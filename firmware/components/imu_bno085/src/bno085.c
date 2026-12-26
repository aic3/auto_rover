// The BNO085 on I2C. See bno085.h.
#include "bno085.h"

#include "esp_check.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define ORIENTATION SH2_GAME_ROTATION_VECTOR
#define MAX_READ 512
#define TIMEOUT_MS 20

static const char *TAG = "bno085";
static i2c_master_dev_handle_t device;
static uint32_t period_us;
static uint8_t channel_seq[6];
static uint8_t packet[MAX_READ];

// One SHTP packet into packet[], header included. Returns its length, or 0 if
// none is waiting. A packet longer than our buffer is read to its end in
// continuation reads, each with a fresh header, and cut off.
static size_t read_packet(void)
{
    uint8_t header[SHTP_HEADER_SIZE];
    if (i2c_master_receive(device, header, sizeof header, TIMEOUT_MS) != ESP_OK) {
        return 0;
    }
    size_t length = shtp_length(header);
    if (length <= SHTP_HEADER_SIZE) {
        return 0;
    }
    size_t first = length < MAX_READ ? length : MAX_READ;
    if (i2c_master_receive(device, packet, first, TIMEOUT_MS) != ESP_OK) {
        return 0;
    }
    size_t left = length - first;
    uint8_t chunk[128];
    while (left > 0) {
        size_t cargo = left < sizeof chunk - SHTP_HEADER_SIZE ? left : sizeof chunk - SHTP_HEADER_SIZE;
        if (i2c_master_receive(device, chunk, cargo + SHTP_HEADER_SIZE, TIMEOUT_MS) != ESP_OK) {
            break;
        }
        left -= cargo;
    }
    return first;
}

static esp_err_t write_packet(const uint8_t *data, size_t len)
{
    return i2c_master_transmit(device, data, len, TIMEOUT_MS);
}

static esp_err_t enable_reports(void)
{
    const uint8_t reports[] = {SH2_ACCELEROMETER, SH2_GYROSCOPE_CALIBRATED, ORIENTATION};
    for (size_t i = 0; i < sizeof reports; i++) {
        uint8_t command[32];
        size_t n = shtp_set_feature(command, channel_seq[SHTP_CHANNEL_CONTROL]++, reports[i], period_us);
        ESP_RETURN_ON_ERROR(write_packet(command, n), TAG, "set feature 0x%02x", reports[i]);
    }
    return ESP_OK;
}

esp_err_t bno085_init(i2c_master_bus_handle_t bus, uint8_t address, uint32_t report_period_us)
{
    period_us = report_period_us;
    i2c_device_config_t config = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = address,
        .scl_speed_hz = 400000,
        .scl_wait_us = 20000,   // the BNO085 stretches the clock while it prepares a packet
    };
    ESP_RETURN_ON_ERROR(i2c_master_bus_add_device(bus, &config, &device), TAG, "add device");
    return ESP_OK;
}

esp_err_t bno085_start(void)
{
    uint8_t reset[8];
    ESP_RETURN_ON_ERROR(write_packet(reset, shtp_soft_reset(reset, channel_seq[SHTP_CHANNEL_EXECUTABLE]++)), TAG,
                        "no answer to a reset");
    // After a reset it sends its advertisement and a reset notice. Read them out.
    vTaskDelay(pdMS_TO_TICKS(300));
    for (int i = 0; i < 20 && read_packet() > 0; i++) {
    }
    return enable_reports();
}

bool bno085_poll(shtp_state_t *state)
{
    size_t n = read_packet();
    if (n == 0) {
        return false;
    }
    bool fresh = shtp_parse(state, packet, n, ORIENTATION);
    if (state->reset) {
        // A brownout or the sensor's own watchdog restarted it, and it forgot our reports.
        ESP_LOGW(TAG, "the BNO085 restarted, turning its reports on again");
        state->reset = false;
        enable_reports();
    }
    return fresh && state->have_angular_velocity && state->have_specific_force;
}
