// The ESP32's end of the link to the Pi. See pi_link.h.
#include "pi_link.h"

#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "esp_check.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include "nvs_flash.h"
#include "protocol.h"

static const char *TAG = "pi_link";

static pi_link_config_t config;
static SemaphoreHandle_t send_lock;
static uint16_t seq;
static pi_link_stats_t stats;
static int sock = -1;               // UDP, once Wi-Fi has an address
static struct sockaddr_in pi_addr;

static void handle(proto_splitter_t *splitter, const uint8_t *data, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        const uint8_t *frame;
        size_t frame_len;
        if (!proto_splitter_push(splitter, data[i], &frame, &frame_len)) {
            continue;
        }
        uint8_t type, body[PROTO_MAX_FRAME];
        uint16_t frame_seq;
        size_t body_len;
        proto_err_t err = proto_decode(frame, frame_len, &type, &frame_seq, body, &body_len);
        if (err != PROTO_OK) {
            stats.bad++;
            ESP_LOGD(TAG, "bad frame from the Pi: %s", proto_err_name(err));
            continue;
        }
        stats.received++;
        config.receive(type, body, body_len, config.context);
    }
    stats.overflows = splitter->overflows;
}

// --- serial -----------------------------------------------------------------

static void serial_task(void *arg)
{
    proto_splitter_t splitter;
    proto_splitter_init(&splitter);
    uint8_t data[256];
    for (;;) {
        int n = usb_serial_jtag_read_bytes(data, sizeof data, pdMS_TO_TICKS(20));
        if (n > 0) {
            handle(&splitter, data, (size_t)n);
        }
    }
}

static esp_err_t start_serial(void)
{
    usb_serial_jtag_driver_config_t usb = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb.rx_buffer_size = 1024;
    usb.tx_buffer_size = 4096;   // 0.4 s of frames, so a busy host doesn't drop them
    ESP_RETURN_ON_ERROR(usb_serial_jtag_driver_install(&usb), TAG, "USB serial driver");
    // The ROM prints its boot text on this port. A lone zero ends it, so the
    // Pi's splitter drops it and starts our first frame clean.
    const uint8_t zero = 0;
    usb_serial_jtag_write_bytes(&zero, 1, 0);
    return xTaskCreate(serial_task, "pi_link_rx", 4096, NULL, 9, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}

// --- UDP over Wi-Fi ---------------------------------------------------------

static void on_wifi_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        // The watchdog stops the wheels while we're away. Keep trying.
        ESP_LOGW(TAG, "Wi-Fi lost, connecting again");
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *event = data;
        ESP_LOGI(TAG, "Wi-Fi up at " IPSTR ", sending to %s:%u", IP2STR(&event->ip_info.ip), config.pi_address, config.pi_port);
    }
}

static void udp_task(void *arg)
{
    proto_splitter_t splitter;
    uint8_t data[1500];
    for (;;) {
        int n = recv(sock, data, sizeof data, 0);
        if (n <= 0) {
            vTaskDelay(pdMS_TO_TICKS(10));   // timeout, or no network yet: don't spin
            continue;
        }
        // A datagram holds whole frames, so nothing carries over to the next one.
        proto_splitter_init(&splitter);
        handle(&splitter, data, (size_t)n);
        const uint8_t zero = 0;
        handle(&splitter, &zero, 1);
    }
}

static esp_err_t start_udp(void)
{
    if (!config.wifi_ssid || !config.wifi_ssid[0]) {
        ESP_LOGE(TAG, "no Wi-Fi network set: run idf.py menuconfig, TwinRover, or use the serial link");
        return ESP_ERR_INVALID_ARG;
    }
    memset(&pi_addr, 0, sizeof pi_addr);
    pi_addr.sin_family = AF_INET;
    pi_addr.sin_port = htons(config.pi_port);
    if (inet_pton(AF_INET, config.pi_address, &pi_addr.sin_addr) != 1) {
        ESP_LOGE(TAG, "the Pi's address '%s' isn't an IPv4 address", config.pi_address);
        return ESP_ERR_INVALID_ARG;
    }
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_RETURN_ON_ERROR(nvs_flash_erase(), TAG, "NVS erase");
        err = nvs_flash_init();
    }
    ESP_RETURN_ON_ERROR(err, TAG, "NVS");
    ESP_RETURN_ON_ERROR(esp_netif_init(), TAG, "netif");
    ESP_RETURN_ON_ERROR(esp_event_loop_create_default(), TAG, "event loop");
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_RETURN_ON_ERROR(esp_wifi_init(&init), TAG, "Wi-Fi");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi_event, NULL), TAG, "Wi-Fi events");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_wifi_event, NULL), TAG, "IP events");
    wifi_config_t wifi = {0};
    strlcpy((char *)wifi.sta.ssid, config.wifi_ssid, sizeof wifi.sta.ssid);
    strlcpy((char *)wifi.sta.password, config.wifi_password ? config.wifi_password : "", sizeof wifi.sta.password);
    ESP_RETURN_ON_ERROR(esp_wifi_set_mode(WIFI_MODE_STA), TAG, "Wi-Fi mode");
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_STA, &wifi), TAG, "Wi-Fi config");
    ESP_RETURN_ON_ERROR(esp_wifi_start(), TAG, "Wi-Fi start");
    // Power save holds packets for up to a beacon interval, about 100 ms. Too slow for wheel commands.
    ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_NONE), TAG, "Wi-Fi power save");

    sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_IP);
    if (sock < 0) {
        return ESP_FAIL;
    }
    // Any local port: the Pi answers whichever address sent it a good frame.
    struct sockaddr_in local = {.sin_family = AF_INET, .sin_port = 0, .sin_addr.s_addr = htonl(INADDR_ANY)};
    bind(sock, (struct sockaddr *)&local, sizeof local);
    // Connected, so lwIP drops datagrams from anyone but the Pi: no other host
    // on the network can send wheel commands.
    if (connect(sock, (struct sockaddr *)&pi_addr, sizeof pi_addr) != 0) {
        ESP_LOGE(TAG, "can't connect the UDP socket to the Pi's address");
        return ESP_FAIL;
    }
    struct timeval timeout = {.tv_sec = 0, .tv_usec = 100000};
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof timeout);
    return xTaskCreate(udp_task, "pi_link_rx", 4096, NULL, 9, NULL) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM;
}

esp_err_t pi_link_start(const pi_link_config_t *link_config)
{
    config = *link_config;
    send_lock = xSemaphoreCreateMutex();
    if (!send_lock) {
        return ESP_ERR_NO_MEM;
    }
    return config.transport == PI_LINK_UDP ? start_udp() : start_serial();
}

void pi_link_send(uint8_t type, const uint8_t *body, size_t len)
{
    uint8_t wire[PROTO_MAX_WIRE];
    xSemaphoreTake(send_lock, portMAX_DELAY);
    size_t n = proto_encode(type, seq, body, len, wire);
    bool sent = false;
    if (n > 0) {
        if (config.transport == PI_LINK_SERIAL) {
            sent = usb_serial_jtag_write_bytes(wire, n, 0) == (int)n;
        } else if (sock >= 0) {
            sent = send(sock, wire, n, 0) == (int)n;
        }
        seq++;   // a dropped frame still takes its number, so the Pi counts it as lost
    }
    if (sent) {
        stats.sent++;
    } else {
        stats.dropped++;
    }
    xSemaphoreGive(send_lock);
}

void pi_link_get_stats(pi_link_stats_t *out)
{
    *out = stats;
}
