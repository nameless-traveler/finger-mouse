"""Checks that the real libraries still work together."""
import os
from pathlib import Path

import mediapipe as mp
import numpy as np
import pytest
from mediapipe.tasks.python import BaseOptions, vision
from Xlib import XK, X, display
from Xlib.ext import xtest

import finger_mouse as fm

MODEL = Path(__file__).resolve().parent.parent / "hand_landmarker.task"


def test_real_model_runs_on_a_blank_frame():
    if not MODEL.exists():
        if os.environ.get("REQUIRE_MODEL"):
            pytest.fail("hand_landmarker.task is missing")
        pytest.skip("run: sh download_model.sh")
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )
    blank = mp.Image(image_format=mp.ImageFormat.SRGB,
                     data=np.zeros((480, 640, 3), np.uint8))
    with vision.HandLandmarker.create_from_options(options) as tracker:
        for timestamp_ms in (0, 66, 133):
            assert tracker.detect_for_video(blank, timestamp_ms).hand_landmarks == []


@pytest.mark.skipif(os.environ.get("FINGER_MOUSE_XTEST") != "1",
                    reason="moves the real pointer, so it only runs in CI")
def test_x11_pointer_moves():
    screen = display.Display()
    try:
        xtest.fake_input(screen, X.MotionNotify, x=123, y=45)
        screen.sync()
        pointer = screen.screen().root.query_pointer()
        assert (pointer.root_x, pointer.root_y) == (123, 45)
    finally:
        screen.close()


@pytest.mark.skipif(os.environ.get("FINGER_MOUSE_XTEST") != "1",
                    reason="uses the real X server, so it only runs in CI")
def test_x11_page_keys_reach_the_focused_window():
    screen = display.Display()
    try:
        root = screen.screen().root
        window = root.create_window(0, 0, 100, 100, 0, screen.screen().root_depth,
                                    event_mask=X.KeyPressMask | X.KeyReleaseMask)
        window.map()
        screen.sync()
        screen.set_input_focus(window, X.RevertToParent, X.CurrentTime)
        wanted = [XK.string_to_keysym("Prior"), XK.string_to_keysym("Next")]
        for keysym in wanted:
            code = screen.keysym_to_keycode(keysym)
            xtest.fake_input(screen, X.KeyPress, code)
            xtest.fake_input(screen, X.KeyRelease, code)
        screen.sync()
        got = []
        while screen.pending_events():
            event = screen.next_event()
            if event.type == X.KeyPress:
                got.append(screen.keycode_to_keysym(event.detail, 0))
        assert got == wanted
    finally:
        screen.close()


@pytest.mark.skipif(os.environ.get("FINGER_MOUSE_XTEST") != "1",
                    reason="uses the real X server, so it only runs in CI")
@pytest.mark.parametrize("steps, button", [(2, 4), (-3, 5)], ids=["in", "out"])
def test_x11_zoom_is_ctrl_plus_wheel_and_ctrl_is_released(steps, button):
    screen = display.Display()
    try:
        root = screen.screen().root
        window = root.create_window(0, 0, 100, 100, 0, screen.screen().root_depth,
                                    event_mask=X.ButtonPressMask | X.ButtonReleaseMask)
        window.map()
        screen.sync()
        xtest.fake_input(screen, X.MotionNotify, x=50, y=50)
        ctrl = screen.keysym_to_keycode(XK.string_to_keysym("Control_L"))
        fm.zoom_wheel(screen, ctrl, steps)
        screen.sync()
        presses = []
        while screen.pending_events():
            event = screen.next_event()
            if event.type == X.ButtonPress:
                presses.append((event.detail, bool(event.state & X.ControlMask)))
        assert presses == [(button, True)] * abs(steps)
        # Ctrl is let go again, so the next wheel step has no modifier
        xtest.fake_input(screen, X.ButtonPress, 4)
        xtest.fake_input(screen, X.ButtonRelease, 4)
        screen.sync()
        after = [e for e in (screen.next_event() for _ in range(screen.pending_events()))
                 if e.type == X.ButtonPress]
        assert [(e.detail, bool(e.state & X.ControlMask)) for e in after] == [(4, False)]
    finally:
        screen.close()


@pytest.mark.skipif(os.environ.get("FINGER_MOUSE_XTEST") != "1",
                    reason="uses the real X server, so it only runs in CI")
def test_x11_back_and_forward_are_alt_plus_arrow_and_alt_is_released():
    screen = display.Display()
    try:
        root = screen.screen().root
        window = root.create_window(0, 0, 100, 100, 0, screen.screen().root_depth,
                                    event_mask=X.KeyPressMask | X.KeyReleaseMask)
        window.map()
        screen.sync()
        screen.set_input_focus(window, X.RevertToParent, X.CurrentTime)
        alt = screen.keysym_to_keycode(XK.string_to_keysym("Alt_L"))
        left = screen.keysym_to_keycode(XK.string_to_keysym("Left"))
        right = screen.keysym_to_keycode(XK.string_to_keysym("Right"))
        fm.press_with_alt(screen, alt, left)
        fm.press_with_alt(screen, alt, right)
        screen.sync()
        keys = []
        while screen.pending_events():
            event = screen.next_event()
            if event.type in (X.KeyPress, X.KeyRelease):  # skip focus and other events
                keys.append((event.type, event.detail))
        assert keys == [
            (X.KeyPress, alt), (X.KeyPress, left), (X.KeyRelease, left),
            (X.KeyRelease, alt), (X.KeyPress, alt), (X.KeyPress, right),
            (X.KeyRelease, right), (X.KeyRelease, alt)]
        # The arrow key is pressed while Alt is held down
        fm.press_with_alt(screen, alt, left)
        screen.sync()
        arrow = [e for e in (screen.next_event() for _ in range(screen.pending_events()))
                 if e.type == X.KeyPress and e.detail == left]
        assert arrow and arrow[0].state & X.Mod1Mask
    finally:
        screen.close()
