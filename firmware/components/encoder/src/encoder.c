// Quadrature encoders on the PCNT. See encoder.h.
#include "encoder.h"

#include "driver/gpio.h"
#include "driver/pulse_cnt.h"
#include "esp_check.h"

#define LIMIT 30000   // the driver adds each overflow to the count (accum_count)

static pcnt_unit_handle_t units[ENCODER_WHEELS];

static esp_err_t start_one(int wheel, int a, int b)
{
    pcnt_unit_config_t unit = {.low_limit = -LIMIT, .high_limit = LIMIT, .flags.accum_count = 1};
    ESP_RETURN_ON_ERROR(pcnt_new_unit(&unit, &units[wheel]), "encoder", "unit");
    // JGA25-370 encoder edges are clean at our speeds. 1 us still passes 250 kHz.
    pcnt_glitch_filter_config_t filter = {.max_glitch_ns = 1000};
    ESP_RETURN_ON_ERROR(pcnt_unit_set_glitch_filter(units[wheel], &filter), "encoder", "filter");
    pcnt_chan_config_t chan_a_config = {.edge_gpio_num = a, .level_gpio_num = b};
    pcnt_chan_config_t chan_b_config = {.edge_gpio_num = b, .level_gpio_num = a};
    pcnt_channel_handle_t chan_a, chan_b;
    ESP_RETURN_ON_ERROR(pcnt_new_channel(units[wheel], &chan_a_config, &chan_a), "encoder", "channel A");
    ESP_RETURN_ON_ERROR(pcnt_new_channel(units[wheel], &chan_b_config, &chan_b), "encoder", "channel B");
    // Count every edge of both channels, up or down by the other channel's level.
    pcnt_channel_set_edge_action(chan_a, PCNT_CHANNEL_EDGE_ACTION_DECREASE, PCNT_CHANNEL_EDGE_ACTION_INCREASE);
    pcnt_channel_set_level_action(chan_a, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE);
    pcnt_channel_set_edge_action(chan_b, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE);
    pcnt_channel_set_level_action(chan_b, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE);
    // The overflow events at the limits are what accum_count adds up.
    ESP_RETURN_ON_ERROR(pcnt_unit_add_watch_point(units[wheel], -LIMIT), "encoder", "low limit");
    ESP_RETURN_ON_ERROR(pcnt_unit_add_watch_point(units[wheel], LIMIT), "encoder", "high limit");
    // Hall encoders may have open-collector outputs.
    gpio_pullup_en(a);
    gpio_pullup_en(b);
    ESP_RETURN_ON_ERROR(pcnt_unit_enable(units[wheel]), "encoder", "enable");
    ESP_RETURN_ON_ERROR(pcnt_unit_clear_count(units[wheel]), "encoder", "clear");
    return pcnt_unit_start(units[wheel]);
}

esp_err_t encoder_init(const int a_pins[ENCODER_WHEELS], const int b_pins[ENCODER_WHEELS])
{
    for (int i = 0; i < ENCODER_WHEELS; i++) {
        ESP_RETURN_ON_ERROR(start_one(i, a_pins[i], b_pins[i]), "encoder", "wheel %d", i);
    }
    return ESP_OK;
}

int64_t encoder_count(int wheel)
{
    int count = 0;
    if (wheel >= 0 && wheel < ENCODER_WHEELS && units[wheel]) {
        pcnt_unit_get_count(units[wheel], &count);
    }
    return count;
}
