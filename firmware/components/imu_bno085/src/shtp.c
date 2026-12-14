// The BNO085's SHTP and SH-2 reports. See shtp.h.
#include "shtp.h"

#include <string.h>

static int16_t s16(const uint8_t *p)
{
    return (int16_t)(p[0] | (p[1] << 8));
}

uint16_t shtp_length(const uint8_t header[SHTP_HEADER_SIZE])
{
    return (uint16_t)((header[0] | (header[1] << 8)) & 0x7FFF);
}

size_t shtp_packet(uint8_t *out, uint8_t channel, uint8_t seq, const uint8_t *payload, size_t len)
{
    size_t total = SHTP_HEADER_SIZE + len;
    out[0] = (uint8_t)(total & 0xFF);
    out[1] = (uint8_t)(total >> 8);
    out[2] = channel;
    out[3] = seq;
    memcpy(out + SHTP_HEADER_SIZE, payload, len);
    return total;
}

size_t shtp_set_feature(uint8_t *out, uint8_t seq, uint8_t report_id, uint32_t interval_us)
{
    uint8_t payload[17] = {0};
    payload[0] = SH2_SET_FEATURE;
    payload[1] = report_id;
    // Bytes 2-4: feature flags and change sensitivity, all 0. Bytes 5-8: report interval.
    for (int i = 0; i < 4; i++) {
        payload[5 + i] = (uint8_t)(interval_us >> (8 * i));
    }
    // Bytes 9-12: batch interval 0, so each report comes at once. 13-16: sensor-specific, 0.
    return shtp_packet(out, SHTP_CHANNEL_CONTROL, seq, payload, sizeof payload);
}

size_t shtp_soft_reset(uint8_t *out, uint8_t seq)
{
    const uint8_t reset = 1;
    return shtp_packet(out, SHTP_CHANNEL_EXECUTABLE, seq, &reset, 1);
}

// Length of each input report on channel 3, from the SH-2 manual, for the
// timestamps and the motion reports. 0 for one we don't know, which we never enable.
static size_t report_length(uint8_t id)
{
    switch (id) {
    case 0xFA: return 5;   // timestamp rebase
    case 0xFB: return 5;   // base timestamp reference
    case 0x01: case 0x02: case 0x03: case 0x04: case 0x06: return 10;
    case 0x05: case 0x09: case 0x2A: return 14;
    case 0x07: case 0x0F: return 16;
    case 0x08: return 12;
    default: return 0;
    }
}

bool shtp_parse(shtp_state_t *state, const uint8_t *packet, size_t len, uint8_t orientation_report)
{
    if (len < SHTP_HEADER_SIZE) {
        return false;
    }
    size_t length = shtp_length(packet);
    if (length < len) {
        len = length;
    }
    uint8_t channel = packet[2];
    const uint8_t *p = packet + SHTP_HEADER_SIZE;
    size_t n = len - SHTP_HEADER_SIZE;
    if (channel == SHTP_CHANNEL_EXECUTABLE) {
        if (n >= 1 && p[0] == 1) {   // reset complete
            state->reset = true;
        }
        return false;
    }
    if (channel != SHTP_CHANNEL_REPORTS) {
        return false;
    }
    bool new_quaternion = false;
    size_t i = 0;
    while (i < n) {
        uint8_t id = p[i];
        size_t size = report_length(id);
        if (size == 0 || i + size > n) {
            // We can't tell where the next report starts, so drop the rest.
            state->unknown_reports++;
            break;
        }
        const uint8_t *r = p + i;
        if (id == SH2_ACCELEROMETER) {
            for (int k = 0; k < 3; k++) {
                state->specific_force[k] = s16(r + 4 + 2 * k) / 256.0f;    // Q8
            }
            state->have_specific_force = true;
        } else if (id == SH2_GYROSCOPE_CALIBRATED) {
            for (int k = 0; k < 3; k++) {
                state->angular_velocity[k] = s16(r + 4 + 2 * k) / 512.0f;  // Q9
            }
            state->have_angular_velocity = true;
        } else if (id == orientation_report && (id == SH2_ROTATION_VECTOR || id == SH2_GAME_ROTATION_VECTOR)) {
            for (int k = 0; k < 4; k++) {
                state->quaternion[k] = s16(r + 4 + 2 * k) / 16384.0f;      // Q14: i, j, k, real
            }
            state->have_quaternion = true;
            new_quaternion = true;
        }
        i += size;
    }
    return new_quaternion;
}
