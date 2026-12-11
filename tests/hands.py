"""Made-up hand poses for tests, using MediaPipe's 21 landmark numbers."""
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
