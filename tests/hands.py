"""Made-up hand poses for tests, using MediaPipe's 21 landmark numbers."""
import math
from types import SimpleNamespace

# name: (base landmark, middle joint, tip, x position)
FINGERS = {"index": (5, 6, 8, 0.46), "middle": (9, 10, 12, 0.50),
           "ring": (13, 14, 16, 0.54), "little": (17, 18, 20, 0.58)}


def make_hand(up=("index",), pinched=False, thumb_out=True, dx=0.0, dy=0.0,
              thumb=None):
    points = [(0.50, 0.80)] * 21
    for name, (base, joint, tip, x) in FINGERS.items():
        points[base] = (x, 0.60)
        points[joint] = (x, 0.50)
        points[tip] = (x, 0.35 if name in up else 0.62)
    points[4] = (0.35, 0.60) if thumb_out else (0.47, 0.60)
    if thumb is not None:
        points[4] = thumb
    if pinched:
        points[4] = points[8]
    return [SimpleNamespace(x=x + dx, y=y + dy) for x, y in points]


POINTING = make_hand()
PINCHED = make_hand(pinched=True)
TWO_FINGERS = make_hand(up=("index", "middle"))
OPEN_PALM = make_hand(up=tuple(FINGERS))
FIST = make_hand(up=())
THUMBS_UP = make_hand(up=(), thumb=(0.40, 0.35))
THUMBS_DOWN = make_hand(up=(), thumb=(0.40, 0.85))
PINKY_ONLY = make_hand(up=("little",))


def tilted(hand, degrees, size=(640, 480)):
    """The hand leaning `degrees` towards the user's right (negative = left).

    The camera sees the user from the front, so the user's right is the picture's left.
    """
    width, height = size
    angle = math.radians(degrees)
    wrist = hand[0]
    leaned = []
    for point in hand:
        dx, dy = (point.x - wrist.x) * width, (point.y - wrist.y) * height
        x = dx * math.cos(angle) + dy * math.sin(angle)
        y = -dx * math.sin(angle) + dy * math.cos(angle)
        leaned.append(SimpleNamespace(x=wrist.x + x / width, y=wrist.y + y / height))
    return leaned


def mirrored(hand):
    """The same pose on the other hand (left and right swapped)."""
    return [SimpleNamespace(x=1 - point.x, y=point.y) for point in hand]

# The thumb tucked in so that its tip rests on the folded index fingertip
TOUCH_FIST = make_hand(up=(), thumb=(0.46, 0.62))
PINKY_TUCKED = make_hand(up=("little",), thumb=(0.46, 0.62))


def thumb_to(side, rise=0.0):
    """A fist with the thumb tip `side` palm lengths to the user's right of the index
    knuckle (negative = left) and `rise` palm lengths above it."""
    return make_hand(up=(), thumb=(0.46 - side * 0.15, 0.60 - rise * 0.2))


THUMB_LEFT = thumb_to(-1.2)  # back
THUMB_RIGHT = thumb_to(1.2)  # forward
