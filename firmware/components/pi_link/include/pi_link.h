// The ESP32's end of the link to twinrover_base: frames from protocol.h over
// the USB port (the Pi's /dev/ttyACM0) or Wi-Fi UDP to the Pi's port 8888
// (docs/base-protocol.md). Sends are safe from any task.
#pragma once

#include <stddef.h>
#include <stdint.h>

#include "esp_err.h"

typedef enum {
    PI_LINK_SERIAL,
    PI_LINK_UDP,
} pi_link_transport_t;

// Called on the link's own task for each good frame from the Pi.
typedef void (*pi_link_receive_t)(uint8_t type, const uint8_t *body, size_t len, void *context);

typedef struct {
    pi_link_transport_t transport;
    const char *wifi_ssid;          // UDP only
    const char *wifi_password;
    const char *pi_address;         // UDP: the Pi's IPv4 address
    uint16_t pi_port;               // UDP: 8888
    pi_link_receive_t receive;
    void *context;
} pi_link_config_t;

typedef struct {
    uint32_t sent;
    uint32_t dropped;               // not sent: no Wi-Fi yet, or the USB buffer was full
    uint32_t received;
    uint32_t bad;                   // frames from the Pi we couldn't read
    uint32_t overflows;
} pi_link_stats_t;

esp_err_t pi_link_start(const pi_link_config_t *config);
// Frames a body and sends it, with the next seq number.
void pi_link_send(uint8_t type, const uint8_t *body, size_t len);
void pi_link_get_stats(pi_link_stats_t *stats);
