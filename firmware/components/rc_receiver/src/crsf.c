// CRSF from an ExpressLRS receiver. See crsf.h.
#include "crsf.h"

#include <string.h>

// Addresses a receiver may put first: flight controller, broadcast, receiver, transmitter module.
static bool is_address(uint8_t byte)
{
    return byte == 0xC8 || byte == 0x00 || byte == 0xEC || byte == 0xEE || byte == 0xEA;
}

uint8_t crsf_crc8(const uint8_t *data, size_t len)
{
    uint8_t crc = 0;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++) {
            crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0xD5) : (uint8_t)(crc << 1);
        }
    }
    return crc;
}

void crsf_init(crsf_t *crsf)
{
    memset(crsf, 0, sizeof *crsf);
}

bool crsf_push(crsf_t *crsf, uint8_t byte, int64_t now_us)
{
    if (crsf->len == 0 && !is_address(byte)) {
        return false;   // not in step yet
    }
    crsf->buffer[crsf->len++] = byte;
    if (crsf->len == 2 && (byte < 2 || byte > CRSF_MAX_FRAME - 2)) {
        crsf->len = 0;
        crsf->bad_frames++;
        return false;
    }
    if (crsf->len < 2 || crsf->len < (size_t)crsf->buffer[1] + 2) {
        return false;
    }
    size_t length = crsf->buffer[1];
    crsf->len = 0;
    if (crsf_crc8(crsf->buffer + 2, length - 1) != crsf->buffer[length + 1]) {
        crsf->bad_frames++;
        return false;
    }
    if (crsf->buffer[2] != CRSF_RC_CHANNELS_PACKED || length != 24) {
        return false;   // link statistics and the rest: not used
    }
    rc_channels_unpack(&crsf->rc, crsf->buffer + 3, now_us);
    return true;
}
