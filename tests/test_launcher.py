"""Tests tools/toggle.sh with a stand-in for the app. The camera is never used."""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "tools" / "toggle.sh"
STAND_IN = """#!/bin/sh
trap 'echo "Average CPU: 1.0%   Peak RAM: 2 MB"; exit 0' TERM
echo started
while :; do sleep 0.1; done
"""
DIES = "#!/bin/sh\necho 'Could not open the camera.'\nexit 1\n"

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="uses /proc")


@pytest.fixture
def box(tmp_path):
    """A private run folder, a fake notify-send and a stand-in app."""
    run = tmp_path / "run"
    run.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    notes = tmp_path / "notes.txt"
    notify = bin_dir / "notify-send"
    notify.write_text(f'#!/bin/sh\necho "$@" >> "{notes}"\n')
    notify.chmod(0o755)
    app = tmp_path / "app"
    app.write_text(STAND_IN)
    app.chmod(0o755)
    env = dict(os.environ, XDG_RUNTIME_DIR=str(run), FINGER_MOUSE_PYTHON=str(app),
               HOME=str(tmp_path), PATH=f"{bin_dir}:{os.environ['PATH']}")
    env.pop("XDG_DATA_HOME", None)
    box = SimpleNamespace(env=env, notes=notes, app=app, tmp=tmp_path,
                          pidfile=run / "finger-mouse.pid")

    def toggle(*args):
        return subprocess.run(["sh", str(SCRIPT), *args], check=False, env=env,
                              text=True, capture_output=True, timeout=30)

    box.toggle = toggle
    yield box
    if box.pidfile.exists():  # never leave a stand-in running
        try:
            os.kill(int(box.pidfile.read_text()), signal.SIGKILL)
        except ProcessLookupError:
            pass


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    # A finished child that nobody has collected yet still answers kill 0
    return Path(f"/proc/{pid}/stat").read_text().split()[2] != "Z"


def test_first_run_starts_second_run_stops(box):
    first = box.toggle()
    assert first.returncode == 0 and "Finger mouse on" in first.stdout
    pid = int(box.pidfile.read_text())
    assert alive(pid)

    second = box.toggle()
    assert second.returncode == 0
    assert "Finger mouse off" in second.stdout
    assert "Average CPU: 1.0%" in second.stdout  # the app's summary line
    deadline = time.monotonic() + 3
    while alive(pid) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not alive(pid)
    assert not box.pidfile.exists()


def test_it_can_start_again_after_stopping(box):
    box.toggle()
    box.toggle()
    again = box.toggle()
    assert "Finger mouse on" in again.stdout
    assert alive(int(box.pidfile.read_text()))


def test_it_tells_you_with_a_popup(box):
    box.toggle()
    assert "Finger mouse on" in box.notes.read_text()


def test_it_tells_you_with_a_popup_when_it_stops(box):
    box.toggle()
    box.toggle()
    popups = box.notes.read_text().splitlines()
    assert len(popups) >= 2
    assert "Finger mouse on" in popups[0]
    assert "Finger mouse off" in popups[-1]
    assert "Average CPU: 1.0%" in popups[-1]  # the stop popup carries the summary
    assert "Peak RAM: 2 MB" in popups[-1]


def test_stale_pid_file_never_stops_another_program(box):
    other = subprocess.Popen(["sleep", "30"])
    try:
        box.pidfile.write_text(f"{other.pid}\n")
        result = box.toggle()
        assert "Finger mouse on" in result.stdout
        assert other.poll() is None  # the unrelated program is still running
        assert int(box.pidfile.read_text()) != other.pid
    finally:
        other.kill()
        other.wait()


def test_missing_python_is_explained(box):
    box.env["FINGER_MOUSE_PYTHON"] = str(box.tmp / "nowhere")
    result = box.toggle()
    assert result.returncode == 1
    assert "README" in result.stdout
    assert not box.pidfile.exists()


def test_app_that_quits_at_once_is_reported(box):
    box.app.write_text(DIES)
    result = box.toggle()
    assert result.returncode == 1
    assert "did not start" in result.stdout
    assert not box.pidfile.exists()


def test_install_writes_a_menu_launcher(box):
    result = box.toggle("--install")
    assert result.returncode == 0
    entry = box.tmp / ".local/share/applications/finger-mouse.desktop"
    text = entry.read_text()
    assert text.startswith("[Desktop Entry]")
    assert f'Exec=sh "{SCRIPT}"' in text
    assert "Terminal=false" in text
    assert not box.pidfile.exists()  # installing does not start the app
