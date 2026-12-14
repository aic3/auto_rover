// Four motors on two TB6612FNG dual drivers: a PWM pin and two direction
// pins per motor (boards/*.h). Forward is positive duty, after each motor's
// wiring inversion. A brake shorts the motor (IN1 and IN2 high), which
// stops it faster than letting it coast.
#pragma once

#include <stdbool.h>

#include "esp_err.h"

#define TB6612_MOTORS 4

typedef struct {
    int pwm[TB6612_MOTORS];
    int in1[TB6612_MOTORS];
    int in2[TB6612_MOTORS];
    bool invert[TB6612_MOTORS];
    unsigned pwm_hz;
} tb6612_config_t;

// Starts with every motor braked.
esp_err_t tb6612_init(const tb6612_config_t *config);
// duty from -1 to 1. brake overrides it.
void tb6612_set(int motor, float duty, bool brake);
