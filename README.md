# Finger Mouse

Control the mouse with your fingers using a webcam. Built to be lightweight.
Tested on Debian 13 with Xfce 4.20.1 (X11). It does not support Wayland.

## Setup

    uv sync --python /usr/bin/python3
    sh download_model.sh

## Run

Run from the project folder. Press Ctrl+C to quit.

    .venv/bin/python finger_mouse.py

## Start and stop without a terminal

`tools/toggle.sh` turns the finger mouse on if it is off, and off if it is on. The
camera is only on while the app runs. You can use it from a terminal, from the
applications menu, or with a keyboard shortcut. Tested on Debian 13 with Xfce 4.20.1:
`xfce4-about --version` prints `xfce4-about 4.20.1 (Xfce 4.20)` there. Other Xfce
versions are not tested. To see yours, run that command in a terminal.

From a terminal, in the project folder:

    sh tools/toggle.sh

Run it again to stop. A popup says "Finger mouse on" or "Finger mouse off", and the
"off" popup shows the average CPU and peak RAM of that run.

### Step 1: add it to the applications menu

In the terminal, in the project folder, run:

    sh tools/toggle.sh --install

Then open the **Applications** menu (top left), go to **Accessories**, and look for
**Finger Mouse (start or stop)**. Click it to turn the finger mouse on, and click it
again to turn it off.

### Step 2: find the full path to the script (for the shortcut)

A shortcut needs the full path, so find it once:

1. Open the `finger-mouse` folder in your file manager. Right-click an empty space in
   the folder and choose **Open Terminal Here**.
2. In the terminal type `pwd` and press Enter. It prints the full path of the
   folder, for example `/home/alex/finger-mouse`. Yours will be different.
3. Add `/tools/toggle.sh` to the end and put `sh ` in front. With the example
   above the command is `sh /home/alex/finger-mouse/tools/toggle.sh`.

To get the whole command ready to copy, type this in the same terminal and copy the
line it prints:

    echo "sh \"$(pwd)/tools/toggle.sh\""

The quotes keep it working if a folder name has spaces in it.

### Step 3: add a keyboard shortcut

1. Open the **Applications** menu (top left), choose **Settings**, then **Keyboard**.
   (Or press Alt+F2, type `xfce4-keyboard-settings` and press Enter.)
2. Open the **Application Shortcuts** tab and click **Add**. A "Shortcut Command"
   box opens.
3. In the **Command** box, paste the command from Step 2, for example
   `sh /home/alex/finger-mouse/tools/toggle.sh`, and click **OK**.
4. A new box asks you to press the keys. Press the combination you want. For
   example `Ctrl+Alt+Shift+M` worked in testing. Pick one that is not already in the
   list on that tab.
5. Try it. Press the shortcut once to turn the finger mouse on and again to turn it
   off. To change or remove it later, select it in the same tab and use **Edit** or
   **Remove**.

### Good to know

- Popups need `notify-send`. On Debian: `sudo apt install libnotify-bin`. Without it
  the app still starts and stops, but you see no popup.
- If it does not start, look at `finger-mouse.log` in your runtime folder (usually
  `/run/user/1000`). The last line of that file after a stop is the average CPU and
  peak RAM.
- The script only knows about copies it started itself. If you started the app in a
  terminal, stop it there with Ctrl+C.
- Other desktops (GNOME, KDE and others) are not tested. The menu entry uses the
  standard format, so it should appear there too. Each desktop has its own keyboard
  shortcut settings: add the same command from Step 2 there.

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
