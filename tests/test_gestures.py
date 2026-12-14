"""Gesture rules. Values follow the settings, so tuning does not break tests."""
from types import SimpleNamespace

import hands
import pytest

import finger_mouse as fm

SIZE = (640, 480)
OPEN = fm.RELEASE + 0.2
SHUT = fm.PINCH / 2
BETWEEN = (fm.PINCH + fm.RELEASE) / 2
SHORT = fm.MAX_PINCH_TIME / 2
LONG = fm.MAX_PINCH_TIME + 0.5


def test_screen_mapping_stays_on_screen():
    assert fm.to_screen(0.25, 0.25, 0.75, 1920) == 0
    assert fm.to_screen(0.75, 0.25, 0.75, 1920) == 1919
    assert fm.to_screen(-1.0, 0.25, 0.75, 1920) == 0
    assert fm.to_screen(2.0, 0.25, 0.75, 1920) == 1919


def test_smoothing_moves_toward_target_without_overshoot():
    assert fm.smooth(None, (5, 6)) == (5, 6)
    x, y = fm.smooth((0, 0), (10, 0))
    assert 0 < x < 10 and y == 0


def test_pinch_ratio_separates_open_and_pinched():
    assert fm.pinch_ratio(hands.POINTING, *SIZE) > fm.RELEASE
    assert fm.pinch_ratio(hands.PINCHED, *SIZE) < fm.PINCH


@pytest.mark.parametrize("frames, clicks", [
    ([(OPEN, 0), (SHUT, 0.01), (OPEN, SHORT)], 1),
    ([(OPEN, 0), (SHUT, 0.01), (OPEN, LONG)], 0),
    ([(SHUT, 0), (OPEN, 0.01)], 0),
    ([(OPEN, 0), (SHUT, 0.01), (BETWEEN, 0.02), (SHUT, 0.03), (OPEN, SHORT)], 1),
], ids=["quick", "too-long", "starts-pinched", "jitter"])
def test_pinch_clicks(frames, clicks):
    pinch = fm.Pinch()
    assert sum(pinch.update(ratio, now) for ratio, now in frames) == clicks


@pytest.mark.parametrize("hand, two, palm", [
    (hands.POINTING, False, False),
    (hands.PINCHED, False, False),
    (hands.TWO_FINGERS, True, False),
    (hands.OPEN_PALM, False, True),
    (hands.FIST, False, False),
    (hands.make_hand(up=tuple(hands.FINGERS), thumb_out=False), False, False),
], ids=["pointing", "pinched", "two-fingers", "palm", "fist", "thumb-tucked"])
def test_poses_are_told_apart(hand, two, palm):
    assert fm.two_fingers(hand, *SIZE) is two
    assert fm.open_palm(hand, *SIZE) is palm


def test_scroll_waits_then_counts_both_directions():
    scroll, step, ready = fm.Scroll(), fm.SCROLL_STEP, fm.SCROLL_DELAY + 0.01
    assert scroll.update(True, 0.5, 0) == 0
    assert scroll.update(True, 0.5, ready) == 0
    assert scroll.update(True, 0.5 - 2.5 * step, ready + 0.1) == 2
    assert scroll.update(True, 0.5 - 0.5 * step, ready + 0.2) == -1


def test_scroll_does_not_jump_after_fingers_are_lowered():
    scroll = fm.Scroll()
    scroll.update(True, 0.5, 0)
    scroll.update(True, 0.5, fm.SCROLL_DELAY + 0.01)
    assert scroll.update(False, 0.1, 1) == 0
    assert scroll.update(True, 0.9, 2) == 0


def test_hold_toggle_fires_once_per_hold():
    toggle, hold = fm.HoldToggle(), fm.PAUSE_HOLD
    times = (0, hold / 2, hold + 0.01, hold * 3)
    assert [toggle.update(True, t) for t in times] == [False, False, True, False]
    assert not toggle.update(False, hold * 4)
    assert not toggle.update(True, hold * 5)
    assert toggle.update(True, hold * 6 + 0.01)


THREE_FINGERS = hands.make_hand(up=("index", "middle", "ring"))
SCREEN = SimpleNamespace(width=1920, height=1080)


@pytest.mark.parametrize("hand, three", [
    (THREE_FINGERS, True),
    (hands.POINTING, False),
    (hands.TWO_FINGERS, False),
    (hands.OPEN_PALM, False),
    (hands.make_hand(up=tuple(hands.FINGERS), thumb_out=False), False),
], ids=["three", "pointing", "two", "palm", "four-thumb-tucked"])
def test_three_finger_pose(hand, three):
    assert fm.three_fingers(hand, *SIZE) is three


def test_three_fingers_is_not_scroll_or_pause():
    assert not fm.two_fingers(THREE_FINGERS, *SIZE)
    assert not fm.open_palm(THREE_FINGERS, *SIZE)


def test_drag_waits_for_real_movement():
    drag, aim = fm.Drag(), (500, 500)
    assert drag.update((100, 100), aim, SCREEN) is None
    assert drag.update((100 + fm.DRAG_START / 2, 100), aim, SCREEN) is None
    move = fm.DRAG_START + 10
    expected = (500 + move * fm.DRAG_SPEED, 500)
    assert drag.update((100 + move, 100), aim, SCREEN) == pytest.approx(expected)


def test_drag_stays_on_screen():
    drag = fm.Drag()
    drag.update((0, 0), (500, 500), SCREEN)
    assert drag.update((-9000, 9000), (500, 500), SCREEN) == (0, 1079)


def test_drag_speed_scales_both_directions(monkeypatch):
    monkeypatch.setattr(fm, "DRAG_SPEED", 0.5)
    drag = fm.Drag()
    drag.update((100, 100), (500, 500), SCREEN)
    assert drag.update((300, 200), (500, 500), SCREEN) == (600, 550)


def test_finger_cutoffs_follow_the_settings(monkeypatch):
    three = hands.make_hand(up=("index", "middle", "ring"))
    assert fm.two_fingers(hands.TWO_FINGERS, *SIZE)
    assert fm.three_fingers(three, *SIZE)
    assert fm.open_palm(hands.OPEN_PALM, *SIZE)
    monkeypatch.setattr(fm, "STRAIGHT", 99)  # nothing counts as straight
    assert not fm.two_fingers(hands.TWO_FINGERS, *SIZE)
    assert not fm.three_fingers(three, *SIZE)
    assert not fm.open_palm(hands.OPEN_PALM, *SIZE)
    monkeypatch.undo()
    monkeypatch.setattr(fm, "FOLDED", 0.0)  # nothing counts as folded
    assert not fm.two_fingers(hands.TWO_FINGERS, *SIZE)
    assert not fm.three_fingers(three, *SIZE)


def test_thumb_away_follows_the_setting(monkeypatch):
    assert fm.open_palm(hands.OPEN_PALM, *SIZE)
    monkeypatch.setattr(fm, "THUMB_AWAY", 99)
    assert not fm.open_palm(hands.OPEN_PALM, *SIZE)


def thumb_at(rise):
    """A fist whose thumb tip is `rise` palm lengths above the index knuckle."""
    return hands.make_hand(up=(), thumb=(0.40, 0.60 - rise * 0.2))


@pytest.mark.parametrize("hand, page", [
    (hands.THUMBS_UP, 1),
    (hands.THUMBS_DOWN, -1),
    (hands.FIST, 0),
    (hands.make_hand(up=(), thumb_out=False), 0),
    (hands.POINTING, 0),
    (hands.TWO_FINGERS, 0),
    (hands.OPEN_PALM, 0),
    (hands.PINCHED, 0),
    (thumb_at(fm.THUMB_RISE / 2), 0),
    (thumb_at(-fm.THUMB_RISE / 2), 0),
    (thumb_at(fm.THUMB_RISE * 1.5), 1),
    (thumb_at(-fm.THUMB_RISE * 1.5), -1),
], ids=["up", "down", "fist", "thumb-tucked", "pointing", "two-fingers", "palm",
        "pinched", "small-rise", "small-drop", "rise-just-enough", "drop-just-enough"])
def test_thumb_page_pose(hand, page):
    assert fm.thumb_page(hand, *SIZE) == page


def test_thumb_page_needs_all_four_fingers_folded():
    thumb_up_pointing = hands.make_hand(up=("index",), thumb=(0.40, 0.35))
    assert fm.thumb_page(thumb_up_pointing, *SIZE) == 0


def test_thumb_page_follows_the_settings(monkeypatch):
    monkeypatch.setattr(fm, "THUMB_RISE", 99)
    assert fm.thumb_page(hands.THUMBS_UP, *SIZE) == 0
    assert fm.thumb_page(hands.THUMBS_DOWN, *SIZE) == 0
    monkeypatch.undo()
    monkeypatch.setattr(fm, "FOLDED", 0.0)
    assert fm.thumb_page(hands.THUMBS_UP, *SIZE) == 0


@pytest.mark.parametrize("hand, expected", [
    (hands.PINKY_ONLY, True),
    (hands.mirrored(hands.PINKY_ONLY), True),
    (hands.make_hand(up=("little",), thumb_out=False), True),
    (hands.make_hand(up=("little",), thumb=(0.40, 0.35)), True),  # thumb is ignored
    (hands.POINTING, False),
    (hands.FIST, False),
    (hands.TWO_FINGERS, False),
    (hands.OPEN_PALM, False),
    (hands.make_hand(up=("ring", "little")), False),
    (hands.make_hand(up=("index", "little")), False),
    (hands.make_hand(up=("middle", "little")), False),
], ids=["pinky", "pinky-other-hand", "pinky-thumb-tucked", "pinky-thumb-up", "pointing",
        "fist", "two-fingers", "palm", "ring-and-pinky", "index-and-pinky",
        "middle-and-pinky"])
def test_pinky_only_pose(hand, expected):
    assert fm.pinky_only(hand, *SIZE) is expected


@pytest.mark.parametrize("hand, expected", [
    (hands.FIST, True),
    (hands.make_hand(up=(), thumb_out=False), True),
    (hands.THUMBS_UP, True),  # a thumb on its own never stops a fist
    (hands.THUMBS_DOWN, True),
    (hands.mirrored(hands.FIST), True),
    (hands.POINTING, False),
    (hands.PINKY_ONLY, False),
    (hands.OPEN_PALM, False),
], ids=["fist", "fist-thumb-tucked", "thumbs-up", "thumbs-down", "fist-other-hand",
        "pointing", "pinky", "palm"])
def test_is_fist_pose(hand, expected):
    assert fm.is_fist(hand, *SIZE) is expected


@pytest.mark.parametrize("degrees", [-45, -20, -5, 0, 5, 20, 45])
@pytest.mark.parametrize("flip", [False, True], ids=["one-hand", "other-hand"])
def test_palm_tilt_is_in_degrees_towards_your_right(degrees, flip):
    pose = hands.mirrored(hands.OPEN_PALM) if flip else hands.OPEN_PALM
    hand = hands.tilted(pose, degrees)
    assert fm.palm_tilt(hand, *SIZE) == pytest.approx(degrees, abs=0.01)


def test_palm_tilt_matches_the_mirrored_pointer():
    # Moving your hand to your right moves the picture's left, and the tilt agrees
    right = hands.tilted(hands.OPEN_PALM, 30)
    assert right[12].x < right[9].x  # fingertips lean to the picture's left
    assert fm.palm_tilt(right, *SIZE) > 0


def test_an_open_palm_is_still_an_open_palm_when_tilted():
    for degrees in (-40, -20, 20, 40):
        assert fm.open_palm(hands.tilted(hands.OPEN_PALM, degrees), *SIZE)


def run_zoom(steps, **settings):
    """Feed the zoom state machine: list of (seconds, pose) -> list of results."""
    zoom, now, results = fm.Zoom(), 0.0, []
    for seconds, pose in steps:
        for _ in range(round(seconds * 30)):
            now += 1 / 30
            pinky, palm, fist, tilt = pose
            results.append(zoom.update(now, pinky, palm, fist, tilt))
    return zoom, results


PINKY = (True, False, False, 0)
UPRIGHT = (False, True, False, 0)
RIGHT_TILT = (False, True, False, 35)
LEFT_TILT = (False, True, False, -35)
FIST_POSE = (False, False, True, 0)


def test_zoom_state_machine_one_step_per_tilt():
    zoom, results = run_zoom([(0.8, PINKY), (0.6, UPRIGHT), (0.5, RIGHT_TILT),
                              (0.5, UPRIGHT), (0.5, LEFT_TILT)])
    assert [r for r in results if r] == [fm.ZOOM_STEPS, -fm.ZOOM_STEPS]
    assert zoom.state == "active"


def test_zoom_steps_follow_the_setting(monkeypatch):
    monkeypatch.setattr(fm, "ZOOM_STEPS", 3)
    _, results = run_zoom([(0.8, PINKY), (0.6, UPRIGHT), (0.5, RIGHT_TILT)])
    assert [r for r in results if r] == [3]


def test_zoom_tilt_follows_the_settings(monkeypatch):
    monkeypatch.setattr(fm, "ZOOM_TILT", 50)  # 35 degrees is no longer enough
    _, results = run_zoom([(0.8, PINKY), (0.6, UPRIGHT), (0.5, RIGHT_TILT)])
    assert not any(results)


def test_a_tilt_beyond_the_far_limit_is_ignored():
    far = (False, True, False, fm.ZOOM_FAR + 20)
    _, results = run_zoom([(0.8, PINKY), (0.6, UPRIGHT), (0.5, far)])
    assert not any(results)


def test_zoom_must_be_armed_with_the_pinky_pose_first():
    zoom, results = run_zoom([(0.6, UPRIGHT), (0.5, RIGHT_TILT)])
    assert zoom.state == "idle" and not any(results)


def test_a_fist_stops_zoom_and_starts_the_cooldown():
    zoom, _ = run_zoom([(0.8, PINKY), (0.6, UPRIGHT), (0.1, FIST_POSE)])
    assert zoom.state == "idle"
    assert zoom.cooling(zoom.ended + fm.ZOOM_COOLDOWN / 2)
    assert not zoom.cooling(zoom.ended + fm.ZOOM_COOLDOWN * 2)
    _, again = run_zoom([(0.8, PINKY), (0.6, UPRIGHT), (0.1, FIST_POSE),
                         (0.5, RIGHT_TILT)])
    assert not any(again)
    assert zoom.reason == "fist"


def test_zoom_ends_by_itself_after_the_idle_time():
    zoom, results = run_zoom([(0.8, PINKY), (0.6, UPRIGHT),
                              (fm.ZOOM_IDLE + 1, UPRIGHT), (0.5, RIGHT_TILT)])
    assert zoom.state == "idle" and not any(results)


def test_zoom_wheel_always_lets_go_of_ctrl(monkeypatch):
    sent = []

    def fake_input(_screen, kind, detail=0, **_):
        sent.append((kind, detail))
        if kind == fm.X.ButtonPress:
            raise RuntimeError("the X server went away")

    monkeypatch.setattr(fm.xtest, "fake_input", fake_input)
    screen = SimpleNamespace(sync=lambda: None)
    with pytest.raises(RuntimeError):
        fm.zoom_wheel(screen, 37, 2)
    assert sent[-1] == (fm.X.KeyRelease, 37)


@pytest.mark.parametrize("hand, expected", [
    (hands.THUMB_LEFT, -1),
    (hands.THUMB_RIGHT, 1),
    (hands.mirrored(hands.THUMB_LEFT), 1),  # the same shape on the other side
    (hands.thumb_to(1.2, rise=0.3), 1),  # a slightly raised thumb is still sideways
    (hands.thumb_to(-1.2, rise=-0.3), -1),
    (hands.thumb_to(fm.THUMB_SIDE / 2), 0),  # thumb only a little out
    (hands.thumb_to(-fm.THUMB_SIDE / 2), 0),
    (hands.FIST, 0),  # the usual loose fist
    (hands.make_hand(up=(), thumb_out=False), 0),
    (hands.THUMBS_UP, 0),
    (hands.THUMBS_DOWN, 0),
    (hands.thumb_to(1.0, rise=1.4), 0),  # up and out, but mostly up
    (hands.POINTING, 0),
    (hands.OPEN_PALM, 0),
    (hands.PINKY_ONLY, 0),
    (hands.make_hand(up=("index", "middle", "ring", "little"), thumb=(0.28, 0.60)), 0),  # open palm, thumb wide
    (hands.make_hand(thumb=(0.28, 0.60)), 0),  # pointing, thumb wide
    (hands.make_hand(up=("index", "middle"), thumb=(0.64, 0.60)), 0),  # scroll pose
], ids=["left", "right", "other-hand", "right-raised", "left-lowered", "a-little-right",
        "a-little-left", "loose-fist", "thumb-tucked", "thumbs-up", "thumbs-down",
        "mostly-up", "pointing", "palm", "pinky", "palm-thumb-wide", "pointing-thumb-wide",
        "scroll-thumb-wide"])
def test_thumb_nav_pose(hand, expected):
    assert fm.thumb_nav(hand, *SIZE) == expected


@pytest.mark.parametrize("hand, expected", [
    (hands.thumb_to(1.2, rise=0.7), 0),  # up and out, but mostly out: not a page key
    (hands.thumb_to(0.4, rise=1.2), 1),
    (hands.thumb_to(0.4, rise=-1.2), -1),
], ids=["mostly-out", "up", "down"])
def test_a_thumb_pointing_sideways_is_not_a_page_key(hand, expected):
    assert fm.thumb_page(hand, *SIZE) == expected


def test_thumb_nav_follows_the_settings(monkeypatch):
    monkeypatch.setattr(fm, "THUMB_SIDE", 99)
    assert fm.thumb_nav(hands.THUMB_LEFT, *SIZE) == 0
    assert fm.thumb_nav(hands.THUMB_RIGHT, *SIZE) == 0


def test_press_with_alt_always_lets_go_of_alt(monkeypatch):
    sent = []

    def fake_input(_screen, kind, detail=0, **_):
        sent.append((kind, detail))
        if kind == fm.X.KeyPress and detail == 50:
            raise RuntimeError("the X server went away")

    monkeypatch.setattr(fm.xtest, "fake_input", fake_input)
    screen = SimpleNamespace(sync=lambda: None)
    with pytest.raises(RuntimeError):
        fm.press_with_alt(screen, 64, 50)
    assert sent[-1] == (fm.X.KeyRelease, 64)
