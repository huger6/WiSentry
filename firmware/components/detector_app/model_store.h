#pragma once

// Chooses and validates the model package the receiver runs (docs/model_package.md): the
// package uploaded into the `model` partition when one is stored and valid, otherwise the
// default package embedded in the application image. Every package is checked against
// its SHA-256 trailer and then parsed; the parsed description points into flash.

#include <stdbool.h>
#include "esp_err.h"
#include "esp_partition.h"
#include "model_package.h"

typedef enum {
    MODEL_SOURCE_NONE = 0,
    MODEL_SOURCE_DEFAULT = 1,              // Embedded in the application image.
    MODEL_SOURCE_UPLOADED = 2,             // Stored in the `model` partition.
} model_source_t;

typedef struct {
    wsm_package_t package;                 // Parsed package; points into flash.
    model_source_t source;                 // Where the package came from.
    char hash[17];                         // First 8 bytes of the SHA-256 trailer, in hex.
    bool mapped;                           // `mmap` holds a mapping of the uploaded package.
    esp_partition_mmap_handle_t mmap;      // Mapping kept while the package is in use.
} model_store_model_t;

// Load the uploaded package when the NVS flag selects it and it validates; otherwise the
// embedded default. Returns ESP_ERR_NOT_FOUND when neither is usable.
esp_err_t model_store_load(model_store_model_t *model);

// Release a package returned by model_store_load (unmaps the uploaded partition).
void model_store_release(model_store_model_t *model);

// Load and check the uploaded package whatever the NVS flag says, for example right after
// an upload. Release it afterwards.
esp_err_t model_store_load_uploaded(model_store_model_t *model);

// True when this firmware can run the package: its frames and working memory fit.
bool model_store_can_run(const model_store_model_t *model);

// Run the uploaded package (true) or the embedded default (false) from the next boot on.
esp_err_t model_store_select_uploaded(bool uploaded);

const char *model_store_source_name(model_source_t source);
