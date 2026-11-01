#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "esp_check.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "csi_config.h"
#include "wifi_connection.h"

// Keeps the station connection state and the metadata needed by CSI filtering
// and traffic generation.
#define WIFI_CONNECTED_BIT BIT0

static const char *TAG = "wifi_connection";       // ESP-IDF log tag for this module.
static EventGroupHandle_t s_wifi_events;          // Signals that station networking is ready.
static esp_netif_t *s_station_netif;               // Default station network interface.
static uint8_t s_router_bssid[6];                  // BSSID of the connected access point.
static esp_ip4_addr_t s_gateway;                   // Gateway address obtained from DHCP.
static bool s_started;                             // Prevents the station from being initialized twice.

// Refresh the connected access point and network gateway after DHCP succeeds.
static esp_err_t refresh_link_info(void)
{
    wifi_ap_record_t ap = {0};                     // Current access-point link information.
    esp_err_t err = esp_wifi_sta_get_ap_info(&ap);
    if (err != ESP_OK)
    {
        return err;
    }
    esp_netif_ip_info_t ip_info = {0};              // Station IP, netmask, and gateway information.
    err = esp_netif_get_ip_info(s_station_netif, &ip_info);
    if (err != ESP_OK)
    {
        return err;
    }
    memcpy(s_router_bssid, ap.bssid, sizeof(s_router_bssid));
    s_gateway = ip_info.gw;
    ESP_LOGW(TAG, "Connected: channel=%u RSSI=%d BSSID=" MACSTR,
             (unsigned)ap.primary, (int)ap.rssi, MAC2STR(ap.bssid));
    if (ap.primary <= 14)
    {
        ESP_LOGW(TAG, "Connected on 2.4 GHz channel %u; 5 GHz was expected",
                 (unsigned)ap.primary);
    }
    return ESP_OK;
}

static void wifi_event_handler(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    // arg and data are unused; base and id identify the received system event.
    (void)arg;
    (void)data;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED)
    {
        xEventGroupClearBits(s_wifi_events, WIFI_CONNECTED_BIT);
        (void)esp_wifi_connect();
    }
    else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP)
    {
        if (refresh_link_info() == ESP_OK)
        {
            xEventGroupSetBits(s_wifi_events, WIFI_CONNECTED_BIT);
        }
    }
}

// Initialize the station interface and block until it has a usable IP address.
esp_err_t wifi_connection_start(uint32_t timeout_ms)
{
    size_t ssid_len = strlen(CONFIG_WIFI_SSID);    // Configured SSID length in bytes.
    size_t password_len = strlen(CONFIG_WIFI_PASSWORD); // Configured password length in bytes.
    if (s_started || timeout_ms == 0 || CONFIG_WIFI_SSID[0] == '\0' ||
        ssid_len > sizeof(((wifi_config_t *)0)->sta.ssid) ||
        password_len > sizeof(((wifi_config_t *)0)->sta.password))
    {
        return ESP_ERR_INVALID_ARG;
    }

    s_wifi_events = xEventGroupCreate();
    if (s_wifi_events == NULL)
    {
        return ESP_ERR_NO_MEM;
    }
    ESP_RETURN_ON_ERROR(esp_netif_init(), TAG, "netif init failed");
    ESP_RETURN_ON_ERROR(esp_event_loop_create_default(), TAG, "event loop init failed");
    s_station_netif = esp_netif_create_default_wifi_sta();
    if (s_station_netif == NULL)
    {
        return ESP_ERR_NO_MEM;
    }

    wifi_init_config_t init_config = WIFI_INIT_CONFIG_DEFAULT(); // ESP-IDF Wi-Fi defaults.
    ESP_RETURN_ON_ERROR(esp_wifi_init(&init_config), TAG, "Wi-Fi init failed");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID,
                                                  wifi_event_handler, NULL),
                        TAG, "Wi-Fi handler registration failed");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP,
                                                  wifi_event_handler, NULL),
                        TAG, "IP handler registration failed");

    wifi_config_t config = {0};                    // Station credentials and authentication settings.
    memcpy(config.sta.ssid, CONFIG_WIFI_SSID, ssid_len);
    memcpy(config.sta.password, CONFIG_WIFI_PASSWORD, password_len);
    config.sta.threshold.authmode = WIFI_AUTH_OPEN;
    ESP_RETURN_ON_ERROR(esp_wifi_set_mode(WIFI_MODE_STA), TAG, "station mode failed");
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_STA, &config), TAG, "station config failed");
    ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_NONE), TAG, "disable Wi-Fi power save failed");
    ESP_RETURN_ON_ERROR(esp_wifi_start(), TAG, "Wi-Fi start failed");
    s_started = true;
    ESP_RETURN_ON_ERROR(esp_wifi_connect(), TAG, "initial connection failed");

    EventBits_t bits = xEventGroupWaitBits(s_wifi_events, WIFI_CONNECTED_BIT, pdFALSE,
                                           pdTRUE, pdMS_TO_TICKS(timeout_ms));
    if ((bits & WIFI_CONNECTED_BIT) == 0)
    {
        return ESP_ERR_TIMEOUT;
    }

    return ESP_OK;
}

// Return the BSSID captured when the station obtained its IP address.
esp_err_t wifi_connection_get_bssid(uint8_t bssid[6])
{
    if (!s_started || bssid == NULL)
    {
        return ESP_ERR_INVALID_ARG;
    }
    memcpy(bssid, s_router_bssid, sizeof(s_router_bssid));
    return ESP_OK;
}

// Return the gateway captured when the station obtained its IP address.
esp_err_t wifi_connection_get_gateway(esp_ip4_addr_t *gateway)
{
    if (!s_started || gateway == NULL)
    {
        return ESP_ERR_INVALID_ARG;
    }
    *gateway = s_gateway;
    return ESP_OK;
}
