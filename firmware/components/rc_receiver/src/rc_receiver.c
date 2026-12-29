// The RC receiver's UART. See rc_receiver.h.
#include "rc_receiver.h"

#include "crsf.h"
#include "driver/gpio.h"
#include "driver/uart.h"
#include "esp_check.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "hal/uart_ll.h"
#include "sbus.h"

static const char *TAG = "rc";

static rc_receiver_config_t config;
static rc_channels_t channels;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;

static void publish(const rc_channels_t *rc)
{
    portENTER_CRITICAL(&lock);
    channels = *rc;
    portEXIT_CRITICAL(&lock);
}

// Once a second, for checking the switches, the sticks and what the receiver
// does when the transmitter goes off.
static void log_channels(const rc_channels_t *rc, uint8_t flags, uint32_t bad_frames)
{
    static int64_t next_us;
    int64_t now = esp_timer_get_time();
    if (!config.log || now < next_us) {
        return;
    }
    next_us = now + 1000000;
    ESP_LOGI(TAG, "us %.0f %.0f %.0f %.0f %.0f %.0f %.0f %.0f, flags 0x%02x, bad frames %u, last channels %lld ms ago, %s",
             rc_channel_us(rc, 1), rc_channel_us(rc, 2), rc_channel_us(rc, 3), rc_channel_us(rc, 4), rc_channel_us(rc, 5),
             rc_channel_us(rc, 6), rc_channel_us(rc, 7), rc_channel_us(rc, 8), flags, (unsigned)bad_frames,
             rc->have ? (now - rc->received_us) / 1000 : -1LL,
             rc_link_lost(rc, now, &config.rc) ? "link lost" : rc_e_stop(rc, now, &config.rc) ? "e-stop on" : "may drive");
}

static void crsf_task(void *arg)
{
    uint8_t data[64];
    static crsf_t crsf;
    crsf_init(&crsf);
    for (;;) {
        int n = uart_read_bytes(config.uart, data, sizeof data, pdMS_TO_TICKS(10));
        int64_t now = esp_timer_get_time();
        for (int i = 0; i < n; i++) {
            if (crsf_push(&crsf, data[i], now)) {
                publish(&crsf.rc);
            }
        }
        log_channels(&crsf.rc, 0, crsf.bad_frames);
    }
}

// A frame takes 3 ms, and the next one starts at least 4 ms after it. The
// UART driver hands bytes over once the line has been quiet for about 10
// characters, 1.2 ms, so a frame arrives in one piece and a read that finds
// nothing for 3 ms is the gap.
static void sbus_task(void *arg)
{
    static sbus_t sbus;
    sbus_init(&sbus);
    for (;;) {
        uint8_t byte;
        if (uart_read_bytes(config.uart, &byte, 1, pdMS_TO_TICKS(3)) == 1) {
            if (sbus_push(&sbus, byte, esp_timer_get_time())) {
                publish(&sbus.rc);
            }
        } else {
            sbus_gap(&sbus);
            log_channels(&sbus.rc, sbus.flags, sbus.bad_frames);
        }
    }
}

esp_err_t rc_receiver_start(const rc_receiver_config_t *rc_config)
{
    config = *rc_config;
    bool sbus = config.protocol == RC_RECEIVER_SBUS;
    uart_config_t uart = {
        .baud_rate = sbus ? 100000 : 420000,
        .data_bits = UART_DATA_8_BITS,
        .parity = sbus ? UART_PARITY_EVEN : UART_PARITY_DISABLE,
        .stop_bits = sbus ? UART_STOP_BITS_2 : UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };
    ESP_RETURN_ON_ERROR(uart_driver_install(config.uart, 512, 0, 0, NULL, 0), TAG, "UART driver");
    ESP_RETURN_ON_ERROR(uart_param_config(config.uart, &uart), TAG, "UART config");
    ESP_RETURN_ON_ERROR(uart_set_pin(config.uart, UART_PIN_NO_CHANGE, config.rx_pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE),
                        TAG, "UART pins");
    if (sbus) {
        // The inverted line idles low, so pull it there when nothing's plugged in.
        ESP_RETURN_ON_ERROR(uart_set_line_inverse(config.uart, UART_SIGNAL_RXD_INV), TAG, "UART inversion");
        ESP_RETURN_ON_ERROR(gpio_set_pull_mode(config.rx_pin, GPIO_PULLDOWN_ONLY), TAG, "RC pin");
        // Drop bytes with a parity error, SBUS's only check. The frame then comes up short and doesn't count.
        uart_ll_discard_error_data(UART_LL_GET_HW(config.uart), true);
    }
    return xTaskCreate(sbus ? sbus_task : crsf_task, "rc_receiver", 4096, NULL, 8, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}

static rc_channels_t latest(void)
{
    portENTER_CRITICAL(&lock);
    rc_channels_t rc = channels;
    portEXIT_CRITICAL(&lock);
    return rc;
}

bool rc_receiver_e_stop(int64_t now_us)
{
    rc_channels_t rc = latest();
    return rc_e_stop(&rc, now_us, &config.rc);
}

rc_sticks_t rc_receiver_sticks(int64_t now_us)
{
    rc_channels_t rc = latest();
    return rc_sticks(&rc, now_us, &config.rc);
}
