"""Finger mouse: pointer, clicks, drag, scroll, page keys, back, zoom, pause. Ctrl+C quits."""
import math
import shutil
import signal
import subprocess
import time
from collections import deque

import cv2
import mediapipe as mp
import psutil
from mediapipe.tasks.python import BaseOptions, vision
from Xlib import XK, X, display
from Xlib.ext import xtest

ACTIVE_FPS, IDLE_FPS = 15, 5
IDLE_AFTER = 2.0  # seconds without a hand before slowing down
# Part of the camera view that maps to the whole screen (0 to 1)
LEFT, RIGHT, TOP, BOTTOM = 0.25, 0.75, 0.25, 0.70
MIN_ALPHA, MAX_ALPHA = 0.2, 0.8  # lower = smoother, higher = faster
FAST_DISTANCE = 200  # pixels; bigger moves get less smoothing

# Pinch = thumb tip to index tip distance, divided by palm length
FREEZE, PINCH, RELEASE = 0.55, 0.28, 0.42
MAX_PINCH_TIME = 0.7  # held longer: no click, move your hand to drag
DOUBLE_HOLD = 0.5  # keep pointer still after a click, for double-click
ROLLBACK = 0.3  # seconds: a finger pose puts the pointer back to where it was this long ago


def pinch_ratio(hand, width, height):
    def gap(a, b):
        return math.hypot((hand[a].x - hand[b].x) * width,
                          (hand[a].y - hand[b].y) * height)
    return gap(4, 8) / max(gap(0, 9), 1e-6)


class Pinch:
    def __init__(self):
        self.reset()

    def reset(self):
        self.armed = False  # fingers must be seen open before a pinch counts
        self.since = None

    def update(self, ratio, now):
        """Return True when a quick pinch has just been released."""
        if self.since is None:
            if ratio > RELEASE:
                self.armed = True
            elif ratio < PINCH and self.armed:
                self.since = now
        elif ratio > RELEASE:
            quick = now - self.since <= MAX_PINCH_TIME
            self.since = None
            return quick
        return False

SCROLL_DELAY = 0.2  # hold the two-finger pose this long before scrolling
SCROLL_STEP = 0.044  # higher = less sensitive
INVERT_SCROLL = False  # True reverses the direction


STRAIGHT = 1.15  # finger counts as straight above this reach (higher = stricter)
FOLDED = 1.05  # finger counts as folded below this reach (lower = stricter)
THUMB_AWAY = 0.5  # open palm: thumb tip this far from the index knuckle, in palm lengths


def finger_reach(hand, width, height, tip):
    """Fingertip distance from the wrist, compared with its middle joint."""
    def from_wrist(i):
        return math.hypot((hand[i].x - hand[0].x) * width,
                          (hand[i].y - hand[0].y) * height)
    return from_wrist(tip) / max(from_wrist(tip - 2), 1e-6)


def two_fingers(hand, width, height):
    """Index and middle fingers straight, ring and little fingers folded."""
    index, middle, ring, little = (
        finger_reach(hand, width, height, tip) for tip in (8, 12, 16, 20))
    return (index > STRAIGHT and middle > STRAIGHT
            and ring < FOLDED and little < FOLDED)


class Scroll:
    def __init__(self):
        self.reset()

    def reset(self):
        self.since = self.anchor = None

    def update(self, posing, y, now):
        """Return wheel steps: positive = hand moved up."""
        if not posing:
            self.reset()
            return 0
        if self.since is None:
            self.since = now
        if self.anchor is None:
            if now - self.since >= SCROLL_DELAY:
                self.anchor = y
            return 0
        steps = int((self.anchor - y) / SCROLL_STEP)
        self.anchor -= steps * SCROLL_STEP
        return steps

PAUSE_HOLD = 1.0  # seconds to hold an open palm to pause or resume


def open_palm(hand, width, height):
    """All four fingers straight and the thumb held well away."""
    def gap(a, b):
        return math.hypot((hand[a].x - hand[b].x) * width,
                          (hand[a].y - hand[b].y) * height)
    straight = all(gap(tip, 0) > STRAIGHT * gap(tip - 2, 0)
                   for tip in (8, 12, 16, 20))
    return straight and gap(4, 5) > THUMB_AWAY * gap(0, 9)


class HoldToggle:
    def __init__(self, hold=PAUSE_HOLD):
        self.hold = hold
        self.reset()

    def reset(self):
        self.since = None
        self.done = False

    def update(self, posing, now):
        """Return True once per hold. The pose must end before it can fire again."""
        if not posing:
            self.reset()
            return False
        if self.since is None:
            self.since = now
        if not self.done and now - self.since >= self.hold:
            self.done = True
            return True
        return False


def notify(message):
    print(message)
    if shutil.which("notify-send"):
        subprocess.Popen(["notify-send", "-t", "1500",
                          "-h", "string:x-canonical-private-synchronous:fingermouse",
                          "Finger mouse", message])


RIGHT_HOLD = 0.5  # seconds to hold three fingers up to right-click
DRAG_START = 60  # screen pixels the hand must move before a drag begins
DRAG_SPEED = 0.65  # drag speed compared with the pointer (lower = slower)


def three_fingers(hand, width, height):
    """Index, middle and ring fingers straight, little finger folded."""
    index, middle, ring, little = (
        finger_reach(hand, width, height, tip) for tip in (8, 12, 16, 20))
    return (index > STRAIGHT and middle > STRAIGHT and ring > STRAIGHT
            and little < FOLDED)


PAGE_HOLD = 0.5  # seconds to hold a thumbs up or down to send Page Up or Page Down
THUMB_RISE = 0.5  # thumb tip above or below the index knuckle, in palm lengths


NAV = True  # False turns back and forward off
NAV_HOLD = 0.5  # seconds to hold a fist with the thumb sideways for back or forward
THUMB_SIDE = 0.8  # thumb tip sideways from the index knuckle, in palm lengths


def thumb_offsets(hand, width, height):
    """Where the thumb tip is from the index knuckle, in palm lengths: (rise, side).

    Rise is positive upwards. Side is positive towards your right: the camera sees
    you from the front, so your right is the left of the picture.
    """
    palm = max(math.hypot((hand[0].x - hand[9].x) * width,
                          (hand[0].y - hand[9].y) * height), 1e-6)
    rise = (hand[5].y - hand[4].y) * height / palm  # image y grows downwards
    side = (hand[5].x - hand[4].x) * width / palm
    return rise, side


def thumb_page(hand, width, height):
    """Fist with the thumb up (1) or down (-1), or 0 for anything else."""
    if not is_fist(hand, width, height):
        return 0
    rise, side = thumb_offsets(hand, width, height)
    if abs(side) > abs(rise):  # pointing sideways, which is back or forward
        return 0
    return 1 if rise > THUMB_RISE else -1 if rise < -THUMB_RISE else 0


def thumb_nav(hand, width, height):
    """Fist with the thumb out to your left (-1, back) or right (1, forward), else 0."""
    if not is_fist(hand, width, height):
        return 0
    rise, side = thumb_offsets(hand, width, height)
    if abs(rise) >= abs(side):  # pointing up or down, which is a page key
        return 0
    return 1 if side > THUMB_SIDE else -1 if side < -THUMB_SIDE else 0


def press_with_alt(screen, alt, key):
    """Alt plus a key, such as Alt+Left for back. Alt is always let go."""
    xtest.fake_input(screen, X.KeyPress, alt)
    try:
        xtest.fake_input(screen, X.KeyPress, key)
        xtest.fake_input(screen, X.KeyRelease, key)
    finally:
        xtest.fake_input(screen, X.KeyRelease, alt)
        screen.sync()


ZOOM = True  # False turns tilt zoom off
ZOOM_HOLD = 0.5  # seconds to hold the pinky-only pose to start zoom
ZOOM_TILT = 20  # degrees the open palm must lean from upright to zoom one step
ZOOM_NEUTRAL = 10  # degrees from upright that still counts as neutral
ZOOM_SETTLE = 0.2  # seconds at neutral before the next tilt counts
ZOOM_FAR = 60  # beyond this lean the hand is not upright, so the tilt is ignored
ZOOM_STEPS = 1  # mouse wheel clicks sent for each tilt
ZOOM_GRACE = 2.5  # seconds to open the palm after the pinky, and to forgive a missing pose
ZOOM_IDLE = 10.0  # seconds without a tilt before zoom ends by itself
ZOOM_COOLDOWN = 0.5  # seconds after zoom ends with no pointer movement or page keys


def pinky_only(hand, width, height):
    """Little finger straight, index, middle and ring folded. The thumb is ignored."""
    index, middle, ring, little = (
        finger_reach(hand, width, height, tip) for tip in (8, 12, 16, 20))
    return little > STRAIGHT and max(index, middle, ring) < FOLDED


def is_fist(hand, width, height):
    """All four fingers folded. The thumb is ignored."""
    return all(finger_reach(hand, width, height, tip) < FOLDED
               for tip in (8, 12, 16, 20))


def palm_tilt(hand, width, height):
    """How far the hand leans, in degrees: 0 upright, positive towards your right.

    The camera sees you from the front, so your right is the left of the picture.
    """
    dx = (hand[9].x - hand[0].x) * width
    dy = (hand[9].y - hand[0].y) * height
    return -math.degrees(math.atan2(dx, -dy))


class Zoom:
    """Pinky only, then open palm, then tilt: one zoom step for each tilt.

    Every tilt has to start from neutral (upright). A fist at any time stops it.
    """

    def __init__(self):
        self.ended = -1e9
        self.reset()

    def reset(self):
        self.reason = ""  # why zoom ended or was cancelled, for the message
        self.state = "idle"  # idle, armed (pinky seen) or active (palm seen)
        self.since = None  # when the pinky-only pose began
        self.seen = None  # last time a pose of the sequence was seen
        self.acted = None  # last tilt, or when zoom turned on
        self.settled = None  # when the hand came back to neutral
        self.locked = True  # must return to neutral before the next tilt

    @property
    def busy(self):
        return self.state != "idle"

    def cooling(self, now):
        return now - self.ended < ZOOM_COOLDOWN

    def stop(self, now, reason):
        self.reset()
        self.ended = now
        self.reason = reason

    def update(self, now, pinky, palm, fist, tilt):
        """Return wheel steps: positive = zoom in (tilt right), negative = zoom out."""
        if fist and self.busy:
            self.stop(now, "fist")
            return 0
        if self.state == "idle":
            if pinky:
                if self.since is None:
                    self.since = now
                if now - self.since >= ZOOM_HOLD:
                    self.state, self.seen = "armed", now
            else:
                self.since = None
            return 0
        if self.state == "armed":
            if palm:
                self.state, self.seen, self.acted = "active", now, now
            elif pinky:
                self.seen = now
            elif now - self.seen > ZOOM_GRACE:
                self.reset()
                self.reason = f"no open palm within {ZOOM_GRACE:g} s"
            return 0
        if not palm:  # active, but the palm is not open right now
            if now - self.seen > ZOOM_GRACE:
                self.stop(now, f"open palm not seen for {ZOOM_GRACE:g} s")
            return 0
        self.seen = now
        if now - self.acted > ZOOM_IDLE:
            self.stop(now, f"no tilt for {ZOOM_IDLE:g} s")
            return 0
        if abs(tilt) < ZOOM_NEUTRAL:
            if self.settled is None:
                self.settled = now
            if now - self.settled >= ZOOM_SETTLE:
                self.locked = False
            return 0
        self.settled = None
        if abs(tilt) >= ZOOM_TILT and abs(tilt) <= ZOOM_FAR and not self.locked:
            self.locked = True
            self.acted = now
            return ZOOM_STEPS if tilt > 0 else -ZOOM_STEPS
        return 0


def zoom_wheel(screen, ctrl, steps):
    """Ctrl plus mouse wheel, which zooms in most apps. Ctrl is always let go."""
    button = 4 if steps > 0 else 5  # wheel up zooms in
    xtest.fake_input(screen, X.KeyPress, ctrl)
    try:
        for _ in range(abs(steps)):
            xtest.fake_input(screen, X.ButtonPress, button)
            xtest.fake_input(screen, X.ButtonRelease, button)
    finally:
        xtest.fake_input(screen, X.KeyRelease, ctrl)
        screen.sync()


def hand_point(hand, size):
    """A knuckle's position in screen pixels. It barely moves when you pinch."""
    return ((1 - hand[9].x) * size.width / (RIGHT - LEFT),
            hand[9].y * size.height / (BOTTOM - TOP))


class Drag:
    """Follows the hand during a long pinch, once it has moved far enough."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.origin = self.start = None
        self.active = False  # True while the left button is held down

    def update(self, point, position, size):
        """Return where to drag the pointer, or None if not dragging yet."""
        if self.origin is None:
            self.origin, self.start = point, position
        dx, dy = point[0] - self.origin[0], point[1] - self.origin[1]
        if not self.active and math.hypot(dx, dy) < DRAG_START:
            return None
        return (min(max(self.start[0] + dx * DRAG_SPEED, 0), size.width - 1),
                min(max(self.start[1] + dy * DRAG_SPEED, 0), size.height - 1))


def to_screen(value, low, high, size):
    ratio = min(max((value - low) / (high - low), 0.0), 1.0)
    return ratio * (size - 1)


def smooth(old, new):
    if old is None:
        return new
    distance = math.dist(old, new)
    alpha = MIN_ALPHA + (MAX_ALPHA - MIN_ALPHA) * min(distance / FAST_DISTANCE, 1.0)
    return tuple(o + alpha * (n - o) for o, n in zip(old, new))


def main():
    screen = display.Display()
    size = screen.screen().root.get_geometry()
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )
    cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise SystemExit("Could not open the camera. Close other apps that use it.")

    proc = psutil.Process()
    proc.cpu_percent()
    start = last = last_seen = time.monotonic()
    position = None
    pinch = Pinch()
    scroll = Scroll()
    toggle = HoldToggle()
    paused = False
    right = HoldToggle(RIGHT_HOLD)
    drag = Drag()
    page_up, page_down = HoldToggle(PAGE_HOLD), HoldToggle(PAGE_HOLD)
    back, forward = HoldToggle(NAV_HOLD), HoldToggle(NAV_HOLD)
    alt = screen.keysym_to_keycode(XK.string_to_keysym("Alt_L"))
    nav_keys = {-1: screen.keysym_to_keycode(XK.string_to_keysym("Left")),
                1: screen.keysym_to_keycode(XK.string_to_keysym("Right"))}
    zoom = Zoom()
    ctrl = screen.keysym_to_keycode(XK.string_to_keysym("Control_L"))
    trail = deque()  # (time, x, y) of the pointer while it followed the finger

    def rollback(now):
        """Making a finger pose shifts the hand a little, and the pointer follows it
        before the pose is seen. Go back to where the pointer was ROLLBACK ago."""
        nonlocal position
        if not trail or position is None or now - trail[-1][0] > ROLLBACK:
            trail.clear()
            return
        earlier = [point for point in trail if point[0] <= now - ROLLBACK]
        _, x, y = earlier[-1] if earlier else trail[0]
        trail.clear()
        if (round(x), round(y)) != (round(position[0]), round(position[1])):
            position = (x, y)
            xtest.fake_input(screen, X.MotionNotify, x=round(x), y=round(y))
            screen.sync()

    def zoom_note(before, reason):  # tell the user why zoom ended
        if before == "active":
            notify(f"Zoom off ({reason})")
        elif before == "armed":
            notify(f"Zoom start cancelled ({reason})")
    page_keys = {1: screen.keysym_to_keycode(XK.string_to_keysym("Prior")),
                 -1: screen.keysym_to_keycode(XK.string_to_keysym("Next"))}

    def drop():  # never leave the left button held down
        if drag.active:
            xtest.fake_input(screen, X.ButtonRelease, 1)
            screen.sync()
            print("Drop")
        drag.reset()

    hold_until = 0.0
    peak_ram = 0
    print("Finger mouse is on. Hold an open palm to pause. Press Ctrl+C here to quit.")
    try:
        with vision.HandLandmarker.create_from_options(options) as tracker:
            while True:
                if not cap.grab():
                    print("Camera stopped sending frames.")
                    break
                now = time.monotonic()
                fps = ACTIVE_FPS if not paused and now - last_seen < IDLE_AFTER else IDLE_FPS
                if now - last < 1 / fps - 0.005:
                    continue
                last = now
                ok, frame = cap.retrieve()
                if not ok:
                    continue
                image = mp.Image(image_format=mp.ImageFormat.SRGB,
                                 data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                result = tracker.detect_for_video(image, int((now - start) * 1000))
                peak_ram = max(peak_ram, proc.memory_info().rss)
                if not result.hand_landmarks:
                    if now - last_seen > 0.3:
                        drop()
                        right.reset()
                        page_up.reset()
                        page_down.reset()
                        back.reset()
                        forward.reset()
                        position = None
                        pinch.reset()
                        scroll.reset()
                        toggle.reset()
                    if zoom.busy and now - last_seen > ZOOM_GRACE:
                        zoom_note(zoom.state, f"hand not seen for {ZOOM_GRACE:g} s")
                        zoom.reset()
                    continue
                last_seen = now
                hand = result.hand_landmarks[0]
                ratio = pinch_ratio(hand, frame.shape[1], frame.shape[0])
                palm = ratio > RELEASE and open_palm(
                    hand, frame.shape[1], frame.shape[0])
                pinky = False  # the pinky-only pose, which never counts as a pinch
                if ZOOM and not paused and not drag.active:
                    w, h = frame.shape[1], frame.shape[0]
                    before = zoom.state
                    pinky = pinky_only(hand, w, h)
                    steps = zoom.update(now, pinky, palm, is_fist(hand, w, h),
                                        palm_tilt(hand, w, h))
                    if zoom.state != before:
                        if zoom.state == "armed":
                            notify("Zoom: pinky seen, now open your palm")
                        elif zoom.state == "active":
                            notify("Zoom on: tilt right = zoom in, left = zoom out")
                        else:
                            zoom_note(before, zoom.reason)
                    # A tucked thumb can touch the folded index finger. A pinch that is
                    # already running is left alone until the pinky pose has been held
                    # long enough to start zoom, which then cancels it.
                    if zoom.busy or (pinky and pinch.since is None):
                        rollback(now)
                        drop()
                        right.reset()
                        page_up.reset()
                        page_down.reset()
                        back.reset()
                        forward.reset()
                        toggle.reset()
                        pinch.reset()
                        scroll.reset()
                        hold_until = now + 0.3
                        if steps:
                            zoom_wheel(screen, ctrl, steps)
                            print("Zoom in" if steps > 0 else "Zoom out")
                        continue
                if zoom.cooling(now):  # just left zoom: no jumps, no page keys
                    hold_until = max(hold_until, zoom.ended + ZOOM_COOLDOWN)
                if toggle.update(palm, now):
                    paused = not paused
                    position = None
                    notify("Paused" if paused else "Resumed")
                if palm or paused:  # no pointer movement, clicks or scrolling
                    drop()
                    right.reset()
                    page_up.reset()
                    page_down.reset()
                    back.reset()
                    forward.reset()
                    pinch.reset()
                    scroll.reset()
                    hold_until = now + 0.3
                    continue
                page = pinch.since is None and not zoom.cooling(now) and thumb_page(
                    hand, frame.shape[1], frame.shape[0])
                fire_up = page_up.update(page == 1, now)
                fire_down = page_down.update(page == -1, now)
                if page:  # thumbs up or down: keep the pointer still
                    pinch.reset()
                    scroll.reset()
                    right.reset()
                    back.reset()
                    forward.reset()
                    hold_until = now + 0.3
                    if fire_up or fire_down:
                        key = page_keys[1 if fire_up else -1]
                        xtest.fake_input(screen, X.KeyPress, key)
                        xtest.fake_input(screen, X.KeyRelease, key)
                        screen.sync()
                        print("Page up" if fire_up else "Page down")
                    continue
                nav = NAV and pinch.since is None and not zoom.cooling(now) and thumb_nav(
                    hand, frame.shape[1], frame.shape[0])
                fire_back = back.update(nav == -1, now)
                fire_forward = forward.update(nav == 1, now)
                if nav:  # thumb sideways: keep the pointer still
                    pinch.reset()
                    scroll.reset()
                    right.reset()
                    hold_until = now + 0.3
                    if fire_back or fire_forward:
                        press_with_alt(screen, alt, nav_keys[-1 if fire_back else 1])
                        print("Back" if fire_back else "Forward")
                    continue
                three = pinch.since is None and three_fingers(
                    hand, frame.shape[1], frame.shape[0])
                right_click = right.update(three, now)
                if three:  # right-click pose: keep the pointer still
                    rollback(now)
                    pinch.reset()
                    scroll.reset()
                    hold_until = now + 0.3
                    if right_click:
                        xtest.fake_input(screen, X.ButtonPress, 3)
                        xtest.fake_input(screen, X.ButtonRelease, 3)
                        screen.sync()
                        hold_until = now + DOUBLE_HOLD
                        print("Right click")
                    continue
                posing = pinch.since is None and two_fingers(
                    hand, frame.shape[1], frame.shape[0])
                steps = scroll.update(posing, hand[9].y, now)
                if posing:  # scrolling: no pointer movement or clicks
                    rollback(now)
                    pinch.reset()
                    hold_until = now + 0.3
                    if INVERT_SCROLL:
                        steps = -steps
                    button = 4 if steps > 0 else 5  # wheel up / down
                    for _ in range(abs(steps)):
                        xtest.fake_input(screen, X.ButtonPress, button)
                        xtest.fake_input(screen, X.ButtonRelease, button)
                    screen.sync()
                    continue
                clicked = pinch.update(ratio, now)
                if pinch.since is None and drag.origin is not None:  # pinch opened
                    if drag.active:
                        hold_until = now + DOUBLE_HOLD
                    drop()
                if (pinch.since is not None and position is not None and not pinky
                        and now - pinch.since > MAX_PINCH_TIME):  # long pinch
                    target = drag.update(hand_point(hand, size), position, size)
                    if target is not None:
                        if not drag.active:
                            xtest.fake_input(screen, X.ButtonPress, 1)
                            drag.active = True
                            print("Drag")
                        position = smooth(position, target)
                        xtest.fake_input(screen, X.MotionNotify,
                                         x=round(position[0]), y=round(position[1]))
                        screen.sync()
                    continue
                frozen = position is not None and (
                    ratio < FREEZE or pinch.since is not None or now < hold_until)
                if clicked:
                    xtest.fake_input(screen, X.ButtonPress, 1)
                    xtest.fake_input(screen, X.ButtonRelease, 1)
                    screen.sync()
                    hold_until = now + DOUBLE_HOLD
                    print("Click")
                elif not frozen:
                    tip = hand[8]  # index fingertip
                    target = (to_screen(1 - tip.x, LEFT, RIGHT, size.width),  # mirrored
                              to_screen(tip.y, TOP, BOTTOM, size.height))
                    position = smooth(position, target)
                    xtest.fake_input(screen, X.MotionNotify,
                                     x=round(position[0]), y=round(position[1]))
                    screen.sync()
                    trail.append((now, position[0], position[1]))
                    while trail[0][0] < now - 1.0:
                        trail.popleft()
    except KeyboardInterrupt:
        pass
    finally:
        drop()  # also covers quitting in the middle of a drag
        cap.release()
        screen.close()
        cpu = proc.cpu_percent() / psutil.cpu_count()
        print(f"\nAverage CPU: {cpu:.1f}%   Peak RAM: {peak_ram / 1024**2:.0f} MB")


if __name__ == "__main__":
    # Closing the terminal or "kill" should also run the cleanup above
    for stop_signal in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(stop_signal, signal.default_int_handler)
    main()
