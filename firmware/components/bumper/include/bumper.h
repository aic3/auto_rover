// The two bumper microswitches (boards/*.h). Raw levels: rover.c debounces them.
#pragma once

#include <stdbool.h>

#include "esp_err.h"

esp_err_t bumper_init(const int pins[2], int pressed_level);
// True while the switch reads pressed: left is 0, right is 1.
bool bumper_pressed(int which);
