// When the wheels may turn. This is the safety that lives below everything
// else (firmware/README.md): it needs no Pi, no Wi-Fi and no ROS clock.
//
// The motors stop, and the PID starts over, while any of these holds:
//
// - the e-stop button is pressed, or was released less than release_hold_us ago,
// - the RC e-stop is on, or the RC link is lost (rc_receiver decides),
// - no good WHEEL_CMD has come for cmd_timeout_us (drive.cmd_timeout_s,
//   proposed 0.5 s in docs/base-protocol.md), or none has come yet,
// - an e-stop cleared and the commands haven't gone quiet for rearm_quiet_us
//   since. A source that kept sending through the stop, such as a held stick
//   or a Nav2 goal, can't drive the rover off the moment someone lets the
//   button up. We don't take a command of 0 as the all-clear, because the
//   collision monitor sends 0 for a source that still wants to move while
//   something, such as the person at the button, stands in front of it.
//
// The button also cuts the motor drivers' standby line in hardware
// (firmware/README.md), so it stops the motors even if this code hangs.
// Pure C with no ESP-IDF, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t cmd_timeout_us;
    uint32_t release_hold_us;   // a released button must stay released this long
    uint32_t rearm_quiet_us;    // no WHEEL_CMD for this long after an e-stop before one counts again.
                                // Must be more than cmd_timeout_us, and safety_init raises it if it isn't
} safety_config_t;

typedef enum {
    SAFETY_DRIVE = 0,
    SAFETY_NO_COMMAND,          // no WHEEL_CMD since startup
    SAFETY_STALE_COMMAND,       // the last WHEEL_CMD is older than cmd_timeout_us
    SAFETY_E_STOP_BUTTON,
    SAFETY_E_STOP_RC,
    SAFETY_WAIT_FOR_QUIET,      // an e-stop cleared, waiting for the commands to stop
    SAFETY_LOW_BATTERY,         // the pack is nearly empty (rover/battery_cutoff.h). rover.c sets this one
    SAFETY_STALLED,             // a wheel stalled and all four are held (wheel_pid.h). rover.c sets this one
} safety_reason_t;
// The numbers go to the Pi in HEALTH frames, so add new reasons at the end
// and in REASONS in twinrover_base's protocol.py.
#define SAFETY_REASONS 8

typedef struct {
    safety_config_t config;
    bool have_command;
    int64_t last_command_us;
    bool button;                // the button as reported: pressed, or released for less than release_hold_us
    int64_t button_released_us;
    bool stopped_by_e_stop;     // until the commands have gone quiet after it
    bool cleared;               // the e-stop has cleared since it stopped us, at e_stop_cleared_us
    int64_t e_stop_cleared_us;
} safety_t;

void safety_init(safety_t *safety, const safety_config_t *config);
// A good WHEEL_CMD arrived at now_us.
void safety_command(safety_t *safety, int64_t now_us);
// Call once per control tick with the raw button and the RC e-stop.
safety_reason_t safety_check(safety_t *safety, int64_t now_us, bool button_pressed, bool rc_stop);
// The button as STATUS reports it, after the last safety_check.
bool safety_button(const safety_t *safety);
const char *safety_reason_name(safety_reason_t reason);
