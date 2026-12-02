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

@dataclass(frozen=True)
class ThresholdResult:
    threshold: float
    balanced_accuracy: float
    sensitivity: float
    specificity: float

def remove_offset(samples: np.ndarray) -> np.ndarray:
    x = np.asarray(samples, dtype=np.float64)
    return x - np.mean(x, axis=0, keepdims=True)

def moving_average(samples: np.ndarray, window_samples: int) -> np.ndarray:
    x = np.asarray(samples, dtype=np.float64)
    if window_samples <= 1: return x.copy()
    if len(x) < window_samples: return np.empty((0, x.shape[1]))
    c = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, axis=0)])
    return (c[window_samples:] - c[:-window_samples]) / window_samples

def calculate_features(window: np.ndarray):
    x = remove_offset(window)
    return (np.sqrt(np.mean(x*x, axis=0)), np.mean(np.abs(x), axis=0),
            np.var(x, axis=0), np.sum(np.abs(np.diff(x, axis=0)), axis=0))

class SignalPipeline:
    def __init__(self, sample_rate: int, channel_count: int, envelope_ms: float = 50.0):
        self.sample_rate = sample_rate
        self.channel_count = channel_count
        self.envelope_samples = max(1, round(sample_rate * envelope_ms / 1000.0))
        self._tail = np.empty((0, channel_count), dtype=np.float64)

    def transform(self, samples: np.ndarray):
        x = np.asarray(samples, dtype=np.float64)
        centered = remove_offset(x)
        rectified = np.abs(centered)
        combined = np.vstack([self._tail, rectified])
        envelope = moving_average(combined, self.envelope_samples)
        tail_count = max(0, self.envelope_samples - 1)
        self._tail = combined[-tail_count:].copy() if tail_count else np.empty((0, self.channel_count))
        if len(envelope) > len(x): envelope = envelope[-len(x):]
        return centered, rectified, envelope

class SlidingFeatureExtractor:
    def __init__(self, sample_rate: int, channel_count: int, window_ms=200.0, hop_ms=50.0):
        self.sample_rate, self.channel_count = sample_rate, channel_count
        self.window_samples = max(1, round(sample_rate * window_ms / 1000.0))
        self.hop_samples = max(1, round(sample_rate * hop_ms / 1000.0))
        self.reset()

    def reset(self):
        self._buffer = np.empty((0, self.channel_count), dtype=np.float64)
        self._first = None

    def add(self, samples: np.ndarray, first_sample_index: int) -> list[FeatureFrame]:
        x = np.asarray(samples, dtype=np.float64)
        if x.ndim != 2 or x.shape[1] != self.channel_count:
            raise ValueError("Unexpected sample shape")
        expected = None if self._first is None else self._first + len(self._buffer)
        if expected is not None and first_sample_index != expected:
            self.reset()
        if self._first is None: self._first = int(first_sample_index)
        self._buffer = np.vstack([self._buffer, x])
        output = []
        while len(self._buffer) >= self.window_samples:
            window = self._buffer[:self.window_samples]
            rms, mav, var, wl = calculate_features(window)
            first = int(self._first)
            output.append(FeatureFrame(first, (first + self.window_samples/2)/self.sample_rate,
                                       rms, mav, var, wl))
            self._buffer = self._buffer[self.hop_samples:]
            self._first += self.hop_samples
        return output

def search_rms_threshold(values: np.ndarray, labels: np.ndarray, grid_size=1000) -> ThresholdResult:
    values = np.asarray(values, float); labels = np.asarray(labels, np.int8)
    if len(values) != len(labels) or not np.any(labels == 0) or not np.any(labels == 1):
        raise ValueError("Both rest and grip samples are required")
    best = None
    for threshold in np.linspace(values.min(), values.max(), grid_size):
        p = values >= threshold
        tp=np.sum(p & (labels==1)); fn=np.sum(~p & (labels==1))
        tn=np.sum(~p & (labels==0)); fp=np.sum(p & (labels==0))
        sensitivity=tp/max(1,tp+fn); specificity=tn/max(1,tn+fp)
        result=ThresholdResult(float(threshold), float((sensitivity+specificity)/2),
                               float(sensitivity), float(specificity))
        if best is None or result.balanced_accuracy > best.balanced_accuracy: best=result
    return best

class GripDetector:
    def __init__(self, threshold_on: float, threshold_off: float,
                 minimum_on_frames=2, minimum_off_frames=2, refractory_frames=8):
        if threshold_off >= threshold_on: raise ValueError("off threshold must be below on threshold")
        self.threshold_on, self.threshold_off = threshold_on, threshold_off
        self.minimum_on_frames, self.minimum_off_frames = minimum_on_frames, minimum_off_frames
        self.refractory_frames = refractory_frames
        self.active=False; self._on=0; self._off=0; self._refractory=0

    def update(self, value: float):
        rising=False
        if self._refractory > 0: self._refractory -= 1
        if not self.active:
            self._off=0; self._on = self._on + 1 if value >= self.threshold_on else 0
            if self._on >= self.minimum_on_frames and self._refractory == 0:
                self.active=True; self._on=0; self._refractory=self.refractory_frames; rising=True
        else:
            self._on=0; self._off = self._off + 1 if value <= self.threshold_off else 0
            if self._off >= self.minimum_off_frames:
                self.active=False; self._off=0
        return self.active, rising
