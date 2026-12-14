"""Draws the gesture pictures in docs/images as SVG files. No libraries needed.

    python tools/gesture_images.py

The pictures are drawn here, not copied from anywhere, so they can be changed freely.
They show your hand as you see it from your own side, with the thumb on the left.
Either hand works in the app. Edit GESTURES below and run the script again, then
commit the new .svg files. tests/test_docs.py fails if they are out of date.
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

SKIN, OUTLINE = "#f4c9a6", "#4a3426"
ACCENT, GOOD, BAD, NOTE, TEXT = "#1f6feb", "#1a7f37", "#cf222e", "#bc4c00", "#24292f"
FONT = "Segoe UI, Helvetica, Arial, sans-serif"
WIDTH, HEIGHT = 240, 360
PIVOT = (120, 196)  # the wrist: leaning turns the hand around this point

BASE_Y = 132
FINGER_X = {"index": 93, "middle": 111, "ring": 129, "little": 147}
FINGER_LEN = {"index": 78, "middle": 88, "ring": 80, "little": 62}
FINGER_W = 17
THUMB_BASE = (84, 178)


def capsule(x1, y1, x2, y2, width=FINGER_W):
    return (x1, y1, x2, y2, width)


def line(part, color, extra=0):
    x1, y1, x2, y2, width = part
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width + extra}" stroke-linecap="round"/>')


def path_part(points, width=FINGER_W):
    return ("path", points, width)


def stroke_path(part, color, extra=0):
    _, points, width = part
    d = "M" + " L".join(f"{x} {y}" for x, y in points)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width + extra}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def draw(part, color, extra=0):
    if part[0] == "path":
        return stroke_path(part, color, extra)
    return line(part, color, extra)


def hand(up=(), thumb="tucked", index_to_thumb=False, lean=0):
    """The arm and hand as SVG. `up` lists the straight fingers. `lean` turns the
    hand (not the arm) around the wrist: positive leans towards the picture's right."""
    arm = capsule(120, 230, 120, 206, 52)
    palm = '<rect x="78" y="126" width="84" height="72" rx="22"'
    parts, bars = [], []
    for name, x in FINGER_X.items():
        if name == "index" and index_to_thumb:
            parts.append(path_part([(x, BASE_Y), (x, 92), (66, 64)]))
        elif name in up:
            parts.append(capsule(x, BASE_Y, x, BASE_Y - FINGER_LEN[name]))
        else:  # folded: a short bar on the palm, like a curled fingertip
            parts.append(capsule(x, BASE_Y + 3, x, BASE_Y + 3, FINGER_W + 1))
            bars.append(capsule(x, 141, x, 153, 15))
    bx, by = THUMB_BASE
    if thumb == "out":
        parts.append(capsule(bx, by, 34, 134, 18))
    elif thumb == "half":
        parts.append(capsule(bx, by, 60, 100, 18))
    elif thumb == "touch":
        parts.append(path_part([(bx, by), (52, 120), (66, 64)], 17))
    elif thumb == "up":
        parts.append(capsule(bx + 4, by - 6, 68, 92, 18))
    elif thumb == "tucked":
        bars.append(capsule(bx + 6, by - 4, 126, 168, 17))
    elif thumb == "side_left":  # the thumb points out to the left of the picture
        parts.append(capsule(bx, by - 2, 24, 166, 18))
    elif thumb == "side_right":  # ... and to the right, from the other side of the palm
        parts.append(capsule(156, by - 2, 216, 166, 18))
    dark = f'{palm} fill="{OUTLINE}" stroke="{OUTLINE}" stroke-width="5"/>'
    dark += "".join(draw(part, OUTLINE, 5) for part in parts)
    skin = f'{palm} fill="{SKIN}" stroke="{SKIN}" stroke-width="0"/>'
    skin += "".join(draw(part, SKIN) for part in parts)
    skin += "".join(draw(bar, OUTLINE, 4) + draw(bar, SKIN) for bar in bars)
    turn = f' transform="rotate({lean} {PIVOT[0]} {PIVOT[1]})"' if lean else ""
    return "\n".join([draw(arm, OUTLINE, 5), f"<g{turn}>{dark}</g>",
                      draw(arm, SKIN), f"<g{turn}>{skin}</g>"])


def arrow(x1, y1, x2, y2, color=ACCENT, both=False, dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    start = ' marker-start="url(#head)"' if both else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="4" stroke-linecap="round"{dash} marker-end="url(#head)"'
            f'{start}/>')


def curved_arrow(x1, y1, cx, cy, x2, y2, color=ACCENT):
    return (f'<path d="M{x1} {y1} Q{cx} {cy} {x2} {y2}" fill="none" stroke="{color}" '
            f'stroke-width="4" stroke-linecap="round" marker-end="url(#head)"/>')


def measure(x1, y1, x2, y2, label, label_at):
    lx, ly = label_at
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{NOTE}" '
            f'stroke-width="3" stroke-dasharray="5 4"/>'
            f'<circle cx="{x1}" cy="{y1}" r="4" fill="{NOTE}"/>'
            f'<circle cx="{x2}" cy="{y2}" r="4" fill="{NOTE}"/>'
            f'<text x="{lx}" y="{ly}" font-size="14" font-weight="600" fill="{NOTE}" '
            f'text-anchor="middle">{escape(label)}</text>')


def label(x, y, text, color=TEXT, size=15, anchor="middle", weight="600"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}">{escape(text)}</text>')


def stop_mark():
    return ('<g transform="translate(205 66)"><circle r="19" fill="#ffffff" '
            f'stroke="{BAD}" stroke-width="4"/><rect x="-8" y="-8" width="16" height="16" '
            f'rx="3" fill="{BAD}"/></g>')


def mark(good):
    color, symbol = (GOOD, "M-9 0 L-3 7 L9 -8") if good else (BAD, "M-8 -8 L8 8 M8 -8 L-8 8")
    return (f'<g transform="translate(205 66)"><circle r="19" fill="#ffffff" '
            f'stroke="{color}" stroke-width="4"/><path d="{symbol}" fill="none" '
            f'stroke="{color}" stroke-width="5" stroke-linecap="round" '
            f'stroke-linejoin="round"/></g>')


def card(title, caption, hand_svg, notes="", flip=False):
    """One picture: a title, the hand with arrows, and a short caption."""
    if flip:
        hand_svg = f'<g transform="rotate(180 120 156)">{hand_svg}</g>'
    lines = "".join(
        label(120, 322 + 20 * i, text, TEXT, 13, weight="400")
        for i, text in enumerate(caption))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="{FONT}" role="img" '
        f'aria-label="{escape(title)}. {escape(" ".join(caption))}">\n'
        f'<defs><marker id="head" markerWidth="5" markerHeight="5" refX="3" refY="2.5" '
        f'orient="auto"><path d="M0 0 L5 2.5 L0 5 Z" fill="{ACCENT}"/></marker></defs>\n'
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="14" '
        f'fill="#f6f8fa" stroke="#d0d7de" stroke-width="2"/>\n'
        f'{label(120, 30, title, TEXT, 18)}\n'
        f'<g transform="translate(0 40)">\n{hand_svg}\n{notes}\n</g>\n'
        f'{lines}\n</svg>\n')


def upright_line():
    """A dashed vertical line: where the hand points when it is neutral."""
    return (f'<line x1="120" y1="{PIVOT[1]}" x2="120" y2="22" stroke="#8c959f" '
            f'stroke-width="3" stroke-dasharray="6 6"/>')


def tilt_notes(direction):
    """The upright line, and an arrow showing which way the hand leans."""
    if direction > 0:
        return (upright_line() + curved_arrow(150, 12, 205, 14, 222, 72)
                + label(204, 108, "zoom in", ACCENT, 15))
    return (upright_line() + curved_arrow(90, 12, 35, 14, 18, 72)
            + label(36, 108, "zoom out", ACCENT, 15))


FOUR = ("index", "middle", "ring", "little")

GESTURES = {
    "move": lambda: card(
        "Move", ["Thumb away from the index.", "The pointer follows the index tip."],
        hand(up=("index",), thumb="out"),
        arrow(62, 28, 132, 28, both=True)
        + measure(34, 134, 93, 54, "wide", (44, 84))),
    "hold-still": lambda: card(
        "Hold still", ["Thumb comes closer (about 3.5 cm):", "the pointer stops moving."],
        hand(up=("index",), thumb="half"),
        measure(60, 100, 93, 54, "about 3.5 cm", (150, 90))),
    "click": lambda: card(
        "Click", ["Touch thumb and index (1 cm or", "less) and let go. Twice = double."],
        hand(up=(), thumb="touch", index_to_thumb=True),
        label(150, 70, "1 cm or less", NOTE, 14)
        + '<g stroke="#1f6feb" stroke-width="4" stroke-linecap="round">'
          '<line x1="44" y1="44" x2="34" y2="34"/><line x1="66" y1="38" x2="66" y2="24"/>'
          '<line x1="88" y1="44" x2="98" y2="34"/></g>'),
    "drag": lambda: card(
        "Drag and drop", ["Touch, hold 0.7 s, then move the", "hand. Open the fingers to drop."],
        hand(up=(), thumb="touch", index_to_thumb=True),
        arrow(80, 40, 190, 40) + label(150, 24, "move", ACCENT, 15)
        + label(150, 62, "hold, then", TEXT, 13, weight="400")),
    "scroll": lambda: card(
        "Scroll", ["Index and middle up, the rest", "folded. Move the hand up or down."],
        hand(up=("index", "middle"), thumb="tucked"),
        arrow(206, 70, 206, 176, both=True)),
    "right-click": lambda: card(
        "Right click", ["Index, middle and ring up, little", "finger folded. Hold for 0.5 s."],
        hand(up=("index", "middle", "ring"), thumb="tucked"),
        label(200, 80, "0.5 s", NOTE, 16)),
    "pause": lambda: card(
        "Pause or resume", ["Open palm, fingers up, thumb out.", "Hold for 1 s."],
        hand(up=FOUR, thumb="out"), label(200, 80, "1 s", NOTE, 16)),
    "page-up": lambda: card(
        "Page Up", ["Fist with the thumb straight up.", "Hold for 0.5 s."],
        hand(up=(), thumb="up"), arrow(30, 70, 30, 20)),
    "page-down": lambda: card(
        "Page Down", ["Fist with the thumb straight down.", "Hold for 0.5 s."],
        hand(up=(), thumb="up"), arrow(206, 168, 206, 228), flip=True),
    "back": lambda: card(
        "Back", ["Fist, thumb out to your left.", "Hold for 0.5 s (Alt+Left)."],
        hand(up=(), thumb="side_left"),
        arrow(150, 84, 50, 84) + label(100, 66, "back", ACCENT, 15)),
    "forward": lambda: card(
        "Forward", ["Fist, thumb out to your right.", "Hold for 0.5 s (Alt+Right)."],
        hand(up=(), thumb="side_right"),
        arrow(90, 84, 190, 84) + label(140, 66, "forward", ACCENT, 15)),
    "zoom-1-pinky": lambda: card(
        "Zoom 1: pinky up", ["Only the little finger up.", "The thumb can be out or tucked."],
        hand(up=("little",), thumb="out"), mark(True)),
    "zoom-1-thumb-tucked": lambda: card(
        "Zoom 1: thumb tucked", ["The thumb can also be tucked in.", "Both ways start zoom."],
        hand(up=("little",), thumb="tucked"), mark(True)),
    "zoom-2-open-palm": lambda: card(
        "Zoom 2: open palm", ["Open the hand within 2.5 s.", "Upright is neutral."],
        hand(up=FOUR, thumb="out"), upright_line() + label(200, 80, "2.5 s", NOTE, 16)),
    "zoom-3-tilt-in": lambda: card(
        "Zoom 3: lean right", ["Palm to the screen. Lean the hand", "to your right: zoom in."],
        hand(up=FOUR, thumb="out", lean=24), tilt_notes(1)),
    "zoom-3-tilt-out": lambda: card(
        "Zoom 3: lean left", ["Palm to the screen. Lean the hand", "to your left: zoom out."],
        hand(up=FOUR, thumb="out", lean=-24), tilt_notes(-1)),
    "zoom-4-fist": lambda: card(
        "Stop zoom", ["Make a fist at any time.", "Zoom switches off."],
        hand(up=(), thumb="tucked"), stop_mark()),
}


def render_all():
    """name -> SVG text for every picture."""
    return {name: make() for name, make in GESTURES.items()}


def main(folder=None):
    folder = Path(folder or Path(__file__).resolve().parent.parent / "docs" / "images")
    folder.mkdir(parents=True, exist_ok=True)
    pictures = render_all()
    for name, svg in pictures.items():
        (folder / f"{name}.svg").write_text(svg, encoding="utf-8")
    print(f"Wrote {len(pictures)} pictures to {folder}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
