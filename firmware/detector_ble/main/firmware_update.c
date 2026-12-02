#include "firmware_update.h"

#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "esp_app_desc.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_partition.h"
#include "esp_timer.h"

// Offsets inside an application image: image header (24 bytes), header of the first segment
// (8 bytes), then esp_app_desc_t.
#define IMAGE_MAGIC 0xE9u
#define APP_DESCRIPTION_OFFSET 32u
#define PROJECT_OFFSET (APP_DESCRIPTION_OFFSET + offsetof(esp_app_desc_t, project_name))
#define PROJECT_SIZE sizeof(((esp_app_desc_t *)0)->project_name)

static const char *TAG = "firmware_update";   // ESP-IDF log tag for this module.
static const esp_partition_t *s_target;       // Slot being written, or NULL.
static esp_ota_handle_t s_handle;             // Update in progress.
static esp_timer_handle_t s_confirm_timer;    // Fires when the new firmware proved stable.

uint32_t firmware_update_max_size(void)
{
    const esp_partition_t *slot = esp_ota_get_next_update_partition(NULL);
    return slot != NULL ? slot->size : 0;
}

prov_status_t firmware_update_begin(void)
{
    firmware_confirm();                       // ESP-IDF refuses updates from an unconfirmed firmware.
    s_target = esp_ota_get_next_update_partition(NULL);
    if (s_target == NULL)
        return PROV_STATUS_NOT_ALLOWED;
    // Sequential writes: each flash sector is erased when the upload reaches it.
    esp_err_t err = esp_ota_begin(s_target, OTA_WITH_SEQUENTIAL_WRITES, &s_handle);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "begin failed: %s", esp_err_to_name(err));
        s_target = NULL;
        return PROV_STATUS_STORAGE_ERROR;
    }
    return PROV_STATUS_OK;
}

// True when the image's project name is the running firmware's.
static bool same_project(const char *name)
{
    const esp_app_desc_t *running = esp_app_get_description();
    return strncmp(name, running->project_name, PROJECT_SIZE) == 0;
}

prov_status_t firmware_update_write(uint32_t offset, const uint8_t *data, size_t length)
{
    if (s_target == NULL)
        return PROV_STATUS_NOT_ALLOWED;
    if (offset == 0) {                        // Refuse a wrong file before spending minutes on it.
        if (data[0] != IMAGE_MAGIC)
            return PROV_STATUS_BAD_PACKAGE;
        if (length >= PROJECT_OFFSET + PROJECT_SIZE && !same_project((const char *)data + PROJECT_OFFSET))
            return PROV_STATUS_INCOMPATIBLE;
    }
    esp_err_t err = esp_ota_write(s_handle, data, length);
    if (err != ESP_OK)
        ESP_LOGE(TAG, "write at %lu failed: %s", (unsigned long)offset, esp_err_to_name(err));
    return err == ESP_OK ? PROV_STATUS_OK : PROV_STATUS_STORAGE_ERROR;
}

prov_status_t firmware_update_finish(char *version, size_t size)
{
    if (s_target == NULL)
        return PROV_STATUS_NOT_ALLOWED;
    const esp_partition_t *target = s_target; // Kept for the checks below.
    s_target = NULL;                          // esp_ota_end releases the update, whatever it returns.
    esp_err_t err = esp_ota_end(s_handle);    // Checks the chip, the checksum and the SHA-256.
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "image refused: %s", esp_err_to_name(err));
        return PROV_STATUS_BAD_PACKAGE;
    }
    esp_app_desc_t description;               // Description inside the new image.
    if (esp_ota_get_partition_description(target, &description) != ESP_OK)
        return PROV_STATUS_BAD_PACKAGE;
    if (!same_project(description.project_name))
        return PROV_STATUS_INCOMPATIBLE;
    err = esp_ota_set_boot_partition(target);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "cannot select the new firmware: %s", esp_err_to_name(err));
        return PROV_STATUS_STORAGE_ERROR;
    }
    snprintf(version, size, "%.*s", (int)sizeof(description.version), description.version);
    ESP_LOGW(TAG, "installed %s in %s; it runs after the restart", version, target->label);
    return PROV_STATUS_OK;
}

void firmware_update_abort(void)
{
    if (s_target == NULL)
        return;
    (void)esp_ota_abort(s_handle);
    s_target = NULL;
}

void firmware_confirm(void)
{
    esp_ota_img_states_t state;               // Pending only right after an update.
    const esp_partition_t *running = esp_ota_get_running_partition();
    if (running == NULL || esp_ota_get_state_partition(running, &state) != ESP_OK ||
        state != ESP_OTA_IMG_PENDING_VERIFY)
        return;
    if (esp_ota_mark_app_valid_cancel_rollback() == ESP_OK)
        ESP_LOGW(TAG, "this firmware works: it is now permanent");
}

static void on_confirm_timer(void *argument)
{
    (void)argument;
    firmware_confirm();
}

void firmware_confirm_after(uint32_t seconds)
{
    const esp_timer_create_args_t arguments = { .callback = on_confirm_timer, .name = "confirm_fw" };
    if (esp_timer_create(&arguments, &s_confirm_timer) == ESP_OK)
        (void)esp_timer_start_once(s_confirm_timer, (uint64_t)seconds * 1000000u);
}
