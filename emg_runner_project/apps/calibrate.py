from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
from byb_stream import SignalReceiver, SlidingFeatureExtractor, search_rms_threshold

DURATION = 30.0
BLOCK = 5.0
CHANNEL = 0
OUTPUT = Path("calibration/calibration.json")


def main() -> None:
    receiver = SignalReceiver()
    receiver.start()
    extractor = None
    values: list[float] = []
    labels: list[int] = []
    started = time.monotonic()
    last_state = None
    print("30-second calibration: REST and GRIP alternate every 5 seconds.")
    try:
        while time.monotonic() - started < DURATION:
            elapsed = time.monotonic() - started
            state = int(elapsed // BLOCK) % 2
            name = "GRIP" if state else "REST"
            if state != last_state:
                print()
                print(f">>> {name} <<<")
                last_state = state
            packet = receiver.get(timeout=1.0)
            if (extractor is None or extractor.sample_rate != packet.sample_rate
                    or extractor.channel_count != packet.channel_count):
                extractor = SlidingFeatureExtractor(packet.sample_rate, packet.channel_count)
            if CHANNEL >= packet.channel_count:
                raise RuntimeError(f"Channel {CHANNEL} is unavailable; device has {packet.channel_count} channels")
            within_block = elapsed % BLOCK
            for feature in extractor.add(packet.samples, packet.first_sample_index):
                if 0.75 <= within_block <= 4.75:
                    values.append(float(feature.rms[CHANNEL]))
                    labels.append(state)
            print(f"\r{name:4s} {elapsed:5.1f}/{DURATION:.0f}s windows={len(values)}", end="", flush=True)
    finally:
        receiver.stop()

    result = search_rms_threshold(np.asarray(values), np.asarray(labels))
    config = {
        "version": 1, "channel": CHANNEL, "feature": "rms",
        "window_ms": 200, "hop_ms": 50, "envelope_ms": 50,
        "threshold_on": result.threshold, "threshold_off": result.threshold * 0.80,
        "minimum_active_ms": 100, "minimum_inactive_ms": 100, "refractory_ms": 400,
        "balanced_accuracy": result.balanced_accuracy,
        "sensitivity": result.sensitivity, "specificity": result.specificity,
        "created_unix": time.time(),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(config, indent=2), encoding="utf-8")
    print()
    print(f"Saved {OUTPUT}")
    print(f"threshold={result.threshold:.2f} balanced_accuracy={result.balanced_accuracy:.3f}")


if __name__ == "__main__":
    main()
