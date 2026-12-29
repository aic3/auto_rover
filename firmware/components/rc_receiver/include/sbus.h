// SBUS, the serial protocol RadioLink's R9DS sends (docs/bom.md): 100000
// baud, 8 data bits, even parity, 2 stop bits, with the levels inverted.
// A frame is 25 bytes: [0x0F][22 bytes of channels][flags][end]. The channels
// are packed as in CRSF, see rc_channels.h.
//
// There's no checksum, only the parity bit, which rc_receiver.c has the UART
// check. 0x0F can turn up inside a frame, so a frame may
// only start after a gap in the stream or right behind a good frame.
//
// Two flags tell us about the link. "Frame lost" means the receiver missed
// the transmitter this time and sends older channels, so we don't count the
// frame, and a row of them runs into the timeout. "Failsafe" means it gave
// up on the transmitter, and the rover stops at once. We haven't confirmed
// that the R9DS sets either one: firmware/README.md has the test. Pure C.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "rc_channels.h"

#define SBUS_FRAME 25
#define SBUS_HEADER 0x0F
#define SBUS_FRAME_LOST 0x04
#define SBUS_FAILSAFE 0x08

typedef struct {
    uint8_t buffer[SBUS_FRAME];
    size_t len;
    bool skipping;              // out of step: wait for the next gap
    uint8_t flags;              // of the last good frame
    uint32_t bad_frames;
    rc_channels_t rc;
} sbus_t;

void sbus_init(sbus_t *sbus);
// Feeds one byte from the receiver. True when it completed a frame, which may
// have changed rc: new channels, or the failsafe flag.
bool sbus_push(sbus_t *sbus, uint8_t byte, int64_t now_us);
// The line went quiet, so the next byte starts a frame.
void sbus_gap(sbus_t *sbus);
