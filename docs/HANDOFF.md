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

With right-click and drag, 5.9% and 204 MB is in line with the earlier versions (one run, so small differences mean little). Page Up and Page Down gave 5.6% and 235 MB. The CPU is fine. The RAM is 31 MB above the row before, but this feature adds almost no memory, so it is probably run-to-run variation. Watch the RAM in later rows. The launcher does not change the app. Its three runs gave 3.3% to 5.5% CPU and 201 to 205 MB, so the RAM is back near the usual 204 MB, which fits the 235 MB being run-to-run variation. The CPU spread most likely reflects how much each run was used. Keep new features near these numbers. Detection was only 1% in a dim room and became reliable with better light, so lighting matters more than any setting.

## Status

| Feature | Status |
|---|---|
| Pointer, left click, double click, scroll, pause and resume | On `main`, CI passing, tried by the user and "worked great" |
| Licence, tests, CI, uv project, README | On `main` |
| Right-click and drag | On `main` (commit "Add right-click and drag", 2026-12-08). Covered by the fake-camera tests. On 2026-12-10 the user said both felt good with the current settings |
| Drag speed `DRAG_SPEED` | 0.65. The user lowered it from 0.75 to 0.7 in commit "chore:reduce drag speed to 0.7" (confirmed good on 2026-12-10), then asked for 0.65 on 2026-12-11 with the Page Up and Page Down patch |
| Page Up and Page Down (thumbs up and down) | Added 2026-12-10, patch "Add Page Up and Page Down". Covered by the fake-camera tests and a real X key test. The user tried it on 2026-12-11 and said everything works great, with `PAGE_HOLD` 0.5 and `THUMB_RISE` 0.5 unchanged. They did not mention accidental fires |
| Start and stop launcher `tools/toggle.sh` | Added 2026-12-11. The user tried it on Debian 13 with Xfce 4.20.1: `sh tools/toggle.sh`, the menu entry (Applications, Accessories) and a keyboard shortcut (Ctrl+Alt+Shift+M) all worked, with a popup on start and stop. The README has step by step Xfce instructions, including how to find the full path with `pwd`. Other desktops are untested |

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
- Order of checks each frame: no hand, pause, page keys, right-click pose, scroll pose, pinch (click or drag), then pointer movement. Earlier checks block later ones.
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
| Others | see the code | Starting values the user accepted by using them |

The finger cut-offs are named settings: `STRAIGHT` (1.15), `FOLDED` (1.05) and `THUMB_AWAY` (0.5). Every pose function uses them. The README has a tuning table.

## Decisions already made

- **MediaPipe 1.2.3**, pinned, with Python 3.13 only (`requires-python = ">=3.13,<3.14"`). It also installs OpenCV. A scheduled CI job tries the newest MediaPipe as an early warning.
- **python-xlib with XTEST** for mouse events: small, direct and enough for X11. No pynput, no evdev.
- **No GUI, no preview, no extra threads** in the app. `tools/preview.py` and `tools/toggle.sh` are separate: the launcher is a plain shell script, so the app itself did not change.
- The model file is downloaded by `download_model.sh` and not stored in Git.
- Desktop pop-ups for pause use `notify-send` if it exists. It is optional.
- MediaPipe sends usage metrics to Google. The README says so. The user has not asked to block it.
- Public repo, MIT licence, `uv.lock` committed, CI runs on pushes, pull requests and every Monday.

## Ideas for next steps

Ask the user which to do first. One at a time.

1. ~~Settle right-click and drag~~ Done on 2026-12-10: the user said both felt good, so `DRAG_SPEED`, `DRAG_START` and `RIGHT_HOLD` stay as they are.
2. ~~Page Up and Page Down~~ Done: thumbs up and down. The user tried it on 2026-12-11 and said everything works great (5.6% CPU, 235 MB).
3. ~~Easy start and stop~~ Done: `tools/toggle.sh`. The user tried it on 2026-12-11 on Debian 13 with Xfce 4.20.1: terminal, menu entry and keyboard shortcut all work (3.3% to 5.5% CPU, 201 to 205 MB).
4. **Pinch zoom:** last, because it is the easiest to confuse with other gestures. Measure false triggers.
5. ~~Make the finger thresholds named settings, and add a tuning guide~~ Done: `STRAIGHT`, `FOLDED`, `THUMB_AWAY`, and the README "Tuning" table. No values changed.

## Known limits

- X11 only. Wayland is not supported.
- Poor light breaks hand detection. Holding an arm up is tiring, so small movements matter.
- Closing or deleting things needs a deliberate action, not a single gesture.
- The MediaPipe library prints harmless `INFO` and `WARNING` lines when it starts.
- CI cannot test the camera or recognition quality. Only the user can.

## Working with this user

- They prefer small steps and short answers, and they run each step and paste back results.
- They wanted the lightest possible app and asked to be told what is and is not tested.
- They push themselves. Early changes came as Python apply scripts. On 2026-12-08 they asked for `git am` patches instead: a branch, `git am ~/Downloads/<file>.patch`, `git push -u origin <branch>`, plus a pull request description every time. See `docs/PATCH_WORKFLOW.md`. Do not use apply scripts.
- Tuning is reported as a one-line `sed` command or a new value, with a table of "if it feels X, try Y".
