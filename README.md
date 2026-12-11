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
| Fist with the thumb straight up, for half a second | Page Up |
| Fist with the thumb straight down, for half a second | Page Down |

Page Up and Page Down are key presses, so they go to the window that has focus
(click it first), not to the window under the pointer like scrolling. Hold the
thumb pose once per press: lower your hand and do it again for another page.

Holding a pinch without moving, then opening it, does nothing.
If hand tracking is lost or you pause during a drag, the item is dropped
where the pointer is.

Settings are at the top of `finger_mouse.py`. See Tuning below.

## Tuning

Change one value at a time, then run the app again. For example, to slow the drag:

    sed -i 's/^DRAG_SPEED = [0-9.]*/DRAG_SPEED = 0.6/' finger_mouse.py

| If it feels like this | Try this |
|---|---|
| Pointer is jumpy | Lower `MAX_ALPHA` or `MIN_ALPHA` (smoother, slower to follow) |
| Pointer is too slow to follow | Raise `MAX_ALPHA` |
| Hand has to move too far | Make the `LEFT`, `RIGHT`, `TOP`, `BOTTOM` area smaller |
| Click does not register | Raise `PINCH` a little (a looser pinch counts) |
| Click fires when you did not mean it | Lower `PINCH` (a tighter pinch is needed) |
| Pinch seems to stick or flicker | Move `RELEASE` further above `PINCH` |
| Double click lands in the wrong place | Raise `DOUBLE_HOLD` |
| Scroll is too sensitive | Raise `SCROLL_STEP` |
| Scroll starts by accident | Raise `SCROLL_DELAY` |
| Pause or resume fires by accident | Raise `PAUSE_HOLD` |
| Right click fires by accident | Raise `RIGHT_HOLD` |
| Page Up or Down fires by accident | Raise `PAGE_HOLD` or `THUMB_RISE` |
| Thumbs up or down is not noticed | Lower `THUMB_RISE`, and fold all four fingers firmly |
| Drag starts by accident | Raise `DRAG_START` |
| Drag is too fast | Lower `DRAG_SPEED` |
| A quick click is treated as a drag | Raise `MAX_PINCH_TIME` |
| A finger you meant straight is not seen as straight | Lower `STRAIGHT` |
| A finger you meant folded is not seen as folded | Raise `FOLDED` |
| Open palm is not seen because of the thumb | Lower `THUMB_AWAY` |
| CPU use is too high | Lower `ACTIVE_FPS` (the pointer gets less smooth) |

`STRAIGHT`, `FOLDED` and `THUMB_AWAY` are used by every finger pose, so change them
last and try all the gestures afterwards.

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
