"""Runs the real main loop with a fake camera, hand tracker and screen.

Nothing here uses your camera, mouse or desktop.
"""
from types import SimpleNamespace

import hands
import numpy as np
import pytest
from Xlib import XK, X

import finger_mouse as fm

CAMERA_FPS = 30
READY = (0.8, hands.POINTING)
QUICK = (fm.MAX_PINCH_TIME / 2, hands.PINCHED)
HOLD_PALM = (fm.PAUSE_HOLD + 0.5, hands.OPEN_PALM)


def run_app(monkeypatch, script):
    """script: list of (seconds, hand or None). Returns the X events sent."""
    clock = SimpleNamespace(now=100.0)
    timeline, end = [], clock.now
    for seconds, hand in script:
        end += seconds
        timeline.append((end, hand))
    events = []

    class Camera:
        def __init__(self, *args):
            pass

        def set(self, *args):
            return True

        def isOpened(self):
            return True

        def grab(self):
            clock.now += 1 / CAMERA_FPS
            return clock.now <= end

        def retrieve(self):
            return True, np.zeros((480, 640, 3), np.uint8)

        def release(self):
            pass

    class Tracker:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def detect_for_video(self, image, timestamp_ms):
            hand = next((h for until, h in timeline if clock.now <= until), None)
            return SimpleNamespace(hand_landmarks=[hand] if hand else [])

    root = SimpleNamespace(
        get_geometry=lambda: SimpleNamespace(width=1920, height=1080))
    screen = SimpleNamespace(screen=lambda: SimpleNamespace(root=root),
                             keysym_to_keycode=lambda keysym: keysym,
                             sync=lambda: None, close=lambda: None)

    def fake_input(_screen, kind, detail=0, x=0, y=0):
        events.append((kind, detail, x, y))

    monkeypatch.setattr(fm, "time", SimpleNamespace(monotonic=lambda: clock.now))
    monkeypatch.setattr(fm.cv2, "VideoCapture", Camera)
    monkeypatch.setattr(fm.vision.HandLandmarker, "create_from_options",
                        lambda options: Tracker())
    monkeypatch.setattr(fm.display, "Display", lambda: screen)
    monkeypatch.setattr(fm.xtest, "fake_input", fake_input)
    monkeypatch.setattr(fm.shutil, "which", lambda name: None)
    monkeypatch.setattr(fm, "INVERT_SCROLL", False)
    fm.main()
    return events


def count(events, button, kind=X.ButtonPress):
    return sum(1 for event in events if event[:2] == (kind, button))


def positions(events):
    return [(x, y) for kind, _, x, y in events if kind == X.MotionNotify]


def test_no_hand_sends_nothing(monkeypatch):
    assert run_app(monkeypatch, [(2, None)]) == []


def test_pointer_follows_finger_mirrored(monkeypatch):
    events = run_app(monkeypatch, [READY, (0.8, hands.make_hand(dx=0.1))])
    assert positions(events)[-1][0] < positions(events)[0][0]
    assert count(events, 1) == 0


def test_pointer_freezes_while_pinching(monkeypatch):
    moved_pinch = hands.make_hand(pinched=True, dx=0.1)
    events = run_app(monkeypatch, [READY, (QUICK[0], moved_pinch)])
    assert len(set(positions(events))) == 1


@pytest.mark.parametrize("pinches", [1, 2], ids=["click", "double-click"])
def test_quick_pinches_click(monkeypatch, pinches):
    events = run_app(monkeypatch, [READY] + [QUICK, (0.3, hands.POINTING)] * pinches)
    assert count(events, 1) == pinches
    assert count(events, 1, X.ButtonRelease) == pinches


def test_long_pinch_is_cancelled(monkeypatch):
    long_pinch = (fm.MAX_PINCH_TIME + 0.5, hands.PINCHED)
    assert count(run_app(monkeypatch, [READY, long_pinch, READY]), 1) == 0


def test_losing_the_hand_cancels_a_pinch(monkeypatch):
    # The gap is short enough that a pinch that was kept would still click
    script = [READY, (0.15, hands.PINCHED), (0.4, None), READY]
    assert count(run_app(monkeypatch, script), 1) == 0


@pytest.mark.parametrize("direction, button", [(-1, 4), (1, 5)], ids=["up", "down"])
def test_two_fingers_scroll_without_clicking(monkeypatch, direction, button):
    moved = hands.make_hand(up=("index", "middle"),
                            dy=direction * 3.5 * fm.SCROLL_STEP)
    events = run_app(monkeypatch, [
        READY, (fm.SCROLL_DELAY + 0.5, hands.TWO_FINGERS), (0.5, moved)])
    assert count(events, button) == 3
    assert count(events, 9 - button) == 0
    assert count(events, 1) == 0


def test_paused_ignores_gestures(monkeypatch):
    moved = hands.make_hand(up=("index", "middle"), dy=-3.5 * fm.SCROLL_STEP)
    events = run_app(monkeypatch, [
        READY, HOLD_PALM, READY, QUICK, READY,
        (1.0, hands.TWO_FINGERS), (1.0, moved), (0.8, hands.make_hand(dx=0.1))])
    assert all(kind == X.MotionNotify for kind, *_ in events)
    assert len(set(positions(events))) == 1


def test_holding_the_palm_toggles_only_once(monkeypatch):
    long_palm = (fm.PAUSE_HOLD * 4, hands.OPEN_PALM)
    events = run_app(monkeypatch, [READY, long_palm, READY, QUICK, READY])
    assert count(events, 1) == 0


@pytest.mark.parametrize("between", [hands.FIST, None], ids=["fist", "no-hand"])
def test_palm_resumes_after_pose_ends(monkeypatch, between):
    events = run_app(monkeypatch, [
        READY, HOLD_PALM, (1.0, between), HOLD_PALM, READY, QUICK, READY])
    assert count(events, 1) == 1


THREE = hands.make_hand(up=("index", "middle", "ring"))
LONG_PINCH = (fm.MAX_PINCH_TIME + 0.4, hands.PINCHED)
PINCH_AND_MOVE = (0.8, hands.make_hand(pinched=True, dx=0.1))
LEFT_DOWN, LEFT_UP = (X.ButtonPress, 1), (X.ButtonRelease, 1)


def buttons(events):
    """Button events only, in order."""
    return [event[:2] for event in events if event[0] != X.MotionNotify]


@pytest.mark.parametrize("seconds, clicks", [
    (fm.RIGHT_HOLD / 2, 0), (fm.RIGHT_HOLD + 0.4, 1), (fm.RIGHT_HOLD * 5, 1),
], ids=["too-short", "held", "held-long"])
def test_three_fingers_right_click_once(monkeypatch, seconds, clicks):
    events = run_app(monkeypatch, [READY, (seconds, THREE), READY])
    assert buttons(events) == [(X.ButtonPress, 3), (X.ButtonRelease, 3)] * clicks


def test_pinch_hold_and_move_drags_then_drops(monkeypatch):
    opened = (0.8, hands.make_hand(dx=0.1))
    events = run_app(monkeypatch, [READY, LONG_PINCH, PINCH_AND_MOVE, opened])
    assert buttons(events) == [LEFT_DOWN, LEFT_UP]
    sent = [event[:2] for event in events]
    down, up = sent.index(LEFT_DOWN), sent.index(LEFT_UP)
    aimed_x = positions(events[:down])[-1][0]
    assert positions(events[down:up])[-1][0] < aimed_x  # camera view is mirrored


def test_small_shake_during_long_pinch_does_not_drag(monkeypatch):
    shake = fm.DRAG_START / 4 * (fm.RIGHT - fm.LEFT) / 1920
    shaking = (0.8, hands.make_hand(pinched=True, dx=shake))
    assert buttons(run_app(monkeypatch, [READY, LONG_PINCH, shaking, READY])) == []


@pytest.mark.parametrize("interruption", [(1.5, None), HOLD_PALM],
                         ids=["hand-lost", "paused"])
def test_interrupted_drag_drops_straight_away(monkeypatch, capsys, interruption):
    events = run_app(monkeypatch, [READY, LONG_PINCH, PINCH_AND_MOVE, interruption])
    assert buttons(events) == [LEFT_DOWN, LEFT_UP]
    output = capsys.readouterr().out
    # Dropped during the run, not only by the cleanup at exit
    assert output.index("Drop") < output.index("Camera stopped")


def test_quitting_mid_drag_releases_the_button(monkeypatch):
    events = run_app(monkeypatch, [READY, LONG_PINCH, PINCH_AND_MOVE])
    assert buttons(events) == [LEFT_DOWN, LEFT_UP]


def test_ok_sign_pinch_does_not_pause(monkeypatch):
    ok_sign = hands.make_hand(up=tuple(hands.FINGERS), pinched=True)
    events = run_app(monkeypatch, [
        READY, (fm.PAUSE_HOLD + 0.5, ok_sign), READY, QUICK, READY])
    assert buttons(events) == [LEFT_DOWN, LEFT_UP]


PAGE_UP, PAGE_DOWN = XK.string_to_keysym("Prior"), XK.string_to_keysym("Next")
PAGE_UP_KEY = [(X.KeyPress, PAGE_UP), (X.KeyRelease, PAGE_UP)]
PAGE_DOWN_KEY = [(X.KeyPress, PAGE_DOWN), (X.KeyRelease, PAGE_DOWN)]


@pytest.mark.parametrize("hand, seconds, expected", [
    (hands.THUMBS_UP, fm.PAGE_HOLD + 0.4, PAGE_UP_KEY),
    (hands.THUMBS_DOWN, fm.PAGE_HOLD + 0.4, PAGE_DOWN_KEY),
    (hands.THUMBS_UP, fm.PAGE_HOLD * 5, PAGE_UP_KEY),
    (hands.THUMBS_DOWN, fm.PAGE_HOLD * 5, PAGE_DOWN_KEY),
    (hands.THUMBS_UP, fm.PAGE_HOLD / 2, []),
    (hands.THUMBS_DOWN, fm.PAGE_HOLD / 2, []),
], ids=["up", "down", "up-held-long", "down-held-long", "up-too-short",
        "down-too-short"])
def test_thumbs_send_one_page_key_per_hold(monkeypatch, hand, seconds, expected):
    events = run_app(monkeypatch, [READY, (seconds, hand), READY])
    assert buttons(events) == expected


def test_page_key_can_repeat_after_the_pose_ends(monkeypatch):
    hold = (fm.PAGE_HOLD + 0.4, hands.THUMBS_DOWN)
    events = run_app(monkeypatch, [READY, hold, READY, hold, READY])
    assert buttons(events) == PAGE_DOWN_KEY * 2


def test_switching_between_thumbs_up_and_down_needs_a_full_hold(monkeypatch):
    short = fm.PAGE_HOLD * 0.6
    script = [READY, (short, hands.THUMBS_UP), (short, hands.THUMBS_DOWN),
              (short, hands.THUMBS_UP), READY]
    assert buttons(run_app(monkeypatch, script)) == []


def test_losing_the_hand_restarts_the_page_hold(monkeypatch):
    short = fm.PAGE_HOLD * 0.6
    script = [READY, (short, hands.THUMBS_UP), (0.5, None),
              (short, hands.THUMBS_UP), READY]
    assert buttons(run_app(monkeypatch, script)) == []


def test_pointer_stays_still_for_thumbs_and_just_after(monkeypatch):
    up_moved = hands.make_hand(up=(), thumb=(0.40, 0.35), dx=0.1)
    pointing_moved = hands.make_hand(dx=0.1)
    events = run_app(monkeypatch, [READY, (0.2, up_moved), (0.2, pointing_moved)])
    assert len(set(positions(events))) == 1
    assert buttons(events) == []


def test_thumbs_do_nothing_while_paused(monkeypatch):
    events = run_app(monkeypatch, [
        READY, HOLD_PALM, (fm.PAGE_HOLD + 0.4, hands.THUMBS_UP)])
    assert buttons(events) == []


def test_thumbs_pose_from_the_start_does_not_move_the_pointer(monkeypatch):
    events = run_app(monkeypatch, [(fm.PAGE_HOLD + 0.4, hands.THUMBS_UP)])
    assert positions(events) == []
    assert buttons(events) == PAGE_UP_KEY


def test_pausing_restarts_the_page_hold(monkeypatch):
    short = fm.PAGE_HOLD * 0.6
    script = [READY, (short, hands.THUMBS_UP), HOLD_PALM, READY, HOLD_PALM,
              (short, hands.THUMBS_UP), READY]
    assert buttons(run_app(monkeypatch, script)) == []
