# Finger Mouse

Control the mouse with your fingers using a webcam. Built to be lightweight.
Tested on Debian 13 with XFCE (X11). It does not support Wayland.

## Setup

    uv sync --python /usr/bin/python3
    sh download_model.sh

## Run

Run from the project folder. Press Ctrl+C to quit.

    .venv/bin/python finger_mouse.py

## Gestures

| Gesture | Action |
|---|---|
| Move index finger | Move pointer |
| Quick thumb-index pinch | Left click (twice for double click) |
| Index and middle fingers up, move hand | Scroll |
| Open palm for 1 second | Pause or resume |
| Three fingers up, little finger folded, for half a second | Right click |
| Pinch, hold for 0.7 seconds, then move your hand | Drag (open to drop) |

Holding a pinch without moving, then opening it, does nothing.
If hand tracking is lost or you pause during a drag, the item is dropped
where the pointer is.

Settings such as `SCROLL_STEP` are at the top of `finger_mouse.py`.

## Troubleshooting

If your hand is not detected well, improve the lighting and check the camera view
(press q to quit):

    .venv/bin/python tools/preview.py

Optional desktop popups for pause and resume need `libnotify-bin`.

## Privacy

Camera images are processed on this computer and the app saves no video.
MediaPipe sends performance and usage metrics to Google:
https://pypi.org/project/mediapipe/

## System packages

On a fresh Debian 13 system, these may be needed:

    sudo apt install wget libgl1 libegl1 libgles2 libglib2.0-0t64 libice6 libsm6 libxext6

## Tests

    uv run ruff check .
    uv run pytest

Local tests never move your real mouse. The real-pointer test runs only in CI.
CI cannot test your camera or how well your hand is recognised, so also try
changes by hand.

## License

MIT, see [LICENSE](LICENSE). Libraries and the hand model have their own licenses.
