# Handoff notes

Written on 2026-12-08 when the work moved to a new assistant. Treat the code as the source of truth for numbers and behaviour. If this file disagrees with it, trust the code and fix this file.

## The project

The user wants to control the computer with their fingers using a webcam, as an extension of the mouse. It must work over any app or website on the screen, for example selecting or closing one of several Chrome windows. The wish list from the start: select, page up and down, double click, pinch zoom, and one or two more gestures. **The top priority is using as few resources as possible.**

## Environment

- Debian 13, Xfce 4.20.1 on **X11** (`xfce4-about --version` prints `xfce4-about 4.20.1 (Xfce 4.20)`), Python 3.13, `uv` for libraries (no pip).
- A modest laptop: 4 cores, 8 threads, about 8 GB RAM, no dedicated GPU, a 640x480 webcam.
- The user tests by running the app on that laptop and pasting back what they saw. You usually cannot run the camera yourself.

## Measured resource use

Reported by the user at each step (printed when the app quits). CPU is the share of the whole processor.

| Version | Average CPU | Peak RAM |
|---|---|---|
| Hand tracking only | 6.4% | 200 MB |
| Pointer | 6.1% | 207 MB |
| Plus click | 6.0% | 204 MB |
| Plus scroll | 6.0% | 207 MB |
| Plus pause (part of the run paused) | 5.0% | 205 MB |
| Plus right-click and drag (reported 2026-12-10) | 5.9% | 204 MB |
| Plus Page Up and Page Down (reported 2026-12-11) | 5.6% | 235 MB |
| Plus start and stop launcher: terminal, menu entry, shortcut (three runs, reported 2026-12-11) | 3.3%, 5.5%, 5.5% | 201, 205, 205 MB |
| Plus tilt zoom (reported 2026-12-13) | 5.2% | 206 MB |
| Plus tucked-thumb fix (reported 2026-12-13) | 5.2% | 206 MB |
| Plus back and forward (reported 2026-12-14) | 5.2% | 206 MB |
| Plus pointer roll-back (reported 2026-12-15) | 3.9% | 209 MB |

With right-click and drag, 5.9% and 204 MB is in line with the earlier versions (one run, so small differences mean little). Page Up and Page Down gave 5.6% and 235 MB. The CPU is fine. The RAM is 31 MB above the row before, but this feature adds almost no memory, so it is probably run-to-run variation. Watch the RAM in later rows. The launcher does not change the app. Its three runs gave 3.3% to 5.5% CPU and 201 to 205 MB, so the RAM is back near the usual 204 MB, which fits the 235 MB being run-to-run variation. The CPU spread most likely reflects how much each run was used. Tilt zoom gave 5.2% and 206 MB, in the same range, which makes the 235 MB look like a one-off. Keep new features near these numbers. Detection was only 1% in a dim room and became reliable with better light, so lighting matters more than any setting.

## Status

| Feature | Status |
|---|---|
| Pointer, left click, double click, scroll, pause and resume | On `main`, CI passing, tried by the user and "worked great" |
| Licence, tests, CI, uv project, README | On `main` |
| Right-click and drag | On `main` (commit "Add right-click and drag", 2026-12-08). Covered by the fake-camera tests. On 2026-12-10 the user said both felt good with the current settings |
| Drag speed `DRAG_SPEED` | 0.65. The user lowered it from 0.75 to 0.7 in commit "chore:reduce drag speed to 0.7" (confirmed good on 2026-12-10), then asked for 0.65 on 2026-12-11 with the Page Up and Page Down patch |
| Page Up and Page Down (thumbs up and down) | Added 2026-12-10, patch "Add Page Up and Page Down". Covered by the fake-camera tests and a real X key test. The user tried it on 2026-12-11 and said everything works great, with `PAGE_HOLD` 0.5 and `THUMB_RISE` 0.5 unchanged. They did not mention accidental fires |
| Start and stop launcher `tools/toggle.sh` | Added 2026-12-11. The user tried it on Debian 13 with Xfce 4.20.1: `sh tools/toggle.sh`, the menu entry (Applications, Accessories) and a keyboard shortcut (Ctrl+Alt+Shift+M) all worked, with a popup on start and stop. The README has step by step Xfce instructions, including how to find the full path with `pwd`. Other desktops are untested |
| Tilt zoom: pinky up, open palm, lean | Added 2026-12-13. **The first design, an L of thumb and index spread apart, was tried on 2026-12-11 and rejected:** unreliable, the fingers hurt after a few zooms, and tucking the thumb in zoomed out. The user then designed this one. They tried it and said it worked great, after `ZOOM_GRACE` went from 1.0 to 2.5 seconds (one second was too short to open the palm, so zoom turned on and straight off). Fake-camera tests and a real X test of Ctrl plus wheel. The user finds it easy to confuse at first and expects to get used to it. It was merged on 2026-12-13 (pull request 7). The user reported 5.2% CPU and 206 MB peak RAM for it |
| Tucked thumb with the pinky pose (fix) | Added 2026-12-13. The user found that raising the pinky with the thumb tucked in gave a drag instead of zoom, because the thumb touched the folded index finger and started a pinch first. Fixed as described under How the app works. The user tried it and said it worked well, 5.2% CPU and 206 MB. The README no longer says to keep the thumb out, and the `zoom-1-thumb-tucked` picture now shows it as fine |
| Back and forward (thumb sideways) | Added 2026-12-14. The user tried it and said everything worked as intended: both directions worked with either hand, right-handed people found the right hand more comfortable, no accidental back or forward in normal use, no values changed. 5.2% CPU and 206 MB. Covered by fake-camera tests and a real X test that Alt is held while the arrow is pressed and is released. Two new pictures |
| Pointer roll-back | Added 2026-12-15. The user found that when they raised the other two fingers for a right click, the index finger drifted and the click landed on something else. This is the Heisenberg effect of selection gestures. The user first suggested an angle limit on the index finger. It was not used: the index is still pointing while the hand shifts, so an angle cannot catch it. The usual fix, the last position from before the gesture started, was built instead. The user tried it and said it was perfect, 3.9% CPU and 209 MB (a lower CPU than the other runs, one run, not explained). Fake-camera tests only for the behaviour itself |
| Gesture pictures in the README | Added 2026-12-13, now 17 drawings: original SVG drawings in `docs/images`, made by `tools/gesture_images.py` (standard library only). The user asked for pictures so people who read words poorly can follow, and will say if a picture is wrong. Internet images were not used: licences, and the sandbox cannot download them. `tests/test_docs.py` keeps the files, the generator and the README in sync. The user looked at them on 2026-12-13 and said they are overall correct |

On 2026-12-08 CI had passed for that commit on `main`, and the Monday run on 2026-12-07 (which also tries the newest MediaPipe) had passed too. Both were read from the GitHub Actions page.

**First steps for you:** read the code and run lint and tests. Right-click and drag are settled. Ask the user for `Average CPU` and `Peak RAM` after the next feature they try.

## How the app works

`finger_mouse.py` is one file with small classes and one `main()` loop.

- The camera is read every loop, but a frame is only decoded and analysed at `ACTIVE_FPS` (15). After `IDLE_AFTER` (2 s) without a hand, and while paused, it drops to `IDLE_FPS` (5). The camera stays on so a pause can be ended. There is no preview window.
- MediaPipe Hand Landmarker (Tasks API, video mode, one hand) gives 21 points per hand. All gestures are simple rules on those points, not trained models.
- **Pinch** is the thumb tip (point 4) to index tip (8) distance divided by the wrist (0) to middle knuckle (9) distance, so it works at any distance from the camera. `PINCH` and `RELEASE` form a gap (hysteresis) so it does not flicker. A pinch only counts after open fingers were seen first.
- **Pointer** follows the index fingertip, mirrored left-right. Only the middle part of the camera view (`LEFT`, `RIGHT`, `TOP`, `BOTTOM`) maps to the whole screen, and it is smoothed more when moving slowly. It freezes while the fingers close in and for `DOUBLE_HOLD` after a click, because pinching moves the fingertip.
- **Click:** a pinch released within `MAX_PINCH_TIME` clicks on release. Two quick pinches make a double click.
- **Scroll:** index and middle fingers straight, ring and little folded, held for `SCROLL_DELAY`. Moving the hand up or down sends wheel steps of `SCROLL_STEP` of the camera view's height. Wheel buttons 4 and 5 are sent.
- **Pause:** an open palm (four fingers straight, thumb away, not pinching) held `PAUSE_HOLD` toggles pause. The pose must end before it can toggle again.
- **Right-click:** index, middle and ring fingers straight, little folded, held `RIGHT_HOLD`. It fires once per hold.
- **Drag:** a pinch held longer than `MAX_PINCH_TIME`, then the hand moving at least `DRAG_START` pixels, presses the left button. The pointer then follows the hand, scaled by `DRAG_SPEED`. Opening the pinch drops it. Losing the hand, pausing, quitting or a kill signal drops it too, through `drop()`, so the button is never left held down.
- **Page keys:** a fist (all four fingers folded) with the thumb tip at least `THUMB_RISE` palm lengths above (Page Up) or below (Page Down) the index knuckle, held `PAGE_HOLD`. It fires once per hold. The key goes to the focused window, not the window under the pointer, unlike scrolling.
- **Tilt zoom** (`Zoom` class): pinky only (little finger straight, index, middle and ring folded, thumb ignored) held `ZOOM_HOLD` arms it. An open palm within `ZOOM_GRACE` turns it on. The hand's lean is the angle of the wrist to middle-knuckle line, positive towards the user's right (the camera image is not mirrored, so the sign is flipped). From neutral (within `ZOOM_NEUTRAL` degrees of upright, for `ZOOM_SETTLE`), a lean past `ZOOM_TILT` sends `ZOOM_STEPS` wheel clicks with Ctrl held (button 4 = zoom in, 5 = out) and Ctrl is always released. It then waits for neutral again. A fist stops it; so do the palm missing for `ZOOM_GRACE`, the hand lost for `ZOOM_GRACE`, or `ZOOM_IDLE` seconds with no lean. Each stop prints its reason. For `ZOOM_COOLDOWN` after it ends the pointer stays still and page keys are ignored. While zoom is starting or on, the open palm does not pause.
- **Tucked thumb:** with the thumb tucked in, its tip can rest on the folded index fingertip and start a pinch before the pinky pose is seen. Zoom therefore keeps watching during a pinch (not during a drag in progress). A pinch that is already running is left alone until the pinky pose has been held `ZOOM_HOLD`, when zoom starts and cancels it with no click, and a long pinch cannot become a drag while the pinky pose shows. Trade-off: a pinch held longer than `ZOOM_HOLD` with only the little finger out also starts zoom. Quick clicks are unchanged.
- **Back and forward** (`thumb_nav`): a fist with the thumb tip at least `THUMB_SIDE` palm lengths sideways from the index knuckle, held `NAV_HOLD`. Thumb to the user's left sends Alt+Left, to the right Alt+Right. The side is positive towards the user's right, and the camera image is not mirrored, so the sign is flipped, as for the zoom lean. Alt is always released. It fires once per hold, goes to the focused window, keeps the pointer still, and is ignored for `ZOOM_COOLDOWN` after zoom ends. When the thumb is diagonal, the axis with the larger offset decides: `thumb_page` returns 0 if the thumb points more sideways than up or down, and `thumb_nav` returns 0 if it points more up or down than sideways. `NAV = False` turns it off. An open palm, pointing or scroll with the thumb far out never counts, because a fist is required.
- **Pointer roll-back** (`rollback` in `main`): while the pointer follows the index finger it keeps a short trail of (time, x, y), about one second. When a right-click, scroll or zoom pose is recognised, and the pointer moved within the last `ROLLBACK` seconds, it warps once to the latest position that is at least `ROLLBACK` old (the oldest one if the trail is shorter), clears the trail, and stays still as before. Page keys, back and forward, pause and pinch do not roll back, because their position does not matter or they already freeze early. `ROLLBACK = 0` turns it off.
- Order of checks each frame: no hand, zoom, pause, page keys, back and forward, right-click pose, scroll pose, pinch (click or drag), then pointer movement. Earlier checks block later ones.
- Quitting with Ctrl+C, terminal close (`SIGHUP`) or `SIGTERM` runs the cleanup and prints the summary.

## Settings the user chose

| Setting | Value | Note |
|---|---|---|
| `SCROLL_STEP` | 0.044 | Tried and chosen by the user. Earlier 0.025 was too sensitive and 0.05 was good |
| `INVERT_SCROLL` | False | |
| `PAUSE_HOLD` | 1.0 | Same movement pauses and resumes. The user accepted this |
| `DRAG_SPEED` | 0.65 | Lowered from 0.75 to 0.7, then to 0.65, by the user. Lower = slower drag |
| `PAGE_HOLD` | 0.5 | The user tried it and it works great |
| `THUMB_RISE` | 0.5 | The user tried it and it works great. Lower = easier to trigger |
| `NAV` | True | `False` turns back and forward off |
| `NAV_HOLD` 0.5, `THUMB_SIDE` 0.8 | as shown | The user tried them and changed nothing. Lower `THUMB_SIDE` = easier to trigger |
| `ROLLBACK` | 0.3 | The user tried it and said it was perfect, no change. Higher = goes back further. 0 = off |
| `ZOOM` | True | `False` turns tilt zoom off |
| `ZOOM_GRACE` | 2.5 | The user raised it from 1.0 and it then worked. It is both the time to open the palm after the pinky and how long a missing palm or hand is forgiven |
| `ZOOM_HOLD` 0.5, `ZOOM_TILT` 20, `ZOOM_NEUTRAL` 10, `ZOOM_SETTLE` 0.2, `ZOOM_STEPS` 1, `ZOOM_IDLE` 10, `ZOOM_COOLDOWN` 0.5, `ZOOM_FAR` 60 | as shown | Used by the user while it worked great. Not tuned further |
| Others | see the code | Starting values the user accepted by using them |

The finger cut-offs are named settings: `STRAIGHT` (1.15), `FOLDED` (1.05) and `THUMB_AWAY` (0.5). Every pose function uses them. The README has a tuning table.

## Decisions already made

- **MediaPipe 1.2.3**, pinned, with Python 3.13 only (`requires-python = ">=3.13,<3.14"`). It also installs OpenCV. A scheduled CI job tries the newest MediaPipe as an early warning.
- **python-xlib with XTEST** for mouse events: small, direct and enough for X11. No pynput, no evdev.
- **No GUI, no preview, no extra threads** in the app. `tools/preview.py` and `tools/toggle.sh` are separate: the launcher is a plain shell script, so the app itself did not change.
- Pointer drift while a finger pose is made is fixed with a roll-back to the earlier position, not an angle limit on the index finger (see Status). If it ever lands off again, the next idea is to freeze the pointer as soon as the other fingers start to rise, but that needs the user's real finger measurements first, not a guessed angle.
- Gesture pictures are original SVG drawings made by `tools/gesture_images.py`, not downloaded images. Change the script, run it, commit the .svg files.
- The model file is downloaded by `download_model.sh` and not stored in Git.
- Desktop pop-ups for pause use `notify-send` if it exists. It is optional.
- MediaPipe sends usage metrics to Google. The README says so. The user has not asked to block it.
- Public repo, MIT licence, `uv.lock` committed, CI runs on pushes, pull requests and every Monday.

## Ideas for next steps

Ask the user which to do first. One at a time.

1. ~~Settle right-click and drag~~ Done on 2026-12-10: the user said both felt good, so `DRAG_SPEED`, `DRAG_START` and `RIGHT_HOLD` stay as they are.
2. ~~Page Up and Page Down~~ Done: thumbs up and down. The user tried it on 2026-12-11 and said everything works great (5.6% CPU, 235 MB).
3. ~~Easy start and stop~~ Done: `tools/toggle.sh`. The user tried it on 2026-12-11 on Debian 13 with Xfce 4.20.1: terminal, menu entry and keyboard shortcut all work (3.3% to 5.5% CPU, 201 to 205 MB).
4. ~~Pinch zoom~~ Done as tilt zoom (see Status). Watch for accidental starts over a long session.
5. ~~Make the finger thresholds named settings, and add a tuning guide~~ Done: `STRAIGHT`, `FOLDED`, `THUMB_AWAY`, and the README "Tuning" table. No values changed.

Not started. These were the assistant's ideas, not requests. Ask before building:

- Lower the camera frame rate or format and make idle cheaper, measured before and after (idle and paused runs were barely cheaper than active ones).
- Print gesture counts when the app quits, to show accidental triggers.
- Triple click to select a line.
- A `tools/calibrate.py` that sets `LEFT`, `RIGHT`, `TOP`, `BOTTOM` from a sweep of the hand.
- A warning when the room is too dark.
- A tool that prints live finger measurements, if a gesture is hard to recognise on the user's hand.

Done from this list: ~~make the pinky pose ignore a tucked thumb~~ (2026-12-13), ~~back and forward from a sideways thumb~~ (2026-12-14).

Not wanted: a close-window gesture (it can lose work), dwell click, any on-screen window.

## Known limits

- X11 only. Wayland is not supported.
- Poor light breaks hand detection. The user finds gestures work best in good light with the hand about 25 to 32 cm from the camera, roughly half an arm's length. That is their observation, not a measured limit. Holding an arm up is tiring, so small movements matter.
- Closing or deleting things needs a deliberate action, not a single gesture.
- The MediaPipe library prints harmless `INFO` and `WARNING` lines when it starts.
- CI cannot test the camera or recognition quality. Only the user can.

## Working with this user

- They prefer small steps and short answers, and they run each step and paste back results.
- They wanted the lightest possible app and asked to be told what is and is not tested.
- They push themselves. Early changes came as Python apply scripts. On 2026-12-08 they asked for `git am` patches instead: a branch, `git am ~/Downloads/<file>.patch`, `git push -u origin <branch>`, plus a pull request description every time. See `docs/PATCH_WORKFLOW.md`. Do not use apply scripts. For gestures that need real hands, use the two step flow in `docs/PATCH_WORKFLOW.md`: a test `.diff` applied with `git apply` and not committed, then one final `git am` patch with their tweaks and numbers.
- Tuning is reported as a one-line `sed` command or a new value, with a table of "if it feels X, try Y".
