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
    float stall_s;              // s near full duty without the wheel following before we call it a fault
    float fault_hold_s;         // s a faulted wheel stays braked before it tries again
    unsigned max_stalls;        // stalls in a row before the wheel gives up until wheel_pid_retry
    float recovered_s;          // s of following the setpoint that end a row of stalls
} wheel_pid_config_t;

typedef struct {
    float setpoint;             // rad/s, after the ramp
    float integral;             // rad
    float stalled_s;            // how long the duty has been near full without the wheel following
    float fault_s;              // > 0 while the wheel is held braked after a stall
    unsigned faults;            // stalls since startup
    unsigned row;               // stalls in a row
    float following_s;          // how long the wheel has followed its setpoint
    bool gave_up;               // max_stalls in a row: braked until wheel_pid_retry
} wheel_pid_t;

void wheel_pid_init(wheel_pid_t *pid);
// Starts the loop over. Keeps the fault count, and a fault in progress.
void wheel_pid_reset(wheel_pid_t *pid);
bool wheel_pid_faulted(const wheel_pid_t *pid);
// Lets a wheel that gave up try again. rover.c calls it once the commands have
// stopped, so whoever is driving has to let go first.
void wheel_pid_retry(wheel_pid_t *pid);
// A dead, unplugged or reversed encoder would make the PI loop drive its
// wheel at full duty. So when the duty stays at 0.9 or more for stall_s while
// the wheel turns at under a quarter of the setpoint in its direction (or
// backward), we brake that wheel for fault_hold_s, then try again. A wheel
// that's blocked by an obstacle gets the same treatment, which also saves the
// motor and the driver. After max_stalls in a row it gives up: pushing on at
// full duty every couple of seconds would only heat the motor.
//
// One control step. Returns the duty from -1 to 1. *brake is true when the
// wheel should be held by a short brake instead, which is whenever the
// command and the ramped setpoint are both 0. A command that isn't finite
// counts as 0.
float wheel_pid_step(wheel_pid_t *pid, const wheel_pid_config_t *config, float command, float measured,
                     float battery_voltage, float dt, bool *brake);
