// A wheel's angle and speed from its encoder count.
//
// The angle is wrapped to [-pi, pi), which keeps an f32's precision however
// far the rover drives. twinrover_base takes each change the short way
// (odometry.py). The speed is the count's change over the last
// WHEEL_SPEED_WINDOW updates, which at 100 Hz and the proposed 1980 counts per
// turn resolves about 0.08 rad/s. Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#define WHEEL_SPEED_WINDOW 4

typedef struct {
    double rad_per_count;       // negative for a wheel whose encoder counts backward
    int64_t counts[WHEEL_SPEED_WINDOW + 1];
    int64_t times_us[WHEEL_SPEED_WINDOW + 1];
    int filled;
    int newest;
} wheel_speed_t;

void wheel_speed_init(wheel_speed_t *wheel, double counts_per_rev, bool invert);
void wheel_speed_update(wheel_speed_t *wheel, int64_t count, int64_t now_us);
float wheel_speed_angle(const wheel_speed_t *wheel);   // rad, wrapped to [-pi, pi)
float wheel_speed_rate(const wheel_speed_t *wheel);    // rad/s, 0 until two updates
