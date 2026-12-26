// The control tick's settings, from the board header and the protocol doc.
// main.c and the host tests both build their rover_config_t here, so the
// tests run the numbers the rover runs.
#pragma once

#include "rover.h"

#ifndef BOARD_HEADER
#define BOARD_HEADER "twinrover_v1_rA.h"
#endif
#include BOARD_HEADER

#define CONTROL_PERIOD_US 10000             // 100 Hz, docs/design.md asks for 100 Hz or more
#define CMD_TIMEOUT_US 500000               // the profile's drive.cmd_timeout_s, proposed 0.5 s
#define E_STOP_RELEASE_HOLD_US 50000
#define E_STOP_REARM_QUIET_US 1000000       // no commands for this long after an e-stop before the wheels may turn, proposed
#define BUMPER_HOLD_US 20000
#define WHEEL_STATE_PERIOD_US 20000         // 50 Hz
#define STATUS_PERIOD_US 50000              // 20 Hz, the bumper's rate_hz
#define FIRMWARE_PERIOD_US 5000000          // the version again every 5 s, for a Pi or recording that starts late
#define RC_PERIOD_US 50000                  // 20 Hz while the drive switch is on, as the other command sources
#define RC_STICK_DEADBAND 0.05f             // of full travel, proposed
#define HEALTH_PERIOD_US 1000000            // 1 Hz
#define BATTERY_PERIOD_US 500000            // 2 Hz
#define IMU_REPORT_PERIOD_US 10000          // 100 Hz, the IMU's rate_hz
#define RC_TIMEOUT_US 250000                // no channels this long means the RC link is lost
#define WHEEL_STALL_S 0.5f                  // near full duty this long without the wheel following is a stall, proposed
#define WHEEL_FAULT_HOLD_S 2.0f             // a stalled wheel stays braked this long, then tries again, proposed
#define WHEEL_MAX_STALLS 3                  // stalls in a row before the wheels stay braked until the commands stop, proposed
#define WHEEL_RECOVERED_S 1.0f              // this long following its setpoint ends a row of stalls, proposed
#define BATTERY_CUTOFF_HOLD_US 5000000      // the pack must stay under BOARD_PACK_CUTOFF_V this long, proposed
#define IMU_SILENT_US 500000                // no IMU reading for this long: start it again. tilt_guard locks at the same age
#define BATTERY_SILENT_US 2000000           // the same for the INA219, four readings
#define SENSOR_RETRY_US 2000000             // between tries to start a sensor that doesn't answer

static inline rover_config_t board_rover_config(const char *commit, const unsigned char version[3])
{
    rover_config_t config = {
        .counts_per_rev = BOARD_ENCODER_COUNTS_PER_REV,
        .encoder_invert = BOARD_ENCODER_INVERT,
        .safety = {.cmd_timeout_us = CMD_TIMEOUT_US, .release_hold_us = E_STOP_RELEASE_HOLD_US,
                   .rearm_quiet_us = E_STOP_REARM_QUIET_US},
        .pid = {
            .kp = BOARD_PID_KP,
            .ki = BOARD_PID_KI,
            .kv = BOARD_WHEEL_KV,
            .static_duty = BOARD_PID_STATIC_DUTY,
            .max_speed = BOARD_WHEEL_MAX_SPEED,
            .accel = BOARD_WHEEL_ACCEL,
            .nominal_voltage = BOARD_PACK_NOMINAL_V,
            .min_voltage = BOARD_PACK_MIN_V,
            .stall_s = WHEEL_STALL_S,
            .fault_hold_s = WHEEL_FAULT_HOLD_S,
            .max_stalls = WHEEL_MAX_STALLS,
            .recovered_s = WHEEL_RECOVERED_S,
        },
        .battery = {
            .stop_v = BOARD_PACK_CUTOFF_V,
            .resume_v = BOARD_PACK_RESUME_V,
            .min_plausible_v = BOARD_PACK_MIN_V,
            .hold_us = BATTERY_CUTOFF_HOLD_US,
        },
        .bumper_hold_us = BUMPER_HOLD_US,
        .wheel_state_period_us = WHEEL_STATE_PERIOD_US,
        .status_period_us = STATUS_PERIOD_US,
        .firmware_period_us = FIRMWARE_PERIOD_US,
        .rc_period_us = RC_PERIOD_US,
        .health_period_us = HEALTH_PERIOD_US,
        .version = {version[0], version[1], version[2]},
        .commit = commit,
        .board = BOARD_NAME,
    };
    return config;
}
