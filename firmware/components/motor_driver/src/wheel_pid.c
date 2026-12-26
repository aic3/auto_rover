// Speed control for one wheel. See wheel_pid.h.
#include "wheel_pid.h"

#include <math.h>

static float clamp(float value, float limit)
{
    return value > limit ? limit : (value < -limit ? -limit : value);
}

#define STALL_DUTY 0.9f
#define STALL_FRACTION 0.25f

void wheel_pid_init(wheel_pid_t *pid)
{
    *pid = (wheel_pid_t){0};
}

void wheel_pid_reset(wheel_pid_t *pid)
{
    pid->setpoint = 0.0f;
    pid->integral = 0.0f;
    pid->stalled_s = 0.0f;
    pid->following_s = 0.0f;
}

void wheel_pid_retry(wheel_pid_t *pid)
{
    pid->gave_up = false;
    pid->row = 0;
}

bool wheel_pid_faulted(const wheel_pid_t *pid)
{
    return pid->fault_s > 0.0f || pid->gave_up;
}

float wheel_pid_step(wheel_pid_t *pid, const wheel_pid_config_t *config, float command, float measured,
                     float battery_voltage, float dt, bool *brake)
{
    if (wheel_pid_faulted(pid)) {
        pid->fault_s -= dt;
        if (pid->fault_s < 1e-4f) {   // float steps don't land on 0 exactly
            pid->fault_s = 0.0f;
        }
        pid->setpoint = 0.0f;
        pid->integral = 0.0f;
        *brake = true;
        return 0.0f;
    }
    float target = isfinite(command) ? clamp(command, config->max_speed) : 0.0f;
    float step = config->accel * dt;
    if (target > pid->setpoint + step) {
        pid->setpoint += step;
    } else if (target < pid->setpoint - step) {
        pid->setpoint -= step;
    } else {
        pid->setpoint = target;
    }
    if (target == 0.0f && pid->setpoint == 0.0f) {
        pid->integral = 0.0f;
        *brake = true;
        return 0.0f;
    }
    *brake = false;
    if (!isfinite(measured)) {
        measured = pid->setpoint;
    }
    float volts = (isfinite(battery_voltage) && battery_voltage >= config->min_voltage) ? battery_voltage : config->nominal_voltage;
    float feedforward = pid->setpoint / (config->kv * volts);
    if (pid->setpoint != 0.0f) {
        feedforward += copysignf(config->static_duty, pid->setpoint);
    }
    float error = pid->setpoint - measured;
    float integral = pid->integral + error * dt;
    float duty = feedforward + config->kp * error + config->ki * integral;
    // Anti-windup: don't integrate further into saturation.
    if (fabsf(duty) <= 1.0f || (duty > 0.0f) != (error > 0.0f)) {
        pid->integral = integral;
    } else {
        duty = feedforward + config->kp * error + config->ki * pid->integral;
    }
    duty = clamp(duty, 1.0f);
    // measured / setpoint below a quarter, or negative, while near full duty: a stall.
    if (fabsf(duty) >= STALL_DUTY && measured * pid->setpoint < STALL_FRACTION * pid->setpoint * pid->setpoint) {
        pid->stalled_s += dt;
        if (pid->stalled_s >= config->stall_s) {
            pid->faults++;
            pid->row++;
            pid->gave_up = pid->row >= config->max_stalls;
            pid->fault_s = config->fault_hold_s;
            wheel_pid_reset(pid);
            *brake = true;
            return 0.0f;
        }
    } else {
        pid->stalled_s = 0.0f;
    }
    if (measured * pid->setpoint > STALL_FRACTION * pid->setpoint * pid->setpoint) {
        pid->following_s += dt;
        if (pid->following_s >= config->recovered_s) {
            pid->row = 0;
        }
    } else {
        pid->following_s = 0.0f;
    }
    return duty;
}
