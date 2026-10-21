#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "esp_log.h"
#include "nvs_flash.h"

// 1. Função de Callback de CSI
// Esta função recebe a matriz física (I e Q) extraída pelo rádio
void csi_callback(void *ctx, wifi_csi_info_t *data)
{
    // O buffer de dados (matriz complexa com amplitude e fase)
    int len = data->len;
    int8_t *csi_buf = (int8_t *)data->buf;

    // Obter o endereço MAC do emissor do pacote
    uint8_t mac[6];
    memcpy(mac, data->mac, 6);

    // Imprimir num formato CSV pronto a ser lido por Python:
    // Formato: CSI,Canal,RSSI,MAC_Address,CSI_Byte_1,CSI_Byte_2,...,CSI_Byte_N
    printf("CSI,%d,%d,%02X:%02X:%02X:%02X:%02X:%02X",
           data->rx_ctrl.channel,
           data->rx_ctrl.rssi,
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);

    // Imprimir os valores brutos (subportadoras) da matriz CSI
    for (int i = 0; i < len; i++)
    {
        printf(",%d", csi_buf[i]);
    }
    printf("\n"); // Nova linha para o próximo pacote
}

void app_main(void)
{
    // 2. Inicializar o NVS
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND)
    {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    // 3. Inicializar a Rede
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));

    // 4. Configurar e arrancar em modo Station
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());

    // 5. Ativar Modo Promíscuo (Obrigatório para capturar tráfego de terceiros)
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));

    // 6. Ativar o modo CSI
    // No ESP-IDF v6.1 e chips Wi-Fi 6 (ESP32-C5), o driver gere as máscaras de hardware internamente.
    // Basta registar a função de callback e ligar a extração.
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_callback, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true)); // Ligar a extração na antena

    // 7. Lógica de Channel Hopping (2.4 GHz e 5 GHz)
    uint8_t canais_para_ouvir[] = {6, 36}; // Canal 6 (2.4 GHz) e Canal 36 (5 GHz)
    int indice_atual = 0;

    // FreeRTOS permite usar um loop infinito com um delay não-bloqueante
    while (1)
    {
        // Mudar o canal do rádio
        esp_wifi_set_channel(canais_para_ouvir[indice_atual], WIFI_SECOND_CHAN_NONE);

        // Alternar o índice para o próximo ciclo
        indice_atual = (indice_atual + 1) % 2;

        // Fica a escutar este canal durante 2000 milissegundos (2 segundos)
        vTaskDelay(2000 / portTICK_PERIOD_MS);
    }
}