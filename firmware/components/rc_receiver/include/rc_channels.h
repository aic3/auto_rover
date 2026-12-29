// The RC channels, whichever receiver they came from, and what they mean:
// whether the rover must stop, and where the sticks are. crsf.c and sbus.c
// fill them in. Both protocols pack 16 channels of 11 bits the same way, 172
// to 1811 for 988 to 2012 us, 992 at the center.
//
// The RC e-stop is a switch channel. The rover may drive only while it's
// high, so a switch that's off, a receiver that's unplugged, and a link that's
// lost all stop it.
//
// A second switch turns driving from the sticks on. The sticks don't drive the
// wheels from here: they go to the Pi in RC frames and come back as WHEEL_CMD
// frames, so the collision monitor still watches them. Pure C, so the host
// tests build it.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#define RC_CHANNELS 16
#define RC_CHANNELS_PACKED_SIZE 22

typedef struct {
    int e_stop_channel;         // the rover may drive only while this switch is on; counted from 1
    int drive_channel;          // the switch that turns driving from the sticks on
    int forward_channel;        // up is forward
    int turn_channel;           // right is a turn to the right
    float on_above_us;          // a switch is on above this
    float deadband;             // of full travel, around the center
    uint32_t timeout_us;        // no channels this long means the link is lost
    // A receiver may hold the last channels when it loses the transmitter,
    // and not say so. A held stick that a person holds trembles a little, so
    // sticks that drive the rover and don't change at all for this long count
    // as a lost link too. 0 turns this off.
    uint32_t frozen_us;
} rc_config_t;

typedef struct {
    bool on;                    // the driver has the sticks
    float forward;              // -1 to 1, forward positive
    float turn;                 // -1 to 1, left positive as in ROS
} rc_sticks_t;

typedef struct {
    uint16_t channels[RC_CHANNELS];
    bool have;
    bool failsafe;              // the receiver says it lost the transmitter
    int64_t received_us;        // when the last channels came
    int64_t changed_us;         // when a channel last had a new value
} rc_channels_t;

// Takes 22 bytes of packed channels.
void rc_channels_unpack(rc_channels_t *rc, const uint8_t *payload, int64_t now_us);
// A channel's pulse width in microseconds. channel counts from 1, as on the transmitter.
float rc_channel_us(const rc_channels_t *rc, int channel);
// True when the transmitter can't be heard, as far as we can tell from here.
bool rc_link_lost(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config);
// True while the rover must stop: the link is lost, or the e-stop switch isn't on.
bool rc_e_stop(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config);
// The sticks, or off and centered while the drive switch is off or the link is lost.
rc_sticks_t rc_sticks(const rc_channels_t *rc, int64_t now_us, const rc_config_t *config);
