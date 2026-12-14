// CRSF, the serial protocol ExpressLRS receivers such as the RadioMaster RP1
// (docs/bom.md) send at 420000 baud: [address][length][type][payload][crc8].
// length counts type, payload and CRC. The CRC is CRC-8/DVB-S2 (poly 0xD5)
// over type and payload. We read RC_CHANNELS_PACKED (0x16): 16 channels of
// 11 bits, 172 to 1811 for 988 to 2012 us, 992 at the center.
//
// The RC e-stop is a switch channel. The rover may drive only while it's
// high, so a switch that's off, a receiver that's unplugged, and a link that's
// lost all stop it. ExpressLRS stops sending channels when it loses the
// transmitter, so a link loss shows up as a timeout. Pure C, so the host
// tests build it.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define CRSF_MAX_FRAME 64
#define CRSF_RC_CHANNELS_PACKED 0x16
#define CRSF_CHANNELS 16

typedef struct {
    uint8_t buffer[CRSF_MAX_FRAME];
    size_t len;
    uint16_t channels[CRSF_CHANNELS];
    bool have_channels;
    int64_t channels_us;        // when the last channels frame came
    uint32_t bad_frames;
} crsf_t;

uint8_t crsf_crc8(const uint8_t *data, size_t len);
void crsf_init(crsf_t *crsf);
// Feeds one byte from the receiver. True when it completed a channels frame.
bool crsf_push(crsf_t *crsf, uint8_t byte, int64_t now_us);
// A channel's pulse width in microseconds. channel counts from 1, as on the transmitter.
float crsf_channel_us(const crsf_t *crsf, int channel);
// True while the rover must stop: no channels for timeout_us, or the e-stop
// channel at or below run_above_us.
bool crsf_e_stop(const crsf_t *crsf, int64_t now_us, int channel, uint32_t timeout_us, float run_above_us);
