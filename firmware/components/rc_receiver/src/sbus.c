// SBUS from a RadioLink receiver. See sbus.h.
#include "sbus.h"

#include <string.h>

void sbus_init(sbus_t *sbus)
{
    memset(sbus, 0, sizeof *sbus);
    sbus->skipping = true;   // we may have started listening mid-frame
}

void sbus_gap(sbus_t *sbus)
{
    if (sbus->len > 0) {
        sbus->bad_frames++;   // cut short
    }
    sbus->len = 0;
    sbus->skipping = false;
}

// 0x00 in SBUS, and 0x04, 0x14, 0x24 or 0x34 in SBUS2.
static bool is_end(uint8_t byte)
{
    return byte == 0x00 || (byte & 0xCF) == 0x04;
}

bool sbus_push(sbus_t *sbus, uint8_t byte, int64_t now_us)
{
    if (sbus->skipping) {
        return false;
    }
    sbus->buffer[sbus->len++] = byte;
    if (sbus->len == 1 && byte != SBUS_HEADER) {
        sbus->len = 0;
        sbus->skipping = true;
        sbus->bad_frames++;
        return false;
    }
    if (sbus->len < SBUS_FRAME) {
        return false;
    }
    sbus->len = 0;
    uint8_t flags = sbus->buffer[SBUS_FRAME - 2];
    if (!is_end(byte) || (flags & 0xF0)) {
        sbus->skipping = true;
        sbus->bad_frames++;
        return false;
    }
    sbus->flags = flags;
    if (flags & SBUS_FAILSAFE) {
        sbus->rc.failsafe = true;   // until new channels come, not only until the next frame
    } else if (!(flags & SBUS_FRAME_LOST)) {
        sbus->rc.failsafe = false;
        rc_channels_unpack(&sbus->rc, sbus->buffer + 1, now_us);
    }
    return true;
}
