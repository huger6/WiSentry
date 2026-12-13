#include "fall_detector.h"

#include <math.h>
#include <string.h>

static void layout(fall_detector_t *detector, const wsm_package_t *package, fall_mode_t mode,
                   inference_arena_t *arena)
{
    csi_dsp_layout(&detector->dsp, package, arena);
    fall_model_layout(&detector->model, package, mode, arena);
    fall_alarm_layout(&detector->alarm, package, arena);
}

size_t fall_detector_arena_size(const wsm_package_t *package, fall_mode_t mode)
{
    static fall_detector_t scratch;        // Only receives NULL pointers during sizing.
    inference_arena_t arena = { NULL, 0, 0 }; // Sizing pass.
    layout(&scratch, package, mode, &arena);
    return arena.used;
}

// One processed sample from the signal path.
static void on_sample(void *context, const float *x, uint64_t t_us)
{
    fall_detector_t *detector = context;
    fall_alarm_sample(&detector->alarm, x, &detector->callbacks);
    if (!fall_model_push(&detector->model, x))
        return;
    bool gated = !fall_alarm_gate_open(&detector->alarm); // Motion gate closed: skip the GRU.
    float logit = -INFINITY;               // Window logit; -inf never votes.
    if (gated) {
        ++detector->stats.gated;
    } else {
        logit = fall_model_window_logit(&detector->model);
        ++detector->stats.windows;
    }
    if (detector->callbacks.on_window)
        detector->callbacks.on_window(detector->callbacks.context, t_us, logit, gated);
    if (fall_alarm_window(&detector->alarm, t_us, logit, gated, &detector->callbacks))
        ++detector->stats.alarms;
}

// The signal path ended a segment: nothing of the old segment may reach the next one.
static void on_break(void *context)
{
    fall_detector_t *detector = context;
    fall_model_reset(&detector->model);
    fall_alarm_break(&detector->alarm, &detector->callbacks);
}

wsm_status_t fall_detector_init(fall_detector_t *detector, const wsm_package_t *package, fall_mode_t mode,
                                void *arena, size_t arena_size, const fall_callbacks_t *callbacks)
{
    if (detector == NULL || package == NULL || arena == NULL)
        return WSM_ERR_ARGUMENT;
    if (mode == FALL_MODE_FLOAT && !package->has_float)
        return WSM_ERR_UNSUPPORTED;
    memset(detector, 0, sizeof(*detector));
    detector->package = *package;
    detector->mode = mode;
    if (callbacks)
        detector->callbacks = *callbacks;
    inference_arena_t region = { arena, arena_size, 0 }; // Real pass.
    layout(detector, &detector->package, mode, &region);
    if (inference_arena_failed(&region))
        return WSM_ERR_ARENA;
    csi_dsp_init(&detector->dsp, &detector->package, on_sample, on_break, detector);
    fall_model_init(&detector->model, &detector->package, mode);
    fall_alarm_init(&detector->alarm, &detector->package);
    return WSM_OK;
}

void fall_detector_push(fall_detector_t *detector, uint64_t t_us, const int8_t *csi, uint16_t len)
{
    csi_dsp_push(&detector->dsp, t_us, csi, len);
}

void fall_detector_tick(fall_detector_t *detector, uint64_t now_us)
{
    csi_dsp_tick(&detector->dsp, now_us);
}

void fall_detector_reset(fall_detector_t *detector)
{
    csi_dsp_break(&detector->dsp);         // Calls on_break when a segment was open.
}
