// The two bumper microswitches. See bumper.h.
#include "bumper.h"

#include "driver/gpio.h"
#include "esp_check.h"

static int bumper_pins[2] = {-1, -1};
static int pressed;

esp_err_t bumper_init(const int pins[2], int pressed_level)
{
    pressed = pressed_level;
    for (int i = 0; i < 2; i++) {
        bumper_pins[i] = pins[i];
        gpio_config_t in = {
            .pin_bit_mask = 1ULL << pins[i],
            .mode = GPIO_MODE_INPUT,
            // Normally closed to ground: the pull-up makes a press or a broken wire read high.
            .pull_up_en = pressed_level ? GPIO_PULLUP_ENABLE : GPIO_PULLUP_DISABLE,
            .pull_down_en = pressed_level ? GPIO_PULLDOWN_DISABLE : GPIO_PULLDOWN_ENABLE,
        };
        ESP_RETURN_ON_ERROR(gpio_config(&in), "bumper", "pin %d", pins[i]);
    }
    return ESP_OK;
}

bool bumper_pressed(int which)
{
    return which >= 0 && which < 2 && bumper_pins[which] >= 0 && gpio_get_level(bumper_pins[which]) == pressed;
}
