// The control tick: encoder counts, switches and the latest wheel command in,
// motor duties and frames for the Pi out. main.c reads the hardware, calls
// rover_tick every tick_us, and applies the result, so everything that
// decides how the wheels move is here, in pure C that the host tests drive
// against a simulated drivetrain and the Pi's own Python code.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "battery_cutoff.h"
#include "debounce.h"
#include "protocol.h"
#include "safety.h"
#include "wheel_pid.h"
#include "wheel_speed.h"

#define ROVER_WHEELS 4   // front left, front right, rear left, rear right, as in WHEEL_STATE

typedef struct {
    double counts_per_rev;              // encoder counts per wheel turn, all four edges
    bool encoder_invert[ROVER_WHEELS];  // true where forward counts down
    safety_config_t safety;
    wheel_pid_config_t pid;
    battery_cutoff_config_t battery;
    uint32_t bumper_hold_us;
    uint32_t wheel_state_period_us;     // 20000 for 50 Hz
    uint32_t status_period_us;          // 50000 for 20 Hz, and at once on a change
    uint32_t firmware_period_us;        // how often the version is sent again
    uint32_t rc_period_us;              // how often the sticks are sent while the drive switch is on
    uint32_t health_period_us;          // how often HEALTH is sent, and at once on a change
    uint8_t version[3];                 // major, minor, patch
    const char *commit;
    const char *board;
} rover_config_t;

typedef struct {
    int64_t now_us;
    int64_t counts[ROVER_WHEELS];
    bool e_stop_button;                 // raw: true while the button is pressed or its circuit is open
    bool bumper[2];                     // raw: left, right
    bool rc_stop;                       // from rc_receiver: switch off or link lost
    bool rc_drive;                      // from rc_receiver: the drive switch is on and the link is up
    float rc_forward, rc_turn;          // -1 to 1, forward and left positive
    float battery_voltage;              // V, NAN while unknown
    uint8_t missing;                    // PROTO_HEALTH_NO_* for each sensor with no readings
    uint16_t sensor_restarts;           // how often a sensor was started again since startup
} rover_inputs_t;

typedef struct {
    float duty[ROVER_WHEELS];           // -1 to 1, forward positive, before any motor wiring inversion
    bool brake[ROVER_WHEELS];
    safety_reason_t reason;
    uint8_t flags;                      // STATUS flags
    uint8_t stalled;                    // bit i set while wheel i is held after a stall (wheel_pid.h). All four brake then
    uint8_t gave_up;                    // bit i set while wheel i has given up after a row of stalls, until the commands stop
} rover_outputs_t;

// Sends one frame body of the given type. main.c's sends it on the link.
typedef void (*rover_send_t)(uint8_t type, const uint8_t *body, size_t len, void *context);

typedef struct {
    rover_config_t config;
    rover_send_t send;
    void *context;
    safety_t safety;
    wheel_pid_t pid[ROVER_WHEELS];
    wheel_speed_t wheels[ROVER_WHEELS];
    debounce_t bumper[2];
    battery_cutoff_t battery;
    float command[2];                   // left, right rad/s
    bool started;
    int64_t last_tick_us;
    int64_t next_wheel_state_us;
    int64_t next_status_us;
    int64_t next_firmware_us;
    int64_t next_health_us;
    int64_t next_rc_us;
    bool rc_was_on;
    uint8_t last_health[PROTO_HEALTH_SIZE];
    int last_flags;                     // -1 before the first STATUS
    uint32_t bad_commands;
} rover_t;

void rover_init(rover_t *rover, const rover_config_t *config, rover_send_t send, void *context);
// A WHEEL_CMD from the Pi. One that isn't finite is counted and ignored, so it
// doesn't feed the watchdog. The caller serializes this with rover_tick.
void rover_command(rover_t *rover, float left, float right, int64_t now_us);
void rover_tick(rover_t *rover, const rover_inputs_t *in, rover_outputs_t *out);
