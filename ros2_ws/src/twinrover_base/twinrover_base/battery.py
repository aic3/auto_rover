"""The battery topic from the INA219's voltage and current (ADR 0011).

The ESP32 sends the pack voltage and current. We smooth the voltage, look up
the charge left on the profile's power.battery.cell_curve, and say when it
crosses cell_low_v and cell_critical_v. Under load the voltage sags, so the
charge reads low while the rover drives. The smoothing hides short bursts,
not a long climb, and the curve is proposed until we measure the pack.
"""

import math

# sensor_msgs/BatteryState constants, kept here so this file needs no ROS.
STATUS_UNKNOWN, STATUS_CHARGING, STATUS_DISCHARGING, STATUS_NOT_CHARGING = 0, 1, 2, 3
HEALTH_GOOD, HEALTH_DEAD, HEALTH_OVERVOLTAGE = 1, 3, 4
TECHNOLOGY_LION = 2

# Below this, in amps either way, the pack is idle: the INA219's offset is a few mA.
IDLE_CURRENT_A = 0.05
# A cell this far above the curve's top is overcharged, or the reading is wrong.
OVERVOLTAGE_MARGIN_V = 0.05
# A level clears only once the cell is this far back above it, so it doesn't flap.
HYSTERESIS_V = 0.05

# No cell in use reads this low: the pack is switched off, as on bench power,
# or the reading is wrong. The firmware's BOARD_PACK_MIN_V is the same limit.
MIN_CELL_V = 2.0

OK, LOW, CRITICAL = "ok", "low", "critical"


class BatteryModel:
    def __init__(self, battery):
        self.cells = battery["cells"]
        self.capacity_ah = float(battery["capacity_ah"])
        self.curve = [(float(v), float(p)) for v, p in battery["cell_curve"]]
        self.low_v = float(battery["cell_low_v"])
        self.critical_v = float(battery["cell_critical_v"])
        self.cutoff_v = float(battery["cell_cutoff_v"])

    @classmethod
    def from_profile(cls, profile):
        return cls(profile["power"]["battery"])

    def percent(self, cell_v):
        """Charge left, 0 to 100, for one cell's voltage, interpolated on the curve."""
        if not math.isfinite(cell_v):
            return math.nan
        if cell_v <= self.curve[0][0]:
            return 0.0
        for (v0, p0), (v1, p1) in zip(self.curve, self.curve[1:]):
            if cell_v <= v1:
                return p0 + (p1 - p0) * (cell_v - v0) / (v1 - v0)
        return 100.0

    def status(self, current_a):
        if not math.isfinite(current_a):
            return STATUS_UNKNOWN
        if current_a > IDLE_CURRENT_A:
            return STATUS_CHARGING
        if current_a < -IDLE_CURRENT_A:
            return STATUS_DISCHARGING
        return STATUS_NOT_CHARGING

    def health(self, raw_cell_v, cell_v):
        """Overvoltage from the raw reading, so a spike shows. Dead from the smoothed one, so a sag doesn't."""
        if math.isfinite(raw_cell_v) and raw_cell_v > self.curve[-1][0] + OVERVOLTAGE_MARGIN_V:
            return HEALTH_OVERVOLTAGE
        if math.isfinite(cell_v) and cell_v < self.curve[0][0]:
            return HEALTH_DEAD
        return HEALTH_GOOD


class Smoother:
    """A first-order low-pass on the cell voltage, with time constant tau_s."""

    def __init__(self, tau_s):
        if not (math.isfinite(tau_s) and tau_s >= 0):
            raise ValueError(f"tau_s must be 0 or more seconds, got {tau_s}")
        self.tau_s = tau_s
        self.value = None
        self.at = None

    def update(self, value, now_s):
        """The smoothed value after this reading. A NaN reading or one older than the last is skipped."""
        if not math.isfinite(value):
            return self.value if self.value is not None else math.nan
        if self.value is None or self.tau_s == 0:
            self.value, self.at = value, now_s
        elif now_s > self.at:
            self.value += (1.0 - math.exp(-(now_s - self.at) / self.tau_s)) * (value - self.value)
            self.at = now_s
        return self.value


class Levels:
    """OK, LOW or CRITICAL from the smoothed cell voltage, with hysteresis."""

    def __init__(self, low_v, critical_v):
        self.low_v, self.critical_v = low_v, critical_v
        self.level = OK

    def update(self, cell_v):
        """The new level, or None if it didn't change."""
        if not math.isfinite(cell_v):
            return None
        new = CRITICAL if cell_v < self.critical_v else LOW if cell_v < self.low_v else OK
        # Going down takes effect at once. Coming back up needs HYSTERESIS_V more.
        if self.level == CRITICAL and new != CRITICAL and cell_v < self.critical_v + HYSTERESIS_V:
            new = CRITICAL
        elif self.level != OK and new == OK and cell_v < self.low_v + HYSTERESIS_V:
            new = LOW
        if new == self.level:
            return None
        self.level = new
        return new


class NavLock:
    """On from the first critical level until the pack is back at OK, so in practice until it's charged.

    The voltage comes back up once Nav2 has stopped and the load is off. If
    the lock followed the critical level alone it would then let go, and Nav2,
    whose goal is still active, would drive off again (PR 175 review, F2).

    A pack that reads LOW at the first reading is locked too. After a restart
    we can't tell a low pack from a critical one that has recovered.
    """

    def __init__(self):
        self.on = False
        self.started = False

    def update(self, cell_v, level):
        """Whether the lock is on, given the smoothed cell voltage and its level."""
        if not math.isfinite(cell_v):
            return self.on
        first, self.started = not self.started, True
        if level == CRITICAL or (first and level == LOW):
            self.on = True
        elif level == OK:
            self.on = False
        return self.on


class Battery:
    """One raw reading in, the fields of a BatteryState out, as a dict."""

    def __init__(self, model, tau_s=10.0):
        self.model = model
        self.smoother = Smoother(tau_s)
        self.levels = Levels(model.low_v, model.critical_v)
        self.lock = NavLock()
        self.known = False   # whether the last reading was one of a pack that's switched on
        self.empty = False   # the wheels have stopped for low voltage, or should have

    def wheels_stopped(self):
        """The ESP32 says it stopped the wheels for low voltage. It names the e-stop instead while that's on."""
        self.empty = True

    def update(self, voltage, current, now_s):
        """(fields, level change or None)."""
        self.known = math.isfinite(voltage) and voltage >= MIN_CELL_V * self.model.cells
        raw_cell = voltage / self.model.cells if self.known else math.nan
        cell = self.smoother.update(raw_cell, now_s)
        percent = self.model.percent(cell)
        fields = {
            "voltage": float(voltage),
            "current": float(current),
            "charge": math.nan,
            "capacity": math.nan,
            "design_capacity": self.model.capacity_ah,
            "percentage": percent / 100.0 if self.known and math.isfinite(percent) else math.nan,
            "power_supply_status": self.model.status(current),
            "power_supply_health": self.model.health(raw_cell, cell),
            "power_supply_technology": TECHNOLOGY_LION,
            "present": self.known,
            # BatteryState asks for one NaN per cell when we know the count but not each voltage.
            "cell_voltage": [math.nan] * self.model.cells,
            "cell_temperature": [],
            "location": "tub",
        }
        change = self.levels.update(cell)
        self.lock.update(cell, self.levels.level)
        # The ESP32 lets the wheels turn again above cell_critical_v, so this ends there too.
        # The level itself stays critical for HYSTERESIS_V more.
        if cell > self.model.critical_v:
            self.empty = False
        elif cell < self.model.cutoff_v:
            self.empty = True
        return fields, change
