// The control tick. See rover.h.
#include "rover.h"

#include <math.h>
#include <string.h>

#include "protocol.h"

void rover_init(rover_t *rover, const rover_config_t *config, rover_send_t send, void *context)
{
    memset(rover, 0, sizeof *rover);
    rover->config = *config;
    rover->send = send;
    rover->context = context;
    safety_init(&rover->safety, &config->safety);
    for (int i = 0; i < ROVER_WHEELS; i++) {
        wheel_pid_reset(&rover->pid[i]);
        wheel_speed_init(&rover->wheels[i], config->counts_per_rev, config->encoder_invert[i]);
    }
    for (int i = 0; i < 2; i++) {
        debounce_init(&rover->bumper[i], config->bumper_hold_us, false);
    }
    rover->last_flags = -1;
}

void rover_command(rover_t *rover, float left, float right, int64_t now_us)
{
    if (!isfinite(left) || !isfinite(right)) {
        rover->bad_commands++;
        return;
    }
    rover->command[0] = left;
    rover->command[1] = right;
    safety_command(&rover->safety, now_us);
}

static void send_wheel_state(rover_t *rover)
{
    float angle[ROVER_WHEELS];
    float speed[ROVER_WHEELS];
    for (int i = 0; i < ROVER_WHEELS; i++) {
        angle[i] = wheel_speed_angle(&rover->wheels[i]);
        speed[i] = wheel_speed_rate(&rover->wheels[i]);
    }
    uint8_t body[PROTO_WHEEL_STATE_SIZE];
    rover->send(PROTO_WHEEL_STATE, body, proto_wheel_state_body(body, angle, speed), rover->context);
}

static void send_firmware(rover_t *rover)
{
    const rover_config_t *c = &rover->config;
    uint8_t body[PROTO_FIRMWARE_SIZE];
    rover->send(PROTO_FIRMWARE, body, proto_firmware_body(body, c->version[0], c->version[1], c->version[2], c->commit, c->board),
                rover->context);
}

void rover_tick(rover_t *rover, const rover_inputs_t *in, rover_outputs_t *out)
{
    const rover_config_t *c = &rover->config;
    int64_t now = in->now_us;
    float dt = rover->started ? (float)(now - rover->last_tick_us) * 1e-6f : 0.0f;
    if (!rover->started) {
        rover->started = true;
        rover->next_wheel_state_us = now;
        rover->next_status_us = now;
        rover->next_firmware_us = now;
    }
    rover->last_tick_us = now;
    for (int i = 0; i < ROVER_WHEELS; i++) {
        wheel_speed_update(&rover->wheels[i], in->counts[i], now);
    }

    out->reason = safety_check(&rover->safety, now, in->e_stop_button, in->rc_stop);
    out->stalled = 0;
    for (int i = 0; i < ROVER_WHEELS; i++) {
        if (out->reason != SAFETY_DRIVE) {
            wheel_pid_reset(&rover->pid[i]);
            out->duty[i] = 0.0f;
            out->brake[i] = true;
            continue;
        }
        float command = rover->command[i % 2];   // FL and RL take the left speed, FR and RR the right
        out->duty[i] = wheel_pid_step(&rover->pid[i], &c->pid, command, wheel_speed_rate(&rover->wheels[i]),
                                      in->battery_voltage, dt, &out->brake[i]);
        if (wheel_pid_faulted(&rover->pid[i])) {
            out->stalled |= (uint8_t)(1 << i);
        }
    }
    // One stalled wheel brakes all four. Driving on three would drag it and
    // pull the rover to one side. The others start over with the stalled one.
    if (out->stalled) {
        for (int i = 0; i < ROVER_WHEELS; i++) {
            if (!wheel_pid_faulted(&rover->pid[i])) {
                wheel_pid_reset(&rover->pid[i]);
            }
            out->duty[i] = 0.0f;
            out->brake[i] = true;
        }
    }

    uint8_t flags = 0;
    if (debounce_update(&rover->bumper[0], in->bumper[0], now)) {
        flags |= PROTO_STATUS_BUMPER_LEFT;
    }
    if (debounce_update(&rover->bumper[1], in->bumper[1], now)) {
        flags |= PROTO_STATUS_BUMPER_RIGHT;
    }
    if (safety_button(&rover->safety)) {
        flags |= PROTO_STATUS_E_STOP_BUTTON;
    }
    if (in->rc_stop) {
        flags |= PROTO_STATUS_E_STOP_RC;
    }
    out->flags = flags;

    if (now >= rover->next_firmware_us) {
        send_firmware(rover);
        rover->next_firmware_us = now + c->firmware_period_us;
    }
    if (now >= rover->next_wheel_state_us) {
        send_wheel_state(rover);
        // Keep the 50 Hz grid, but don't send a burst to catch up after a stall.
        rover->next_wheel_state_us += c->wheel_state_period_us;
        if (rover->next_wheel_state_us <= now) {
            rover->next_wheel_state_us = now + c->wheel_state_period_us;
        }
    }
    if (now >= rover->next_status_us || flags != rover->last_flags) {
        uint8_t body[PROTO_STATUS_SIZE];
        rover->send(PROTO_STATUS, body, proto_status_body(body, flags), rover->context);
        rover->last_flags = flags;
        rover->next_status_us = now + c->status_period_us;
    }
}
