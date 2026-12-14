// Quadrature encoders on the ESP32-S3's pulse counter (PCNT): one unit per
// wheel, both channels, all four edges, with a glitch filter. The PCNT's
// 16-bit counter is extended by the driver into a 32-bit int, which at the
// proposed 1980 counts per turn lasts about a million wheel turns.
#pragma once

#include <stdint.h>

#include "esp_err.h"

#define ENCODER_WHEELS 4

esp_err_t encoder_init(const int a_pins[ENCODER_WHEELS], const int b_pins[ENCODER_WHEELS]);
// The count since startup, as the encoder's wiring gives it.
int64_t encoder_count(int wheel);
