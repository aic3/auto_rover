// Stops the wheels when the pack is nearly empty, before its own protection
// board cuts everything off at once or a cell gets damaged. On a low pack the
// Pi locks Nav2 out and later shuts itself down (twinrover_base), but it lets
// a person keep driving, so this is what stops the rover. The voltage sags
// under load, so it must stay below stop_v for hold_us, and a stopped pack
// recovers a little, so it must come back above resume_v before the wheels
// turn again. Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    float stop_v;           // V, the whole pack
    float resume_v;
    float min_plausible_v;  // below this the reading is wrong or the pack is off, so it doesn't count
    uint32_t hold_us;
} battery_cutoff_config_t;

typedef struct {
    battery_cutoff_config_t config;
    bool stopped;
    bool crossing;          // on the far side of the voltage that would change stopped, since since_us
    int64_t since_us;
    int64_t last_known_us;
} battery_cutoff_t;

void battery_cutoff_init(battery_cutoff_t *cutoff, const battery_cutoff_config_t *config);
// True while the wheels must stay stopped. An unknown voltage (NAN)
// changes nothing, so a lost reading doesn't start the count again. After
// hold_us with no reading, the count does start again.
bool battery_cutoff_update(battery_cutoff_t *cutoff, float volts, int64_t now_us);
