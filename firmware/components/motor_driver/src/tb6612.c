// Four motors on two TB6612FNG drivers. See tb6612.h.
#include "tb6612.h"

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_check.h"

#define RESOLUTION LEDC_TIMER_11_BIT   // 2048 steps. 80 MHz / 20 kHz is 4000 clocks a period, too few for 12 bits
#define FULL ((1 << 11) - 1)

static tb6612_config_t config;

esp_err_t tb6612_init(const tb6612_config_t *motor_config)
{
    config = *motor_config;
    uint64_t pins = 0;
    for (int i = 0; i < TB6612_MOTORS; i++) {
        pins |= (1ULL << config.in1[i]) | (1ULL << config.in2[i]);
    }
    gpio_config_t out = {.pin_bit_mask = pins, .mode = GPIO_MODE_OUTPUT};
    ESP_RETURN_ON_ERROR(gpio_config(&out), "tb6612", "direction pins");
    ledc_timer_config_t timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = RESOLUTION,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = config.pwm_hz,
        .clk_cfg = LEDC_AUTO_CLK,
    };
    ESP_RETURN_ON_ERROR(ledc_timer_config(&timer), "tb6612", "PWM timer");
    for (int i = 0; i < TB6612_MOTORS; i++) {
        ledc_channel_config_t channel = {
            .gpio_num = config.pwm[i],
            .speed_mode = LEDC_LOW_SPEED_MODE,
            .channel = (ledc_channel_t)i,
            .timer_sel = LEDC_TIMER_0,
            .duty = 0,
            .hpoint = 0,
        };
        ESP_RETURN_ON_ERROR(ledc_channel_config(&channel), "tb6612", "PWM channel");
        tb6612_set(i, 0.0f, true);
    }
    return ESP_OK;
}

void tb6612_set(int motor, float duty, bool brake)
{
    if (motor < 0 || motor >= TB6612_MOTORS) {
        return;
    }
    if (config.invert[motor]) {
        duty = -duty;
    }
    if (brake || duty == 0.0f || duty != duty) {
        gpio_set_level(config.in1[motor], 1);
        gpio_set_level(config.in2[motor], 1);
        duty = 0.0f;
    } else {
        gpio_set_level(config.in1[motor], duty > 0.0f);
        gpio_set_level(config.in2[motor], duty < 0.0f);
    }
    float magnitude = duty < 0.0f ? -duty : duty;
    if (magnitude > 1.0f) {
        magnitude = 1.0f;
    }
    ledc_set_duty(LEDC_LOW_SPEED_MODE, (ledc_channel_t)motor, (uint32_t)(magnitude * FULL + 0.5f));
    ledc_update_duty(LEDC_LOW_SPEED_MODE, (ledc_channel_t)motor);
}
