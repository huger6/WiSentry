#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "esp_log.h"
#include "nvs_flash.h"

// Tamanho máximo da fila (quantos pacotes aguenta em buffer antes de descartar)
#define CSI_QUEUE_SIZE 50

// Estrutura do "pacote" que viaja na fila
typedef struct
{
    uint16_t channel;
    uint16_t len;
    int8_t *csi_data; // Ponteiro dinâmico para a matriz I/Q
} csi_item_t;

// Variável global para a fila
QueueHandle_t csi_queue;

// 1. O Produtor (Executa ultra-rápido, não bloqueia o rádio)
void csi_callback(void *ctx, wifi_csi_info_t *data)
{
    csi_item_t item;
    item.channel = data->rx_ctrl.channel;
    item.len = data->len;

    // Aloca memória dinamicamente apenas para os bytes deste pacote específico
    item.csi_data = (int8_t *)malloc(data->len);

    if (item.csi_data != NULL)
    {
        // Copia a matriz bruta
        memcpy(item.csi_data, data->buf, data->len);

        // Envia a estrutura para a fila. Se a fila estiver cheia (timeout de 0 ticks), descarta.
        if (xQueueSend(csi_queue, &item, 0) != pdTRUE)
        {
            // Prevenção de memory leak: liberta a memória se não conseguiu enfiar na fila
            free(item.csi_data);
        }
    }
}

// 2. O Consumidor (A nossa "Thread" dedicada à porta série)
void csi_process_task(void *pvParameters)
{
    csi_item_t item;

    while (1)
    {
        // Bloqueia e espera indefinidamente (portMAX_DELAY) até chegar um pacote na fila
        if (xQueueReceive(csi_queue, &item, portMAX_DELAY) == pdTRUE)
        {

            // Processa o printf pesado com todo o tempo do mundo
            printf("CSI,%d", item.channel);
            for (int i = 0; i < item.len; i++)
            {
                printf(",%d", item.csi_data[i]);
            }
            printf("\n");

            // CRÍTICO: Libertar a memória alocada pelo produtor após o uso
            free(item.csi_data);
        }
    }
}

void app_main(void)
{
    // Inicialização NVS
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND)
    {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_start());

    // Criar a fila no FreeRTOS (50 espaços x tamanho da struct)
    csi_queue = xQueueCreate(CSI_QUEUE_SIZE, sizeof(csi_item_t));

    // Criar a Task consumidora
    // 4096 é o tamanho da stack. A prioridade é 5 (intermédia).
    xTaskCreate(csi_process_task, "csi_task", 4096, NULL, 5, NULL);

    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));

    // Fixar permanentemente no Canal 36 (5 GHz)
    ESP_ERROR_CHECK(esp_wifi_set_channel(36, WIFI_SECOND_CHAN_NONE));

    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_callback, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));

    // O loop principal pode agora morrer tranquilamente, o RTOS mantém a task viva
    vTaskDelete(NULL);
}