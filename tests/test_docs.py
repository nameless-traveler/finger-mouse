"""The gesture pictures and the README must agree with the code that draws them."""
import importlib.util
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "docs" / "images"


def load_generator():
    spec = importlib.util.spec_from_file_location(
        "gesture_images", ROOT / "tools" / "gesture_images.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pictures_match_the_generator():
    # Fails if someone edits tools/gesture_images.py but forgets to run it
    pictures = load_generator().render_all()
    assert sorted(path.stem for path in IMAGES.glob("*.svg")) == sorted(pictures)
    for name, svg in pictures.items():
        assert (IMAGES / f"{name}.svg").read_text(encoding="utf-8") == svg, name


def test_every_picture_is_valid_svg_with_a_description():
    for path in IMAGES.glob("*.svg"):
        root = ET.fromstring(path.read_text(encoding="utf-8"))
        assert root.tag.endswith("svg"), path.name
        assert root.get("aria-label"), path.name


def test_the_readme_shows_every_picture_and_only_real_ones():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    shown = set(re.findall(r"docs/images/([\w-]+\.svg)", readme))
    on_disk = {path.name for path in IMAGES.glob("*.svg")}
    assert shown == on_disk


def test_the_readme_pictures_have_alt_text():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for tag in re.findall(r"<img [^>]*docs/images/[^>]*>", readme):
        assert re.search(r'alt="[^"]+"', tag), tag
