"""Checks that the real libraries still work together."""
import os
from pathlib import Path

import mediapipe as mp
import numpy as np
import pytest
from mediapipe.tasks.python import BaseOptions, vision
from Xlib import XK, X, display
from Xlib.ext import xtest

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
