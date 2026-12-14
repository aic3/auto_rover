// The INA219's register values in volts and amps (TI datasheet SBOS448).
// Pure C, so the host tests build it.
#pragma once

#include <stdint.h>

#define INA219_REG_CONFIG 0x00
#define INA219_REG_SHUNT 0x01
#define INA219_REG_BUS 0x02
// 32 V bus range, +-320 mV shunt range, 128-sample averages on both (68 ms
// a conversion), shunt and bus continuous. At 2 Hz the averages cost nothing.
#define INA219_CONFIG 0x3FFF

// Bus voltage: bits 15-3, 4 mV each. This is the voltage on the load side of the shunt.
float ina219_bus_volts(uint16_t reg);
// Shunt voltage: signed, 10 uV each.
float ina219_shunt_volts(uint16_t reg);
// The pack's voltage and current. With the shunt on the high side, the pack
// is at the bus voltage plus the shunt's drop. current_sign is -1 when
// current out of the pack reads positive on the shunt, so a discharge reads
// negative as docs/base-protocol.md asks.
void ina219_pack(uint16_t shunt_reg, uint16_t bus_reg, float shunt_ohms, float current_sign, float *volts, float *amps);
