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

The pictures show your hand as you see it from your own side. Either hand works.
They are drawn by `tools/gesture_images.py`, so they are easy to correct if one is
wrong.

For best results, use good lighting and keep your hand about 25 to 32 cm from the
camera, roughly half an arm's length for an adult. Recognition is more reliable under
those conditions. These figures come from testing, so treat them as a guide and not a
hard limit.

| Gesture | Action |
|---|---|
| Move index finger, thumb away | Move pointer |
| Quick thumb-index pinch | Left click (twice for double click) |
| Index and middle fingers up, move hand | Scroll |
| Open palm for 1 second | Pause or resume |
| Three fingers up, little finger folded, for half a second | Right click |
| Pinch, hold for 0.7 seconds, then move your hand | Drag (open to drop) |
| Fist with the thumb straight up, for half a second | Page Up |
| Fist with the thumb straight down, for half a second | Page Down |
| Fist with the thumb pointing out to your left, for half a second | Back (Alt+Left) |
| Fist with the thumb pointing out to your right, for half a second | Forward (Alt+Right) |
| Pinky up, then open palm, then lean your hand | Zoom (see below) |

### Pointer and clicks: thumb and index finger

The app watches the gap between your thumb tip and your index fingertip. It measures
the gap against the size of your hand, so the distances here are rough.

| Move | Hold still | Click | Drag and drop |
|:-:|:-:|:-:|:-:|
| <img src="docs/images/move.svg" width="170" alt="Index finger up, thumb far away"> | <img src="docs/images/hold-still.svg" width="170" alt="Thumb a little closer to the index finger"> | <img src="docs/images/click.svg" width="170" alt="Thumb and index finger touching"> | <img src="docs/images/drag.svg" width="170" alt="Thumb and index touching, hand moving"> |
| Thumb away from the index finger. The pointer follows the fingertip. | Thumb comes closer (about 3.5 cm). The pointer stops moving, so the click does not push it. | Touch (1 cm or less) and let go quickly. Twice quickly is a double click. | Touch, hold for 0.7 seconds, then move your hand. Open your fingers to drop. |

Holding a pinch without moving, then opening it, does nothing.
If hand tracking is lost or you pause during a drag, the item is dropped
where the pointer is.

### Scroll, right click, pause, page keys, back and forward

| Scroll | Right click | Pause or resume | Page Up | Page Down |
|:-:|:-:|:-:|:-:|:-:|
| <img src="docs/images/scroll.svg" width="140" alt="Index and middle fingers up"> | <img src="docs/images/right-click.svg" width="140" alt="Three fingers up"> | <img src="docs/images/pause.svg" width="140" alt="Open palm"> | <img src="docs/images/page-up.svg" width="140" alt="Fist with thumb up"> | <img src="docs/images/page-down.svg" width="140" alt="Fist with thumb down"> |

- **Scroll:** move your hand up or down. In testing, the two fingers were recognised
  better when tilted slightly towards the screen.
- **Page Up and Page Down** are key presses, so they go to the window that has focus
  (click it first), not to the window under the pointer like scrolling. Hold the
  thumb pose once per press: lower your hand and do it again for another page.

| Back | Forward |
|:-:|:-:|
| <img src="docs/images/back.svg" width="140" alt="Fist with the thumb pointing out to the left"> | <img src="docs/images/forward.svg" width="140" alt="Fist with the thumb pointing out to the right"> |
| Fist, thumb out to **your left**, for half a second. | Fist, thumb out to **your right**, for half a second. |

- **Aim first, then raise the fingers.** Making a right-click, scroll or zoom pose
  shifts your hand a little before the app sees the pose, which could move the
  pointer off its target. So when one of those poses is recognised, the pointer goes
  back once to where it was 0.3 seconds earlier and then stays still. If the pointer
  was already resting, nothing changes. This is `ROLLBACK` in `finger_mouse.py`
  (`0` turns it off).
- **Back and Forward** send Alt+Left and Alt+Right, which browsers and many other
  apps use. Like the page keys, they go to the window that has focus (click it
  first), they fire once per hold, and the pointer stays still while you hold the
  pose. Page Up and Page Down need the thumb straight up or down. A thumb that points
  more sideways than up is Back or Forward.
- In testing, both directions worked with either hand. Right-handed users found the
  right hand more comfortable. With the palm facing the screen, your right thumb
  points to your left most easily: to point it to your right, turn your hand so the
  back of it faces the screen, or use your other hand.
- To turn Back and Forward off:

      sed -i 's/^NAV = True/NAV = False/' finger_mouse.py

### Zoom: pinky, open palm, lean

Zoom sends Ctrl plus the mouse wheel to the window under the pointer, so it works in
browsers and other apps that zoom that way, not in every app. The app prints a
message at every step, so you always know where you are.

| 1. Pinky up | 1. Or thumb tucked | 2. Open palm | 3. Lean right | 3. Lean left | 4. Fist |
|:-:|:-:|:-:|:-:|:-:|:-:|
| <img src="docs/images/zoom-1-pinky.svg" width="125" alt="Only the little finger up, thumb out"> | <img src="docs/images/zoom-1-thumb-tucked.svg" width="125" alt="Only the little finger up, thumb tucked in"> | <img src="docs/images/zoom-2-open-palm.svg" width="125" alt="Open palm, upright"> | <img src="docs/images/zoom-3-tilt-in.svg" width="125" alt="Open palm leaning right"> | <img src="docs/images/zoom-3-tilt-out.svg" width="125" alt="Open palm leaning left"> | <img src="docs/images/zoom-4-fist.svg" width="125" alt="Fist"> |

1. **Pinky up.** Raise only the little finger, straight up, and curl the index,
   middle and ring fingers in. Your thumb can be out or tucked in. Hold for half a
   second. You see "Zoom: pinky seen, now open your palm". If your thumb touches the
   folded index finger the app may start a pinch first, but holding the pinky pose
   cancels it with no click and starts zoom.
2. **Open palm.** Within 2.5 seconds, open your hand fully, fingers up and spread,
   palm to the screen. You see "Zoom on". Upright, with the fingers pointing straight
   up, is neutral. An open palm is also the pause gesture, but after step 1 the app
   treats it as zoom.
3. **Lean.** Keep the palm facing the screen and lean the top of your hand sideways
   by about 20 degrees or more, like a slow wave. Leaning to your right zooms in and
   leaning to your left zooms out. Each lean is one zoom step. Holding the lean does
   nothing: come back to upright for a moment before the next one.
4. **Fist.** Make a fist at any time to stop. Zoom also stops by itself if the open
   palm is gone for 2.5 seconds, your hand leaves the camera for 2.5 seconds, or you
   do not lean for 10 seconds. The message says which one happened.

For half a second after zoom ends the pointer stays still and the thumb gestures
(Page Up, Page Down, Back and Forward) are ignored, so closing your fist does not trigger them. To turn zoom off completely:

    sed -i 's/^ZOOM = True/ZOOM = False/' finger_mouse.py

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
| Zoom starts by accident while pointing | Raise `ZOOM_HOLD`, or set `ZOOM = False` |
| Zoom turns off too soon, or there is too little time to open the palm | Raise `ZOOM_GRACE` |
| Zoom needs a big lean | Lower `ZOOM_TILT` |
| Zoom happens by accident when the hand sways | Raise `ZOOM_TILT` or `ZOOM_SETTLE` |
| One lean zooms too little | Raise `ZOOM_STEPS` (mouse wheel clicks per lean) |
| Page Up or Down fires by accident | Raise `PAGE_HOLD` or `THUMB_RISE` |
| Back or Forward fires by accident | Raise `NAV_HOLD` or `THUMB_SIDE`, or set `NAV = False` |
| Back or Forward is not noticed | Lower `THUMB_SIDE` (try 0.6), and point the thumb straight out sideways |
| Right click, scroll or zoom still starts a little off the target | Raise `ROLLBACK` (try 0.4 or 0.5) |
| The pointer jumps back when you start a right click, scroll or zoom | Lower `ROLLBACK`, or set it to `0` |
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

If your hand is not detected well, improve the lighting, keep your hand about 25 to
32 cm from the camera, and check the camera view (press q to quit):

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
