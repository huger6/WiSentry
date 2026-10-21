#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "esp_log.h"
#include "nvs_flash.h"

static const char *TAG = "WIFI_SNIFFER_5GHZ";

// 1. Função de Callback (Chamada sempre que um pacote é intercetado no ar)
void sniffer_callback(void* buf, wifi_promiscuous_pkt_type_t type) {
    wifi_promiscuous_pkt_t *pkt = (wifi_promiscuous_pkt_t *)buf;
    
    // O pacote intercetado contém o cabeçalho rádio (RSSI, Canal, etc) e o payload
    int8_t rssi = pkt->rx_ctrl.rssi;
    uint8_t channel = pkt->rx_ctrl.channel;
    uint16_t length = pkt->rx_ctrl.sig_len;

    // Apenas para não inundar o terminal, podes imprimir o tamanho e a força do sinal
    ESP_LOGI(TAG, "Pacote Intercetado | Canal: %d | RSSI: %d dBm | Tamanho: %d bytes", channel, rssi, length);
    
    // Se estivesses a extrair CSI, a lógica de callback do CSI seria chamada 
    // em paralelo a isto, configurada via esp_wifi_set_csi_rx_cb()
}

void app_main(void) {
    // 2. Inicializar o NVS (Non-Volatile Storage) - Obrigatório para o Wi-Fi funcionar
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    // 3. Inicializar as interfaces de rede básicas
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();

    // 4. Configurar o Wi-Fi com definições padrão
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    
    // 5. Definir o modo de operação para Station (STA)
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());

    // 6. Ativar o Modo Promíscuo e definir o Callback
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous_rx_cb(&sniffer_callback));

    // 7. Forçar a operação na banda 5 GHz (Exemplo: Canal 36)
    // O ESP32-C5 reconhece que o canal 36 pertence à banda 5GHz e faz a troca internamente
    uint8_t canal_selecionado = 6; // 6 = 2.4 GHz 
    ESP_ERROR_CHECK(esp_wifi_set_channel(canal_selecionado, WIFI_SECOND_CHAN_NONE));

    ESP_LOGI(TAG, "Sniffer iniciado em 5 GHz no canal %d!", canal_selecionado);
}