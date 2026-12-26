// The ExpressLRS receiver's CRSF stream. See rc_receiver.h.
#include "rc_receiver.h"

#include "crsf.h"
#include "driver/uart.h"
#include "esp_check.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static rc_receiver_config_t config;
static crsf_t crsf;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

static void rc_task(void *arg)
{
    uint8_t data[64];
    crsf_t local;
    crsf_init(&local);
    for (;;) {
        int n = uart_read_bytes(config.uart, data, sizeof data, pdMS_TO_TICKS(10));
        int64_t now = esp_timer_get_time();
        for (int i = 0; i < n; i++) {
            if (crsf_push(&local, data[i], now)) {
                portENTER_CRITICAL(&lock);
                crsf = local;
                portEXIT_CRITICAL(&lock);
            }
        }
    }
}

esp_err_t rc_receiver_start(const rc_receiver_config_t *rc_config)
{
    config = *rc_config;
    crsf_init(&crsf);
    uart_config_t uart = {
        .baud_rate = 420000,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_RETURN_ON_ERROR(uart_driver_install(config.uart, 512, 0, 0, NULL, 0), "rc", "UART driver");
    ESP_RETURN_ON_ERROR(uart_param_config(config.uart, &uart), "rc", "UART config");
    ESP_RETURN_ON_ERROR(uart_set_pin(config.uart, UART_PIN_NO_CHANGE, config.rx_pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE),
                        "rc", "UART pins");
    return xTaskCreate(rc_task, "rc_receiver", 3072, NULL, 8, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}

bool rc_receiver_e_stop(int64_t now_us)
{
    portENTER_CRITICAL(&lock);
    bool stop = crsf_e_stop(&crsf, now_us, config.e_stop_channel, config.timeout_us, config.run_above_us);
    portEXIT_CRITICAL(&lock);
    return stop;
}

crsf_sticks_t rc_receiver_sticks(int64_t now_us)
{
    portENTER_CRITICAL(&lock);
    crsf_sticks_t sticks = crsf_sticks(&crsf, now_us, &config.sticks);
    portEXIT_CRITICAL(&lock);
    return sticks;
}
