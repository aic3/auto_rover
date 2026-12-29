// The RC receiver on a UART, read on its own task: the RC e-stop, and the
// sticks for driving by hand. It's either an ExpressLRS receiver (crsf.h) or
// a RadioLink one (sbus.h).
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "esp_err.h"
#include "rc_channels.h"

typedef enum {
    RC_RECEIVER_CRSF,
    RC_RECEIVER_SBUS,
} rc_receiver_protocol_t;

typedef struct {
    rc_receiver_protocol_t protocol;
    int uart;
    int rx_pin;
    bool log;                       // print the channels once a second
    rc_config_t rc;
} rc_receiver_config_t;

esp_err_t rc_receiver_start(const rc_receiver_config_t *config);
// True while the RC e-stop is on or the link is lost, as STATUS's E_STOP_RC.
bool rc_receiver_e_stop(int64_t now_us);
// The sticks, off while the drive switch is off or the link is lost.
rc_sticks_t rc_receiver_sticks(int64_t now_us);
