// The wire protocol between the ESP32 and twinrover_base on the Pi (ADR 0011).
//
// Every frame is the same on serial and on UDP:
//
//     COBS( version u8 | type u8 | seq u16 | body | crc16 u16 ) 0x00
//
// Numbers are little-endian and floats are IEEE 754 f32. docs/base-protocol.md
// is the reference, and ros2_ws/src/twinrover_base/twinrover_base/protocol.py
// is the Pi's end. firmware/test checks this code against that one.
//
// Nothing here touches ESP-IDF, so the host tests build it with gcc.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define PROTO_VERSION 1

// ESP32 to Pi.
#define PROTO_WHEEL_STATE 0x01   // 4 x f32 angle (rad), 4 x f32 speed (rad/s): FL, FR, RL, RR
#define PROTO_BATTERY     0x02   // f32 pack voltage (V), f32 pack current (A, negative while discharging)
#define PROTO_IMU         0x03   // f32 quaternion x, y, z, w, 3 x f32 angular velocity, 3 x f32 specific force
#define PROTO_STATUS      0x04   // u8 flags, PROTO_STATUS_* below
#define PROTO_FIRMWARE    0x05   // u8 major, minor, patch, 12 bytes commit, 16 bytes board, ASCII padded with 0
#define PROTO_HEALTH      0x06   // u8 reason, u8 stalled wheels, u8 wheels that gave up, u8 missing sensors, u16 stalls, u16 sensor restarts
#define PROTO_RC          0x07   // u8 on, f32 forward, f32 turn (-1 to 1, forward and left positive)
// Pi to ESP32.
#define PROTO_WHEEL_CMD   0x81   // f32 left, f32 right wheel speed (rad/s, forward positive)

// STATUS flags. A reader ignores bits it doesn't know.
#define PROTO_STATUS_BUMPER_LEFT   0x01
#define PROTO_STATUS_BUMPER_RIGHT  0x02
#define PROTO_STATUS_E_STOP_BUTTON 0x04
#define PROTO_STATUS_E_STOP_RC     0x08

// HEALTH's missing sensors.
#define PROTO_HEALTH_NO_IMU     0x01
#define PROTO_HEALTH_NO_BATTERY 0x02   // the INA219, so no pack voltage

#define PROTO_HEADER_SIZE 4
#define PROTO_CRC_SIZE 2
// The longest frame before COBS, as in protocol.py.
#define PROTO_MAX_FRAME 256
// The longest frame after COBS, without its 0x00. Splitter.max_encoded in protocol.py.
#define PROTO_MAX_ENCODED (PROTO_MAX_FRAME + PROTO_MAX_FRAME / 254 + 2)
// Room for any frame we write, with its trailing 0x00.
#define PROTO_MAX_WIRE (PROTO_MAX_ENCODED + 1)

#define PROTO_WHEEL_STATE_SIZE 32
#define PROTO_BATTERY_SIZE 8
#define PROTO_IMU_SIZE 40
#define PROTO_STATUS_SIZE 1
#define PROTO_FIRMWARE_SIZE 31
#define PROTO_HEALTH_SIZE 8
#define PROTO_RC_SIZE 9
#define PROTO_FIRMWARE_COMMIT_LEN 12
#define PROTO_FIRMWARE_BOARD_LEN 16
#define PROTO_WHEEL_CMD_SIZE 8

typedef enum {
    PROTO_OK = 0,
    PROTO_ERR_COBS,      // a zero byte inside, or a block that runs past the end
    PROTO_ERR_SHORT,     // shorter than a header and a CRC
    PROTO_ERR_CRC,
    PROTO_ERR_VERSION,
    PROTO_ERR_TYPE,      // a type we don't know
    PROTO_ERR_SIZE,      // the body doesn't fit its type
} proto_err_t;

// CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, no final XOR.
uint16_t proto_crc16(const uint8_t *data, size_t len);

// COBS. encode writes at most len + len / 254 + 1 bytes and no zero.
size_t proto_cobs_encode(const uint8_t *in, size_t len, uint8_t *out);
// decode writes at most len bytes. False for a zero byte or a block past the end.
bool proto_cobs_decode(const uint8_t *in, size_t len, uint8_t *out, size_t *out_len);

// The body size of a type, or -1 for a type we don't know.
int proto_body_size(uint8_t type);

// One frame, ready to write, ending in its 0x00. out needs PROTO_MAX_WIRE bytes.
// Returns the bytes written, or 0 if the body doesn't fit the type.
size_t proto_encode(uint8_t type, uint16_t seq, const uint8_t *body, size_t body_len, uint8_t *out);

// Decodes one frame without its 0x00. body needs PROTO_MAX_FRAME bytes.
proto_err_t proto_decode(const uint8_t *frame, size_t len, uint8_t *type, uint16_t *seq, uint8_t *body, size_t *body_len);

const char *proto_err_name(proto_err_t err);

// Bodies.
void proto_put_f32(uint8_t *out, float value);
float proto_get_f32(const uint8_t *in);
size_t proto_wheel_state_body(uint8_t *out, const float angle[4], const float speed[4]);
size_t proto_battery_body(uint8_t *out, float voltage, float current);
size_t proto_imu_body(uint8_t *out, const float quaternion_xyzw[4], const float angular_velocity[3], const float specific_force[3]);
size_t proto_status_body(uint8_t *out, uint8_t flags);
// commit and board are cut to their field and padded with zeros.
size_t proto_firmware_body(uint8_t *out, uint8_t major, uint8_t minor, uint8_t patch, const char *commit, const char *board);
// reason is a safety_reason_t. stalled and gave_up have bit i set for wheel i, in WHEEL_STATE's order.
size_t proto_health_body(uint8_t *out, uint8_t reason, uint8_t stalled, uint8_t gave_up, uint8_t missing, uint16_t stalls,
                         uint16_t sensor_restarts);
size_t proto_rc_body(uint8_t *out, bool on, float forward, float turn);
// False if the body isn't a WHEEL_CMD body.
bool proto_wheel_cmd_parse(const uint8_t *body, size_t len, float *left, float *right);

// Cuts a byte stream into frames at each 0x00, as Splitter in protocol.py.
// A run of more than PROTO_MAX_ENCODED bytes with no zero is dropped up to the
// next zero and counted in overflows.
typedef struct {
    uint8_t buffer[PROTO_MAX_ENCODED];
    size_t len;
    bool skipping;
    bool done;        // the last push returned a frame, so the next one starts over
    uint32_t overflows;
} proto_splitter_t;

void proto_splitter_init(proto_splitter_t *splitter);
// True when byte ends a frame: then *frame and *len hold it, without its 0x00,
// until the next push. Empty frames are skipped.
bool proto_splitter_push(proto_splitter_t *splitter, uint8_t byte, const uint8_t **frame, size_t *len);
