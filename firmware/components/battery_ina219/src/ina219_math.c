// The INA219's registers in volts and amps. See ina219_math.h.
#include "ina219_math.h"

float ina219_bus_volts(uint16_t reg)
{
    return (float)(reg >> 3) * 0.004f;
}

float ina219_shunt_volts(uint16_t reg)
{
    return (float)(int16_t)reg * 10e-6f;
}

void ina219_pack(uint16_t shunt_reg, uint16_t bus_reg, float shunt_ohms, float current_sign, float *volts, float *amps)
{
    float shunt = ina219_shunt_volts(shunt_reg);
    *volts = ina219_bus_volts(bus_reg) + shunt;
    *amps = current_sign * shunt / shunt_ohms;
}
