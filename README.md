# Gesture Control

Control your PC using hand gestures via webcam.

## Requirements

- Python 3.8+
- Webcam
- Windows OS (required for volume control)

## Installation

```bash
pip install opencv-python mediapipe pyautogui pycaw comtypes
```

## Run

```bash
python gesture_control.py
```

Press `ESC` to exit.

## Gestures

| Gesture | Action |
|---|---|
| Fist | Pause all controls |
| Index finger up (no pinch) | Move mouse |
| Index + thumb pinch (moving) | Scroll |
| Index up + thumb spread, rotate | Volume control |
| Thumb + index pinch (while moving) | Drag |
| Thumb + middle finger pinch | Right click |
