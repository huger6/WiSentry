#pragma once

// Bump allocator over one caller-provided buffer. Inference state is laid out once, when a
// model is loaded, so the hot path never allocates. With `base == NULL` the allocator only
// counts bytes: running the same layout code twice gives the exact arena size first and
// the real pointers second.

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t *base;                         // Arena start, or NULL for a sizing pass.
    size_t size;                           // Arena capacity in bytes.
    size_t used;                           // Bytes handed out so far, including alignment.
} inference_arena_t;

// Returns 8-byte aligned memory, or NULL during a sizing pass or when the arena is full.
static inline void *inference_arena_alloc(inference_arena_t *arena, size_t bytes)
{
    size_t start = (arena->used + 7u) & ~(size_t)7u; // 8-byte alignment fits every element type.
    arena->used = start + bytes;
    if (arena->base == NULL || arena->used > arena->size)
        return NULL;
    return arena->base + start;
}

// True once the real pass has run out of space (always false while sizing).
static inline bool inference_arena_failed(const inference_arena_t *arena)
{
    return arena->base != NULL && arena->used > arena->size;
}
