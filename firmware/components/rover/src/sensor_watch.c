// When to start an I2C sensor again. See sensor_watch.h.
#include "sensor_watch.h"

#include <string.h>

void sensor_watch_init(sensor_watch_t *watch, uint32_t silent_us, uint32_t retry_us)
{
    memset(watch, 0, sizeof *watch);
    watch->silent_us = silent_us;
    watch->retry_us = retry_us;
}

bool sensor_watch_due(sensor_watch_t *watch, int64_t now_us)
{
    uint32_t limit_us = watch->heard ? watch->silent_us : watch->retry_us;
    if (watch->running && now_us - watch->last_good_us > limit_us) {
        watch->running = false;
        watch->heard = false;
        watch->next_start_us = now_us;
    }
    return !watch->running && now_us >= watch->next_start_us;
}

void sensor_watch_started(sensor_watch_t *watch, int64_t now_us, bool ok)
{
    if (watch->starts < UINT16_MAX) {
        watch->starts++;
    }
    watch->running = ok;
    watch->heard = false;
    watch->last_good_us = now_us;
    watch->next_start_us = now_us + watch->retry_us;
}

void sensor_watch_good(sensor_watch_t *watch, int64_t now_us)
{
    watch->heard = true;
    watch->last_good_us = now_us;
}

bool sensor_watch_healthy(const sensor_watch_t *watch)
{
    return watch->running && (watch->heard || watch->starts == 1);
}

uint16_t sensor_watch_restarts(const sensor_watch_t *watch)
{
    return watch->starts > 0 ? watch->starts - 1 : 0;
}
