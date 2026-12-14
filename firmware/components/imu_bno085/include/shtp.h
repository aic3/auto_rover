// The parts of the BNO085's SHTP and SH-2 protocols we use, from CEVA's SH-2
// reference manual (1000-3625) and SHTP reference (1000-3535): Set Feature
// commands to turn reports on, and the input reports that carry them.
//
// Every SHTP packet starts with a 4-byte header: length (u16, little-endian,
// top bit means continuation, and the length includes the header), channel
// and a sequence number per channel. Pure C, so the host tests build it.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define SHTP_HEADER_SIZE 4

#define SHTP_CHANNEL_COMMAND 0
#define SHTP_CHANNEL_EXECUTABLE 1
#define SHTP_CHANNEL_CONTROL 2
#define SHTP_CHANNEL_REPORTS 3

// SH-2 report IDs.
#define SH2_ACCELEROMETER 0x01          // calibrated, gravity included: specific force, Q8 m/s^2
#define SH2_GYROSCOPE_CALIBRATED 0x02   // Q9 rad/s
#define SH2_ROTATION_VECTOR 0x05        // fused with the magnetometer, Q14
#define SH2_GAME_ROTATION_VECTOR 0x08   // without the magnetometer, Q14
#define SH2_SET_FEATURE 0xFD

typedef struct {
    float quaternion[4];        // x, y, z, w
    float angular_velocity[3];  // rad/s
    float specific_force[3];    // m/s^2
    bool have_quaternion;
    bool have_angular_velocity;
    bool have_specific_force;
    bool reset;                 // the sensor reported a reset, so its reports must be turned on again
    uint32_t unknown_reports;
} shtp_state_t;

// Packet length from a header, without the continuation bit. 0 means no packet waiting.
uint16_t shtp_length(const uint8_t header[SHTP_HEADER_SIZE]);
// Writes a whole packet into out and returns its length.
size_t shtp_packet(uint8_t *out, uint8_t channel, uint8_t seq, const uint8_t *payload, size_t len);
// A Set Feature command that reports report_id every interval_us. Returns the packet length.
size_t shtp_set_feature(uint8_t *out, uint8_t seq, uint8_t report_id, uint32_t interval_us);
// The executable channel's reset command.
size_t shtp_soft_reset(uint8_t *out, uint8_t seq);
// Reads one whole packet, header included. Returns true when it brought a new
// quaternion, the report we send an IMU frame on.
bool shtp_parse(shtp_state_t *state, const uint8_t *packet, size_t len, uint8_t orientation_report);
