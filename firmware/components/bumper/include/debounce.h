// A switch input that changes only after holding its new level for hold_us.
// Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    bool state;
    bool last_raw;
    int64_t raw_since_us;
    uint32_t hold_us;
} debounce_t;

void debounce_init(debounce_t *debounce, uint32_t hold_us, bool initial);
bool debounce_update(debounce_t *debounce, bool raw, int64_t now_us);
