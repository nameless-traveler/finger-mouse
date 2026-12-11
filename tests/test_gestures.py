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
