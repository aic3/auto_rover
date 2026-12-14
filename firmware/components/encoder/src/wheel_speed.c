// A wheel's angle and speed from its encoder count. See wheel_speed.h.
#include "wheel_speed.h"

#include <math.h>
#include <string.h>

#define SLOTS (WHEEL_SPEED_WINDOW + 1)

void wheel_speed_init(wheel_speed_t *wheel, double counts_per_rev, bool invert)
{
    memset(wheel, 0, sizeof *wheel);
    wheel->rad_per_count = (invert ? -2.0 : 2.0) * M_PI / counts_per_rev;
    wheel->newest = -1;
}

void wheel_speed_update(wheel_speed_t *wheel, int64_t count, int64_t now_us)
{
    wheel->newest = (wheel->newest + 1) % SLOTS;
    wheel->counts[wheel->newest] = count;
    wheel->times_us[wheel->newest] = now_us;
    if (wheel->filled < SLOTS) {
        wheel->filled++;
    }
}

float wheel_speed_angle(const wheel_speed_t *wheel)
{
    if (wheel->filled == 0) {
        return 0.0f;
    }
    double angle = fmod((double)wheel->counts[wheel->newest] * wheel->rad_per_count + M_PI, 2.0 * M_PI);
    if (angle < 0.0) {
        angle += 2.0 * M_PI;
    }
    angle -= M_PI;
    // Rounding can land a hair past the top of the range.
    return angle >= M_PI ? (float)-M_PI : (float)angle;
}

float wheel_speed_rate(const wheel_speed_t *wheel)
{
    if (wheel->filled < 2) {
        return 0.0f;
    }
    int oldest = wheel->filled < SLOTS ? 0 : (wheel->newest + 1) % SLOTS;
    int64_t dt = wheel->times_us[wheel->newest] - wheel->times_us[oldest];
    if (dt <= 0) {
        return 0.0f;
    }
    return (float)((double)(wheel->counts[wheel->newest] - wheel->counts[oldest]) * wheel->rad_per_count / (dt * 1e-6));
}
