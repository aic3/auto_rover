// The wire protocol, docs/base-protocol.md. See protocol.h.
#include "protocol.h"

#include <string.h>

uint16_t proto_crc16(const uint8_t *data, size_t len)
{
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < len; i++) {
        crc ^= (uint16_t)data[i] << 8;
        for (int bit = 0; bit < 8; bit++) {
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
        }
    }
    return crc;
}

size_t proto_cobs_encode(const uint8_t *in, size_t len, uint8_t *out)
{
    size_t code_at = 0;   // where the current block's length byte goes
    size_t n = 1;
    uint8_t code = 1;
    for (size_t i = 0; i < len; i++) {
        if (in[i] == 0) {
            out[code_at] = code;
            code_at = n++;
            code = 1;
        } else {
            out[n++] = in[i];
            if (++code == 0xFF) {
                out[code_at] = code;
                code_at = n++;
                code = 1;
            }
        }
    }
    out[code_at] = code;
    return n;
}

bool proto_cobs_decode(const uint8_t *in, size_t len, uint8_t *out, size_t *out_len)
{
    size_t i = 0;
    size_t n = 0;
    while (i < len) {
        uint8_t code = in[i];
        if (code == 0 || i + code > len) {
            return false;
        }
        for (size_t j = i + 1; j < i + code; j++) {
            if (in[j] == 0) {
                return false;
            }
            out[n++] = in[j];
        }
        i += code;
        // A block shorter than 254 bytes stands for a zero after it, except the last.
        if (code != 0xFF && i < len) {
            out[n++] = 0;
        }
    }
    *out_len = n;
    return true;
}

int proto_body_size(uint8_t type)
{
    switch (type) {
    case PROTO_WHEEL_STATE: return PROTO_WHEEL_STATE_SIZE;
    case PROTO_BATTERY: return PROTO_BATTERY_SIZE;
    case PROTO_IMU: return PROTO_IMU_SIZE;
    case PROTO_STATUS: return PROTO_STATUS_SIZE;
    case PROTO_FIRMWARE: return PROTO_FIRMWARE_SIZE;
    case PROTO_HEALTH: return PROTO_HEALTH_SIZE;
    case PROTO_RC: return PROTO_RC_SIZE;
    case PROTO_WHEEL_CMD: return PROTO_WHEEL_CMD_SIZE;
    default: return -1;
    }
}

size_t proto_encode(uint8_t type, uint16_t seq, const uint8_t *body, size_t body_len, uint8_t *out)
{
    if (proto_body_size(type) != (int)body_len) {
        return 0;
    }
    uint8_t raw[PROTO_MAX_FRAME];
    raw[0] = PROTO_VERSION;
    raw[1] = type;
    raw[2] = (uint8_t)(seq & 0xFF);
    raw[3] = (uint8_t)(seq >> 8);
    memcpy(raw + PROTO_HEADER_SIZE, body, body_len);
    size_t n = PROTO_HEADER_SIZE + body_len;
    uint16_t crc = proto_crc16(raw, n);
    raw[n++] = (uint8_t)(crc & 0xFF);
    raw[n++] = (uint8_t)(crc >> 8);
    size_t written = proto_cobs_encode(raw, n, out);
    out[written++] = 0;
    return written;
}

proto_err_t proto_decode(const uint8_t *frame, size_t len, uint8_t *type, uint16_t *seq, uint8_t *body, size_t *body_len)
{
    if (len > PROTO_MAX_ENCODED) {
        return PROTO_ERR_SIZE;
    }
    uint8_t raw[PROTO_MAX_ENCODED];
    size_t n;
    if (!proto_cobs_decode(frame, len, raw, &n)) {
        return PROTO_ERR_COBS;
    }
    if (n < PROTO_HEADER_SIZE + PROTO_CRC_SIZE) {
        return PROTO_ERR_SHORT;
    }
    size_t payload = n - PROTO_CRC_SIZE;
    uint16_t crc = (uint16_t)(raw[payload] | (raw[payload + 1] << 8));
    if (proto_crc16(raw, payload) != crc) {
        return PROTO_ERR_CRC;
    }
    if (raw[0] != PROTO_VERSION) {
        return PROTO_ERR_VERSION;
    }
    int size = proto_body_size(raw[1]);
    if (size < 0) {
        return PROTO_ERR_TYPE;
    }
    if ((size_t)size != payload - PROTO_HEADER_SIZE) {
        return PROTO_ERR_SIZE;
    }
    *type = raw[1];
    *seq = (uint16_t)(raw[2] | (raw[3] << 8));
    memcpy(body, raw + PROTO_HEADER_SIZE, (size_t)size);
    *body_len = (size_t)size;
    return PROTO_OK;
}

const char *proto_err_name(proto_err_t err)
{
    switch (err) {
    case PROTO_OK: return "ok";
    case PROTO_ERR_COBS: return "bad COBS";
    case PROTO_ERR_SHORT: return "too short";
    case PROTO_ERR_CRC: return "bad CRC";
    case PROTO_ERR_VERSION: return "other protocol version";
    case PROTO_ERR_TYPE: return "unknown type";
    case PROTO_ERR_SIZE: return "wrong body size";
    }
    return "?";
}

void proto_put_f32(uint8_t *out, float value)
{
    uint32_t bits;
    memcpy(&bits, &value, sizeof bits);
    for (int i = 0; i < 4; i++) {
        out[i] = (uint8_t)(bits >> (8 * i));
    }
}

float proto_get_f32(const uint8_t *in)
{
    uint32_t bits = (uint32_t)in[0] | ((uint32_t)in[1] << 8) | ((uint32_t)in[2] << 16) | ((uint32_t)in[3] << 24);
    float value;
    memcpy(&value, &bits, sizeof value);
    return value;
}

static size_t put_floats(uint8_t *out, const float *values, size_t count)
{
    for (size_t i = 0; i < count; i++) {
        proto_put_f32(out + 4 * i, values[i]);
    }
    return 4 * count;
}

size_t proto_wheel_state_body(uint8_t *out, const float angle[4], const float speed[4])
{
    size_t n = put_floats(out, angle, 4);
    return n + put_floats(out + n, speed, 4);
}

size_t proto_battery_body(uint8_t *out, float voltage, float current)
{
    proto_put_f32(out, voltage);
    proto_put_f32(out + 4, current);
    return PROTO_BATTERY_SIZE;
}

size_t proto_imu_body(uint8_t *out, const float quaternion_xyzw[4], const float angular_velocity[3], const float specific_force[3])
{
    size_t n = put_floats(out, quaternion_xyzw, 4);
    n += put_floats(out + n, angular_velocity, 3);
    return n + put_floats(out + n, specific_force, 3);
}

size_t proto_status_body(uint8_t *out, uint8_t flags)
{
    out[0] = flags;
    return PROTO_STATUS_SIZE;
}

static void put_text(uint8_t *out, const char *text, size_t field)
{
    memset(out, 0, field);
    for (size_t i = 0; text && text[i] && i < field; i++) {
        out[i] = (uint8_t)text[i];
    }
}

size_t proto_firmware_body(uint8_t *out, uint8_t major, uint8_t minor, uint8_t patch, const char *commit, const char *board)
{
    out[0] = major;
    out[1] = minor;
    out[2] = patch;
    put_text(out + 3, commit, PROTO_FIRMWARE_COMMIT_LEN);
    put_text(out + 3 + PROTO_FIRMWARE_COMMIT_LEN, board, PROTO_FIRMWARE_BOARD_LEN);
    return PROTO_FIRMWARE_SIZE;
}

static void put_u16(uint8_t *out, uint16_t value)
{
    out[0] = (uint8_t)(value & 0xFF);
    out[1] = (uint8_t)(value >> 8);
}

size_t proto_health_body(uint8_t *out, uint8_t reason, uint8_t stalled, uint8_t gave_up, uint8_t missing, uint16_t stalls,
                         uint16_t sensor_restarts)
{
    out[0] = reason;
    out[1] = stalled;
    out[2] = gave_up;
    out[3] = missing;
    put_u16(out + 4, stalls);
    put_u16(out + 6, sensor_restarts);
    return PROTO_HEALTH_SIZE;
}

size_t proto_rc_body(uint8_t *out, bool on, float forward, float turn)
{
    out[0] = on ? 1 : 0;
    proto_put_f32(out + 1, forward);
    proto_put_f32(out + 5, turn);
    return PROTO_RC_SIZE;
}

bool proto_wheel_cmd_parse(const uint8_t *body, size_t len, float *left, float *right)
{
    if (len != PROTO_WHEEL_CMD_SIZE) {
        return false;
    }
    *left = proto_get_f32(body);
    *right = proto_get_f32(body + 4);
    return true;
}

void proto_splitter_init(proto_splitter_t *splitter)
{
    memset(splitter, 0, sizeof *splitter);
}

bool proto_splitter_push(proto_splitter_t *splitter, uint8_t byte, const uint8_t **frame, size_t *len)
{
    if (splitter->done) {
        splitter->len = 0;
        splitter->done = false;
    }
    if (byte == 0) {
        bool whole = splitter->len > 0 && !splitter->skipping;
        splitter->skipping = false;
        if (whole) {
            *frame = splitter->buffer;
            *len = splitter->len;
            splitter->done = true;
            return true;
        }
        splitter->len = 0;
        return false;
    }
    if (splitter->skipping) {
        return false;
    }
    if (splitter->len >= sizeof splitter->buffer) {
        // No zero for too long: drop it all up to the next zero.
        splitter->len = 0;
        splitter->skipping = true;
        splitter->overflows++;
        return false;
    }
    splitter->buffer[splitter->len++] = byte;
    return false;
}
