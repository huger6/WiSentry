#include "setup_wifi.h"

#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"
#include "esp_check.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"

#define BIT_CONNECTED BIT0                    // Has an IP address.
#define BIT_FAILED BIT1                       // Gave up joining.
#define JOIN_ATTEMPTS 4                       // Connection attempts of one join.

static const char *TAG = "setup_wifi";        // ESP-IDF log tag for this module.
static EventGroupHandle_t s_events;           // BIT_* flags.
static esp_netif_t *s_netif;                  // Station interface.
static volatile bool s_joining;               // A join is in progress.
static volatile bool s_associated;            // Joined the access point, maybe without an address.
static volatile uint8_t s_reason;             // Last disconnection reason.
static volatile int s_attempts;               // Attempts left.

static void on_event(void *argument, esp_event_base_t base, int32_t id, void *data)
{
    (void)argument;
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        xEventGroupSetBits(s_events, BIT_CONNECTED);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_CONNECTED) {
        s_associated = true;
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        const wifi_event_sta_disconnected_t *event = data;
        s_associated = false;
        xEventGroupClearBits(s_events, BIT_CONNECTED);
        // Leaving the previous network also ends here: it is not a failed attempt.
        if (!s_joining || (event != NULL && event->reason == WIFI_REASON_ASSOC_LEAVE))
            return;
        s_reason = event != NULL ? event->reason : 0;
        s_attempts = s_attempts - 1;
        if (s_attempts > 0)
            (void)esp_wifi_connect();
        else
            xEventGroupSetBits(s_events, BIT_FAILED);
    }
}

esp_err_t setup_wifi_start(bool only_5ghz)
{
    s_events = xEventGroupCreate();
    s_netif = esp_netif_create_default_wifi_sta();
    if (s_events == NULL || s_netif == NULL)
        return ESP_ERR_NO_MEM;
    wifi_init_config_t config = WIFI_INIT_CONFIG_DEFAULT(); // ESP-IDF Wi-Fi defaults.
    ESP_RETURN_ON_ERROR(esp_wifi_init(&config), TAG, "Wi-Fi init failed");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL), TAG,
                        "Wi-Fi handler registration failed");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL), TAG,
                        "IP handler registration failed");
    // A network that is only being tested must not be remembered by the driver.
    ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), TAG, "storage failed");
    ESP_RETURN_ON_ERROR(esp_wifi_set_mode(WIFI_MODE_STA), TAG, "station mode failed");
    ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_MIN_MODEM), TAG, "power save failed");
    ESP_RETURN_ON_ERROR(esp_wifi_start(), TAG, "Wi-Fi start failed");
    if (only_5ghz)
        ESP_RETURN_ON_ERROR(esp_wifi_set_band_mode(WIFI_BAND_MODE_5G_ONLY), TAG, "5 GHz band mode failed");
    return ESP_OK;
}

static prov_wifi_error_t classify(uint8_t reason)
{
    switch (reason) {
    case WIFI_REASON_NO_AP_FOUND:
    case WIFI_REASON_NO_AP_FOUND_IN_RSSI_THRESHOLD:
        return PROV_WIFI_ERROR_NOT_FOUND;
    case WIFI_REASON_AUTH_EXPIRE:
    case WIFI_REASON_MIC_FAILURE:
    case WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT:
    case WIFI_REASON_802_1X_AUTH_FAILED:
    case WIFI_REASON_AUTH_FAIL:
    case WIFI_REASON_HANDSHAKE_TIMEOUT:
    case WIFI_REASON_NO_AP_FOUND_W_COMPATIBLE_SECURITY:
    case WIFI_REASON_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD:
        return PROV_WIFI_ERROR_AUTH_FAILED;
    case WIFI_REASON_ASSOC_TOOMANY:
    case WIFI_REASON_ASSOC_FAIL:
    case WIFI_REASON_CONNECTION_FAIL:
        return PROV_WIFI_ERROR_ASSOC_FAILED;
    default:
        return PROV_WIFI_ERROR_DISCONNECTED;
    }
}

prov_wifi_error_t setup_wifi_join(const char *ssid, const char *password, uint32_t timeout_ms)
{
    setup_wifi_leave();
    wifi_config_t config = { 0 };             // Same security rules as wifi_connection.c.
    memcpy(config.sta.ssid, ssid, strnlen(ssid, sizeof(config.sta.ssid)));
    memcpy(config.sta.password, password, strnlen(password, sizeof(config.sta.password)));
    config.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK; // WPA2 or WPA3-Personal; never open networks.
    config.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    if (esp_wifi_set_config(WIFI_IF_STA, &config) != ESP_OK)
        return PROV_WIFI_ERROR_DISCONNECTED;
    xEventGroupClearBits(s_events, BIT_CONNECTED | BIT_FAILED);
    s_reason = 0;
    s_attempts = JOIN_ATTEMPTS;
    s_joining = true;
    EventBits_t bits = 0;                     // How the join ended.
    if (esp_wifi_connect() == ESP_OK)
        bits = xEventGroupWaitBits(s_events, BIT_CONNECTED | BIT_FAILED, pdFALSE, pdFALSE, pdMS_TO_TICKS(timeout_ms));
    s_joining = false;
    if (bits & BIT_CONNECTED)
        return PROV_WIFI_ERROR_NONE;
    prov_wifi_error_t error = s_associated ? PROV_WIFI_ERROR_DHCP_TIMEOUT : classify(s_reason);
    ESP_LOGW(TAG, "could not join %s (last reason %u)", ssid, (unsigned)s_reason);
    setup_wifi_leave();
    return error;
}

void setup_wifi_leave(void)
{
    s_joining = false;
    (void)esp_wifi_disconnect();
    vTaskDelay(pdMS_TO_TICKS(100));           // Let the disconnection event arrive.
}

bool setup_wifi_get_link(setup_wifi_link_t *link)
{
    esp_netif_ip_info_t ip = { 0 };           // Current address.
    wifi_ap_record_t ap = { 0 };              // Current access point.
    if (s_events == NULL || !(xEventGroupGetBits(s_events) & BIT_CONNECTED) ||
        esp_netif_get_ip_info(s_netif, &ip) != ESP_OK || esp_wifi_sta_get_ap_info(&ap) != ESP_OK)
        return false;
    memcpy(link->ipv4, &ip.ip.addr, sizeof(link->ipv4));
    link->rssi = ap.rssi;
    link->channel = ap.primary;
    return true;
}
