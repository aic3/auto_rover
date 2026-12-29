// The RC channels and what they mean. See rc_channels.h.
#include "rc_channels.h"

void rc_channels_unpack(rc_channels_t *rc, const uint8_t *payload, int64_t now_us)
{
    uint32_t bits = 0;
    int held = 0;
    int channel = 0;
    bool changed = !rc->have;
    for (int i = 0; i < RC_CHANNELS_PACKED_SIZE; i++) {
        bits |= (uint32_t)payload[i] << held;
        held += 8;
        if (held >= 11) {
            uint16_t value = (uint16_t)(bits & 0x7FF);
            changed |= value != rc->channels[channel];
            rc->channels[channel++] = value;
            bits >>= 11;
            held -= 11;
        }
    }
    rc->have = true;
    rc->received_us = now_us;
    if (changed) {
        rc->changed_us = now_us;
    }
}

float rc_channel_us(const rc_channels_t *rc, int channel)
{
    if (channel < 1 || channel > RC_CHANNELS) {
        return 0.0f;
    }
    return 1500.0f + ((float)rc->channels[channel - 1] - 992.0f) * 5.0f / 8.0f;
}

// -1 to 1 from a stick, 0 inside the deadband, and no jump at its edge.
static float stick(const rc_channels_t *rc, int channel, float deadband)
{
    float value = (rc_channel_us(rc, channel) - 1500.0f) / 512.0f;
    float size = value < 0.0f ? -value : value;
    if (size <= deadband) {
        return 0.0f;
    }
    size = (size - deadband) / (1.0f - deadband);
    size = size > 1.0f ? 1.0f : size;
    return value < 0.0f ? -size : size;
}

// Centered sticks may stay the same for as long as they like: nobody touches
// them, and they hold the rover still.
static bool frozen(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config)
{
    return config->frozen_us > 0 && now_us - rc->changed_us > config->frozen_us &&
           rc_channel_us(rc, config->drive_channel) > config->on_above_us &&
           (stick(rc, config->forward_channel, config->deadband) != 0.0f ||
            stick(rc, config->turn_channel, config->deadband) != 0.0f);
}

bool rc_link_lost(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config)
{
    return !rc->have || rc->failsafe || now_us - rc->received_us > config->timeout_us || frozen(rc, now_us, config);
}

bool rc_e_stop(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config)
{
    return rc_link_lost(rc, now_us, config) || rc_channel_us(rc, config->e_stop_channel) <= config->on_above_us;
}

rc_sticks_t rc_sticks(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config)
{
    rc_sticks_t sticks = {0};
    if (rc_link_lost(rc, now_us, config) || rc_channel_us(rc, config->drive_channel) <= config->on_above_us) {
        return sticks;
    }
    sticks.on = true;
    sticks.forward = stick(rc, config->forward_channel, config->deadband);
    sticks.turn = -stick(rc, config->turn_channel, config->deadband);
    return sticks;
}
