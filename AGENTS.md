# Instructions for AI coding agents

Finger Mouse lets the user control the mouse with their fingers through a webcam on Linux (X11). Its top goal is to stay as light as possible on the computer. You are taking over from another assistant that built it step by step with the user.

**Read `docs/HANDOFF.md` next.** It has the current status, the decisions already made and what to do first. `docs/PATCH_WORKFLOW.md` explains how changes are made and tested here.

## Rules

1. **Work in small steps.** One feature or fix at a time, each tested before the next. The user does not want long answers or big rewrites. Give exact commands and say what result you expect.
2. **Never push, force-push or delete branches unless the user says so in that message.** The user reviews and pushes. Hand changes over as `git format-patch` files that the user applies with `git am` on a branch you name. Every time, also give the apply commands and a pull request description (see `docs/PATCH_WORKFLOW.md`). Commits are authored as the user, with your `Co-Authored-By` trailer. Never change the author to yourself. Keep commit messages short.
3. **Keep it light.** CPU and RAM use is the main quality measure. Do not add dependencies, windows, threads or per-frame work without measuring the cost and getting the user's agreement.
4. **X11 only.** Mouse events go through python-xlib (XTEST). Do not add Wayland, evdev or pynput support without asking.
5. **Test before you hand over.** Run `uv run ruff check .` and `uv run pytest`. For a behaviour change, break the code on purpose and check that a test fails (see `docs/PATCH_WORKFLOW.md`).
6. **Say what you did not test.** CI cannot test the camera, real hands or the real desktop. Never say a gesture "works" until the user has tried it with the camera.
7. **Keep the user's tuned settings.** Settings live at the top of `finger_mouse.py`. `docs/HANDOFF.md` lists the values the user chose. Do not change them silently.
8. Keep the MIT licence. Keep `hand_landmarker.task`, `.venv` and camera photos out of Git.

## Commands

Run these in the project folder.

```
uv sync --python /usr/bin/python3    # first time: create .venv with the locked libraries
sh download_model.sh                 # first time: download the hand model
.venv/bin/python finger_mouse.py     # run; Ctrl+C quits and prints average CPU and peak RAM
.venv/bin/python tools/preview.py    # camera view with hand dots, for lighting problems (q quits)
sh tools/toggle.sh                   # start the app, or stop it if it is running
.venv/bin/python tools/gesture_images.py   # redraw docs/images/*.svg after editing the script
uv run ruff check .                  # lint
uv run pytest -rs                    # tests; they never move the real mouse
FINGER_MOUSE_XTEST=1 xvfb-run -a uv run pytest -rs   # also the real-pointer test, on a virtual screen
```

## Layout

| Path | What it is |
|---|---|
| `finger_mouse.py` | The whole app: settings, gesture rules, main loop |
| `tests/` | `hands.py` makes fake hand poses; `test_gestures.py` tests the rules; `test_app.py` runs the real main loop with a fake camera, tracker and screen; `test_compat.py` runs the real model, pointer and keys; `test_launcher.py` runs `tools/toggle.sh` with a stand-in app; `test_docs.py` keeps `docs/images`, `tools/gesture_images.py` and the README in sync |
| `tools/preview.py` | Troubleshooting camera view, not part of the app |
| `tools/toggle.sh` | Start or stop the app from a shortcut or menu launcher; `--install` adds a menu entry. Plain `sh`, no extra libraries |
| `tools/gesture_images.py` | Draws the gesture pictures in `docs/images` as SVG. Standard library only, not part of the app |
| `.github/workflows/ci.yml` | CI on Debian 13: lint and tests on every push; newest-MediaPipe check on Mondays and by hand |
| `download_model.sh` | Downloads `hand_landmarker.task` (not stored in Git) |
| `pyproject.toml`, `uv.lock` | Libraries, pinned and locked; commit `uv.lock` when it changes |
| `docs/` | Handoff notes, the patch workflow, and `images/` (the gesture pictures, generated) |
