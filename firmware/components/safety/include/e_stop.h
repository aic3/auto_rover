// The e-stop button's circuit (boards/*.h): the ESP32 drives the motor
// drivers' STBY line through the button's normally closed contact and reads
// the driver side back. Pressing the button, or a broken wire, drops STBY in
// hardware, so the motors stop even if the firmware hangs, and reads as pressed.
#pragma once

#include <stdbool.h>

#include "esp_err.h"

esp_err_t e_stop_init(int stby_pin, int sense_pin);
// True while the button is pressed or its circuit is open.
bool e_stop_pressed(void);
