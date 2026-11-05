#include "freertos/FreeRTOS.h"
#include "lwip/inet.h"
#include "lwip/ip_addr.h"
#include "ping/ping_sock.h"
#include "csi_config.h"
#include "traffic_generator.h"

static esp_ping_handle_t s_session;
static volatile uint32_t s_ping_ok;
static volatile uint32_t s_ping_timeout;

static void ping_succeeded(esp_ping_handle_t handle, void *arg)
{
    (void)handle;
    (void)arg;
    ++s_ping_ok;
}

static void ping_timed_out(esp_ping_handle_t handle, void *arg)
{
    (void)handle;
    (void)arg;
    ++s_ping_timeout;
}

esp_err_t traffic_generator_start(const esp_ip4_addr_t *target)
{
    if (target == NULL || s_session != NULL || PING_INTERVAL_MS == 0 ||
        pdMS_TO_TICKS(PING_INTERVAL_MS) == 0 || PING_TIMEOUT_MS == 0)
        return ESP_ERR_INVALID_ARG;
    ip_addr_t address = {0};
    IP_ADDR4(&address, esp_ip4_addr1(target), esp_ip4_addr2(target),
             esp_ip4_addr3(target), esp_ip4_addr4(target));
    esp_ping_config_t config = ESP_PING_DEFAULT_CONFIG();
    config.count = ESP_PING_COUNT_INFINITE;
    config.interval_ms = PING_INTERVAL_MS;
    config.timeout_ms = PING_TIMEOUT_MS;
    config.data_size = PING_PAYLOAD_SIZE;
    config.target_addr = address;
    esp_ping_callbacks_t callbacks = {
        .cb_args = NULL,
        .on_ping_success = ping_succeeded,
        .on_ping_timeout = ping_timed_out,
        .on_ping_end = NULL,
    };
    esp_err_t err = esp_ping_new_session(&config, &callbacks, &s_session);
    if (err != ESP_OK)
        return err;
    err = esp_ping_start(s_session);
    if (err != ESP_OK)
    {
        (void)esp_ping_delete_session(s_session);
        s_session = NULL;
    }
    return err;
}

esp_err_t traffic_generator_stop(void)
{
    if (s_session == NULL)
        return ESP_ERR_INVALID_STATE;
    esp_err_t err = esp_ping_stop(s_session);
    if (err != ESP_OK)
        return err;
    err = esp_ping_delete_session(s_session);
    if (err == ESP_OK)
        s_session = NULL;
    return err;
}

traffic_generator_stats_t traffic_generator_get_stats(void)
{
    return (traffic_generator_stats_t){
        .replies = s_ping_ok,
        .timeouts = s_ping_timeout,
    };
}
