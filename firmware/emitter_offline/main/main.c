#include <string.h>

#include "freertos/FreeRTOS.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "nvs_flash.h"

static const char *TAG = "csi_emitter";

static void initialize_nvs(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND)
    {
        ESP_ERROR_CHECK(nvs_flash_erase());
        err = nvs_flash_init();
    }
    ESP_ERROR_CHECK(err);
}

static void start_softap(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    if (esp_netif_create_default_wifi_ap() == NULL)
        ESP_ERROR_CHECK(ESP_ERR_NO_MEM);

    wifi_init_config_t init_config = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init_config));

    wifi_config_t config = {0};
    size_t ssid_len = strlen(CONFIG_EMITTER_WIFI_SSID);
    size_t password_len = strlen(CONFIG_EMITTER_WIFI_PASSWORD);
    if (ssid_len == 0 || ssid_len > sizeof(config.ap.ssid) ||
        password_len >= sizeof(config.ap.password) ||
        (password_len != 0 && password_len < 8) ||
        (CONFIG_EMITTER_WIFI_CHANNEL != 36 && CONFIG_EMITTER_WIFI_CHANNEL != 40 &&
         CONFIG_EMITTER_WIFI_CHANNEL != 44 && CONFIG_EMITTER_WIFI_CHANNEL != 48))
    {
        ESP_ERROR_CHECK(ESP_ERR_INVALID_ARG);
    }
    memcpy(config.ap.ssid, CONFIG_EMITTER_WIFI_SSID, ssid_len);
    config.ap.ssid_len = ssid_len;
    memcpy(config.ap.password, CONFIG_EMITTER_WIFI_PASSWORD, password_len);
    config.ap.channel = CONFIG_EMITTER_WIFI_CHANNEL;
    config.ap.max_connection = 1;
    config.ap.authmode = password_len == 0 ? WIFI_AUTH_OPEN : WIFI_AUTH_WPA2_PSK;
    if (CONFIG_EMITTER_BEACON_INTERVAL_TU < 100 ||
        CONFIG_EMITTER_BEACON_INTERVAL_TU > 60000 ||
        CONFIG_EMITTER_BEACON_INTERVAL_TU % 100 != 0)
    {
        ESP_ERROR_CHECK(ESP_ERR_INVALID_ARG);
    }
    config.ap.beacon_interval = CONFIG_EMITTER_BEACON_INTERVAL_TU;

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &config));
    ESP_ERROR_CHECK(esp_wifi_start());
    wifi_config_t applied_config = {0};
    ESP_ERROR_CHECK(esp_wifi_get_config(WIFI_IF_AP, &applied_config));
    ESP_LOGW(TAG,
             "beacon_tu requested=%u applied=%u dtim requested=%u applied=%u",
             (unsigned)config.ap.beacon_interval,
             (unsigned)applied_config.ap.beacon_interval,
             (unsigned)config.ap.dtim_period,
             (unsigned)applied_config.ap.dtim_period);
    // This API requires Wi-Fi to be started. The configured AP channel (36 by
    // default) already selects 5 GHz while the AP starts.
    ESP_ERROR_CHECK(esp_wifi_set_band_mode(WIFI_BAND_MODE_5G_ONLY));
    ESP_LOGI(TAG, "SoftAP started: SSID=%s band=5 GHz channel=%d",
             CONFIG_EMITTER_WIFI_SSID, CONFIG_EMITTER_WIFI_CHANNEL);
}

void app_main(void)
{
    initialize_nvs();
    start_softap();
}
