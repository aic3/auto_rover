// Unit tests for the firmware's pure C code, run on the host by ctest.
// test_frames.py and test_rover_sim.py check the same code against the Pi's
// Python end of the link.
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "battery_cutoff.h"
#include "board_config.h"
#include "crsf.h"
#include "sbus.h"
#include "debounce.h"
#include "ina219_math.h"
#include "plant.h"
#include "protocol.h"
#include "rover.h"
#include "safety.h"
#include "sensor_watch.h"
#include "shtp.h"
#include "wheel_pid.h"
#include "wheel_speed.h"

static int failures;
static int checks;

#define CHECK(cond)                                                              \
    do {                                                                         \
        checks++;                                                                \
        if (!(cond)) {                                                           \
            failures++;                                                          \
            printf("%s:%d: %s: CHECK(%s) failed\n", __FILE__, __LINE__, __func__, #cond); \
        }                                                                        \
    } while (0)
#define NEAR(a, b, tol) CHECK(fabs((double)(a) - (double)(b)) <= (tol))

// --- protocol ---------------------------------------------------------------

static void test_crc_matches_the_ccitt_false_check_value(void)
{
    CHECK(proto_crc16((const uint8_t *)"123456789", 9) == 0x29B1);
}

static void cobs_round_trip(const uint8_t *data, size_t len)
{
    uint8_t encoded[1200], decoded[1200];
    size_t n = proto_cobs_encode(data, len, encoded);
    CHECK(n <= len + len / 254 + 1);
    CHECK(memchr(encoded, 0, n) == NULL);
    size_t m = 0;
    CHECK(proto_cobs_decode(encoded, n, decoded, &m));
    CHECK(m == len && memcmp(decoded, data, len) == 0);
}

static void test_cobs_round_trips_and_leaves_no_zero(void)
{
    uint8_t data[1000] = {0};
    cobs_round_trip(data, 0);
    memset(data, 0, sizeof data);
    cobs_round_trip(data, 1);
    cobs_round_trip(data, 300);
    for (size_t i = 0; i < sizeof data; i++) {
        data[i] = (uint8_t)(i % 255 + 1);
    }
    cobs_round_trip(data, 253);
    cobs_round_trip(data, 254);
    cobs_round_trip(data, 255);
    cobs_round_trip(data, 1000);
    for (size_t i = 0; i < sizeof data; i++) {
        data[i] = (uint8_t)((i * 37) % 7 == 0 ? 0 : i);
    }
    cobs_round_trip(data, 1000);
}

static void test_cobs_refuses_a_zero_or_a_short_block(void)
{
    uint8_t out[16];
    size_t n;
    const uint8_t zero[] = {0x03, 0x01, 0x00};
    const uint8_t short_block[] = {0x05, 0x01, 0x02};
    CHECK(!proto_cobs_decode(zero, sizeof zero, out, &n));
    CHECK(!proto_cobs_decode(short_block, sizeof short_block, out, &n));
}

static void test_a_frame_round_trips_and_ends_in_one_zero(void)
{
    uint8_t body[PROTO_MAX_FRAME], wire[PROTO_MAX_WIRE], back[PROTO_MAX_FRAME];
    const float angle[4] = {0.0f, 1.0f, -2.0f, 3.0f};
    const float speed[4] = {4.0f, 0.0f, -6.0f, 7.5f};
    size_t n = proto_encode(PROTO_WHEEL_STATE, 0xBEEF, body, proto_wheel_state_body(body, angle, speed), wire);
    CHECK(n > 0 && wire[n - 1] == 0 && memchr(wire, 0, n - 1) == NULL);
    uint8_t type;
    uint16_t seq;
    size_t len;
    CHECK(proto_decode(wire, n - 1, &type, &seq, back, &len) == PROTO_OK);
    CHECK(type == PROTO_WHEEL_STATE && seq == 0xBEEF && len == PROTO_WHEEL_STATE_SIZE);
    CHECK(proto_get_f32(back + 8) == -2.0f && proto_get_f32(back + 28) == 7.5f);
}

static void test_encode_refuses_a_body_of_the_wrong_size(void)
{
    uint8_t body[4] = {0}, wire[PROTO_MAX_WIRE];
    CHECK(proto_encode(PROTO_BATTERY, 0, body, 4, wire) == 0);
    CHECK(proto_encode(0x7F, 0, body, 1, wire) == 0);
}

// Builds a raw frame with any header and body, for the refusals below.
static size_t raw_frame(uint8_t version, uint8_t type, const uint8_t *body, size_t len, bool break_crc, uint8_t *wire)
{
    uint8_t raw[PROTO_MAX_FRAME];
    raw[0] = version;
    raw[1] = type;
    raw[2] = 1;
    raw[3] = 0;
    memcpy(raw + 4, body, len);
    uint16_t crc = proto_crc16(raw, 4 + len) ^ (break_crc ? 1 : 0);
    raw[4 + len] = (uint8_t)crc;
    raw[5 + len] = (uint8_t)(crc >> 8);
    return proto_cobs_encode(raw, 6 + len, wire);
}

static void test_a_broken_frame_is_refused(void)
{
    uint8_t body[8] = {0}, wire[PROTO_MAX_WIRE], out[PROTO_MAX_FRAME];
    uint8_t type;
    uint16_t seq;
    size_t len;
    size_t n = raw_frame(1, PROTO_WHEEL_CMD, body, 8, true, wire);
    CHECK(proto_decode(wire, n, &type, &seq, out, &len) == PROTO_ERR_CRC);
    n = raw_frame(2, PROTO_WHEEL_CMD, body, 8, false, wire);
    CHECK(proto_decode(wire, n, &type, &seq, out, &len) == PROTO_ERR_VERSION);
    n = raw_frame(1, 0x42, body, 8, false, wire);
    CHECK(proto_decode(wire, n, &type, &seq, out, &len) == PROTO_ERR_TYPE);
    n = raw_frame(1, PROTO_WHEEL_CMD, body, 7, false, wire);
    CHECK(proto_decode(wire, n, &type, &seq, out, &len) == PROTO_ERR_SIZE);
    const uint8_t tiny[] = {0x02, 0x01};
    CHECK(proto_decode(tiny, sizeof tiny, &type, &seq, out, &len) == PROTO_ERR_SHORT);
}

static void test_the_firmware_body_pads_and_cuts_its_text(void)
{
    uint8_t body[PROTO_FIRMWARE_SIZE];
    CHECK(proto_firmware_body(body, 1, 2, 3, "abc", "a_board_name_that_is_too_long") == PROTO_FIRMWARE_SIZE);
    CHECK(body[0] == 1 && body[1] == 2 && body[2] == 3);
    CHECK(memcmp(body + 3, "abc\0\0\0\0\0\0\0\0\0", 12) == 0);
    CHECK(memcmp(body + 15, "a_board_name_tha", 16) == 0);
}

static int split_all(proto_splitter_t *splitter, const uint8_t *data, size_t len, size_t *lengths)
{
    int frames = 0;
    for (size_t i = 0; i < len; i++) {
        const uint8_t *frame;
        size_t n;
        if (proto_splitter_push(splitter, data[i], &frame, &n)) {
            lengths[frames++] = n;
        }
    }
    return frames;
}

static void test_the_splitter_finds_frames_across_pushes_and_recovers_from_overflow(void)
{
    proto_splitter_t splitter;
    proto_splitter_init(&splitter);
    size_t lengths[8];
    const uint8_t stream[] = {0x00, 0x00, 0x01, 0x02, 0x00, 0x03};
    CHECK(split_all(&splitter, stream, sizeof stream, lengths) == 1 && lengths[0] == 2);
    const uint8_t more[] = {0x04, 0x00};
    CHECK(split_all(&splitter, more, sizeof more, lengths) == 1 && lengths[0] == 2);
    uint8_t flood[600];
    memset(flood, 0x11, sizeof flood);
    CHECK(split_all(&splitter, flood, sizeof flood, lengths) == 0 && splitter.overflows == 1);
    const uint8_t end[] = {0x00, 0x05, 0x00};
    CHECK(split_all(&splitter, end, sizeof end, lengths) == 1 && lengths[0] == 1);
}

// --- safety -----------------------------------------------------------------

static const safety_config_t SAFETY = {.cmd_timeout_us = 500000, .release_hold_us = 50000, .rearm_quiet_us = 1000000};

static void test_safety_waits_for_a_command_and_times_out(void)
{
    safety_t s;
    safety_init(&s, &SAFETY);
    CHECK(safety_check(&s, 0, false, false) == SAFETY_NO_COMMAND);
    safety_command(&s, 1000);
    CHECK(safety_check(&s, 2000, false, false) == SAFETY_DRIVE);
    CHECK(safety_check(&s, 501000, false, false) == SAFETY_DRIVE);
    CHECK(safety_check(&s, 501001, false, false) == SAFETY_STALE_COMMAND);
    safety_command(&s, 600000);
    CHECK(safety_check(&s, 600000, false, false) == SAFETY_DRIVE);
}

static void test_the_button_stops_at_once_and_a_bounce_doesnt_release_it(void)
{
    safety_t s;
    safety_init(&s, &SAFETY);
    safety_command(&s, 0);
    CHECK(safety_check(&s, 10000, true, false) == SAFETY_E_STOP_BUTTON && safety_button(&s));
    // Bounce: released for less than the hold.
    CHECK(safety_check(&s, 20000, false, false) == SAFETY_E_STOP_BUTTON);
    CHECK(safety_check(&s, 30000, true, false) == SAFETY_E_STOP_BUTTON);
    CHECK(safety_check(&s, 70000, false, false) == SAFETY_E_STOP_BUTTON);
    CHECK(safety_check(&s, 80000, false, false) == SAFETY_WAIT_FOR_QUIET && !safety_button(&s));
}

// Commands every 50 ms from before the stop until until_us, checked every 10 ms.
static safety_reason_t keep_commanding(safety_t *s, int64_t *now, int64_t until_us, bool button, bool rc_stop)
{
    safety_reason_t reason = SAFETY_NO_COMMAND;
    for (; *now < until_us; *now += 10000) {
        if (*now % 50000 == 0) {
            safety_command(s, *now);
        }
        reason = safety_check(s, *now, button, rc_stop);
        if (*now > 0 && (button || rc_stop)) {
            CHECK(reason != SAFETY_DRIVE);
        }
    }
    return reason;
}

static void test_a_source_that_kept_sending_doesnt_restart_the_wheels_after_an_e_stop(void)
{
    for (int rc = 0; rc < 2; rc++) {
        safety_t s;
        safety_init(&s, &SAFETY);
        int64_t now = 0;
        CHECK(keep_commanding(&s, &now, 1000000, false, false) == SAFETY_DRIVE);
        CHECK(keep_commanding(&s, &now, 2000000, !rc, rc) == (rc ? SAFETY_E_STOP_RC : SAFETY_E_STOP_BUTTON));
        // Ten seconds after the release, still sending: still stopped.
        for (; now < 12000000; now += 10000) {
            if (now % 50000 == 0) {
                safety_command(&s, now);
            }
            CHECK(safety_check(&s, now, false, false) != SAFETY_DRIVE);
        }
        // The last command was at 11.95 s. The wheels are free at 12.95 s, and need a new command.
        CHECK(safety_check(&s, 12940000, false, false) == SAFETY_WAIT_FOR_QUIET);
        CHECK(safety_check(&s, 12950000, false, false) == SAFETY_STALE_COMMAND);
        safety_command(&s, 13000000);
        CHECK(safety_check(&s, 13000000, false, false) == SAFETY_DRIVE);
    }
}

static void test_the_quiet_after_an_e_stop_counts_from_the_release(void)
{
    // Nothing was driving during a long stop. A command right after the release still waits.
    safety_t s;
    safety_init(&s, &SAFETY);
    CHECK(safety_check(&s, 0, false, true) == SAFETY_E_STOP_RC);
    CHECK(safety_check(&s, 60000000, false, true) == SAFETY_E_STOP_RC);
    CHECK(safety_check(&s, 60010000, false, false) == SAFETY_WAIT_FOR_QUIET);
    CHECK(safety_check(&s, 61000000, false, false) == SAFETY_WAIT_FOR_QUIET);
    CHECK(safety_check(&s, 61010000, false, false) == SAFETY_NO_COMMAND);
    // A second stop during the wait starts it over.
    CHECK(safety_check(&s, 62000000, false, true) == SAFETY_E_STOP_RC);
    CHECK(safety_check(&s, 62010000, false, false) == SAFETY_WAIT_FOR_QUIET);
    CHECK(safety_check(&s, 62500000, false, true) == SAFETY_E_STOP_RC);
    CHECK(safety_check(&s, 62510000, false, false) == SAFETY_WAIT_FOR_QUIET);
    CHECK(safety_check(&s, 63500000, false, false) == SAFETY_WAIT_FOR_QUIET);
    CHECK(safety_check(&s, 63510000, false, false) == SAFETY_NO_COMMAND);
}

static void test_the_quiet_is_never_shorter_than_the_command_timeout(void)
{
    safety_config_t config = SAFETY;
    config.rearm_quiet_us = 100000;
    safety_t s;
    safety_init(&s, &config);
    CHECK(safety_check(&s, 0, false, true) == SAFETY_E_STOP_RC);
    CHECK(safety_check(&s, 10000, false, false) == SAFETY_WAIT_FOR_QUIET);
    safety_command(&s, 20000);
    for (int64_t now = 20000; now < 2000000; now += 10000) {
        CHECK(safety_check(&s, now, false, false) != SAFETY_DRIVE);
    }
}

// --- wheel PID --------------------------------------------------------------

static wheel_pid_config_t pid_config(void)
{
    return board_rover_config("", (const unsigned char[3]){0, 0, 0}).pid;
}

static void test_the_pid_brakes_at_zero_and_ramps_the_setpoint(void)
{
    wheel_pid_config_t c = pid_config();
    wheel_pid_t pid;
    wheel_pid_init(&pid);
    bool brake = false;
    CHECK(wheel_pid_step(&pid, &c, 0.0f, 0.0f, 11.1f, 0.01f, &brake) == 0.0f && brake);
    float duty = wheel_pid_step(&pid, &c, 10.0f, 0.0f, 11.1f, 0.01f, &brake);
    CHECK(!brake && duty > 0.0f);
    NEAR(pid.setpoint, c.accel * 0.01f, 1e-6);
    // Going back to 0 ramps down before it brakes.
    wheel_pid_step(&pid, &c, 0.0f, 0.0f, 11.1f, 0.001f, &brake);
    CHECK(!brake && pid.setpoint > 0.0f);
    for (int i = 0; i < 10; i++) {
        wheel_pid_step(&pid, &c, 0.0f, 0.0f, 11.1f, 0.01f, &brake);
    }
    CHECK(brake && pid.setpoint == 0.0f && pid.integral == 0.0f);
}

static void test_the_pid_cuts_commands_to_the_limit_and_refuses_nan(void)
{
    wheel_pid_config_t c = pid_config();
    wheel_pid_t pid = {.setpoint = c.max_speed, .integral = 0.0f};
    bool brake;
    wheel_pid_step(&pid, &c, 100.0f, c.max_speed, 11.1f, 0.01f, &brake);
    CHECK(pid.setpoint == c.max_speed);
    wheel_pid_t stopped = {0};
    CHECK(wheel_pid_step(&stopped, &c, NAN, 0.0f, 11.1f, 0.01f, &brake) == 0.0f && brake);
}

static void test_the_feedforward_follows_the_battery(void)
{
    wheel_pid_config_t c = pid_config();
    wheel_pid_t a = {.setpoint = 5.0f}, b = {.setpoint = 5.0f}, d = {.setpoint = 5.0f};
    bool brake;
    float full = wheel_pid_step(&a, &c, 5.0f, 5.0f, 12.6f, 0.01f, &brake);
    float low = wheel_pid_step(&b, &c, 5.0f, 5.0f, 10.0f, 0.01f, &brake);
    float unknown = wheel_pid_step(&d, &c, 5.0f, 5.0f, NAN, 0.01f, &brake);
    NEAR(full, 5.0f / (c.kv * 12.6f) + c.static_duty, 1e-5);
    CHECK(low > full);
    NEAR(unknown, 5.0f / (c.kv * c.nominal_voltage) + c.static_duty, 1e-5);
}

static void test_the_integral_doesnt_wind_up_in_saturation(void)
{
    wheel_pid_config_t c = pid_config();
    c.stall_s = 100.0f;   // this test is about the integral, not the stall guard
    wheel_pid_t pid = {.setpoint = c.max_speed};
    bool brake;
    for (int i = 0; i < 500; i++) {
        CHECK(wheel_pid_step(&pid, &c, c.max_speed, 0.0f, 8.0f, 0.01f, &brake) == 1.0f);
    }
    // Saturated with the error pushing further, so the integral stopped growing early.
    CHECK(pid.integral < 2.0f);
}

static void test_a_wheel_that_doesnt_follow_full_duty_is_braked_then_tried_again(void)
{
    wheel_pid_config_t c = pid_config();
    wheel_pid_t pid;
    wheel_pid_init(&pid);
    bool brake = false;
    int ticks = 0;
    // A dead encoder: the wheel reads 0 however hard we drive it.
    while (!wheel_pid_faulted(&pid) && ticks < 1000) {
        wheel_pid_step(&pid, &c, 10.0f, 0.0f, 11.1f, 0.01f, &brake);
        ticks++;
    }
    CHECK(wheel_pid_faulted(&pid) && brake && pid.faults == 1);
    // About 0.1 s to saturate, then stall_s.
    CHECK(ticks * 0.01f >= c.stall_s && ticks * 0.01f < c.stall_s + 0.3f);
    for (int i = 0; i < (int)(c.fault_hold_s / 0.01f) - 1; i++) {
        CHECK(wheel_pid_step(&pid, &c, 10.0f, 0.0f, 11.1f, 0.01f, &brake) == 0.0f && brake);
    }
    wheel_pid_step(&pid, &c, 10.0f, 0.0f, 11.1f, 0.01f, &brake);
    wheel_pid_step(&pid, &c, 10.0f, 0.0f, 11.1f, 0.01f, &brake);
    CHECK(!wheel_pid_faulted(&pid) && !brake);
    // A reversed encoder reads the wheel going backward: the same fault.
    wheel_pid_t reversed;
    wheel_pid_init(&reversed);
    for (int i = 0; i < 200; i++) {
        float duty = wheel_pid_step(&reversed, &c, 10.0f, -10.0f * fminf(1.0f, i / 50.0f), 11.1f, 0.01f, &brake);
        (void)duty;
    }
    CHECK(reversed.faults == 1);
    // A wheel that follows doesn't fault, even saturated.
    wheel_pid_t good;
    wheel_pid_init(&good);
    for (int i = 0; i < 500; i++) {
        wheel_pid_step(&good, &c, c.max_speed, 0.9f * good.setpoint, 8.0f, 0.01f, &brake);
    }
    CHECK(good.faults == 0);
}

static void drive(wheel_pid_t *pid, const wheel_pid_config_t *c, float seconds, float follow, bool *brake)
{
    for (int i = 0; i < (int)(seconds / 0.01f); i++) {
        wheel_pid_step(pid, c, 10.0f, follow * pid->setpoint, 11.1f, 0.01f, brake);
    }
}

static void test_a_wheel_gives_up_after_a_row_of_stalls_until_its_told_to_retry(void)
{
    wheel_pid_config_t c = pid_config();
    wheel_pid_t pid;
    wheel_pid_init(&pid);
    bool brake = false;
    // Each try takes about 0.6 s to stall and 2 s braked.
    drive(&pid, &c, 60.0f, 0.0f, &brake);
    CHECK(pid.gave_up && wheel_pid_faulted(&pid) && brake && pid.faults == c.max_stalls);
    wheel_pid_retry(&pid);
    drive(&pid, &c, 3.0f, 1.0f, &brake);
    CHECK(!wheel_pid_faulted(&pid) && !brake && pid.faults == c.max_stalls);
    // Stalls with driving in between aren't a row, so a rover that gets stuck now and then keeps going.
    for (int i = 0; i < 5; i++) {
        while (!wheel_pid_faulted(&pid)) {
            drive(&pid, &c, 0.02f, 0.0f, &brake);
        }
        drive(&pid, &c, c.fault_hold_s + c.recovered_s + 1.0f, 1.0f, &brake);
        CHECK(!pid.gave_up && pid.row == 0);
    }
}

// --- battery cutoff and sensor restarts -------------------------------------

static void test_the_battery_cutoff_waits_out_a_sag_and_holds_until_the_pack_recovers(void)
{
    battery_cutoff_config_t c = {.stop_v = 9.0f, .resume_v = 9.9f, .min_plausible_v = 6.0f, .hold_us = 5000000};
    battery_cutoff_t b;
    battery_cutoff_init(&b, &c);
    int64_t s = 1000000;
    CHECK(!battery_cutoff_update(&b, 8.5f, 0) && !battery_cutoff_update(&b, 8.5f, 4 * s));
    CHECK(!battery_cutoff_update(&b, 9.2f, 5 * s));    // it was a sag
    CHECK(!battery_cutoff_update(&b, 8.5f, 6 * s) && !battery_cutoff_update(&b, 8.5f, 10 * s));
    CHECK(battery_cutoff_update(&b, 8.5f, 11 * s));
    // At rest it comes back up to 9.5 V, which isn't enough, and a lost reading changes nothing.
    CHECK(battery_cutoff_update(&b, 9.5f, 20 * s) && battery_cutoff_update(&b, 9.5f, 40 * s));
    CHECK(battery_cutoff_update(&b, NAN, 41 * s));
    CHECK(battery_cutoff_update(&b, 12.0f, 50 * s) && !battery_cutoff_update(&b, 12.0f, 55 * s));
    // No reading, or 0 V because only USB powers the board, never stops the wheels.
    CHECK(!battery_cutoff_update(&b, NAN, 60 * s) && !battery_cutoff_update(&b, NAN, 90 * s));
    CHECK(!battery_cutoff_update(&b, 0.0f, 91 * s) && !battery_cutoff_update(&b, 0.0f, 120 * s));
}

static void test_a_lost_reading_doesnt_restart_the_low_voltage_count(void)
{
    battery_cutoff_config_t c = {.stop_v = 9.0f, .resume_v = 9.9f, .min_plausible_v = 6.0f, .hold_us = 5000000};
    battery_cutoff_t b;
    battery_cutoff_init(&b, &c);
    const int64_t s = 1000000;
    for (int i = 0; i < 10; i++) {   // 2 Hz, one reading in three lost
        CHECK(!battery_cutoff_update(&b, i % 3 == 2 ? NAN : 8.0f, i * s / 2));
    }
    CHECK(battery_cutoff_update(&b, 8.0f, 5 * s));
    // Two low readings with nothing between them for longer than hold_us don't make a count.
    battery_cutoff_init(&b, &c);
    CHECK(!battery_cutoff_update(&b, 8.0f, 0));
    CHECK(!battery_cutoff_update(&b, NAN, 3 * s) && !battery_cutoff_update(&b, 8.0f, 6 * s));
    CHECK(!battery_cutoff_update(&b, 8.0f, 10 * s) && battery_cutoff_update(&b, 8.0f, 11 * s));
}

static void test_a_sensor_that_fails_to_start_or_goes_quiet_is_started_again(void)
{
    sensor_watch_t w;
    sensor_watch_init(&w, 500000, 2000000);
    CHECK(sensor_watch_due(&w, 0) && !sensor_watch_healthy(&w));
    sensor_watch_started(&w, 0, false);
    CHECK(!sensor_watch_due(&w, 1999999) && sensor_watch_due(&w, 2000000));
    sensor_watch_started(&w, 2000000, true);
    CHECK(sensor_watch_restarts(&w) == 1 && !sensor_watch_healthy(&w));   // it hasn't said anything yet
    sensor_watch_good(&w, 2100000);
    CHECK(sensor_watch_healthy(&w) && !sensor_watch_due(&w, 2600000));
    // The wire comes loose at 2.1 s, so it's started again at once, then every 2 s.
    CHECK(sensor_watch_due(&w, 2600001) && !sensor_watch_healthy(&w));
    sensor_watch_started(&w, 2600001, false);
    CHECK(!sensor_watch_due(&w, 4600000) && sensor_watch_due(&w, 4600001));
    sensor_watch_started(&w, 4600001, true);
    sensor_watch_good(&w, 4700000);
    CHECK(sensor_watch_healthy(&w) && sensor_watch_restarts(&w) == 3);
}

static void test_a_normal_power_up_doesnt_report_a_missing_sensor(void)
{
    sensor_watch_t w;
    sensor_watch_init(&w, 500000, 2000000);
    CHECK(sensor_watch_due(&w, 0));
    sensor_watch_started(&w, 300000, true);
    CHECK(sensor_watch_healthy(&w) && !sensor_watch_due(&w, 2300000));
    // It started but never said anything. It gets the same 2 s after every start.
    CHECK(sensor_watch_due(&w, 2300001) && !sensor_watch_healthy(&w));
    sensor_watch_started(&w, 2600001, true);
    CHECK(!sensor_watch_due(&w, 4600001) && !sensor_watch_healthy(&w) && sensor_watch_due(&w, 4600002));
}

// --- encoders ---------------------------------------------------------------

static void test_angle_wraps_and_speed_comes_from_counts(void)
{
    wheel_speed_t w;
    wheel_speed_init(&w, 1000.0, false);
    CHECK(wheel_speed_rate(&w) == 0.0f);
    for (int i = 0; i <= 10; i++) {
        wheel_speed_update(&w, 100 * i, 10000 * i);   // 100 counts per 10 ms: 10 turns/s
    }
    NEAR(wheel_speed_rate(&w), 2.0 * M_PI * 10.0, 1e-3);
    // 1000 counts is a whole turn, so 1000 lands at 0.
    NEAR(wheel_speed_angle(&w), 0.0, 1e-6);
    wheel_speed_update(&w, 1250, 110000);
    NEAR(wheel_speed_angle(&w), M_PI / 2, 1e-6);
    wheel_speed_update(&w, 1750, 120000);
    NEAR(wheel_speed_angle(&w), -M_PI / 2, 1e-6);
    wheel_speed_t r;
    wheel_speed_init(&r, 1000.0, true);
    wheel_speed_update(&r, 0, 0);
    wheel_speed_update(&r, -250, 100000);
    NEAR(wheel_speed_rate(&r), 2.0 * M_PI * 2.5, 1e-3);
    NEAR(wheel_speed_angle(&r), M_PI / 2, 1e-6);
}

static void test_angle_keeps_its_precision_far_from_the_start(void)
{
    wheel_speed_t w;
    wheel_speed_init(&w, 1980.0, false);
    wheel_speed_update(&w, 1980LL * 1000000 + 495, 0);   // a million turns and a quarter
    NEAR(wheel_speed_angle(&w), M_PI / 2, 1e-5);
}

// --- BNO085 -----------------------------------------------------------------

static void test_set_feature_has_the_sh2_layout(void)
{
    uint8_t packet[32];
    size_t n = shtp_set_feature(packet, 7, SH2_GAME_ROTATION_VECTOR, 10000);
    CHECK(n == 21 && shtp_length(packet) == 21);
    CHECK(packet[2] == SHTP_CHANNEL_CONTROL && packet[3] == 7);
    CHECK(packet[4] == 0xFD && packet[5] == 0x08);
    CHECK(packet[9] == 0x10 && packet[10] == 0x27 && packet[11] == 0 && packet[12] == 0);   // 10000 us
}

static void put_s16(uint8_t *p, int value)
{
    p[0] = (uint8_t)(value & 0xFF);
    p[1] = (uint8_t)((value >> 8) & 0xFF);
}

static void test_reports_parse_with_their_q_points(void)
{
    uint8_t payload[64] = {0};
    size_t n = 0;
    payload[n] = 0xFB;                       // base timestamp
    n += 5;
    payload[n] = SH2_ACCELEROMETER;
    put_s16(payload + n + 4, 0);
    put_s16(payload + n + 6, -128);          // -0.5 m/s^2 in Q8
    put_s16(payload + n + 8, (int)(9.81 * 256));
    n += 10;
    payload[n] = SH2_GYROSCOPE_CALIBRATED;
    put_s16(payload + n + 4, 256);           // 0.5 rad/s in Q9
    n += 10;
    payload[n] = SH2_GAME_ROTATION_VECTOR;
    put_s16(payload + n + 10, 16384);        // w = 1 in Q14
    n += 12;
    uint8_t packet[80];
    size_t len = shtp_packet(packet, SHTP_CHANNEL_REPORTS, 0, payload, n);
    shtp_state_t state = {0};
    CHECK(shtp_parse(&state, packet, len, SH2_GAME_ROTATION_VECTOR));
    CHECK(state.have_quaternion && state.have_angular_velocity && state.have_specific_force);
    NEAR(state.specific_force[1], -0.5, 1e-6);
    NEAR(state.specific_force[2], 9.81, 0.004);
    NEAR(state.angular_velocity[0], 0.5, 1e-6);
    NEAR(state.quaternion[3], 1.0, 1e-6);
    // The other rotation vector isn't the one we asked for, so it brings no quaternion.
    shtp_state_t other = {0};
    CHECK(!shtp_parse(&other, packet, len, SH2_ROTATION_VECTOR) && !other.have_quaternion);
}

static void test_a_reset_is_noticed_and_an_unknown_report_stops_the_packet(void)
{
    uint8_t packet[32];
    const uint8_t reset_complete = 1;
    size_t len = shtp_packet(packet, SHTP_CHANNEL_EXECUTABLE, 0, &reset_complete, 1);
    shtp_state_t state = {0};
    shtp_parse(&state, packet, len, SH2_GAME_ROTATION_VECTOR);
    CHECK(state.reset);
    const uint8_t odd[] = {0x7E, 1, 2, 3, SH2_GYROSCOPE_CALIBRATED, 0, 0, 0, 0, 1, 0, 0, 0, 0};
    len = shtp_packet(packet, SHTP_CHANNEL_REPORTS, 0, odd, sizeof odd);
    shtp_state_t after = {0};
    shtp_parse(&after, packet, len, SH2_GAME_ROTATION_VECTOR);
    CHECK(after.unknown_reports == 1 && !after.have_angular_velocity);
}

// --- RC ---------------------------------------------------------------------

static const rc_config_t RC = {.e_stop_channel = 5, .drive_channel = 6, .forward_channel = 2, .turn_channel = 1,
                               .on_above_us = 1700.0f, .deadband = 0.05f, .timeout_us = 250000};

static void pack_channels(const uint16_t channels[16], uint8_t *out)
{
    memset(out, 0, 22);
    for (int at = 0; at < 16 * 11; at++) {
        if (channels[at / 11] & (1 << (at % 11))) {
            out[at / 8] |= (uint8_t)(1 << (at % 8));
        }
    }
}

static size_t crsf_frame(const uint16_t channels[16], uint8_t *out)
{
    out[0] = 0xC8;
    out[1] = 24;
    out[2] = CRSF_RC_CHANNELS_PACKED;
    pack_channels(channels, out + 3);
    out[25] = crsf_crc8(out + 2, 23);
    return 26;
}

static bool feed(crsf_t *crsf, const uint8_t *data, size_t len, int64_t now_us)
{
    bool got = false;
    for (size_t i = 0; i < len; i++) {
        got |= crsf_push(crsf, data[i], now_us);
    }
    return got;
}

static void test_crsf_channels_unpack_and_drive_the_e_stop(void)
{
    uint16_t channels[16];
    for (int i = 0; i < 16; i++) {
        channels[i] = (uint16_t)(172 + 100 * i);
    }
    channels[4] = 1811;   // channel 5 high: run
    uint8_t frame[32];
    size_t n = crsf_frame(channels, frame);
    crsf_t crsf;
    crsf_init(&crsf);
    CHECK(rc_e_stop(&crsf.rc, 0, &RC));   // nothing heard yet
    const uint8_t garbage[] = {0x12, 0x34};
    CHECK(!feed(&crsf, garbage, sizeof garbage, 0));
    CHECK(feed(&crsf, frame, n, 1000));
    for (int i = 0; i < 16; i++) {
        CHECK(crsf.rc.channels[i] == channels[i]);
    }
    NEAR(rc_channel_us(&crsf.rc, 5), 2011.875, 1e-3);
    NEAR(rc_channel_us(&crsf.rc, 1), 987.5, 1e-3);
    CHECK(!rc_e_stop(&crsf.rc, 200000, &RC));
    CHECK(rc_e_stop(&crsf.rc, 252000, &RC));   // link lost
    channels[4] = 992;    // switch to the middle: stop
    n = crsf_frame(channels, frame);
    CHECK(feed(&crsf, frame, n, 300000));
    CHECK(rc_e_stop(&crsf.rc, 300000, &RC));
    frame[25] ^= 0xFF;
    CHECK(!feed(&crsf, frame, n, 310000) && crsf.bad_frames == 1);
}

static void test_the_sticks_drive_only_with_the_switch_on_and_the_link_up(void)
{
    uint16_t channels[16];
    for (int i = 0; i < 16; i++) {
        channels[i] = 992;
    }
    channels[0] = 1811;   // right stick right
    channels[1] = 1401;   // half forward
    channels[5] = 1811;   // drive switch on
    uint8_t frame[32];
    crsf_t crsf;
    crsf_init(&crsf);
    CHECK(!rc_sticks(&crsf.rc, 0, &RC).on);
    CHECK(feed(&crsf, frame, crsf_frame(channels, frame), 1000));
    rc_sticks_t s = rc_sticks(&crsf.rc, 2000, &RC);
    CHECK(s.on);
    NEAR(s.forward, (0.5 - 0.05) / 0.95, 0.002);
    NEAR(s.turn, -1.0, 1e-3);   // right is negative in ROS
    CHECK(!rc_sticks(&crsf.rc, 251001, &RC).on);   // no channels for over 250 ms
    channels[0] = 992 + 40;     // 5 % of 819 is 41
    channels[1] = 172;
    CHECK(feed(&crsf, frame, crsf_frame(channels, frame), 300000));
    s = rc_sticks(&crsf.rc, 300000, &RC);
    CHECK(s.on && s.turn == 0.0f && s.forward == -1.0f);
    channels[5] = 172;
    CHECK(feed(&crsf, frame, crsf_frame(channels, frame), 400000));
    s = rc_sticks(&crsf.rc, 400000, &RC);
    CHECK(!s.on && s.forward == 0.0f && s.turn == 0.0f);
}

static bool feed_sbus(sbus_t *sbus, const uint8_t *data, size_t len, int64_t now_us)
{
    bool got = false;
    for (size_t i = 0; i < len; i++) {
        got |= sbus_push(sbus, data[i], now_us);
    }
    return got;
}

// One frame after a gap, as the receiver sends them.
static bool send_sbus(sbus_t *sbus, const uint16_t channels[16], uint8_t flags, int64_t now_us)
{
    uint8_t frame[SBUS_FRAME] = {SBUS_HEADER};
    pack_channels(channels, frame + 1);
    frame[23] = flags;
    sbus_gap(sbus);
    return feed_sbus(sbus, frame, sizeof frame, now_us);
}

// Both switches on and the right stick half forward.
static void driving(uint16_t channels[16])
{
    for (int i = 0; i < 16; i++) {
        channels[i] = 992;
    }
    channels[1] = 1401;
    channels[4] = channels[5] = 1811;
}

static void test_sbus_channels_unpack_and_drive_the_e_stop(void)
{
    // Center on every channel, worked out by hand: 992 is 0b01111100000, sent low bit first.
    const uint8_t centered[SBUS_FRAME] = {0x0F, 0xE0, 0x03, 0x1F, 0xF8, 0xC0, 0x07, 0x3E, 0xF0, 0x81, 0x0F, 0x7C,
                                          0xE0, 0x03, 0x1F, 0xF8, 0xC0, 0x07, 0x3E, 0xF0, 0x81, 0x0F, 0x7C, 0x00, 0x00};
    sbus_t sbus;
    sbus_init(&sbus);
    CHECK(rc_e_stop(&sbus.rc, 0, &RC));   // nothing heard yet
    sbus_gap(&sbus);
    CHECK(feed_sbus(&sbus, centered, sizeof centered, 500));
    for (int i = 0; i < 16; i++) {
        CHECK(sbus.rc.channels[i] == 992);
    }
    CHECK(rc_e_stop(&sbus.rc, 500, &RC));   // the switch isn't high

    uint16_t channels[16];
    driving(channels);
    channels[15] = 2047;
    CHECK(send_sbus(&sbus, channels, 0, 1000));
    for (int i = 0; i < 16; i++) {
        CHECK(sbus.rc.channels[i] == channels[i]);
    }
    CHECK(!rc_e_stop(&sbus.rc, 200000, &RC) && rc_sticks(&sbus.rc, 200000, &RC).on);
    CHECK(rc_e_stop(&sbus.rc, 252000, &RC));   // the receiver went silent
    // The fail-safe preset: the receiver keeps sending, with the e-stop channel low.
    channels[4] = 172;
    CHECK(send_sbus(&sbus, channels, 0, 300000));
    CHECK(rc_e_stop(&sbus.rc, 300000, &RC));
}

static void test_sbus_stops_on_its_failsafe_flag_and_on_a_row_of_lost_frames(void)
{
    uint16_t channels[16];
    driving(channels);
    sbus_t sbus;
    sbus_init(&sbus);
    CHECK(send_sbus(&sbus, channels, SBUS_FRAME_LOST, 0) && rc_e_stop(&sbus.rc, 0, &RC));   // never heard the transmitter
    CHECK(send_sbus(&sbus, channels, 0, 1000) && !rc_e_stop(&sbus.rc, 1000, &RC));
    CHECK(send_sbus(&sbus, channels, SBUS_FAILSAFE | SBUS_FRAME_LOST, 15000));
    CHECK(rc_e_stop(&sbus.rc, 15000, &RC) && !rc_sticks(&sbus.rc, 15000, &RC).on);
    CHECK(send_sbus(&sbus, channels, SBUS_FRAME_LOST, 20000) && rc_e_stop(&sbus.rc, 20000, &RC));   // no new channels yet
    CHECK(send_sbus(&sbus, channels, 0, 30000) && !rc_e_stop(&sbus.rc, 30000, &RC));   // the link is back
    // One lost frame doesn't stop the rover. 250 ms of them does, though the channels still say drive.
    int64_t now = 30000;
    for (; now <= 280000; now += 10000) {
        CHECK(!rc_e_stop(&sbus.rc, now, &RC));
        send_sbus(&sbus, channels, SBUS_FRAME_LOST, now);
    }
    CHECK(rc_e_stop(&sbus.rc, now, &RC));
}

static void test_sticks_that_drive_and_never_change_count_as_a_lost_link(void)
{
    rc_config_t config = RC;
    config.frozen_us = 2000000;
    uint16_t channels[16];
    driving(channels);
    sbus_t sbus;
    sbus_init(&sbus);
    // The transmitter goes off and the receiver repeats the last channels, with no flag.
    int64_t now = 0;
    for (; now <= 2000000; now += 14000) {
        CHECK(send_sbus(&sbus, channels, 0, now) && !rc_e_stop(&sbus.rc, now, &config));
    }
    CHECK(send_sbus(&sbus, channels, 0, now));
    CHECK(rc_e_stop(&sbus.rc, now, &config) && !rc_sticks(&sbus.rc, now, &config).on);
    CHECK(!rc_e_stop(&sbus.rc, now, &RC));   // 0 turns the check off
    channels[1]++;                           // one step is enough to show there's a hand on it
    CHECK(send_sbus(&sbus, channels, 0, now) && !rc_e_stop(&sbus.rc, now, &config));
    // Untouched sticks are fine, centered or with the drive switch off.
    channels[1] = 992;
    CHECK(send_sbus(&sbus, channels, 0, now) && send_sbus(&sbus, channels, 0, now + 60000000));
    CHECK(!rc_e_stop(&sbus.rc, now + 60000000, &config));
    channels[1] = 1401;
    channels[5] = 172;
    CHECK(send_sbus(&sbus, channels, 0, now + 60000000) && send_sbus(&sbus, channels, 0, now + 90000000));
    CHECK(!rc_e_stop(&sbus.rc, now + 90000000, &config));
}

static void test_sbus_gets_back_in_step_at_the_next_gap(void)
{
    uint16_t channels[16];
    driving(channels);
    uint8_t frame[SBUS_FRAME] = {SBUS_HEADER};
    pack_channels(channels, frame + 1);
    sbus_t sbus;
    sbus_init(&sbus);
    CHECK(!feed_sbus(&sbus, frame, sizeof frame, 0));       // no gap seen yet, so this may be mid-frame
    sbus_gap(&sbus);
    CHECK(!feed_sbus(&sbus, frame + 7, sizeof frame - 7, 0) && sbus.bad_frames == 1);
    CHECK(!feed_sbus(&sbus, frame, sizeof frame, 0));       // out of step until the gap
    sbus_gap(&sbus);
    CHECK(feed_sbus(&sbus, frame, sizeof frame, 0) && feed_sbus(&sbus, frame, sizeof frame, 0));   // back to back is fine
    feed_sbus(&sbus, frame, 10, 0);
    sbus_gap(&sbus);                                        // cut short
    CHECK(sbus.bad_frames == 2 && feed_sbus(&sbus, frame, sizeof frame, 0));
    frame[24] = 0x55;                                       // no end byte
    CHECK(!feed_sbus(&sbus, frame, sizeof frame, 0) && sbus.bad_frames == 3);
    frame[24] = 0x00;
    frame[23] = 0x40;                                       // bits the flags don't use
    sbus_gap(&sbus);
    CHECK(!feed_sbus(&sbus, frame, sizeof frame, 0) && sbus.bad_frames == 4);
}

// --- INA219 and debounce ----------------------------------------------------

static void test_ina219_registers_become_pack_volts_and_amps(void)
{
    NEAR(ina219_bus_volts(3000 << 3), 12.0, 1e-5);
    NEAR(ina219_shunt_volts(1000), 0.010, 1e-7);
    NEAR(ina219_shunt_volts((uint16_t)-1000), -0.010, 1e-7);
    float volts, amps;
    ina219_pack(1000, 3000 << 3, 0.1f, -1.0f, &volts, &amps);
    NEAR(volts, 12.01, 1e-5);
    NEAR(amps, -0.1, 1e-6);    // discharging reads negative
}

static void test_debounce_waits_for_a_steady_level(void)
{
    debounce_t d;
    debounce_init(&d, 20000, false);
    CHECK(!debounce_update(&d, true, 0));
    CHECK(!debounce_update(&d, false, 5000));
    CHECK(!debounce_update(&d, true, 10000));
    CHECK(!debounce_update(&d, true, 29000));
    CHECK(debounce_update(&d, true, 30000));
    CHECK(debounce_update(&d, false, 40000));
    CHECK(!debounce_update(&d, false, 60000));
}

// --- the control tick -------------------------------------------------------

typedef struct {
    int counts[256];
    uint8_t last_status;
    uint8_t last_health[PROTO_HEALTH_SIZE];
    uint8_t last_rc[PROTO_RC_SIZE];
} sent_t;

static void record(uint8_t type, const uint8_t *body, size_t len, void *context)
{
    sent_t *sent = context;
    sent->counts[type]++;
    CHECK((int)len == proto_body_size(type));
    if (type == PROTO_STATUS) {
        sent->last_status = body[0];
    }
    if (type == PROTO_HEALTH) {
        memcpy(sent->last_health, body, len);
    }
    if (type == PROTO_RC) {
        memcpy(sent->last_rc, body, len);
    }
}

static rover_config_t test_config(void)
{
    static const unsigned char version[3] = {0, 1, 0};
    return board_rover_config("test", version);
}

static void run(rover_t *rover, plant_t *plant, rover_inputs_t *in, rover_outputs_t *out, int64_t *now, int ticks)
{
    for (int i = 0; i < ticks; i++) {
        in->now_us = *now;
        plant_counts(plant, in->counts);
        rover_tick(rover, in, out);
        plant_step(plant, out, CONTROL_PERIOD_US * 1e-6f);
        *now += CONTROL_PERIOD_US;
    }
}

static void test_the_tick_sends_each_frame_at_its_rate(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f};
    rover_outputs_t out;
    int64_t now = 0;
    run(&rover, &plant, &in, &out, &now, 100);   // 1 s
    CHECK(sent.counts[PROTO_WHEEL_STATE] == 50);
    CHECK(sent.counts[PROTO_STATUS] == 20);
    CHECK(sent.counts[PROTO_FIRMWARE] == 1);
    CHECK(sent.counts[PROTO_HEALTH] == 1);
    CHECK(out.reason == SAFETY_NO_COMMAND);
    for (int i = 0; i < ROVER_WHEELS; i++) {
        CHECK(out.brake[i] && out.duty[i] == 0.0f);
    }
    // A flag change goes out at once, between the 20 Hz frames: the bumper
    // holds for 20 ms from 1.00 s, so it goes out at 1.02 s after the 1.00 s one.
    in.bumper[1] = true;
    run(&rover, &plant, &in, &out, &now, 2);
    CHECK(sent.counts[PROTO_STATUS] == 21 && sent.last_status == 0);
    run(&rover, &plant, &in, &out, &now, 1);
    CHECK(sent.counts[PROTO_STATUS] == 22 && sent.last_status == PROTO_STATUS_BUMPER_RIGHT);
}

static void test_the_wheels_follow_the_command_then_stop_when_commands_stop(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f};
    rover_outputs_t out;
    int64_t now = 0;
    for (int i = 0; i < 20; i++) {   // 1 s of commands at 20 Hz: left 6 rad/s, right -4 rad/s
        rover_command(&rover, 6.0f, -4.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
    }
    CHECK(out.reason == SAFETY_DRIVE);
    for (int i = 0; i < ROVER_WHEELS; i++) {
        NEAR(plant.speed[i], i % 2 ? -4.0 : 6.0, 0.3);
        NEAR(wheel_speed_rate(&rover.wheels[i]), i % 2 ? -4.0 : 6.0, 0.4);
    }
    // The last command came at 0.95 s, so the watchdog brakes after 1.45 s.
    run(&rover, &plant, &in, &out, &now, 46);   // up to 1.45 s
    CHECK(out.reason == SAFETY_DRIVE);
    run(&rover, &plant, &in, &out, &now, 1);
    CHECK(out.reason == SAFETY_STALE_COMMAND);
    run(&rover, &plant, &in, &out, &now, 20);
    for (int i = 0; i < ROVER_WHEELS; i++) {
        NEAR(plant.speed[i], 0.0, 0.05);
    }
}

static void test_the_e_stop_button_brakes_within_a_tick(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f};
    rover_outputs_t out;
    int64_t now = 0;
    for (int i = 0; i < 10; i++) {
        rover_command(&rover, 8.0f, 8.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
    }
    in.e_stop_button = true;
    rover_command(&rover, 8.0f, 8.0f, now);
    run(&rover, &plant, &in, &out, &now, 1);
    CHECK(out.reason == SAFETY_E_STOP_BUTTON && (out.flags & PROTO_STATUS_E_STOP_BUTTON));
    CHECK(sent.last_status & PROTO_STATUS_E_STOP_BUTTON);
    for (int i = 0; i < ROVER_WHEELS; i++) {
        CHECK(out.brake[i]);
    }
    // Commands keep coming, but the wheels stay stopped while it's pressed.
    for (int i = 0; i < 10; i++) {
        rover_command(&rover, 8.0f, 8.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
    }
    for (int i = 0; i < ROVER_WHEELS; i++) {
        NEAR(plant.speed[i], 0.0, 0.01);
    }
    in.e_stop_button = false;
    run(&rover, &plant, &in, &out, &now, 6);
    CHECK(out.reason == SAFETY_WAIT_FOR_QUIET && !(out.flags & PROTO_STATUS_E_STOP_BUTTON));
    // The same source is still asking, so nothing moves.
    for (int i = 0; i < 40; i++) {
        rover_command(&rover, 8.0f, 8.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
        CHECK(out.reason == SAFETY_WAIT_FOR_QUIET && out.brake[0]);
    }
    // It lets go for a second, and then a new command drives.
    run(&rover, &plant, &in, &out, &now, 101);
    CHECK(out.reason == SAFETY_STALE_COMMAND);
    rover_command(&rover, 8.0f, 8.0f, now);
    run(&rover, &plant, &in, &out, &now, 1);
    CHECK(out.reason == SAFETY_DRIVE);
}

static void test_a_dead_encoder_shows_as_a_stalled_wheel(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f};
    rover_outputs_t out;
    int64_t now = 0;
    for (int i = 0; i < 20; i++) {
        rover_command(&rover, 8.0f, 8.0f, now);
        for (int t = 0; t < 5; t++) {
            in.now_us = now;
            plant_counts(&plant, in.counts);
            in.counts[2] = 0;   // the rear left encoder is unplugged
            rover_tick(&rover, &in, &out);
            plant_step(&plant, &out, CONTROL_PERIOD_US * 1e-6f);
            now += CONTROL_PERIOD_US;
        }
    }
    CHECK(out.stalled == (1 << 2) && out.reason == SAFETY_STALLED && !out.gave_up);
    CHECK(sent.last_health[0] == SAFETY_STALLED && sent.last_health[1] == (1 << 2) && sent.last_health[4] == 1);
    // All four brake, so the rover doesn't drag the stalled wheel.
    for (int i = 0; i < ROVER_WHEELS; i++) {
        CHECK(out.brake[i] && out.duty[i] == 0.0f);
        NEAR(plant.speed[i], 0.0, 0.05);
    }
}

static void test_a_blocked_wheel_gives_up_and_drives_again_after_a_pause(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f};
    rover_outputs_t out;
    int64_t now = 0;
    float most_after_giving_up = 0.0f;
    for (int i = 0; i < 1200; i++) {   // 60 s of commands with the front right wheel held
        rover_command(&rover, 8.0f, 8.0f, now);
        for (int t = 0; t < 5; t++) {
            plant.speed[1] = 0.0f;
            run(&rover, &plant, &in, &out, &now, 1);
            if (out.gave_up) {
                most_after_giving_up = fmaxf(most_after_giving_up, fabsf(out.duty[1]) + fabsf(plant.speed[0]));
            }
        }
    }
    CHECK(out.gave_up == (1 << 1) && out.reason == SAFETY_STALLED && rover.pid[1].faults == WHEEL_MAX_STALLS);
    CHECK(sent.last_health[2] == (1 << 1) && most_after_giving_up < 8.5f);
    NEAR(plant.speed[0], 0.0, 0.01);
    // Someone frees the wheel and lets go of the controls for 0.5 s.
    run(&rover, &plant, &in, &out, &now, 60);
    CHECK(out.reason == SAFETY_STALE_COMMAND && !out.gave_up && sent.last_health[2] == 0);
    for (int i = 0; i < 20; i++) {
        rover_command(&rover, 8.0f, 8.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
    }
    CHECK(out.reason == SAFETY_DRIVE);
    NEAR(plant.speed[1], 8.0, 0.4);
}

static void test_an_empty_battery_stops_the_wheels_and_shows_in_health(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 8.8f);
    rover_inputs_t in = {.battery_voltage = 8.8f, .missing = PROTO_HEALTH_NO_IMU, .sensor_restarts = 258};
    rover_outputs_t out;
    int64_t now = 0;
    for (int i = 0; i < 90; i++) {   // 4.5 s
        rover_command(&rover, 4.0f, 4.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
    }
    CHECK(out.reason == SAFETY_DRIVE);
    int before = sent.counts[PROTO_HEALTH];
    for (int i = 0; i < 20; i++) {
        rover_command(&rover, 4.0f, 4.0f, now);
        run(&rover, &plant, &in, &out, &now, 5);
    }
    CHECK(out.reason == SAFETY_LOW_BATTERY && out.brake[0]);
    CHECK(sent.counts[PROTO_HEALTH] >= before + 1);
    const uint8_t want[PROTO_HEALTH_SIZE] = {SAFETY_LOW_BATTERY, 0, 0, PROTO_HEALTH_NO_IMU, 0, 0, 2, 1};
    CHECK(memcmp(sent.last_health, want, sizeof want) == 0);
    // It still says so once the commands have stopped, and an e-stop comes first.
    run(&rover, &plant, &in, &out, &now, 200);
    CHECK(out.reason == SAFETY_LOW_BATTERY && sent.last_health[0] == SAFETY_LOW_BATTERY && out.brake[0]);
    in.e_stop_button = true;
    run(&rover, &plant, &in, &out, &now, 1);
    CHECK(out.reason == SAFETY_E_STOP_BUTTON);
}

static void test_the_sticks_go_to_the_pi_while_the_drive_switch_is_on(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f, .rc_forward = 0.5f, .rc_turn = -0.25f};
    rover_outputs_t out;
    int64_t now = 0;
    run(&rover, &plant, &in, &out, &now, 100);
    CHECK(sent.counts[PROTO_RC] == 0);   // the switch is off
    in.rc_drive = true;
    run(&rover, &plant, &in, &out, &now, 100);
    CHECK(sent.counts[PROTO_RC] == 20 && sent.last_rc[0] == 1);
    CHECK(proto_get_f32(sent.last_rc + 1) == 0.5f && proto_get_f32(sent.last_rc + 5) == -0.25f);
    // Switched off: one last frame says so, with the sticks at 0.
    in.rc_drive = false;
    run(&rover, &plant, &in, &out, &now, 100);
    CHECK(sent.counts[PROTO_RC] == 21 && sent.last_rc[0] == 0 && proto_get_f32(sent.last_rc + 1) == 0.0f);
    // After an e-stop, a held stick is still sent, and so keeps the wheels stopped. Centered sticks aren't.
    in.rc_drive = true;
    in.e_stop_button = true;
    run(&rover, &plant, &in, &out, &now, 10);
    in.e_stop_button = false;
    run(&rover, &plant, &in, &out, &now, 6);
    CHECK(out.reason == SAFETY_WAIT_FOR_QUIET);
    int before = sent.counts[PROTO_RC];
    run(&rover, &plant, &in, &out, &now, 20);
    CHECK(sent.counts[PROTO_RC] == before + 4);
    in.rc_forward = in.rc_turn = 0.0f;
    before = sent.counts[PROTO_RC];
    run(&rover, &plant, &in, &out, &now, 60);
    CHECK(out.reason == SAFETY_WAIT_FOR_QUIET && sent.counts[PROTO_RC] == before);
    run(&rover, &plant, &in, &out, &now, 40);
    CHECK(out.reason == SAFETY_NO_COMMAND && sent.counts[PROTO_RC] > before);
}

static void test_a_command_that_isnt_finite_is_ignored(void)
{
    rover_config_t config = test_config();
    sent_t sent = {0};
    rover_t rover;
    rover_init(&rover, &config, record, &sent);
    rover_command(&rover, NAN, 1.0f, 0);
    rover_command(&rover, 1.0f, INFINITY, 0);
    CHECK(rover.bad_commands == 2 && !rover.safety.have_command);
}

int main(void)
{
    test_crc_matches_the_ccitt_false_check_value();
    test_cobs_round_trips_and_leaves_no_zero();
    test_cobs_refuses_a_zero_or_a_short_block();
    test_a_frame_round_trips_and_ends_in_one_zero();
    test_encode_refuses_a_body_of_the_wrong_size();
    test_a_broken_frame_is_refused();
    test_the_firmware_body_pads_and_cuts_its_text();
    test_the_splitter_finds_frames_across_pushes_and_recovers_from_overflow();
    test_safety_waits_for_a_command_and_times_out();
    test_the_button_stops_at_once_and_a_bounce_doesnt_release_it();
    test_a_source_that_kept_sending_doesnt_restart_the_wheels_after_an_e_stop();
    test_the_quiet_after_an_e_stop_counts_from_the_release();
    test_the_quiet_is_never_shorter_than_the_command_timeout();
    test_the_pid_brakes_at_zero_and_ramps_the_setpoint();
    test_the_pid_cuts_commands_to_the_limit_and_refuses_nan();
    test_the_feedforward_follows_the_battery();
    test_the_integral_doesnt_wind_up_in_saturation();
    test_a_wheel_that_doesnt_follow_full_duty_is_braked_then_tried_again();
    test_a_wheel_gives_up_after_a_row_of_stalls_until_its_told_to_retry();
    test_the_battery_cutoff_waits_out_a_sag_and_holds_until_the_pack_recovers();
    test_a_lost_reading_doesnt_restart_the_low_voltage_count();
    test_a_sensor_that_fails_to_start_or_goes_quiet_is_started_again();
    test_a_normal_power_up_doesnt_report_a_missing_sensor();
    test_angle_wraps_and_speed_comes_from_counts();
    test_angle_keeps_its_precision_far_from_the_start();
    test_set_feature_has_the_sh2_layout();
    test_reports_parse_with_their_q_points();
    test_a_reset_is_noticed_and_an_unknown_report_stops_the_packet();
    test_crsf_channels_unpack_and_drive_the_e_stop();
    test_the_sticks_drive_only_with_the_switch_on_and_the_link_up();
    test_sbus_channels_unpack_and_drive_the_e_stop();
    test_sbus_stops_on_its_failsafe_flag_and_on_a_row_of_lost_frames();
    test_sticks_that_drive_and_never_change_count_as_a_lost_link();
    test_sbus_gets_back_in_step_at_the_next_gap();
    test_ina219_registers_become_pack_volts_and_amps();
    test_debounce_waits_for_a_steady_level();
    test_the_tick_sends_each_frame_at_its_rate();
    test_the_wheels_follow_the_command_then_stop_when_commands_stop();
    test_the_e_stop_button_brakes_within_a_tick();
    test_a_dead_encoder_shows_as_a_stalled_wheel();
    test_a_blocked_wheel_gives_up_and_drives_again_after_a_pause();
    test_an_empty_battery_stops_the_wheels_and_shows_in_health();
    test_the_sticks_go_to_the_pi_while_the_drive_switch_is_on();
    test_a_command_that_isnt_finite_is_ignored();
    printf("%d checks, %d failed\n", checks, failures);
    return failures ? 1 : 0;
}
