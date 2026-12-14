// Speed control for one wheel. See wheel_pid.h.
#include "wheel_pid.h"

#include <math.h>

static float clamp(float value, float limit)
{
    return value > limit ? limit : (value < -limit ? -limit : value);
}

void wheel_pid_reset(wheel_pid_t *pid)
{
    pid->setpoint = 0.0f;
    pid->integral = 0.0f;
}

float wheel_pid_step(wheel_pid_t *pid, const wheel_pid_config_t *config, float command, float measured,
                     float battery_voltage, float dt, bool *brake)
{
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
    return clamp(duty, 1.0f);
}
