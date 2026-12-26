// When to start an I2C sensor again. A loose connector, a brownout or a hung
// bus can silence a sensor at any time, and one that's slow to power up can
// miss its first start. So main.c asks this before each pass, and restarts a
// sensor that didn't start or has gone quiet. Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t silent_us;     // no good reading for this long means it's gone
    uint32_t retry_us;      // how long to wait after a start that failed
    bool running;           // it started, and hasn't been silent for silent_us
    bool heard;             // a good reading came since it last started
    int64_t last_good_us;   // or when it started
    int64_t next_start_us;
    uint16_t starts;        // tries so far, the first one included
} sensor_watch_t;

void sensor_watch_init(sensor_watch_t *watch, uint32_t silent_us, uint32_t retry_us);
// True when the sensor should be started now. Call sensor_watch_started with the outcome.
bool sensor_watch_due(sensor_watch_t *watch, int64_t now_us);
void sensor_watch_started(sensor_watch_t *watch, int64_t now_us, bool ok);
void sensor_watch_good(sensor_watch_t *watch, int64_t now_us);
// True while good readings come. A first start that worked counts as healthy
// until silent_us, so a normal power-up doesn't report a missing sensor.
bool sensor_watch_healthy(const sensor_watch_t *watch);
// How often it was started again after the first time.
uint16_t sensor_watch_restarts(const sensor_watch_t *watch);
