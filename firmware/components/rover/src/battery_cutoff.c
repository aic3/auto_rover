// Stops the wheels when the pack is nearly empty. See battery_cutoff.h.
#include "battery_cutoff.h"

#include <math.h>
#include <string.h>

void battery_cutoff_init(battery_cutoff_t *cutoff, const battery_cutoff_config_t *config)
{
    memset(cutoff, 0, sizeof *cutoff);
    cutoff->config = *config;
}

bool battery_cutoff_update(battery_cutoff_t *cutoff, float volts, int64_t now_us)
{
    const battery_cutoff_config_t *c = &cutoff->config;
    bool known = isfinite(volts) && volts >= c->min_plausible_v;
    if (cutoff->crossing && now_us - cutoff->last_known_us > c->hold_us) {
        cutoff->crossing = false;
    }
    if (!known) {
        return cutoff->stopped;
    }
    cutoff->last_known_us = now_us;
    bool change = cutoff->stopped ? volts > c->resume_v : volts < c->stop_v;
    if (!change) {
        cutoff->crossing = false;
    } else if (!cutoff->crossing) {
        cutoff->crossing = true;
        cutoff->since_us = now_us;
    } else if (now_us - cutoff->since_us >= c->hold_us) {
        cutoff->stopped = !cutoff->stopped;
        cutoff->crossing = false;
    }
    return cutoff->stopped;
}
