#include <string.h>

#include "freertos/FreeRTOS.h"
#include "esp_err.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#if CONFIG_EMITTER_UPLINK_ENABLE
#include "lwip/netdb.h"
#include "ping/ping_sock.h"
#endif

static const char *TAG = "csi_emitter";

#if CONFIG_EMITTER_UPLINK_ENABLE
// Router mode: the emitter also joins an upstream network and forwards the receiver's
// traffic (alerts, heartbeats) through NAPT, like a home router would.
#define DHCPS_OFFER_DNS 0x02                  // dhcpserver option flag: offer a DNS server.
#define PUBLIC_DNS "8.8.8.8"                  // Used when the upstream network gives no DNS server.
#define CHECK_TARGET "8.8.8.8"                // Address outside the local network, for the check at start.
#define CHECK_NAME "example.com"              // Name that the same check looks up.
#define CHECK_PINGS 4                         // Enough to tell a lost packet from no Internet.
#define CHECK_STACK 4096                      // Task stack (bytes): the name lookup needs more than a ping.

static esp_netif_t *s_ap_netif;               // SoftAP interface the receiver joins.
static esp_netif_t *s_sta_netif;              // Station interface towards the upstream network.
static bool s_napt_enabled;                   // NAPT is set up once, on the first upstream IP.
static bool s_internet_checked;               // The Internet check runs once per start.
#endif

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

#if CONFIG_EMITTER_UPLINK_ENABLE
// Hand the upstream DNS server to SoftAP clients through DHCP. Some networks give none, and the
// receiver could then not find the backend: use a public one.
static void offer_upstream_dns(void)
{
    esp_netif_dns_info_t dns = { 0 };         // Server that the receiver will use.
    if (esp_netif_get_dns_info(s_sta_netif, ESP_NETIF_DNS_MAIN, &dns) != ESP_OK ||
        dns.ip.type != ESP_IPADDR_TYPE_V4 || dns.ip.u_addr.ip4.addr == 0)
    {
        ESP_LOGW(TAG, "The upstream network gave no DNS server; using %s", PUBLIC_DNS);
        dns.ip.type = ESP_IPADDR_TYPE_V4;
        dns.ip.u_addr.ip4.addr = esp_ip4addr_aton(PUBLIC_DNS);
        ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_set_dns_info(s_sta_netif, ESP_NETIF_DNS_MAIN, &dns));
    }
    uint8_t offer = DHCPS_OFFER_DNS;
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_dhcps_stop(s_ap_netif));
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_dhcps_option(s_ap_netif, ESP_NETIF_OP_SET, ESP_NETIF_DOMAIN_NAME_SERVER,
                                                         &offer, sizeof(offer)));
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_set_dns_info(s_ap_netif, ESP_NETIF_DNS_MAIN, &dns));
    ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_dhcps_start(s_ap_netif));
}

// Last step of the check: print the result and look up a name.
static void check_finished(esp_ping_handle_t ping, void *context)
{
    (void)context;
    uint32_t sent = 0;                        // Pings sent.
    uint32_t received = 0;                    // Pings answered.
    uint32_t last_ms = 0;                     // Round trip of the last answer.
    (void)esp_ping_get_profile(ping, ESP_PING_PROF_REQUEST, &sent, sizeof(sent));
    (void)esp_ping_get_profile(ping, ESP_PING_PROF_REPLY, &received, sizeof(received));
    (void)esp_ping_get_profile(ping, ESP_PING_PROF_TIMEGAP, &last_ms, sizeof(last_ms));
    if (received > 0)
        ESP_LOGW(TAG, "INTERNET OK: %s answered %u of %u pings (%u ms)", CHECK_TARGET, (unsigned)received,
                 (unsigned)sent, (unsigned)last_ms);
    else
        ESP_LOGE(TAG, "NO INTERNET: %s answered none of %u pings", CHECK_TARGET, (unsigned)sent);
    (void)esp_ping_delete_session(ping);

    const struct addrinfo hints = { .ai_family = AF_INET };
    struct addrinfo *found = NULL;            // Addresses of the name.
    if (getaddrinfo(CHECK_NAME, NULL, &hints, &found) == 0 && found != NULL)
        ESP_LOGW(TAG, "DNS OK: found %s", CHECK_NAME);
    else
        ESP_LOGE(TAG, "NO DNS: could not find %s, so the receiver will not find the backend", CHECK_NAME);
    if (found != NULL)
        freeaddrinfo(found);
}

// Say once per start whether the Internet can be reached. Never stops the emitter.
static void check_internet(void)
{
    esp_ping_config_t config = ESP_PING_DEFAULT_CONFIG();
    config.count = CHECK_PINGS;
    config.task_stack_size = CHECK_STACK;
    const esp_ping_callbacks_t callbacks = { .on_ping_end = check_finished };
    esp_ping_handle_t ping = NULL;            // Deleted by check_finished.
    if (!ipaddr_aton(CHECK_TARGET, &config.target_addr) ||
        esp_ping_new_session(&config, &callbacks, &ping) != ESP_OK)
    {
        ESP_LOGE(TAG, "The Internet check could not start");
        return;
    }
    if (esp_ping_start(ping) != ESP_OK)
    {
        ESP_LOGE(TAG, "The Internet check could not start");
        (void)esp_ping_delete_session(ping);
    }
}

static void uplink_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START)
    {
        (void)esp_wifi_connect();
    }
    else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED)
    {
        wifi_event_sta_disconnected_t *event = data;
        ESP_LOGW(TAG, "Upstream %s lost (reason %d); retrying", CONFIG_EMITTER_UPLINK_SSID,
                 event != NULL ? event->reason : -1);
        (void)esp_wifi_connect();
    }
    else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP)
    {
        uint8_t primary = 0;
        wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
        ESP_ERROR_CHECK_WITHOUT_ABORT(esp_wifi_get_channel(&primary, &second));
        ESP_LOGW(TAG, "Upstream %s connected; SoftAP now on channel %u", CONFIG_EMITTER_UPLINK_SSID,
                 (unsigned)primary);
        if (primary != CONFIG_EMITTER_WIFI_CHANNEL)
            ESP_LOGW(TAG, "One radio: the SoftAP follows the upstream channel %u instead of %d, so CSI is not "
                     "recorded under the dataset's conditions", (unsigned)primary, CONFIG_EMITTER_WIFI_CHANNEL);
        offer_upstream_dns();
        ESP_ERROR_CHECK_WITHOUT_ABORT(esp_netif_set_default_netif(s_sta_netif));
        if (!s_napt_enabled)
        {
            s_napt_enabled = esp_netif_napt_enable(s_ap_netif) == ESP_OK;
            ESP_LOGW(TAG, "NAPT %s", s_napt_enabled ? "enabled" : "could not be enabled");
        }
        // Clients that joined earlier have a lease without DNS (and maybe the old channel):
        // make them reconnect so they pick up the new lease.
        ESP_ERROR_CHECK_WITHOUT_ABORT(esp_wifi_deauth_sta(0));
        if (!s_internet_checked)
        {
            s_internet_checked = true;
            check_internet();
        }
    }
}
#endif

static void start_softap(void)
{
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_t *ap_netif = esp_netif_create_default_wifi_ap();
    if (ap_netif == NULL)
        ESP_ERROR_CHECK(ESP_ERR_NO_MEM);
#if CONFIG_EMITTER_UPLINK_ENABLE
    s_ap_netif = ap_netif;
    s_sta_netif = esp_netif_create_default_wifi_sta();
    if (s_sta_netif == NULL)
        ESP_ERROR_CHECK(ESP_ERR_NO_MEM);
#endif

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

#if CONFIG_EMITTER_UPLINK_ENABLE
    wifi_config_t upstream = {0};
    size_t upstream_ssid_len = strlen(CONFIG_EMITTER_UPLINK_SSID);
    size_t upstream_password_len = strlen(CONFIG_EMITTER_UPLINK_PASSWORD);
    if (upstream_ssid_len == 0 || upstream_ssid_len > sizeof(upstream.sta.ssid) ||
        upstream_password_len > sizeof(upstream.sta.password))
    {
        ESP_ERROR_CHECK(ESP_ERR_INVALID_ARG);
    }
    memcpy(upstream.sta.ssid, CONFIG_EMITTER_UPLINK_SSID, upstream_ssid_len);
    memcpy(upstream.sta.password, CONFIG_EMITTER_UPLINK_PASSWORD, upstream_password_len);
    upstream.sta.threshold.authmode = upstream_password_len ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    upstream.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, uplink_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, uplink_event, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_APSTA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &upstream));
#else
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
#endif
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
    // default) already selects 5 GHz while the AP starts; in router mode it also keeps
    // the station on 5 GHz upstream networks.
    ESP_ERROR_CHECK(esp_wifi_set_band_mode(WIFI_BAND_MODE_5G_ONLY));
    ESP_LOGI(TAG, "SoftAP started: SSID=%s band=5 GHz channel=%d",
             CONFIG_EMITTER_WIFI_SSID, CONFIG_EMITTER_WIFI_CHANNEL);
#if CONFIG_EMITTER_UPLINK_ENABLE
    ESP_LOGW(TAG, "Router mode: joining upstream %s (5 GHz)", CONFIG_EMITTER_UPLINK_SSID);
#endif
}

void app_main(void)
{
    initialize_nvs();
    start_softap();
}
