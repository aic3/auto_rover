// TwinRover v1, electronics revision A: an ESP32-S3-DevKitC-1 N16R8, two
// TB6612FNG dual drivers, four 12 V JGA25-370 gearmotors with Hall encoders,
// a BNO085 and an INA219 on I2C, two bumper microswitches, a latching e-stop
// button and a RadioLink R9DS receiver (docs/bom.md).
//
// Proposed: nothing has been wired to this map yet. Check every pin against
// your board before you solder, and change this file, not the components,
// if the wiring differs. A new wiring layout gets a new header next to this
// one (firmware/README.md, "Board revisions are files").
//
// GPIOs 19 and 20 are the USB port that talks to the Pi, 26 to 37 belong to
// the flash and the octal PSRAM, and 43 and 44 are the log console on the
// board's UART port. GPIO 0 and 45 are left free for the boot straps. Pins
// 38 and 48 drive the RGB LED on some board versions, so we put only slow or
// static signals there, and the LED may flicker.
#pragma once

#define BOARD_NAME "twinrover_v1_rA"

// --- Motors: TB6612FNG #1 drives the left side (A front, B rear), #2 the right.
// Wheel order is WHEEL_STATE's: front left, front right, rear left, rear right.
#define BOARD_MOTOR_PWM  {4, 17, 7, 9}
#define BOARD_MOTOR_IN1  {5, 18, 15, 10}
#define BOARD_MOTOR_IN2  {6, 8, 16, 11}
// The right motors face the other way, so forward is the other direction for
// them. Check on the bench with the wheels off the ground (firmware/README.md).
#define BOARD_MOTOR_INVERT {false, true, false, true}
#define BOARD_MOTOR_PWM_HZ 20000   // above hearing; the TB6612 is rated to 100 kHz

// Both drivers' STBY pins, through the e-stop button's normally closed
// contact. A 10 kOhm pull-down on the driver side holds STBY low whenever
// the button is open, the ESP32 is resetting, or this pin isn't driven, so
// the motors coast. The firmware drives this pin high from startup on.
#define BOARD_STBY_PIN 12
// The driver side of the button, read back: low while the button is pressed
// or the circuit is broken.
#define BOARD_E_STOP_SENSE_PIN 48

// --- Encoders: two channels each, counted on all four edges by the PCNT.
// Power them from 3.3 V: the ESP32-S3's pins aren't 5 V tolerant.
#define BOARD_ENCODER_A {14, 42, 1, 40}
#define BOARD_ENCODER_B {21, 41, 2, 39}
#define BOARD_ENCODER_INVERT {false, true, false, true}
// 11 pulses per motor turn on both channels, 4 edges each, through a gearbox
// we assume is 45:1 for the 130 RPM version. Proposed: count 10 turns of a
// wheel by hand and put the measured number here and in the profile's
// drive.encoder_counts_per_wheel_rev.
#define BOARD_ENCODER_COUNTS_PER_REV (11.0 * 4.0 * 45.0)

// --- I2C: the BNO085 (0x4A, Adafruit 4754's default) and the INA219 (0x40).
#define BOARD_I2C_SDA 13
#define BOARD_I2C_SCL 47
#define BOARD_I2C_HZ 400000
#define BOARD_BNO085_ADDRESS 0x4A
#define BOARD_INA219_ADDRESS 0x40
// The HiLetgo and Adafruit INA219 boards have a 0.1 Ohm shunt, which reads
// only up to 3.2 A. Four stalled motors draw more, so a 0.01 Ohm shunt
// (32 A) is proposed for the rover. Set this to the shunt you fit.
#define BOARD_INA219_SHUNT_OHMS 0.1f
// Pack on VIN+, load on VIN-: discharge reads positive on the shunt, so flip it.
#define BOARD_INA219_CURRENT_SIGN (-1.0f)

// --- Bumpers: KW12-3 microswitches wired normally closed to ground, with the
// internal pull-up. Pressed, or a broken wire, reads high.
#define BOARD_BUMPER_PINS {3, 46}   // left, right
#define BOARD_BUMPER_PRESSED_LEVEL 1

// --- RC receiver: the R9DS's SBUS output, or an ExpressLRS receiver's CRSF TX,
// into this pin. At most 3.3 V: measure the R9DS first (firmware/README.md).
#define BOARD_RC_RX_PIN 38
#define BOARD_RC_UART 1

// --- Drive numbers. Proposed until iteration 1's system identification.
#define BOARD_WHEEL_KV (13.6f / 12.0f)      // 130 RPM at 12 V, no load: rad/s per volt
#define BOARD_WHEEL_MAX_SPEED 14.0f         // rad/s, a little over the profile's 0.65 m/s / 0.05 m
#define BOARD_WHEEL_ACCEL 20.0f             // rad/s^2, 1 m/s^2 at the rim
#define BOARD_PID_KP 0.03f                  // duty per rad/s
#define BOARD_PID_KI 0.3f                   // duty per rad
#define BOARD_PID_STATIC_DUTY 0.05f
#define BOARD_PACK_NOMINAL_V 11.1f          // 3S Li-ion
#define BOARD_PACK_MIN_V 6.0f               // below this the reading is wrong, not the pack
#define BOARD_PACK_CUTOFF_V 9.0f            // the wheels stop below this: the profile's cell_cutoff_v times cells
#define BOARD_PACK_RESUME_V 9.9f            // and may turn again above this: its cell_critical_v times cells
