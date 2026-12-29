// TwinRover ESP32-S3 firmware: wiring only. It reads the board header,
// starts each component, and runs two tasks:
//
// - control, 100 Hz on core 1: encoders, e-stop, bumpers and RC in, the
//   control tick in rover.c, motor duties out, and WHEEL_STATE, STATUS,
//   HEALTH and FIRMWARE frames to the Pi. If it stops for 200 ms, the task watchdog
//   drops the drivers' STBY line and resets the chip.
// - sensors: the BNO085 at 100 Hz and the INA219 at 2 Hz on I2C, as IMU and
//   BATTERY frames. A sensor that doesn't start or goes quiet is started again.
//
// WHEEL_CMD frames from the Pi arrive on pi_link's task and go to rover.c.
#include <math.h>

#include "bno085.h"
#include "bumper.h"
#include "driver/i2c_master.h"
#include "esp_attr.h"
#include "e_stop.h"
#include "encoder.h"
#include "esp_log.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "hal/gpio_ll.h"
#include "ina219.h"
#include "pi_link.h"
#include "protocol.h"
#include "rc_receiver.h"
#include "rover.h"
#include "sdkconfig.h"
#include "sensor_watch.h"
#include "tb6612.h"

#if CONFIG_TWINROVER_BOARD_V1_RA
#define BOARD_HEADER "twinrover_v1_rA.h"
#endif
#include "board_config.h"

#define CONTROL_WATCHDOG_MS 200
#define RC_ON_ABOVE_US 1700.0f

static const char *TAG = "twinrover";

static rover_t rover;
static SemaphoreHandle_t rover_lock;
// Written by the sensor task, read by the control task. A 32-bit store is atomic here.
static volatile float battery_voltage = NAN;
static volatile uint8_t missing_sensors;
static volatile uint16_t sensor_restarts;

// The task watchdog calls this from its interrupt before the panic handler
// prints and resets, which takes long enough to matter. Dropping STBY turns
// every motor off at once.
void IRAM_ATTR esp_task_wdt_isr_user_handler(void)
{
    gpio_ll_set_level(&GPIO, BOARD_STBY_PIN, 0);
}

static void send_frame(uint8_t type, const uint8_t *body, size_t len, void *context)
{
    pi_link_send(type, body, len);
}

static void on_frame(uint8_t type, const uint8_t *body, size_t len, void *context)
{
    float left, right;
    if (type == PROTO_WHEEL_CMD && proto_wheel_cmd_parse(body, len, &left, &right)) {
        xSemaphoreTake(rover_lock, portMAX_DELAY);
        rover_command(&rover, left, right, esp_timer_get_time());
        xSemaphoreGive(rover_lock);
    }
}

static bool read_rc_e_stop(int64_t now_us)
{
#if CONFIG_TWINROVER_RC_REQUIRED
    return rc_receiver_e_stop(now_us);
#else
    return false;
#endif
}

static rc_sticks_t read_rc_sticks(int64_t now_us)
{
#if CONFIG_TWINROVER_RC_REQUIRED
    return rc_receiver_sticks(now_us);
#else
    return (rc_sticks_t){0};
#endif
}

static bool bumper(int side)
{
#if CONFIG_TWINROVER_BUMPERS_FITTED
    return bumper_pressed(side);
#else
    return false;   // an unwired pin reads high, which would be a press
#endif
}

static void control_task(void *arg)
{
    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    TickType_t wake = xTaskGetTickCount();
    int last_reason = -1;
    uint8_t last_stalled = 0;
    int64_t next_log_us = 0;
    for (;;) {
        vTaskDelayUntil(&wake, pdMS_TO_TICKS(CONTROL_PERIOD_US / 1000));
        rover_inputs_t in = {
            .now_us = esp_timer_get_time(),
            .e_stop_button = e_stop_pressed(),
            .bumper = {bumper(0), bumper(1)},
            .battery_voltage = battery_voltage,
            .missing = missing_sensors,
            .sensor_restarts = sensor_restarts,
        };
        in.rc_stop = read_rc_e_stop(in.now_us);
        rc_sticks_t sticks = read_rc_sticks(in.now_us);
        in.rc_drive = sticks.on;
        in.rc_forward = sticks.forward;
        in.rc_turn = sticks.turn;
        for (int i = 0; i < ROVER_WHEELS; i++) {
            in.counts[i] = encoder_count(i);
        }
        rover_outputs_t out;
        xSemaphoreTake(rover_lock, portMAX_DELAY);
        rover_tick(&rover, &in, &out);
        xSemaphoreGive(rover_lock);
        for (int i = 0; i < ROVER_WHEELS; i++) {
            tb6612_set(i, out.duty[i], out.brake[i]);
        }
        if ((int)out.reason != last_reason) {
            ESP_LOGI(TAG, "wheels: %s", safety_reason_name(out.reason));
            last_reason = out.reason;
        }
        if (out.stalled != last_stalled) {
            if (out.stalled) {
                ESP_LOGW(TAG, "wheels 0x%x stalled at full duty%s: check for something blocking them, the encoder wiring and "
                         "BOARD_ENCODER_INVERT", out.stalled, out.gave_up ? ", and gave up until the commands stop" : "");
            }
            last_stalled = out.stalled;
        }
#if CONFIG_TWINROVER_LOG_WHEELS
        if (in.now_us >= next_log_us) {
            next_log_us = in.now_us + 1000000;
            ESP_LOGI(TAG, "counts %lld %lld %lld %lld, rad/s %.2f %.2f %.2f %.2f, flags 0x%02x", in.counts[0], in.counts[1],
                     in.counts[2], in.counts[3], wheel_speed_rate(&rover.wheels[0]), wheel_speed_rate(&rover.wheels[1]),
                     wheel_speed_rate(&rover.wheels[2]), wheel_speed_rate(&rover.wheels[3]), out.flags);
        }
#else
        (void)next_log_us;
#endif
        esp_task_wdt_reset();
    }
}

// Starts a sensor, or starts it again. A device that lost power halfway
// through a transfer can hold SDA low, which stops the other sensor too, so
// clock the bus free first.
static void start_sensor(i2c_master_bus_handle_t bus, sensor_watch_t *watch, esp_err_t (*start)(void), const char *name)
{
    if (watch->starts > 0) {
        i2c_master_bus_reset(bus);
    }
    bool ok = start() == ESP_OK;
    sensor_watch_started(watch, esp_timer_get_time(), ok);
    if (ok) {
        ESP_LOGI(TAG, "%s started, %u restart(s)", name, (unsigned)sensor_watch_restarts(watch));
    } else {
        ESP_LOGE(TAG, "no answer from the %s, trying again in %d s", name, SENSOR_RETRY_US / 1000000);
    }
}

static void sensor_task(void *arg)
{
    i2c_master_bus_config_t bus_config = {
        .i2c_port = -1,
        .sda_io_num = BOARD_I2C_SDA,
        .scl_io_num = BOARD_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,
    };
    i2c_master_bus_handle_t bus;
    ESP_ERROR_CHECK(i2c_new_master_bus(&bus_config, &bus));
    ESP_ERROR_CHECK(bno085_init(bus, BOARD_BNO085_ADDRESS, IMU_REPORT_PERIOD_US));
    ESP_ERROR_CHECK(ina219_init(bus, BOARD_INA219_ADDRESS, BOARD_INA219_SHUNT_OHMS, BOARD_INA219_CURRENT_SIGN));
    sensor_watch_t imu_watch, battery_watch;
    sensor_watch_init(&imu_watch, IMU_SILENT_US, SENSOR_RETRY_US);
    sensor_watch_init(&battery_watch, BATTERY_SILENT_US, SENSOR_RETRY_US);
    shtp_state_t imu = {0};
    int64_t next_battery_us = 0;
    for (;;) {
        // No IMU frames means tilt_guard on the Pi holds its lock, so the rover won't drive autonomously.
        if (sensor_watch_due(&imu_watch, esp_timer_get_time())) {
            imu = (shtp_state_t){0};
            start_sensor(bus, &imu_watch, bno085_start, "BNO085");
        }
        // No BATTERY frames means no low-voltage stop here and no charge on the Pi.
        if (sensor_watch_due(&battery_watch, esp_timer_get_time())) {
            battery_voltage = NAN;
            start_sensor(bus, &battery_watch, ina219_start, "INA219");
        }
        // Up to 4 packets a pass: the three reports come about every 10 ms.
        for (int i = 0; imu_watch.running && i < 4; i++) {
            if (bno085_poll(&imu)) {
                sensor_watch_good(&imu_watch, esp_timer_get_time());
                uint8_t body[PROTO_IMU_SIZE];
                pi_link_send(PROTO_IMU, body, proto_imu_body(body, imu.quaternion, imu.angular_velocity, imu.specific_force));
            }
        }
        int64_t now = esp_timer_get_time();
        if (battery_watch.running && now >= next_battery_us) {
            next_battery_us = now + BATTERY_PERIOD_US;
            float volts, amps;
            if (ina219_read(&volts, &amps) == ESP_OK) {
                sensor_watch_good(&battery_watch, now);
                battery_voltage = volts;
                uint8_t body[PROTO_BATTERY_SIZE];
                pi_link_send(PROTO_BATTERY, body, proto_battery_body(body, volts, amps));
            } else {
                battery_voltage = NAN;
            }
        }
        missing_sensors = (sensor_watch_healthy(&imu_watch) ? 0 : PROTO_HEALTH_NO_IMU)
                        | (sensor_watch_healthy(&battery_watch) ? 0 : PROTO_HEALTH_NO_BATTERY);
        sensor_restarts = sensor_watch_restarts(&imu_watch) + sensor_watch_restarts(&battery_watch);
        vTaskDelay(pdMS_TO_TICKS(2));
    }
}

void app_main(void)
{
    static const unsigned char version[3] = {FIRMWARE_MAJOR, FIRMWARE_MINOR, FIRMWARE_PATCH};
    ESP_LOGI(TAG, "firmware %d.%d.%d (%s) on %s", version[0], version[1], version[2], FIRMWARE_COMMIT, BOARD_NAME);
    rover_lock = xSemaphoreCreateMutex();
    rover_config_t config = board_rover_config(FIRMWARE_COMMIT, version);
    rover_init(&rover, &config, send_frame, NULL);

    // Motors braked first, then STBY up, so the drivers never wake to a stray input.
    const tb6612_config_t motors = {
        .pwm = BOARD_MOTOR_PWM,
        .in1 = BOARD_MOTOR_IN1,
        .in2 = BOARD_MOTOR_IN2,
        .invert = BOARD_MOTOR_INVERT,
        .pwm_hz = BOARD_MOTOR_PWM_HZ,
    };
    ESP_ERROR_CHECK(tb6612_init(&motors));
    ESP_ERROR_CHECK(e_stop_init(BOARD_STBY_PIN, BOARD_E_STOP_SENSE_PIN));
    const int encoder_a[ENCODER_WHEELS] = BOARD_ENCODER_A;
    const int encoder_b[ENCODER_WHEELS] = BOARD_ENCODER_B;
    ESP_ERROR_CHECK(encoder_init(encoder_a, encoder_b));
#if CONFIG_TWINROVER_BUMPERS_FITTED
    const int bumpers[2] = BOARD_BUMPER_PINS;
    ESP_ERROR_CHECK(bumper_init(bumpers, BOARD_BUMPER_PRESSED_LEVEL));
#else
    ESP_LOGW(TAG, "no bumpers (CONFIG_TWINROVER_BUMPERS_FITTED): they always read released");
#endif
#if CONFIG_TWINROVER_RC_REQUIRED
    const rc_receiver_config_t rc = {
#if CONFIG_TWINROVER_RC_RECEIVER_SBUS
        .protocol = RC_RECEIVER_SBUS,
#else
        .protocol = RC_RECEIVER_CRSF,
#endif
        .uart = BOARD_RC_UART,
        .rx_pin = BOARD_RC_RX_PIN,
#if CONFIG_TWINROVER_LOG_RC
        .log = true,
#endif
        .rc = {
            .e_stop_channel = CONFIG_TWINROVER_RC_E_STOP_CHANNEL,
            .drive_channel = CONFIG_TWINROVER_RC_DRIVE_CHANNEL,
            .forward_channel = CONFIG_TWINROVER_RC_FORWARD_CHANNEL,
            .turn_channel = CONFIG_TWINROVER_RC_TURN_CHANNEL,
            .on_above_us = RC_ON_ABOVE_US,
            .deadband = RC_STICK_DEADBAND,
            .timeout_us = RC_TIMEOUT_US,
#if CONFIG_TWINROVER_RC_RECEIVER_SBUS
            .frozen_us = CONFIG_TWINROVER_RC_FROZEN_MS * 1000,
#endif
        },
    };
    ESP_ERROR_CHECK(rc_receiver_start(&rc));
#else
    ESP_LOGW(TAG, "the RC e-stop is off (CONFIG_TWINROVER_RC_REQUIRED): bench use only");
#endif

    pi_link_config_t link = {
#if CONFIG_TWINROVER_LINK_UDP
        .transport = PI_LINK_UDP,
        .wifi_ssid = CONFIG_TWINROVER_WIFI_SSID,
        .wifi_password = CONFIG_TWINROVER_WIFI_PASSWORD,
        .pi_address = CONFIG_TWINROVER_PI_ADDRESS,
        .pi_port = CONFIG_TWINROVER_PI_PORT,
#else
        .transport = PI_LINK_SERIAL,
#endif
        .receive = on_frame,
    };
    // Without a link the watchdog keeps the wheels stopped, so carry on and log it.
    esp_err_t err = pi_link_start(&link);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "link to the Pi didn't start: %s", esp_err_to_name(err));
    }

    esp_task_wdt_config_t watchdog = {.timeout_ms = CONTROL_WATCHDOG_MS, .idle_core_mask = 0, .trigger_panic = true};
    ESP_ERROR_CHECK(esp_task_wdt_reconfigure(&watchdog));
    xTaskCreatePinnedToCore(control_task, "control", 4096, NULL, configMAX_PRIORITIES - 2, NULL, 1);
    xTaskCreatePinnedToCore(sensor_task, "sensors", 4096, NULL, 10, NULL, 1);
}
