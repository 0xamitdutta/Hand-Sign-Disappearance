# Itachi Clone Exit (Virtual Camera)

A Python virtual camera script for video calls (Google Meet, Zoom, etc.) that detects a two-handed "clone seal" gesture via MediaPipe Hands and triggers an Itachi-style crow genjutsu exit, leaving an empty room on your camera feed.

![Clone Seal Hand Sign](assets/clone_seal.jpg)

## How It Works

1. Captures your webcam feed (`1920x1080`) and streams it to a virtual camera via `pyvirtualcam`.
2. Runs MediaPipe Hands to detect two hands with index and middle fingers extended, ring and pinky fingers curled, and both hands crossed within `CROSS_THRESHOLD`.
3. When the seal is held for `HOLD_DURATION` (`0.5s`), it plays `itachi_exit.mp3`, crossfades from your last frame to `empty_room.jpg` (or a black frame if not captured yet) while overlaying `crows_green.mp4` with green-screen keying, and holds the empty room feed until you quit.

## Prerequisites

- Python 3.11+
- A virtual camera driver supported by [`pyvirtualcam`](https://github.com/letmaik/pyvirtualcam) (for example, OBS Studio's Virtual Camera on macOS/Windows, or `v4l2loopback` on Linux).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

1. Start your virtual camera (or ensure OBS Virtual Camera is available) and select it as your camera in Google Meet.
2. Run the script:
   ```bash
   python itachi_clone_exit.py
   ```
3. Click the **`Itachi Exit Preview (Press q to quit)`** window to use keyboard controls:
   - **`b`** — Step out of frame and press `b` to save your empty room snapshot (`empty_room.jpg`).
   - **`q`** — Quit the preview and stop the virtual camera.
4. Hold the two-hand clone seal for `0.5` seconds to trigger the exit.

## Configuration

Edit the constants at the top of `itachi_clone_exit.py`:

| Setting | Default | Description |
| --- | --- | --- |
| `CAMERA_INDEX` | `2` | Webcam device index (try `0` if your default camera is different) |
| `SOUND_FILE` | `"itachi_exit.mp3"` | Audio clip played on trigger |
| `CROW_VIDEO_FILE` | `"crows_green.mp4"` | Green-screen crow overlay video |
| `BG_IMAGE_FILE` | `"empty_room.jpg"` | Empty room background snapshot |
| `HOLD_DURATION` | `0.5` | Seconds to hold the seal before triggering |
| `CROSS_THRESHOLD` | `0.22` | Normalized distance threshold for crossed hands |
