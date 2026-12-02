from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class FeatureFrame:
    first_sample_index: int
    center_time_seconds: float
    rms: np.ndarray
    mav: np.ndarray
    variance: np.ndarray
    waveform_length: np.ndarray


def remove_offset(
    samples: np.ndarray,
) -> np.ndarray:
    data = np.asarray(samples, dtype=np.float64)

    return data - np.mean(
        data,
        axis=0,
        keepdims=True,
    )


def full_wave_rectify(
    samples: np.ndarray,
) -> np.ndarray:
    return np.abs(samples)


def moving_average(
    samples: np.ndarray,
    window_samples: int,
) -> np.ndarray:
    if window_samples <= 1:
        return samples.copy()

    if len(samples) < window_samples:
        return np.empty(
            (0, samples.shape[1]),
            dtype=np.float64,
        )

    cumulative = np.cumsum(
        samples,
        axis=0,
        dtype=np.float64,
    )

    cumulative = np.vstack(
        [
            np.zeros(
                (1, samples.shape[1]),
                dtype=np.float64,
            ),
            cumulative,
        ]
    )

    return (
        cumulative[window_samples:] -
        cumulative[:-window_samples]
    ) / window_samples


def calculate_features(
    window: np.ndarray,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    centered = remove_offset(window)

    rms = np.sqrt(
        np.mean(centered ** 2, axis=0)
    )

    mav = np.mean(
        np.abs(centered),
        axis=0,
    )

    variance = np.var(
        centered,
        axis=0,
        ddof=0,
    )

    waveform_length = np.sum(
        np.abs(np.diff(centered, axis=0)),
        axis=0,
    )

    return rms, mav, variance, waveform_length