// The INA219 on I2C. See ina219.h.
#include "ina219.h"

#include "esp_check.h"
#include "ina219_math.h"

#define TIMEOUT_MS 20

static i2c_master_dev_handle_t device;
static float shunt;
static float sign;

static esp_err_t read_reg(uint8_t reg, uint16_t *value)
{
    uint8_t data[2];
    ESP_RETURN_ON_ERROR(i2c_master_transmit_receive(device, &reg, 1, data, 2, TIMEOUT_MS), "ina219", "read 0x%02x", reg);
    *value = (uint16_t)((data[0] << 8) | data[1]);   // big-endian on the wire
    return ESP_OK;
}

esp_err_t ina219_init(i2c_master_bus_handle_t bus, uint8_t address, float shunt_ohms, float current_sign)
{
    shunt = shunt_ohms;
    sign = current_sign;
    i2c_device_config_t config = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = address,
        .scl_speed_hz = 400000,
    };
    ESP_RETURN_ON_ERROR(i2c_master_bus_add_device(bus, &config, &device), "ina219", "add device");
    return ESP_OK;
}

esp_err_t ina219_start(void)
{
    const uint8_t write[3] = {INA219_REG_CONFIG, INA219_CONFIG >> 8, INA219_CONFIG & 0xFF};
    return i2c_master_transmit(device, write, sizeof write, TIMEOUT_MS);
}

esp_err_t ina219_read(float *volts, float *amps)
{
    uint16_t shunt_reg, bus_reg;
    ESP_RETURN_ON_ERROR(read_reg(INA219_REG_SHUNT, &shunt_reg), "ina219", "shunt");
    ESP_RETURN_ON_ERROR(read_reg(INA219_REG_BUS, &bus_reg), "ina219", "bus");
    ina219_pack(shunt_reg, bus_reg, shunt, sign, volts, amps);
    return ESP_OK;
}
