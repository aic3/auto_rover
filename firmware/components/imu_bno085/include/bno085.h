// The BNO085 on I2C (Adafruit 4754, address 0x4A). We turn on the
// accelerometer, the calibrated gyroscope and one rotation vector at the
// IMU's rate_hz, and send an IMU frame with each new rotation vector.
//
// We use the game rotation vector, which fuses no magnetometer: the motors
// and the battery sit centimeters from the sensor, so magnetic heading would
// be wrong indoors. Its yaw drifts slowly instead. The EKF reads only the yaw
// rate from imu/data (ekf.yaml), and tilt_guard reads roll and pitch, so
// neither needs an absolute heading.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "driver/i2c_master.h"
#include "esp_err.h"
#include "shtp.h"

// Adds the sensor to the bus, once. It doesn't talk to it yet.
esp_err_t bno085_init(i2c_master_bus_handle_t bus, uint8_t address, uint32_t report_period_us);
// Resets the sensor and turns its reports on. Takes about 0.3 s. Call it again
// if the sensor goes quiet.
esp_err_t bno085_start(void);
// Reads at most one waiting packet. True when it brought a new orientation
// and the state holds all three readings.
bool bno085_poll(shtp_state_t *state);
