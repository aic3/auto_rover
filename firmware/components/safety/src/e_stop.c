// The e-stop button's circuit. See e_stop.h.
#include "e_stop.h"

#include "driver/gpio.h"
#include "esp_check.h"

static int sense = -1;

esp_err_t e_stop_init(int stby_pin, int sense_pin)
{
    sense = sense_pin;
    gpio_config_t in = {
        .pin_bit_mask = 1ULL << sense_pin,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,   // with the board's 10 kOhm, an open circuit reads low
    };
    ESP_RETURN_ON_ERROR(gpio_config(&in), "e_stop", "sense pin");
    gpio_config_t out = {.pin_bit_mask = 1ULL << stby_pin, .mode = GPIO_MODE_OUTPUT};
    ESP_RETURN_ON_ERROR(gpio_config(&out), "e_stop", "STBY pin");
    // The drivers wake up, but every motor input is already set to brake.
    return gpio_set_level(stby_pin, 1);
}

bool e_stop_pressed(void)
{
    return sense < 0 || gpio_get_level(sense) == 0;
}
