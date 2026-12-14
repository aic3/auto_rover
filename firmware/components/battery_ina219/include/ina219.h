// The INA219 on I2C (address 0x40): the pack's voltage and current for
// BATTERY frames. The shunt and the current's sign come from the board header.
#pragma once

#include <stdint.h>

#include "driver/i2c_master.h"
#include "esp_err.h"

esp_err_t ina219_init(i2c_master_bus_handle_t bus, uint8_t address, float shunt_ohms, float current_sign);
esp_err_t ina219_read(float *volts, float *amps);
