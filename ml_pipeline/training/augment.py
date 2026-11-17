"""Vectorized batch augmentations that run on the training device.

Each training batch gets fresh random variations, so the network learns to ignore
differences that do not change whether a window shows a fall (gain, noise, fading).
Validation, test and replay always use the original data.
"""
from __future__ import annotations

import torch
import torch.nn.functional as F

from .config import AugmentConfig


def augment_batch(x: torch.Tensor, cfg: AugmentConfig, generator: torch.Generator,
                  energy_channel: bool = False) -> torch.Tensor:
    """Augment model inputs ``x`` (B, C, L).

    - Gains model room / AGC differences.
    - Noise models receiver noise.
    - Subcarrier masking models frequency-selective fading.
    - Optional time stretch models faster or slower movements.

    With ``energy_channel`` the last channel is log(RMS): gains shift it additively
    and masking/noise skip it.
    """
    batch, _, length = x.shape
    device = x.device

    # Separate the subcarrier channels from the optional energy channel.
    signal = x[:, :-1] if energy_channel else x
    count = signal.shape[1]

    # Seeded random helpers: the same seed reproduces the same augmentations.
    def normal(*shape):
        return torch.randn(*shape, generator=generator, device=device)

    def uniform(*shape):
        return torch.rand(*shape, generator=generator, device=device)

    # 1. Gains: one log-normal factor per window, times one per subcarrier.
    log_gain = cfg.global_gain_sigma * normal(batch, 1, 1)
    gain = torch.exp(log_gain + cfg.subcarrier_gain_sigma * normal(batch, count, 1))
    signal = signal * gain

    # 2. Gaussian noise, scaled to each window's own RMS.
    if cfg.noise_fraction > 0:
        rms = signal.pow(2).mean(dim=(1, 2), keepdim=True).sqrt()
        signal = signal + cfg.noise_fraction * rms * normal(batch, count, length)

    # 3. Subcarrier masking: each window drops a random fraction (0..max) of subcarriers.
    if cfg.max_mask_fraction > 0:
        drop = uniform(batch, 1, 1) * cfg.max_mask_fraction
        signal = signal * (uniform(batch, count, 1) >= drop)

    # Re-attach the energy channel; multiplying the signal by g adds log(g) to log(RMS).
    if energy_channel:
        x = torch.cat([signal, x[:, -1:] + log_gain], dim=1)
    else:
        x = signal

    # 4. Time stretch (off by default).
    if cfg.time_stretch > 0:
        # One factor per batch keeps this a single interpolation call. The window end
        # (most recent samples) stays aligned so causal labels remain valid.
        factor = 1.0 + cfg.time_stretch * (2 * float(uniform(1)) - 1)
        new_length = max(2, round(length * factor))
        stretched = F.interpolate(x, size=new_length, mode="linear", align_corners=False)

        if stretched.shape[2] >= length:
            x = stretched[:, :, -length:]                                   # Keep the most recent samples.
        else:
            x = F.pad(stretched, (length - stretched.shape[2], 0), mode="replicate")  # Pad the past.

    return x
