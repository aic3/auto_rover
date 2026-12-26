// The ExpressLRS receiver's CRSF stream on a UART at 420000 baud, read on its
// own task: the RC e-stop, and the sticks for driving by hand.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "crsf.h"
#include "esp_err.h"

typedef struct {
    int uart;
    int rx_pin;
    int e_stop_channel;             // counted from 1, as on the transmitter
    float run_above_us;             // the rover may drive only while the channel is above this
    uint32_t timeout_us;            // no channels this long means the link is lost
    crsf_sticks_config_t sticks;
} rc_receiver_config_t;

esp_err_t rc_receiver_start(const rc_receiver_config_t *config);
// True while the RC e-stop is on or the link is lost, as STATUS's E_STOP_RC.
bool rc_receiver_e_stop(int64_t now_us);
// The sticks, off while the drive switch is off or the link is lost.
crsf_sticks_t rc_receiver_sticks(int64_t now_us);
