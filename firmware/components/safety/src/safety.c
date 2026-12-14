// When the wheels may turn. See safety.h.
#include "safety.h"

#include <string.h>

void safety_init(safety_t *safety, const safety_config_t *config)
{
    memset(safety, 0, sizeof *safety);
    safety->config = *config;
}

void safety_command(safety_t *safety, int64_t now_us)
{
    safety->have_command = true;
    safety->last_command_us = now_us;
}

safety_reason_t safety_check(safety_t *safety, int64_t now_us, bool button_pressed, bool rc_stop)
{
    // A press counts at once. A release counts once it has held, so contact bounce can't restart the motors.
    if (button_pressed) {
        safety->button = true;
        safety->button_released_us = now_us;
    } else if (safety->button && now_us - safety->button_released_us >= safety->config.release_hold_us) {
        safety->button = false;
    }
    if (safety->button || rc_stop) {
        safety->stopped_by_e_stop = true;
        safety->cleared = false;
        return safety->button ? SAFETY_E_STOP_BUTTON : SAFETY_E_STOP_RC;
    }
    if (safety->stopped_by_e_stop) {
        if (!safety->cleared) {
            safety->cleared = true;
            safety->e_stop_cleared_us = now_us;
        }
        if (!safety->have_command || safety->last_command_us <= safety->e_stop_cleared_us) {
            return SAFETY_WAIT_FOR_COMMAND;
        }
        safety->stopped_by_e_stop = false;
    }
    if (!safety->have_command) {
        return SAFETY_NO_COMMAND;
    }
    if (now_us - safety->last_command_us > safety->config.cmd_timeout_us) {
        return SAFETY_STALE_COMMAND;
    }
    return SAFETY_DRIVE;
}

bool safety_button(const safety_t *safety)
{
    return safety->button;
}

const char *safety_reason_name(safety_reason_t reason)
{
    switch (reason) {
    case SAFETY_DRIVE: return "driving";
    case SAFETY_NO_COMMAND: return "no wheel command yet";
    case SAFETY_STALE_COMMAND: return "wheel commands stopped";
    case SAFETY_E_STOP_BUTTON: return "e-stop button";
    case SAFETY_E_STOP_RC: return "RC e-stop or RC link lost";
    case SAFETY_WAIT_FOR_COMMAND: return "e-stop cleared, waiting for a new wheel command";
    }
    return "?";
}
