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


CTRL = XK.string_to_keysym("Control_L")
ARM = (fm.ZOOM_HOLD + 0.3, hands.PINKY_ONLY)


def palm_at(degrees):
    return hands.tilted(hands.OPEN_PALM, degrees)


NEUTRAL = (fm.ZOOM_SETTLE + 0.5, palm_at(0))
RIGHT = (0.4, palm_at(fm.ZOOM_TILT * 1.6))
LEFT = (0.4, palm_at(-fm.ZOOM_TILT * 1.6))
STARTED = [READY, ARM, NEUTRAL]  # zoom is on and the hand is at neutral


def zoom_keys(button, clicks=None):
    clicks = fm.ZOOM_STEPS if clicks is None else clicks
    wheel = [(X.ButtonPress, button), (X.ButtonRelease, button)] * clicks
    return [(X.KeyPress, CTRL), *wheel, (X.KeyRelease, CTRL)]


def zoom_events(events):
    return [e for e in buttons(events) if e[0] != X.MotionNotify]


def test_tilt_right_zooms_in(monkeypatch):
    events = run_app(monkeypatch, [*STARTED, RIGHT])
    assert zoom_events(events) == zoom_keys(4)


def test_tilt_left_zooms_out(monkeypatch):
    events = run_app(monkeypatch, [*STARTED, LEFT])
    assert zoom_events(events) == zoom_keys(5)


def test_it_works_the_same_with_the_other_hand(monkeypatch):
    def left_palm(degrees):  # the mirrored pose, leaning the same way as you see it
        return hands.tilted(hands.mirrored(hands.OPEN_PALM), degrees)
    lean = fm.ZOOM_TILT * 1.6
    script = [
        (0.8, hands.mirrored(hands.POINTING)),
        (ARM[0], hands.mirrored(hands.PINKY_ONLY)),
        (NEUTRAL[0], left_palm(0)), (0.4, left_palm(lean)),
        (NEUTRAL[0], left_palm(0)), (0.4, left_palm(-lean)),
    ]
    events = run_app(monkeypatch, script)
    assert zoom_events(events) == zoom_keys(4) + zoom_keys(5)


def test_holding_a_tilt_zooms_only_once(monkeypatch):
    events = run_app(monkeypatch, [*STARTED, (3.0, RIGHT[1])])
    assert zoom_events(events) == zoom_keys(4)


def test_returning_to_neutral_allows_the_next_zoom(monkeypatch):
    events = run_app(monkeypatch, [*STARTED, RIGHT, NEUTRAL, RIGHT, NEUTRAL, LEFT])
    assert zoom_events(events) == zoom_keys(4) * 2 + zoom_keys(5)


def test_passing_through_neutral_quickly_does_not_count(monkeypatch):
    brief = (fm.ZOOM_SETTLE / 3, palm_at(0))
    events = run_app(monkeypatch, [*STARTED, RIGHT, brief, RIGHT, brief, LEFT])
    assert zoom_events(events) == zoom_keys(4)


def test_a_swing_to_the_other_side_needs_neutral_first(monkeypatch):
    events = run_app(monkeypatch, [*STARTED, RIGHT, LEFT, RIGHT])
    assert zoom_events(events) == zoom_keys(4)


def test_starting_zoom_while_tilted_waits_for_neutral(monkeypatch):
    tilted = (1.0, palm_at(fm.ZOOM_TILT * 1.6))
    events = run_app(monkeypatch, [READY, ARM, tilted])
    assert zoom_events(events) == []
    events = run_app(monkeypatch, [READY, ARM, tilted, NEUTRAL, RIGHT])
    assert zoom_events(events) == zoom_keys(4)


def test_a_small_lean_is_not_a_tilt(monkeypatch):
    lean = (0.6, palm_at((fm.ZOOM_NEUTRAL + fm.ZOOM_TILT) / 2))
    assert zoom_events(run_app(monkeypatch, [*STARTED, lean])) == []


def test_zoom_steps_follow_the_setting(monkeypatch):
    monkeypatch.setattr(fm, "ZOOM_STEPS", 3)
    events = run_app(monkeypatch, [*STARTED, RIGHT])
    assert zoom_events(events) == zoom_keys(4, 3)


@pytest.mark.parametrize("script", [
    [READY, (fm.ZOOM_HOLD / 2, hands.PINKY_ONLY), NEUTRAL, RIGHT],
    [READY, ARM, (fm.ZOOM_GRACE + 0.6, hands.POINTING), NEUTRAL, RIGHT],
    [READY, NEUTRAL, RIGHT],
    [READY, (0.3, hands.PINKY_ONLY), (0.3, hands.POINTING),
     (0.3, hands.PINKY_ONLY), NEUTRAL, RIGHT],
], ids=["pinky-too-short", "palm-too-late", "no-pinky", "pinky-broken-off"])
def test_zoom_needs_a_proper_start(monkeypatch, script):
    assert zoom_events(run_app(monkeypatch, script)) == []


def test_a_short_gap_between_pinky_and_palm_is_forgiven(monkeypatch):
    gap = (fm.ZOOM_GRACE / 2, hands.POINTING)
    events = run_app(monkeypatch, [READY, ARM, gap, NEUTRAL, RIGHT])
    assert zoom_events(events) == zoom_keys(4)


@pytest.mark.parametrize("stop", [FIST := (0.3, hands.FIST),
                                  (0.3, hands.make_hand(up=(), thumb_out=False)),
                                  (0.3, hands.THUMBS_UP)],
                         ids=["fist", "fist-thumb-tucked", "fist-thumb-up"])
def test_a_fist_stops_zoom(monkeypatch, stop):
    events = run_app(monkeypatch, [*STARTED, stop, NEUTRAL, RIGHT])
    assert zoom_events(events) == []


def test_a_fist_stops_zoom_while_it_is_still_starting(monkeypatch):
    script = [READY, ARM, (0.3, hands.FIST), NEUTRAL, RIGHT]
    assert zoom_events(run_app(monkeypatch, script)) == []


def test_zoom_ends_after_the_idle_time(monkeypatch):
    script = [*STARTED, (fm.ZOOM_IDLE + 0.5, palm_at(0)), (0.4, RIGHT[1])]
    assert zoom_events(run_app(monkeypatch, script)) == []


def test_losing_the_hand_for_long_ends_zoom(monkeypatch):
    script = [*STARTED, (fm.ZOOM_GRACE + 0.4, None), NEUTRAL, RIGHT]
    assert zoom_events(run_app(monkeypatch, script)) == []


def test_losing_the_hand_for_a_moment_is_forgiven(monkeypatch):
    # The tracker can drop a leaning hand for a moment
    script = [*STARTED, (fm.ZOOM_GRACE / 2, None), NEUTRAL, RIGHT]
    assert zoom_events(run_app(monkeypatch, script)) == zoom_keys(4)


def test_zoom_is_off_when_the_setting_is_off(monkeypatch):
    monkeypatch.setattr(fm, "ZOOM", False)
    assert zoom_events(run_app(monkeypatch, [*STARTED, RIGHT])) == []


def test_zoom_does_nothing_while_paused(monkeypatch):
    events = run_app(monkeypatch, [READY, HOLD_PALM, ARM, NEUTRAL, RIGHT])
    assert zoom_events(events) == []


def test_the_open_palm_inside_zoom_does_not_pause(monkeypatch):
    # The palm is held longer than PAUSE_HOLD, yet the tilt after it still zooms
    script = [READY, ARM, (fm.PAUSE_HOLD + 1.0, palm_at(0)), RIGHT]
    assert zoom_events(run_app(monkeypatch, script)) == [*zoom_keys(4)]


def test_pause_still_works_after_zoom_ends(monkeypatch):
    script = [*STARTED, (0.3, hands.FIST), (0.6, hands.POINTING), HOLD_PALM,
              ARM, NEUTRAL, RIGHT]
    assert zoom_events(run_app(monkeypatch, script)) == []  # paused: no zoom


def test_pointer_stays_still_through_zoom_and_just_after(monkeypatch):
    def moved(item):
        seconds, hand = item
        return seconds, hands.make_hand(dx=0.1) if hand is hands.POINTING else (
            [type(p)(x=p.x + 0.1, y=p.y) for p in hand])
    script = [READY, moved(ARM), moved(NEUTRAL), moved(RIGHT),
              moved((0.3, hands.FIST)), moved((0.2, hands.POINTING))]
    events = run_app(monkeypatch, script)
    assert len(set(positions(events))) == 1
    assert zoom_events(events) == zoom_keys(4)


def test_zoom_pose_from_the_start_does_not_move_the_pointer(monkeypatch):
    events = run_app(monkeypatch, [ARM, NEUTRAL, RIGHT])
    assert positions(events) == []
    assert zoom_events(events) == zoom_keys(4)


def test_closing_the_fist_does_not_send_page_keys(monkeypatch):
    # The thumb may point up while the hand closes. Page keys wait for the cooldown
    script = [*STARTED, (fm.PAGE_HOLD + 0.2, hands.THUMBS_UP)]
    events = run_app(monkeypatch, script)
    assert [e for e in buttons(events) if e[1] in (PAGE_UP, PAGE_DOWN)] == []


def test_thumbs_up_still_sends_page_up_long_after_zoom(monkeypatch):
    script = [*STARTED, (0.3, hands.FIST), (fm.ZOOM_COOLDOWN + 0.5, hands.POINTING),
              (fm.PAGE_HOLD + 0.4, hands.THUMBS_UP)]
    events = run_app(monkeypatch, script)
    assert [e for e in buttons(events) if e[1] == PAGE_UP] == PAGE_UP_KEY


def test_quick_click_still_works_with_zoom_on(monkeypatch):
    events = run_app(monkeypatch, [READY, QUICK, (0.3, hands.POINTING)])
    assert buttons(events) == [LEFT_DOWN, LEFT_UP]


def test_zoom_ends_when_the_palm_stays_away_too_long(monkeypatch):
    away = (fm.ZOOM_GRACE + 0.6, hands.POINTING)
    events = run_app(monkeypatch, [*STARTED, away, NEUTRAL, RIGHT])
    assert zoom_events(events) == []


def test_a_short_moment_without_the_palm_is_forgiven(monkeypatch):
    short = (fm.ZOOM_GRACE / 2, hands.POINTING)
    events = run_app(monkeypatch, [*STARTED, short, NEUTRAL, RIGHT])
    assert zoom_events(events) == zoom_keys(4)


def test_pointer_stays_still_when_a_zoom_start_times_out(monkeypatch):
    moved = (fm.ZOOM_GRACE + 0.25, hands.make_hand(dx=0.1))
    events = run_app(monkeypatch, [READY, ARM, moved])
    assert len(set(positions(events))) == 1


def messages(capsys):
    return [line for line in capsys.readouterr().out.splitlines()
            if line.startswith("Zoom")]


def test_every_zoom_step_is_announced(monkeypatch, capsys):
    run_app(monkeypatch, [*STARTED, RIGHT, NEUTRAL, LEFT, (0.3, hands.FIST)])
    assert messages(capsys) == [
        "Zoom: pinky seen, now open your palm",
        "Zoom on: tilt right = zoom in, left = zoom out",
        "Zoom in",
        "Zoom out",
        "Zoom off (fist)",
    ]


@pytest.mark.parametrize("script, expected", [
    ([READY, ARM, (fm.ZOOM_GRACE + 0.6, hands.POINTING)],
     f"Zoom start cancelled (no open palm within {fm.ZOOM_GRACE:g} s)"),
    ([READY, ARM, (0.3, hands.FIST)], "Zoom start cancelled (fist)"),
    ([*STARTED, (fm.ZOOM_GRACE + 0.6, hands.POINTING)],
     f"Zoom off (open palm not seen for {fm.ZOOM_GRACE:g} s)"),
    ([*STARTED, (fm.ZOOM_GRACE + 0.4, None)],
     f"Zoom off (hand not seen for {fm.ZOOM_GRACE:g} s)"),
    ([*STARTED, (fm.ZOOM_IDLE + 0.5, palm_at(0))],
     f"Zoom off (no tilt for {fm.ZOOM_IDLE:g} s)"),
], ids=["no-palm", "fist-while-starting", "palm-away", "hand-lost", "idle"])
def test_zoom_says_why_it_ended(monkeypatch, capsys, script, expected):
    run_app(monkeypatch, script)
    assert expected in messages(capsys)


TUCKED_ARM = (fm.ZOOM_HOLD + 0.3, hands.PINKY_TUCKED)
FIRST_TOUCH = (0.3, hands.TOUCH_FIST)  # the thumb lands before the pinky is up


def left_button(events):
    return [event for event in buttons(events) if event[1] == 1]


def test_pinky_with_a_tucked_thumb_still_starts_zoom(monkeypatch):
    script = [READY, FIRST_TOUCH, TUCKED_ARM, NEUTRAL, RIGHT]
    events = run_app(monkeypatch, script)
    assert zoom_events(events) == zoom_keys(4)  # and no click or drag in between


def test_pinky_with_a_tucked_thumb_never_drags(monkeypatch):
    long_touch = (fm.MAX_PINCH_TIME + 0.3, hands.TOUCH_FIST)
    moved = (0.4, hands.make_hand(up=("little",), thumb=(0.46, 0.62), dx=0.1))
    events = run_app(monkeypatch, [READY, long_touch, moved])
    assert left_button(events) == []


def test_zoom_starting_cancels_the_pinch_without_a_click(monkeypatch):
    events = run_app(monkeypatch, [READY, FIRST_TOUCH, TUCKED_ARM, READY])
    assert left_button(events) == []


def test_a_quick_pinch_that_passes_through_that_shape_still_clicks(monkeypatch):
    # The pinky pose is held for less than ZOOM_HOLD, so this is an ordinary click
    brief = (fm.ZOOM_HOLD / 4, hands.PINKY_TUCKED)
    events = run_app(monkeypatch, [READY, (0.15, hands.TOUCH_FIST), brief, READY])
    assert left_button(events) == [LEFT_DOWN, LEFT_UP]


def test_the_pinky_pose_straight_from_pointing_is_not_a_pinch(monkeypatch):
    events = run_app(monkeypatch, [READY, (0.4, hands.PINKY_TUCKED), READY])
    assert left_button(events) == []


def test_a_drag_in_progress_is_not_cut_off_by_the_pinky_pose(monkeypatch, capsys):
    dragging = hands.make_hand(up=("little",), thumb=(0.46, 0.62), dx=0.1)
    hold = (fm.ZOOM_HOLD + 0.8, dragging)
    opened = (0.8, hands.make_hand(dx=0.1))
    events = run_app(monkeypatch, [READY, LONG_PINCH, PINCH_AND_MOVE, hold, opened])
    assert left_button(events) == [LEFT_DOWN, LEFT_UP]  # one drag, dropped at the end
    assert not [line for line in capsys.readouterr().out.splitlines()
                if line.startswith("Zoom")]


ALT, LEFT_KEY, RIGHT_KEY = (XK.string_to_keysym(name) for name in ("Alt_L", "Left", "Right"))


def alt_keys(key):
    return [(X.KeyPress, ALT), (X.KeyPress, key), (X.KeyRelease, key),
            (X.KeyRelease, ALT)]


BACK_KEYS, FORWARD_KEYS = alt_keys(LEFT_KEY), alt_keys(RIGHT_KEY)


def nav_events(events):
    return [e for e in buttons(events) if e[1] in (ALT, LEFT_KEY, RIGHT_KEY)]


@pytest.mark.parametrize("hand, seconds, expected", [
    (hands.THUMB_LEFT, fm.NAV_HOLD + 0.4, BACK_KEYS),
    (hands.THUMB_RIGHT, fm.NAV_HOLD + 0.4, FORWARD_KEYS),
    (hands.THUMB_LEFT, fm.NAV_HOLD * 5, BACK_KEYS),
    (hands.THUMB_RIGHT, fm.NAV_HOLD * 5, FORWARD_KEYS),
    (hands.THUMB_LEFT, fm.NAV_HOLD / 2, []),
    (hands.THUMB_RIGHT, fm.NAV_HOLD / 2, []),
], ids=["back", "forward", "back-held-long", "forward-held-long", "back-too-short",
        "forward-too-short"])
def test_thumb_sideways_sends_one_back_or_forward_per_hold(
        monkeypatch, hand, seconds, expected):
    events = run_app(monkeypatch, [READY, (seconds, hand), READY])
    assert nav_events(events) == expected


def test_back_can_repeat_after_the_pose_ends(monkeypatch):
    hold = (fm.NAV_HOLD + 0.4, hands.THUMB_LEFT)
    events = run_app(monkeypatch, [READY, hold, READY, hold, READY])
    assert nav_events(events) == BACK_KEYS * 2


def test_switching_between_back_and_forward_needs_a_full_hold(monkeypatch):
    short = fm.NAV_HOLD * 0.6
    script = [READY, (short, hands.THUMB_LEFT), (short, hands.THUMB_RIGHT),
              (short, hands.THUMB_LEFT), READY]
    assert nav_events(run_app(monkeypatch, script)) == []


def test_losing_the_hand_restarts_the_back_hold(monkeypatch):
    short = fm.NAV_HOLD * 0.6
    script = [READY, (short, hands.THUMB_LEFT), (0.5, None),
              (short, hands.THUMB_LEFT), READY]
    assert nav_events(run_app(monkeypatch, script)) == []


def test_pausing_restarts_the_back_hold(monkeypatch):
    short = fm.NAV_HOLD * 0.6
    script = [READY, (short, hands.THUMB_LEFT), HOLD_PALM, READY, HOLD_PALM,
              (short, hands.THUMB_LEFT), READY]
    assert nav_events(run_app(monkeypatch, script)) == []


def test_a_page_pose_restarts_the_back_hold(monkeypatch):
    short = fm.NAV_HOLD * 0.6
    script = [READY, (short, hands.THUMB_LEFT), (0.4, hands.THUMBS_UP),
              (short, hands.THUMB_LEFT), READY]
    assert nav_events(run_app(monkeypatch, script)) == []


def test_a_thumb_pointing_up_still_pages_and_never_goes_back(monkeypatch):
    events = run_app(monkeypatch, [READY, (fm.PAGE_HOLD + 0.4, hands.THUMBS_UP), READY])
    assert nav_events(events) == []
    assert [e for e in buttons(events) if e[1] == PAGE_UP] == PAGE_UP_KEY


def test_back_and_forward_do_nothing_while_paused(monkeypatch):
    events = run_app(monkeypatch, [
        READY, HOLD_PALM, (fm.NAV_HOLD + 0.4, hands.THUMB_LEFT)])
    assert nav_events(events) == []


def test_it_is_off_when_the_setting_is_off(monkeypatch):
    monkeypatch.setattr(fm, "NAV", False)
    events = run_app(monkeypatch, [READY, (fm.NAV_HOLD + 0.4, hands.THUMB_LEFT)])
    assert nav_events(events) == []


def test_pointer_stays_still_for_back_and_just_after(monkeypatch):
    sideways = hands.thumb_to(-1.2)
    moved_fist = [type(p)(x=p.x + 0.1, y=p.y) for p in sideways]
    events = run_app(monkeypatch, [READY, (0.2, moved_fist),
                                   (0.2, hands.make_hand(dx=0.1))])
    assert len(set(positions(events))) == 1
    assert nav_events(events) == []


def test_back_from_the_start_does_not_move_the_pointer(monkeypatch):
    events = run_app(monkeypatch, [(fm.NAV_HOLD + 0.4, hands.THUMB_LEFT)])
    assert positions(events) == []
    assert nav_events(events) == BACK_KEYS


def test_closing_the_fist_after_zoom_does_not_go_back(monkeypatch):
    script = [*STARTED, (fm.NAV_HOLD + 0.2, hands.THUMB_LEFT)]
    assert nav_events(run_app(monkeypatch, script)) == []


def test_back_works_long_after_zoom(monkeypatch):
    script = [*STARTED, (0.3, hands.FIST), (fm.ZOOM_COOLDOWN + 0.5, hands.POINTING),
              (fm.NAV_HOLD + 0.4, hands.THUMB_LEFT)]
    assert nav_events(run_app(monkeypatch, script)) == BACK_KEYS


def test_a_pinch_is_not_back(monkeypatch):
    events = run_app(monkeypatch, [READY, QUICK, (0.3, hands.POINTING)])
    assert nav_events(events) == []


def test_an_open_palm_with_the_thumb_wide_pauses_and_never_goes_back(monkeypatch):
    wide = hands.make_hand(up=("index", "middle", "ring", "little"),
                           thumb=(0.64, 0.60))  # thumb far out to the user's left
    events = run_app(monkeypatch, [READY, (fm.PAUSE_HOLD + 1.0, wide), READY])
    assert nav_events(events) == []


DRIFT = (0.2, hands.make_hand(dx=0.05))  # the hand shifts a little as the fingers come up


def aimed_at(monkeypatch):
    """Where the pointer sits when the hand has been pointing steadily."""
    return positions(run_app(monkeypatch, [READY]))[-1]


def drifted_pose(up, dx=0.05, **kwargs):
    return hands.make_hand(up=up, dx=dx, **kwargs)


def test_right_click_lands_where_you_aimed_not_where_the_hand_drifted(monkeypatch):
    aim = aimed_at(monkeypatch)
    three = (fm.RIGHT_HOLD + 0.4, drifted_pose(("index", "middle", "ring")))
    events = run_app(monkeypatch, [READY, DRIFT, three])
    assert positions(events)[-1] == aim
    assert [e for e in buttons(events) if e[1] == 3] == [(X.ButtonPress, 3),
                                                         (X.ButtonRelease, 3)]


def test_the_pointer_did_follow_the_drift_before_it_went_back(monkeypatch):
    # Without this, the tests here could pass only because nothing ever moved
    aim = aimed_at(monkeypatch)
    three = (0.3, drifted_pose(("index", "middle", "ring")))
    events = run_app(monkeypatch, [READY, DRIFT, three])
    assert any(position != aim for position in positions(events))


def test_scrolling_starts_where_you_aimed(monkeypatch):
    aim = aimed_at(monkeypatch)
    two = (0.5, drifted_pose(("index", "middle"), thumb_out=False))
    events = run_app(monkeypatch, [READY, DRIFT, two])
    assert positions(events)[-1] == aim


def test_zoom_starts_where_you_aimed(monkeypatch):
    aim = aimed_at(monkeypatch)
    pinky = (fm.ZOOM_HOLD + 0.3, drifted_pose(("little",)))
    events = run_app(monkeypatch, [READY, DRIFT, pinky])
    assert positions(events)[-1] == aim


def test_a_pointer_that_was_already_still_does_not_move_back(monkeypatch):
    resting = (fm.ROLLBACK + 0.6, hands.POINTING)
    three = (fm.RIGHT_HOLD + 0.4, hands.make_hand(up=("index", "middle", "ring")))
    plain = run_app(monkeypatch, [READY, resting])
    events = run_app(monkeypatch, [READY, resting, three])
    assert positions(events) == positions(plain)  # no extra movement at all


def test_the_pointer_goes_back_only_once_per_move(monkeypatch):
    aim = aimed_at(monkeypatch)
    two = (0.4, drifted_pose(("index", "middle"), thumb_out=False))
    three = (0.4, drifted_pose(("index", "middle", "ring")))
    events = run_app(monkeypatch, [READY, DRIFT, two, three])
    assert positions(events)[-1] == aim


def test_rollback_can_be_turned_off(monkeypatch):
    monkeypatch.setattr(fm, "ROLLBACK", 0)
    aim = aimed_at(monkeypatch)
    three = (fm.RIGHT_HOLD + 0.4, drifted_pose(("index", "middle", "ring")))
    events = run_app(monkeypatch, [READY, DRIFT, three])
    assert positions(events)[-1] != aim


def test_a_longer_rollback_goes_back_further(monkeypatch):
    # The hand keeps moving to the picture's left (the pointer moves left) until the
    # pose starts. A longer ROLLBACK reaches an earlier position, which is further right.
    walk = [(0.1, hands.make_hand(dx=0.02 * step)) for step in range(1, 9)]
    pose = (0.4, drifted_pose(("index", "middle", "ring"), dx=0.16))
    monkeypatch.setattr(fm, "ROLLBACK", 0.2)
    short = positions(run_app(monkeypatch, [READY, *walk, pose]))[-1]
    monkeypatch.setattr(fm, "ROLLBACK", 0.6)
    long = positions(run_app(monkeypatch, [READY, *walk, pose]))[-1]
    assert long[0] > short[0]
