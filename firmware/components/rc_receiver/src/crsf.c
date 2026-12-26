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

static void unpack_channels(crsf_t *crsf, const uint8_t *payload)
{
    uint32_t bits = 0;
    int held = 0;
    int channel = 0;
    for (int i = 0; i < 22 && channel < CRSF_CHANNELS; i++) {
        bits |= (uint32_t)payload[i] << held;
        held += 8;
        while (held >= 11 && channel < CRSF_CHANNELS) {
            crsf->channels[channel++] = (uint16_t)(bits & 0x7FF);
            bits >>= 11;
            held -= 11;
        }
    }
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
    unpack_channels(crsf, crsf->buffer + 3);
    crsf->have_channels = true;
    crsf->channels_us = now_us;
    return true;
}

float crsf_channel_us(const crsf_t *crsf, int channel)
{
    if (channel < 1 || channel > CRSF_CHANNELS) {
        return 0.0f;
    }
    return 1500.0f + ((float)crsf->channels[channel - 1] - 992.0f) * 5.0f / 8.0f;
}

bool crsf_e_stop(const crsf_t *crsf, int64_t now_us, int channel, uint32_t timeout_us, float run_above_us)
{
    if (!crsf->have_channels || now_us - crsf->channels_us > timeout_us) {
        return true;
    }
    return crsf_channel_us(crsf, channel) <= run_above_us;
}

// -1 to 1 from a stick, 0 inside the deadband, and no jump at its edge.
static float stick(const crsf_t *crsf, int channel, float deadband)
{
    float value = (crsf_channel_us(crsf, channel) - 1500.0f) / 512.0f;
    float size = value < 0.0f ? -value : value;
    if (size <= deadband) {
        return 0.0f;
    }
    size = (size - deadband) / (1.0f - deadband);
    size = size > 1.0f ? 1.0f : size;
    return value < 0.0f ? -size : size;
}

crsf_sticks_t crsf_sticks(const crsf_t *crsf, int64_t now_us, const crsf_sticks_config_t *config)
{
    crsf_sticks_t sticks = {0};
    if (!crsf->have_channels || now_us - crsf->channels_us > config->timeout_us ||
        crsf_channel_us(crsf, config->drive_channel) <= config->on_above_us) {
        return sticks;
    }
    sticks.on = true;
    sticks.forward = stick(crsf, config->forward_channel, config->deadband);
    sticks.turn = -stick(crsf, config->turn_channel, config->deadband);
    return sticks;
}
