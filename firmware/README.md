# Firmware (ESP32-S3)

Real-time tier: motor PWM and PID, encoders, IMU, battery monitor, bumper switches, RC receiver and the hardware e-stop. It talks to `twinrover_base` on the Pi with our own framed protocol over USB serial or Wi-Fi UDP ([docs/base-protocol.md](../docs/base-protocol.md), [ADR 0011](../docs/adr/0011-own-protocol-for-the-esp32-link.md)). The Pi applies the stale-command rule and the skid-steer math and sends wheel speeds.

**Status, 2026-12-29:** version 0.5.0 builds with ESP-IDF v6.1.1 and passes its host tests, but it hasn't run on an ESP32 yet. Every pin, gain and count in [boards/twinrover_v1_rA.h](boards/twinrover_v1_rA.h) is proposed. Run the bench checks below before the wheels touch the ground. The ToF imagers and the bumpers come in iteration 3.

## Layout (ESP-IDF)

```
firmware/
  main/                    Wiring only: reads the board config, starts components, runs the control and sensor tasks
  components/
    pi_link/               Frames to and from the Pi (protocol.c), over USB serial or UDP (pi_link.c)
    rover/                 The 100 Hz control tick: safety, wheel PID and frames out, the low-voltage stop
                           (battery_cutoff.c) and when to restart a sensor (sensor_watch.c), in pure C
    safety/                When the wheels may turn (safety.c), and the e-stop button's circuit (e_stop.c)
    motor_driver/          Wheel speed PID (wheel_pid.c) and the two TB6612FNG drivers (tb6612.c)
    encoder/               Wheel angle and speed from counts (wheel_speed.c), and the PCNT (encoder.c)
    imu_bno085/            SH-2 reports (shtp.c) and the BNO085 on I2C (bno085.c)
    battery_ina219/        Register math (ina219_math.c) and the INA219 on I2C (ina219.c)
    bumper/                Debouncing (debounce.c) and the microswitch pins (bumper.c)
    rc_receiver/           SBUS from a RadioLink receiver (sbus.c) or CRSF from an ExpressLRS one (crsf.c) on a UART
                           (rc_receiver.c), and what the channels mean (rc_channels.c)
  boards/
    twinrover_v1_rA.h      Pin map and hardware options for one electronics revision
    board_config.h         Rates, timeouts and the control tick's settings from the board header
  test/                    Host tests: C unit tests, and pytest against twinrover_base
```

Each component splits into a pure C file, with no ESP-IDF, and a thin driver. The pure files hold every decision: what goes on the wire, when the wheels may turn, the PID, the sensor parsing. `test/` builds them with gcc, so CI tests them without hardware.

## What it does

| Task | Rate | Work |
| --- | --- | --- |
| `control`, core 1, highest priority but one | 100 Hz | Reads the encoders, the e-stop sense pin, the bumpers and the RC e-stop. `rover_tick` decides with `safety.c` whether the wheels may turn, runs each wheel's PID, and sends `WHEEL_STATE` at 50 Hz, `STATUS` at 20 Hz and on every change, `HEALTH` at 1 Hz and on every change, and `FIRMWARE` at startup and every 5 s. Then it sets the motors |
| `sensors`, core 1 | 500 Hz poll | Reads the BNO085 and sends an `IMU` frame with each game rotation vector, 100 Hz. Reads the INA219 and sends `BATTERY` at 2 Hz. Starts either one again if it didn't start or goes quiet |
| `pi_link_rx` | as frames come | Decodes `WHEEL_CMD` frames and hands them to the control tick |
| `rc_receiver` | as bytes come | Parses SBUS or CRSF channels from the receiver, for the e-stop and the sticks |

### Driving from the RC sticks

Put a second two-position switch on channel 6. While it's on, the right stick drives: up and down for speed, left and right to turn. The ESP32 sends the sticks to the Pi in `RC` frames, and `base_bridge` publishes them on `cmd_vel/rc`, which twist_mux puts ahead of every other source. That means bringup has to be running, on the Pi or, for the iteration 1 chassis, on the PC the ESP32 talks to. With a lidar the collision monitor still stops the rover in front of an obstacle. **The chassis has no lidar, so nothing stops it but you and the e-stop.** Centered sticks hold the rover still. Turn the switch off to give Nav2 the rover back. `idf.py menuconfig` can change the channels.

### When the wheels stop

The wheels brake (both motor inputs high, a short brake) and each PID starts over while any of these holds. `HEALTH`, on `diagnostics` in ROS, and the log on the UART console say which.

- **No good `WHEEL_CMD` for 0.5 s**, or none since startup. This is the profile's `drive.cmd_timeout_s`, proposed. The firmware can't read the profile, so `test_board.py` checks that `CMD_TIMEOUT_US` matches it. A command that isn't finite doesn't count.
- **The e-stop button is pressed.** It acts on the next tick, within 10 ms, and a release must hold 50 ms. The button also cuts the drivers' STBY line in hardware, see the wiring below.
- **The RC e-stop is on:** the e-stop channel, channel 5 by default, is at or below 1700 us.
- **The RC link is lost.** Any of these counts, and each one is an e-stop too:
  - The receiver has sent no channels for 250 ms. An ExpressLRS receiver goes silent when it loses the transmitter.
  - An SBUS frame has the failsafe flag, or every frame for 250 ms has the frame-lost flag. We haven't confirmed that the R9DS sets these.
  - The drive switch is on, a stick is off center, and no channel has changed at all for 2 s (`CONFIG_TWINROVER_RC_FROZEN_MS`, proposed, SBUS only). A RadioLink receiver [holds the last positions](https://www.radiolink.com/pixhawk_manual) when it loses the transmitter, unless you set its fail-safe. This is only the backup: at 0.4 m/s the rover goes 0.8 m in 2 s. It also can't see a lost link while Nav2 drives and the sticks are centered, so **the fail-safe on channel 5 has to be set and tested**, see [Setting up the RadioLink AT9](#setting-up-the-radiolink-at9-and-r9ds).
- **An e-stop has cleared, but the commands haven't paused.** The wheels stay stopped until no `WHEEL_CMD` has come for 1 s (proposed), counted from the release at the earliest. So a held stick, a stuck teleop client or an old Nav2 goal can't drive the rover off the moment you let the button up. To drive again, let go of the controls for a second, or send Nav2 a new goal: `goal_guard` on the Pi cancels the old one. A command of 0 doesn't count as the pause, because the collision monitor sends 0 for a source that still wants to move while you stand in front of the rover. This has a limit: the ESP32 only sees that no command arrived, so if Wi-Fi drops for 1 s or more after the release while a stick is still held, it takes that as the pause. Use the USB link on a rover that drives. A lost RC link is an e-stop too, so the same holds after a dropout.
- **The control loop stops.** After 200 ms without a tick, the task watchdog's interrupt drops STBY, which turns every motor off, and then the chip resets. During the reset the STBY pin floats and the pull-down keeps STBY low.
- **A wheel doesn't follow.** If a wheel's duty stays at 0.9 or more for 0.5 s while it turns at under a quarter of its setpoint, or backward, all four wheels brake for 2 s and then try again, and the console logs which wheel stalled. Braking only that one would drag it and pull the rover to one side. That catches an unplugged or reversed encoder, which would otherwise run the wheel at full duty, and a blocked wheel. After three stalls in a row the wheels stay braked until the commands stop for 0.5 s, so a stuck rover doesn't cook its motors. Following the setpoint for 1 s ends the row. All of these are proposed.
- **The pack is nearly empty.** Under 9.0 V for 5 s, 3.0 V a cell, the wheels stop until the pack is back above 9.9 V, in practice until you charge it. The profile's `cell_cutoff_v` and `cell_critical_v` set these, and `test_board.py` checks them. With no battery reading this can't act, and `HEALTH` says so.

A sensor that didn't start, or that has gone quiet (0.5 s for the IMU, 2 s for the INA219), is started again. A start that fails, or that brings no reading, is tried again after 2 s. Before each new try the firmware clocks the I2C bus free, because a device that lost power halfway through a transfer can hold the data line low and silence the other sensor too.

The bumpers don't stop the wheels here. They're reported in `STATUS`, and the Pi's twist_mux locks out every command source but teleop and the RC sticks, so you can still back away. Until they're wired in iteration 3, leave `CONFIG_TWINROVER_BUMPERS_FITTED` off. An unwired pin reads as pressed, which would lock Nav2 out.

The wheel speed loop ramps its setpoint at 20 rad/s² (1 m/s² at the rim), feeds forward the speed per volt from the 130 RPM motor and the measured pack voltage, and adds a PI term. Every gain is in the board header and proposed until system identification.

## Build and flash

You need ESP-IDF v6.1 ([install guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/)). From this folder:

```bash
idf.py set-target esp32s3          # once
idf.py menuconfig                  # TwinRover: the link, Wi-Fi, the Pi's address, the RC receiver and channels
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```

The DevKitC-1 has two USB connectors. **USB** is the ESP32-S3's own port, which carries frames to the Pi as `/dev/ttyACM0`. **UART** goes through the board's USB-UART bridge and carries the log console, so flash and watch logs on that one. Over Wi-Fi, the firmware takes frames only from the Pi's address and port. The ROM prints its boot text on the USB port too, and the firmware sends a lone 0x00 after it, so the Pi's reader drops the text.

`idf.py menuconfig` saves your settings, the Wi-Fi password included, to `firmware/sdkconfig`, which git ignores. Start the Pi's end with the same transport: `ros2 launch twinrover_base base.launch.py transport:=serial` or `transport:=udp`.

## Wiring, board revision A

The pin map is in [boards/twinrover_v1_rA.h](boards/twinrover_v1_rA.h). It's proposed: check each pin against your board before you solder.

- **Motors:** TB6612FNG #1 drives the left side (A front, B rear), #2 the right. Each motor has a PWM pin and two direction pins. VM comes from the pack through the fuse, VCC from the ESP32's 3.3 V.
- **E-stop:** wire the ESP32's STBY pin (GPIO 12) through the button's normally closed contact to both drivers' STBY pins. Put a 10 kOhm resistor from the drivers' STBY to ground, and run the driver side of the button back to the sense pin (GPIO 48). Pressing the button drops STBY in hardware, so the motors stop even if the firmware hangs, and the firmware reads the press on the sense pin. A broken wire also stops the motors and reads as pressed.
- **Power.** From the pack's plus lead: the 10 A fuse, as close to the pack as you can, then the kill switch, then the INA219's shunt, then the motor drivers' VM and the 5 V buck. The P24 panel's charging socket joins between the fuse and the kill switch, so you can charge with the rover switched off. Put a keyed connector, such as an XT30, between the pack and the rest. The half with female contacts goes on the pack's side, so nothing bare carries the pack's voltage when it's unplugged. It can't go in backward, and you can take the pack out without a screwdriver.
- **Charging socket:** it carries the pack's voltage even with the kill switch off. Before you connect it the first time, measure the charger's plug and the socket with a multimeter, and check that plus meets plus. Cover the socket's screw terminals with heat shrink or tape once they're wired.
- **Motor supply capacitor:** 470 µF, 25 V or more, across VM and ground right at the drivers. Its striped lead goes to ground: fitted backward it can burst. The motors' current jumps at each start and stall, and without it the pack's voltage at the drivers and the buck dips and spikes.
- **5 V for the ESP32: one source at a time.** On the rover, the Pi's USB cable powers it. On the bench without a Pi, use the buck on the 5 V pin and leave USB out, or use USB alone. With both, one supply can push current back into the other.
- **Connectors:** put a plug on every lead between the tub and the lid (each motor with its encoder, and the pack), and label both halves, such as FL and RR. The electronics hang under the lid, so otherwise you can't take it off.
- **Encoders:** power them from 3.3 V, not 5 V, because the ESP32-S3's pins aren't 5 V tolerant. The PCNT counts all four edges of both channels.
- **I2C:** the BNO085 (0x4A) and the INA219 (0x40) share SDA GPIO 13 and SCL GPIO 47. Mount the BNO085 with its x axis forward and z up, as the profile's IMU pose has no rotation. Put the INA219's shunt in the pack's positive lead, VIN+ on the pack side.
- **Bumpers:** each KW12-3 wired normally closed to ground on GPIO 3 and 46. A press, or a broken wire, reads high.
- **RC receiver:** the RadioLink R9DS's SBUS signal to GPIO 38, 5 V and ground from the power board. Measure the signal's voltage before you connect it, and set up the transmitter, both as in the next section. Put two-position switches on channel 5, the e-stop, and channel 6, driving from the sticks. The transmitter isn't optional: without one the wheels never turn, unless you turn off `CONFIG_TWINROVER_RC_REQUIRED` for the bench. An ExpressLRS receiver, such as the RP1, works too: its TX goes to the same pin, and you pick CRSF under "RC receiver" in `idf.py menuconfig`.

The INA219 boards we listed carry a 0.1 Ohm shunt, which reads only up to 3.2 A. Four motors near stall draw more, so swap it for a 0.01 Ohm one (2512 size, 2 W or more, 1 %) before the rover drives, and set `BOARD_INA219_SHUNT_OHMS` to 0.01. The whole rover's current then goes through the board's terminals and copper, so feel them for heat after the first loaded run. At 9 A the stock shunt would also turn 8 W into heat and take 0.9 V from the motors. Until then, use the board as it is only for bench checks with the wheels off the ground.

## Setting up the RadioLink AT9 and R9DS

Do these in order, with the rover on a stand, wheels off the ground. Menu names are from the [AT9 manual](https://manualmachine.com/radiolink/at9/19559216-instruction-manual). None of this has been tried on our R9DS yet.

If the AT9 also flies a drone, **take the drone's battery out first**, and never power both at once. Both receivers listen to the same AT9, so the drone's motors could start.

1. **A model of its own.** Hold MODE for 1 s, then PARAMETER, MODEL SEL, and pick an empty memory. The rover's settings then stay apart from the drone's. Check the model's name on the home screen each time you drive. Use a plain airplane model with no mixes, and set the channel count to 10, which [the R9DS needs](https://radiolink.com/r9ds_faq).
2. **Bind.** Give the R9DS 5 V and ground only, with the signal wire off, about 50 cm from the AT9. Turn on the AT9, then the receiver. Press ID SET for 1 s and let go. The LED flashes and then stays on.
3. **SBUS mode.** The LED must be blue or purple. If it's red, press ID SET twice within 1 s. SBUS comes out of the channel 9 connector, according to the AT9S Pro manual.
4. **Measure the signal before it touches the ESP32.** RadioLink doesn't state the level, and GPIO 38 takes 3.3 V at most. A meter straight on the signal shows only an average, far below the real level, because the line is low most of the time. Use an oscilloscope. Without one, put a small diode such as a 1N4148 in line with the signal, stripe away from the receiver, and a 100 nF capacitor from the stripe end to ground, and measure DC volts across the capacitor. It shows the level less about 0.5 V.
   - **Up to about 3 V on the meter, 3.3 V or less on a scope:** wire the signal straight to GPIO 38.
   - **More than that:** put 10 kOhm between the signal and GPIO 38, and 20 kOhm from GPIO 38 to ground. That turns 5 V into 3.3 V. Don't fit them to a 3.3 V signal, which they'd make too weak to read reliably.
5. **Switches.** In AUX-CH, give channel 5 and channel 6 a two-position switch each. Turn on `CONFIG_TWINROVER_LOG_RC`, flash, and watch the console. With a switch on, its channel must read above 1700, and off, well below. Channel 1 must go up with the right stick to the right, and channel 2 up with the stick forward. If one goes the wrong way, flip it under REVERSE. "Bad frames" shouldn't keep climbing.
6. **Fail-safe.** Under F/S, pick channel 5, put its switch in the stop position and press PUSH to store it. Do the same for channel 6, with the switch off. The default, NOR, holds the last position, which is what we can't have. The AT9 sends these to the receiver only about every 2 minutes, so leave both on for 3 minutes.
7. **Switch-off test.** Start bringup as in bench check 6. Turn on both switches, hold the right stick half forward so that the wheels turn, and have someone switch the AT9 off while you hold it. **The wheels must stop within 1 s.** The log shows what stopped them: channel 5 low, flag 0x08, or no channels. If it takes about 2 s, only the backup worked: the fail-safe isn't set, so go back to step 6.
8. **Again, right after power-up.** Switch the rover off and on, and repeat step 7 within a minute. This shows whether the receiver remembers the fail-safe. If it fails, wait 3 minutes after every power-up before you drive.
9. **Again with the sticks centered.** Turn on channel 5 only, drive the wheels with the command from bench check 2, and switch the AT9 off. The wheels must stop within 1 s here too. The backup can't help in this one, so it's the real test of the fail-safe.

Don't put the wheels on the ground until steps 7 to 9 have passed. Repeat them after you change the model's settings, bind again, or swap the receiver. If you can't get them to pass, use an ExpressLRS transmitter with the RP1, which goes silent by itself.

If the rover stops while you hold a stick perfectly still, the backup is too eager. Raise `CONFIG_TWINROVER_RC_FROZEN_MS`, or set it to 0 once steps 7 to 9 pass without it.

## Bench checks

Do these with the rover on a stand, wheels off the ground, before it drives.

1. **E-stop and watchdog first.** Flash, plug the USB port into the Pi or PC, and start the Pi's end on its own: `ros2 launch twinrover_base base.launch.py transport:=serial`. The console should log `wheels: no wheel command yet`, and `firmware` should show the version. Press the button: `e_stop` shows true. Without the RC transmitter on, `E_STOP_RC` keeps `e_stop` true too. Turn `CONFIG_TWINROVER_RC_REQUIRED` off only for this bench work. Topics are in the profile's namespace, such as `/rover_1/e_stop`.
2. **Directions.** Send a slow forward command straight to the bridge: `ros2 topic pub --rate 20 /rover_1/cmd_vel geometry_msgs/msg/TwistStamped "{header: {frame_id: base_footprint}, twist: {linear: {x: 0.1}}}"`. The zero stamp counts as now. Every wheel should turn forward, and `joint_states` should show all four speeds near +2 rad/s. If a wheel turns backward, flip its `BOARD_MOTOR_INVERT`. If it turns forward but reads negative, flip its `BOARD_ENCODER_INVERT`.
3. **Stop.** Stop publishing. The wheels should brake within about 0.5 s, and the console logs `wheels: wheel commands stopped`. Then start again and press the e-stop while they turn: they should stop at once. Leave the publisher running and release the button: the wheels must stay still, and the console logs `wheels: e-stop cleared, waiting for the wheel commands to stop`. Stop the publisher for 2 s and start it again, and they turn.
4. **Counts per turn.** Turn on `CONFIG_TWINROVER_LOG_WHEELS`, mark a wheel, and turn it 10 times by hand. Put a tenth of the count change in `BOARD_ENCODER_COUNTS_PER_REV` and in the profile's `drive.encoder_counts_per_wheel_rev`.
5. **IMU and battery.** `imu/data` should show about +9.8 m/s² on z with the rover level, and `battery` the pack voltage within 0.1 V of a meter. Unplug each sensor's cable for a few seconds and plug it in again: `diagnostics` names it, and its topic comes back.
6. **Sticks.** Set up the transmitter first, as in the section above. Stop the bridge and start the whole bringup, since the bridge alone doesn't turn the sticks into wheel commands: `ros2 launch twinrover_bringup bringup.launch.py profile:=variants/chassis.yaml base:=serial`. Turn on channel 6. Pushing the right stick forward turns every wheel forward, and pushing it right turns the left wheels forward and the right ones back. Hold the stick forward, press the e-stop and release it: the wheels stay still until you've let the stick go for a second.
7. **A blocked wheel.** Hold one wheel with a gloved hand at a slow command. All four should brake, try again twice, and then stay stopped until you stop the command. Do this once, briefly, because it runs the motor at its stall current.
8. **Low voltage.** Run the rover from a bench supply at 11 V instead of the pack, with a slow command. Turn it down to 8.8 V: after 5 s the wheels stop and `diagnostics` says `battery nearly empty`, also after you stop the command. Back at 11 V, the message clears after 5 s. Start the command again, and they turn.

## Tests

```bash
cmake -S firmware/test -B /tmp/firmware-host && cmake --build /tmp/firmware-host
ctest --test-dir /tmp/firmware-host --output-on-failure
FIRMWARE_HOST_BUILD=/tmp/firmware-host PYTHONPATH=ros2_ws/src/twinrover_base:ros2_ws/src/twinrover_description pytest -q firmware/test
```

`test_main.c` unit-tests the pure C files. `test_board.py` checks the board header's rates, wheel speed cap and encoder counts against the profiles and the protocol doc, since the firmware can't read a profile. `test_frames.py` checks that the C and `twinrover_base/protocol.py` write the same bytes, read each other's frames and refuse the same broken ones. `test_rover_sim.py` runs the control tick against a simulated drivetrain (`plant.h`), with wheel commands from `link.Base` and its frames read back by `link.Base` and `WheelOdometry`, as `base_bridge` does. CI's `firmware` job runs all four, then builds the firmware three times with ESP-IDF: as it ships, with the Wi-Fi link and no RC e-stop, and with an ExpressLRS receiver.

## Rules

- **One device, one component.** Adding a sensor adds a component and a line in `main/`, not edits across the codebase.
- **Board revisions are files.** A new wiring layout is a new header in `boards/` and a choice in `main/Kconfig.projbuild`, so older rovers keep building.
- **Safety lives here, below everything else.** The watchdog and e-stop must work with the Pi off, Wi-Fi down, or a learned policy misbehaving.
- **Frames match the protocol doc.** If the firmware needs a new message, add its type to [docs/base-protocol.md](../docs/base-protocol.md) and to `twinrover_base` first, and the topic to [docs/ros2-contract.md](../docs/ros2-contract.md) if it's new.
- **Firmware version is sent** in the `FIRMWARE` frame, at startup and every 5 s, and `base_bridge` publishes it on `firmware`, so every MCAP recording knows which firmware produced it. Bump `PROJECT_VER` in `CMakeLists.txt` with each change that reaches a rover.
