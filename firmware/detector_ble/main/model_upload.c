#include "model_upload.h"

#include <stdio.h>
#include <string.h>
#include "esp_log.h"
#include "esp_partition.h"
#include "model_store.h"
#include "wsm_format.h"

static const char *TAG = "model_upload";      // ESP-IDF log tag for this module.
static const esp_partition_t *s_partition;    // `model` partition, or NULL.
static uint32_t s_erased;                     // Bytes erased since the upload started.

static const esp_partition_t *find_partition(void)
{
    if (s_partition == NULL)
        s_partition = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_UNDEFINED, "model");
    return s_partition;
}

uint32_t model_upload_max_size(void)
{
    const esp_partition_t *partition = find_partition();
    if (partition == NULL)
        return 0;
    return partition->size < WSM_MAX_PACKAGE_SIZE ? partition->size : WSM_MAX_PACKAGE_SIZE;
}

prov_status_t model_upload_begin(void)
{
    if (find_partition() == NULL)
        return PROV_STATUS_NOT_ALLOWED;
    // From here until the upload succeeds, the built-in model is the one that runs.
    if (model_store_select_uploaded(false) != ESP_OK)
        return PROV_STATUS_STORAGE_ERROR;
    s_erased = 0;
    return PROV_STATUS_OK;
}

prov_status_t model_upload_write(uint32_t offset, const uint8_t *data, size_t length)
{
    static const uint8_t magic[] = { WSM_MAGIC_0, WSM_MAGIC_1, WSM_MAGIC_2, WSM_MAGIC_3 };
    if (offset == 0 && (length < sizeof(magic) || memcmp(data, magic, sizeof(magic)) != 0))
        return PROV_STATUS_BAD_PACKAGE;       // Not a model package.
    while (s_erased < offset + length) {      // One flash sector at a time, when it is reached.
        if (esp_partition_erase_range(s_partition, s_erased, s_partition->erase_size) != ESP_OK)
            return PROV_STATUS_STORAGE_ERROR;
        s_erased += s_partition->erase_size;
    }
    return esp_partition_write(s_partition, offset, data, length) == ESP_OK ? PROV_STATUS_OK
                                                                            : PROV_STATUS_STORAGE_ERROR;
}

prov_status_t model_upload_finish(char *id, size_t size)
{
    model_store_model_t model;                // Package read back from flash.
    esp_err_t err = model_store_load_uploaded(&model); // Its own SHA-256, then every parser rule.
    if (err != ESP_OK) {
        ESP_LOGW(TAG, "package refused: %s", esp_err_to_name(err));
        return PROV_STATUS_BAD_PACKAGE;
    }
    prov_status_t status = model_store_can_run(&model) ? PROV_STATUS_OK : PROV_STATUS_INCOMPATIBLE;
    if (status == PROV_STATUS_OK) {
        snprintf(id, size, "%s", model.package.model_id);
        if (model_store_select_uploaded(true) != ESP_OK)
            status = PROV_STATUS_STORAGE_ERROR;
    }
    model_store_release(&model);
    return status;
}

prov_status_t model_upload_use_default(void)
{
    return model_store_select_uploaded(false) == ESP_OK ? PROV_STATUS_OK : PROV_STATUS_STORAGE_ERROR;
}
