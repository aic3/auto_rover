// A simulated drivetrain for the host tests: four DC gearmotors whose speed
// follows the duty with a first-order lag, and encoders that count whole
// counts. The numbers are rough guesses for the JGA25-370 on a 1.5 kg
// rover, there to exercise the control tick, not to model the rover.
#pragma once

#include <math.h>
#include <stdbool.h>
#include <stdint.h>

#include "board_config.h"

#define PLANT_TAU_S 0.08f        // speed lag of a loaded wheel
#define PLANT_BRAKE_TAU_S 0.03f  // a short brake stops it faster
#define PLANT_FRICTION 0.04f     // duty lost to friction

typedef struct {
    double angle[ROVER_WHEELS];  // rad, forward positive
    float speed[ROVER_WHEELS];   // rad/s
    float voltage;
} plant_t;

static inline void plant_init(plant_t *plant, float voltage)
{
    for (int i = 0; i < ROVER_WHEELS; i++) {
        plant->angle[i] = 0.0;
        plant->speed[i] = 0.0f;
    }
    plant->voltage = voltage;
}

static inline void plant_step(plant_t *plant, const rover_outputs_t *out, float dt)
{
    for (int i = 0; i < ROVER_WHEELS; i++) {
        float target = 0.0f;
        float tau = PLANT_TAU_S;
        if (out->brake[i]) {
            tau = PLANT_BRAKE_TAU_S;
        } else if (fabsf(out->duty[i]) > PLANT_FRICTION) {
            target = BOARD_WHEEL_KV * plant->voltage * (out->duty[i] - copysignf(PLANT_FRICTION, out->duty[i]));
        }
        plant->speed[i] += (target - plant->speed[i]) * dt / tau;
        if (out->brake[i] && fabsf(plant->speed[i]) < 0.05f) {
            plant->speed[i] = 0.0f;   // a short brake holds the wheel once it's nearly stopped
        }
        plant->angle[i] += plant->speed[i] * dt;
    }
}

// The count each encoder shows, with its wiring's direction.
static inline void plant_counts(const plant_t *plant, int64_t counts[ROVER_WHEELS])
{
    static const bool invert[ROVER_WHEELS] = BOARD_ENCODER_INVERT;
    for (int i = 0; i < ROVER_WHEELS; i++) {
        double count = floor(plant->angle[i] * BOARD_ENCODER_COUNTS_PER_REV / (2.0 * M_PI));
        counts[i] = (int64_t)(invert[i] ? -count : count);
    }
}
