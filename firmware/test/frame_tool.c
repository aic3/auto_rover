// Writes and reads frames with the firmware's code, for test_frames.py to
// check against twinrover_base's protocol.py.
//
//     frame_tool samples         one known frame of each type the ESP32 sends, as "NAME HEX"
//     frame_tool reasons         the names of HEALTH's reasons, in order
//     frame_tool decode HEX      "TYPE SEQ VALUE..." for a WHEEL_CMD, or "error NAME"
//     frame_tool cobs HEX        the COBS encoding of the bytes
//     frame_tool crc HEX         the CRC-16 of the bytes
//     frame_tool split HEX       each frame the splitter finds in a stream, one per line
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "protocol.h"
#include "safety.h"

static size_t from_hex(const char *hex, uint8_t *out, size_t room)
{
    size_t n = 0;
    for (size_t i = 0; hex[i] && hex[i + 1] && n < room; i += 2) {
        unsigned value;
        if (sscanf(hex + i, "%2x", &value) != 1) {
            break;
        }
        out[n++] = (uint8_t)value;
    }
    return n;
}

static void print_hex(const uint8_t *data, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        printf("%02x", data[i]);
    }
    printf("\n");
}

static void sample(const char *name, uint8_t type, uint16_t seq, const uint8_t *body, size_t len)
{
    uint8_t wire[PROTO_MAX_WIRE];
    size_t n = proto_encode(type, seq, body, len, wire);
    printf("%s ", name);
    print_hex(wire, n);
}

int main(int argc, char **argv)
{
    static uint8_t data[4096];
    static uint8_t out[8192];
    if (argc == 2 && strcmp(argv[1], "samples") == 0) {
        uint8_t body[PROTO_MAX_FRAME];
        const float angle[4] = {0.5f, -1.0f, 3.0f, -3.1f};
        const float speed[4] = {1.0f, 2.5f, -3.0f, 12.75f};
        sample("WHEEL_STATE", PROTO_WHEEL_STATE, 1, body, proto_wheel_state_body(body, angle, speed));
        sample("BATTERY", PROTO_BATTERY, 7, body, proto_battery_body(body, 11.5f, -1.25f));
        const float q[4] = {0.0f, 0.0f, 0.70710677f, 0.70710677f};
        const float w[3] = {0.1f, -0.2f, 0.3f};
        const float f[3] = {0.0f, 0.5f, 9.81f};
        sample("IMU", PROTO_IMU, 65535, body, proto_imu_body(body, q, w, f));
        sample("STATUS", PROTO_STATUS, 0, body, proto_status_body(body, PROTO_STATUS_BUMPER_LEFT | PROTO_STATUS_E_STOP_RC));
        sample("FIRMWARE", PROTO_FIRMWARE, 300, body, proto_firmware_body(body, 0, 1, 2, "1a2b3c4d+", "twinrover_v1_rA"));
        sample("HEALTH", PROTO_HEALTH, 12, body, proto_health_body(body, SAFETY_STALLED, 0x5, 0x4, PROTO_HEALTH_NO_BATTERY, 700, 3));
        sample("RC", PROTO_RC, 13, body, proto_rc_body(body, true, 0.5f, -0.25f));
        return 0;
    }
    if (argc == 2 && strcmp(argv[1], "reasons") == 0) {
        for (int i = 0; i < SAFETY_REASONS; i++) {
            printf("%s\n", safety_reason_name((safety_reason_t)i));
        }
        return 0;
    }
    if (argc != 3) {
        fprintf(stderr, "usage: frame_tool samples | reasons | decode HEX | cobs HEX | crc HEX | split HEX\n");
        return 2;
    }
    size_t len = from_hex(argv[2], data, sizeof data);
    if (strcmp(argv[1], "decode") == 0) {
        uint8_t type, body[PROTO_MAX_FRAME];
        uint16_t seq;
        size_t body_len;
        proto_err_t err = proto_decode(data, len, &type, &seq, body, &body_len);
        if (err != PROTO_OK) {
            printf("error %s\n", proto_err_name(err));
            return 0;
        }
        float left, right;
        if (proto_wheel_cmd_parse(body, body_len, &left, &right) && type == PROTO_WHEEL_CMD) {
            printf("%u %u %.9g %.9g\n", type, seq, left, right);
        } else {
            printf("%u %u\n", type, seq);
        }
    } else if (strcmp(argv[1], "cobs") == 0) {
        print_hex(out, proto_cobs_encode(data, len, out));
    } else if (strcmp(argv[1], "crc") == 0) {
        printf("%u\n", proto_crc16(data, len));
    } else if (strcmp(argv[1], "split") == 0) {
        proto_splitter_t splitter;
        proto_splitter_init(&splitter);
        for (size_t i = 0; i < len; i++) {
            const uint8_t *frame;
            size_t frame_len;
            if (proto_splitter_push(&splitter, data[i], &frame, &frame_len)) {
                print_hex(frame, frame_len);
            }
        }
        printf("overflows %u\n", splitter.overflows);
    } else {
        return 2;
    }
    return 0;
}
