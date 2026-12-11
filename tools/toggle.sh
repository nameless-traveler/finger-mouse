#!/bin/sh
# Start Finger mouse if it is stopped, stop it if it is running.
# Bind this to a keyboard shortcut or a menu launcher (see the README).
#   sh tools/toggle.sh                start or stop
#   sh tools/toggle.sh --install      add a launcher to your applications menu
# The camera is only on while the app runs.
set -eu

dir=$(cd "$(dirname "$0")/.." && pwd)
python=${FINGER_MOUSE_PYTHON:-$dir/.venv/bin/python}
run=${XDG_RUNTIME_DIR:-/tmp}
pidfile=$run/finger-mouse.pid
log=$run/finger-mouse.log

say() {
    echo "$1"
    if command -v notify-send >/dev/null 2>&1; then
        notify-send -t 2000 \
            -h string:x-canonical-private-synchronous:fingermouse-toggle \
            "Finger mouse" "$1" || true
    fi
}

running() {  # true if the pid file names a live finger_mouse.py
    [ -s "$pidfile" ] || return 1
    pid=$(cat "$pidfile")
    [ -r "/proc/$pid/cmdline" ] || return 1
    tr '\0' ' ' < "/proc/$pid/cmdline" | grep -q 'finger_mouse\.py'
}

if [ "${1:-}" = "--install" ]; then
    apps=${XDG_DATA_HOME:-$HOME/.local/share}/applications
    mkdir -p "$apps"
    {
        echo "[Desktop Entry]"
        echo "Type=Application"
        echo "Name=Finger Mouse (start or stop)"
        echo "Comment=Turn the finger mouse on or off"
        echo "Exec=sh \"$dir/tools/toggle.sh\""
        echo "Terminal=false"
        echo "Categories=Utility;"
    } > "$apps/finger-mouse.desktop"
    echo "Added $apps/finger-mouse.desktop"
    exit 0
fi

if running; then
    pid=$(cat "$pidfile")
    kill -TERM "$pid"  # the app drops a drag and releases the camera when asked
    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25; do
        running || break
        sleep 0.2
    done
    if running; then
        say "Asked Finger mouse to stop, but it is still running (pid $pid)"
        exit 1
    fi
    rm -f "$pidfile"
    say "Finger mouse off. $(tail -n 1 "$log" 2>/dev/null || true)"
else
    if [ ! -x "$python" ]; then
        say "Cannot find $python. Run the setup steps in the README first"
        exit 1
    fi
    cd "$dir"
    PYTHONUNBUFFERED=1 "$python" "$dir/finger_mouse.py" > "$log" 2>&1 < /dev/null &
    echo $! > "$pidfile"
    sleep 1
    if running; then
        say "Finger mouse on"
    else
        rm -f "$pidfile"
        say "Finger mouse did not start. See $log"
        exit 1
    fi
fi
