// Runs the control tick against the simulated drivetrain in plant.h, with the
// Pi's frames in and the ESP32's frames out, for test_rover_sim.py.
//
//     rover_sim SECONDS < input > output
//
// Each input line is "TIME HEX", a frame from the Pi without its 0x00 sent at
// TIME seconds, or "TIME e_stop 0|1", "TIME rc_stop 0|1" or
// "TIME bumper_left 0|1". Lines must come in time order. Each output line is
// "TIME HEX", a frame the ESP32 sent, with its 0x00.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "board_config.h"
#include "plant.h"
#include "protocol.h"

static double now_s;
static uint16_t seq;

static void send(uint8_t type, const uint8_t *body, size_t len, void *context)
{
    uint8_t wire[PROTO_MAX_WIRE];
    size_t n = proto_encode(type, seq++, body, len, wire);
    printf("%.4f ", now_s);
    for (size_t i = 0; i < n; i++) {
        printf("%02x", wire[i]);
    }
    printf("\n");
}

typedef struct {
    double time;
    char what[600];    // a frame's hex, or an input's name
    char value[16];
} line_t;

static bool next_line(line_t *line)
{
    char text[800];
    if (!fgets(text, sizeof text, stdin)) {
        return false;
    }
    line->value[0] = 0;
    return sscanf(text, "%lf %599s %15s", &line->time, line->what, line->value) >= 2;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: rover_sim SECONDS < input\n");
        return 2;
    }
    double seconds = atof(argv[1]);
    static const unsigned char version[3] = {0, 1, 0};
    rover_config_t config = board_rover_config("sim", version);
    rover_t rover;
    rover_init(&rover, &config, send, NULL);
    plant_t plant;
    plant_init(&plant, 11.4f);
    rover_inputs_t in = {.battery_voltage = 11.4f};
    rover_outputs_t out;
    line_t line;
    bool pending = next_line(&line);
    const double dt = CONTROL_PERIOD_US * 1e-6;
    for (long tick = 0; tick * dt <= seconds; tick++) {
        now_s = tick * dt;
        int64_t now_us = (int64_t)tick * CONTROL_PERIOD_US;
        while (pending && line.time <= now_s + 1e-9) {
            if (strcmp(line.what, "e_stop") == 0) {
                in.e_stop_button = atoi(line.value) != 0;
            } else if (strcmp(line.what, "rc_stop") == 0) {
                in.rc_stop = atoi(line.value) != 0;
            } else if (strcmp(line.what, "bumper_left") == 0) {
                in.bumper[0] = atoi(line.value) != 0;
            } else {
                uint8_t frame[PROTO_MAX_ENCODED];
                size_t n = 0;
                for (size_t i = 0; line.what[i] && line.what[i + 1] && n < sizeof frame; i += 2) {
                    unsigned value;
                    sscanf(line.what + i, "%2x", &value);
                    frame[n++] = (uint8_t)value;
                }
                uint8_t type, body[PROTO_MAX_FRAME];
                uint16_t frame_seq;
                size_t body_len;
                float left, right;
                if (proto_decode(frame, n, &type, &frame_seq, body, &body_len) == PROTO_OK && type == PROTO_WHEEL_CMD &&
                    proto_wheel_cmd_parse(body, body_len, &left, &right)) {
                    rover_command(&rover, left, right, now_us);
                }
            }
            pending = next_line(&line);
        }
        in.now_us = now_us;
        plant_counts(&plant, in.counts);
        rover_tick(&rover, &in, &out);
        plant_step(&plant, &out, (float)dt);
    }
    return 0;
}
