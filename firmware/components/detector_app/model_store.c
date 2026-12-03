#include "model_store.h"

#include <string.h>
#include "esp_check.h"
#include "esp_log.h"
#include "nvs.h"
#include "psa/crypto.h"
#include "sdkconfig.h"
#include "fall_detector.h"

#define MODEL_NVS_NAMESPACE "wisentry"        // NVS namespace shared with provisioning.
#define MODEL_NVS_UPLOADED "model_up"         // u8: 1 = run the uploaded package.
#define MODEL_PARTITION "model"               // Partition label in partitions.csv.

static const char *TAG = "model_store";       // ESP-IDF log tag for this module.

#if WISENTRY_HAS_DEFAULT_MODEL
// Emitted by the generated default_model.S (4-byte aligned .incbin of model/default_model.wsm).
extern const uint8_t wisentry_default_model_start[];
extern const uint8_t wisentry_default_model_end[];
#endif

const char *model_store_source_name(model_source_t source)
{
    switch (source) {
    case MODEL_SOURCE_DEFAULT: return "default";
    case MODEL_SOURCE_UPLOADED: return "uploaded";
    default: return "none";
    }
}

// Check the SHA-256 trailer, then parse. Data is hashed through a small RAM buffer because
// the SHA peripheral may use DMA, which cannot read flash-mapped addresses.
static esp_err_t verify(const uint8_t *data, uint32_t size, model_store_model_t *model)
{
    if (size < WSM_HEADER_SIZE + WSM_TRAILER_SIZE || size > WSM_MAX_PACKAGE_SIZE)
        return ESP_ERR_INVALID_SIZE;
    uint32_t body = size - WSM_TRAILER_SIZE; // Bytes covered by the trailer.
    uint8_t chunk[256];                    // RAM copy of the bytes being hashed.
    uint8_t digest[32];                    // Computed SHA-256.
    size_t digest_len = 0;                 // Bytes written to digest.
    psa_hash_operation_t operation = PSA_HASH_OPERATION_INIT;
    psa_status_t status = psa_hash_setup(&operation, PSA_ALG_SHA_256);
    for (uint32_t offset = 0; status == PSA_SUCCESS && offset < body;) {
        uint32_t count = body - offset < sizeof(chunk) ? body - offset : (uint32_t)sizeof(chunk);
        memcpy(chunk, data + offset, count);
        status = psa_hash_update(&operation, chunk, count);
        offset += count;
    }
    if (status == PSA_SUCCESS)
        status = psa_hash_finish(&operation, digest, sizeof(digest), &digest_len);
    else
        (void)psa_hash_abort(&operation);
    if (status != PSA_SUCCESS || digest_len != sizeof(digest)) {
        ESP_LOGW(TAG, "SHA-256 failed (PSA status %d)", (int)status);
        return ESP_FAIL;
    }
    if (memcmp(digest, data + body, sizeof(digest)) != 0)
        return ESP_ERR_INVALID_CRC;
    wsm_status_t parsed = wsm_parse(data, size, &model->package); // Structure and limits.
    if (parsed != WSM_OK) {
        ESP_LOGW(TAG, "package rejected: %s", wsm_status_name(parsed));
        return ESP_ERR_INVALID_ARG;
    }
    static const char digits[] = "0123456789abcdef"; // Lowercase hex.
    for (int i = 0; i < 8; ++i) {
        model->hash[2 * i] = digits[data[body + i] >> 4];
        model->hash[2 * i + 1] = digits[data[body + i] & 0x0F];
    }
    model->hash[16] = '\0';
    return ESP_OK;
}

static bool uploaded_selected(void)
{
    nvs_handle_t handle;                   // Read-only NVS handle.
    uint8_t selected = 0;                  // NVS flag value.
    if (nvs_open(MODEL_NVS_NAMESPACE, NVS_READONLY, &handle) != ESP_OK)
        return false;
    (void)nvs_get_u8(handle, MODEL_NVS_UPLOADED, &selected);
    nvs_close(handle);
    return selected == 1;
}

esp_err_t model_store_load_uploaded(model_store_model_t *model)
{
    memset(model, 0, sizeof(*model));
    const esp_partition_t *partition = esp_partition_find_first(
        ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_UNDEFINED, MODEL_PARTITION);
    if (partition == NULL)
        return ESP_ERR_NOT_FOUND;
    uint8_t header[WSM_HEADER_SIZE];       // Package header, read before mapping.
    ESP_RETURN_ON_ERROR(esp_partition_read(partition, 0, header, sizeof(header)), TAG, "header read failed");
    uint32_t size = wsm_read_u32(header + 8); // total_size.
    if (size < WSM_HEADER_SIZE + WSM_TRAILER_SIZE || size > partition->size || size > WSM_MAX_PACKAGE_SIZE)
        return ESP_ERR_INVALID_SIZE;
    const void *mapped = NULL;             // Package in the data address space.
    esp_partition_mmap_handle_t handle;    // Mapping to release on failure.
    ESP_RETURN_ON_ERROR(esp_partition_mmap(partition, 0, size, ESP_PARTITION_MMAP_DATA, &mapped, &handle),
                        TAG, "mmap failed");
    esp_err_t err = verify(mapped, size, model);
    if (err != ESP_OK) {
        esp_partition_munmap(handle);
        return err;
    }
    model->mapped = true;
    model->mmap = handle;
    model->source = MODEL_SOURCE_UPLOADED;
    return ESP_OK;
}

esp_err_t model_store_load(model_store_model_t *model)
{
    memset(model, 0, sizeof(*model));
    if (uploaded_selected()) {
        esp_err_t err = model_store_load_uploaded(model);
        if (err == ESP_OK)
            return ESP_OK;
        ESP_LOGW(TAG, "uploaded model unusable (%s); using the default", esp_err_to_name(err));
        memset(model, 0, sizeof(*model));
    }
#if WISENTRY_HAS_DEFAULT_MODEL
    uint32_t size = (uint32_t)(wisentry_default_model_end - wisentry_default_model_start); // Embedded bytes.
    esp_err_t err = verify(wisentry_default_model_start, size, model);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "default model unusable (%s)", esp_err_to_name(err));
        return err;
    }
    model->source = MODEL_SOURCE_DEFAULT;
    return ESP_OK;
#else
    return ESP_ERR_NOT_FOUND;
#endif
}

bool model_store_can_run(const model_store_model_t *model)
{
#if CONFIG_WISENTRY_INFERENCE_ENABLE
    return model->package.csi_len <= CONFIG_WISENTRY_INFERENCE_MAX_CSI_LEN &&
           fall_detector_arena_size(&model->package, FALL_MODE_INT) <= CONFIG_WISENTRY_MODEL_MAX_ARENA;
#else
    (void)model;
    return false;
#endif
}

esp_err_t model_store_select_uploaded(bool uploaded)
{
    nvs_handle_t handle;                   // Read-write NVS handle.
    esp_err_t err = nvs_open(MODEL_NVS_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK)
        return err;
    err = nvs_set_u8(handle, MODEL_NVS_UPLOADED, uploaded ? 1 : 0);
    if (err == ESP_OK)
        err = nvs_commit(handle);
    nvs_close(handle);
    return err;
}

void model_store_release(model_store_model_t *model)
{
    if (model->mapped)
        esp_partition_munmap(model->mmap);
    memset(model, 0, sizeof(*model));
}
