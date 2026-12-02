# BYB EMG Runner

Spike Recorder modified UDP stream (`BYB1`) receiver, waveform viewer, calibration tool, and EMG-controlled runner game.

## Setup

```powershell
cd emg_runner_project
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Start the modified Spike Recorder first or before data is needed. UDP must be sent to `127.0.0.1:5000`.

## 1. Waveform viewer

```powershell
python -m apps.waveform_viewer
```

Shows the Spike Recorder output, offset-removed waveform, rectified 50 ms moving average envelope, and RMS/MAV/VAR/WL.

## 2. Calibration

```powershell
python -m apps.calibrate
```

For 30 seconds, alternate REST and GRIP every 5 seconds. The first 0.75 s and last 0.25 s of each block are excluded. A balanced-accuracy grid search selects the RMS threshold and writes `calibration/calibration.json`.

## 3. Game

```powershell
python -m apps.runner_game
```

A rest-to-grip transition jumps. Space also jumps. After game over, Space restarts.

## Processing

- Feature window: 200 ms
- Hop: 50 ms
- Features: RMS, MAV, variance, waveform length
- Envelope: offset removal, full-wave rectification, 50 ms moving average
- Detection: RMS hysteresis, 2-frame confirmation, 400 ms refractory period

## Notes

- Default detection channel is channel 0.
- Re-run calibration after changing device, electrode placement, gain, or Spike Recorder filters.
- This is for experimentation and education, not medical diagnosis.
