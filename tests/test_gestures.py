"""Gesture rules. Values follow the settings, so tuning does not break tests."""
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
