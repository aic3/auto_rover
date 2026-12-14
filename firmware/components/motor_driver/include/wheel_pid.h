// Speed control for one wheel: a ramp on the setpoint, feedforward from the
// motor's speed per volt, and a PI loop on the measured speed.
//
//     duty = setpoint / (kv * battery) + static_duty * sign(setpoint) + kp * error + ki * integral
//
// Every gain is proposed until iteration 1's wheel step response (system
// identification in docs/iterations.md). Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>

typedef struct {
    float kp;                   // duty per rad/s of error
    float ki;                   // duty per rad of integrated error
    float kv;                   // no-load wheel speed per volt, rad/s/V
    float static_duty;          // added in the direction of travel to get past friction
    float max_speed;            // rad/s, commands beyond it are cut to it
    float accel;                // rad/s^2, how fast the setpoint follows the command
    float nominal_voltage;      // V, used while the battery reading is missing or implausible
    float min_voltage;          // V, below this a battery reading is taken as missing
} wheel_pid_config_t;

typedef struct {
    float setpoint;             // rad/s, after the ramp
    float integral;             // rad
} wheel_pid_t;

void wheel_pid_reset(wheel_pid_t *pid);
// One control step. Returns the duty from -1 to 1. *brake is true when the
// wheel should be held by a short brake instead, which is whenever the
// command and the ramped setpoint are both 0. A command that isn't finite
// counts as 0.
float wheel_pid_step(wheel_pid_t *pid, const wheel_pid_config_t *config, float command, float measured,
                     float battery_voltage, float dt, bool *brake);
