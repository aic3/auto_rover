// CRSF, the serial protocol ExpressLRS receivers such as the RadioMaster RP1
// (docs/bom.md) send at 420000 baud: [address][length][type][payload][crc8].
// length counts type, payload and CRC. The CRC is CRC-8/DVB-S2 (poly 0xD5)
// over type and payload. We read RC_CHANNELS_PACKED (0x16): 16 channels of
// 11 bits, 172 to 1811 for 988 to 2012 us, 992 at the center.
//
// ExpressLRS stops sending channels when it loses the transmitter, so a link
// loss shows up as a timeout. rc_channels.h decides what the channels mean.
// Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "rc_channels.h"

#define CRSF_MAX_FRAME 64
#define CRSF_RC_CHANNELS_PACKED 0x16

typedef struct {
    uint8_t buffer[CRSF_MAX_FRAME];
    size_t len;
    uint32_t bad_frames;
    rc_channels_t rc;
} crsf_t;

uint8_t crsf_crc8(const uint8_t *data, size_t len);
void crsf_init(crsf_t *crsf);
// Feeds one byte from the receiver. True when it completed a channels frame.
bool crsf_push(crsf_t *crsf, uint8_t byte, int64_t now_us);
