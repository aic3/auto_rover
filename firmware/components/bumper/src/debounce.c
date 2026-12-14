// A switch input with debouncing. See debounce.h.
#include "debounce.h"

void debounce_init(debounce_t *debounce, uint32_t hold_us, bool initial)
{
    debounce->state = initial;
    debounce->last_raw = initial;
    debounce->raw_since_us = 0;
    debounce->hold_us = hold_us;
}

bool debounce_update(debounce_t *debounce, bool raw, int64_t now_us)
{
    if (raw != debounce->last_raw) {
        debounce->last_raw = raw;
        debounce->raw_since_us = now_us;
    }
    if (raw != debounce->state && now_us - debounce->raw_since_us >= debounce->hold_us) {
        debounce->state = raw;
    }
    return debounce->state;
}
