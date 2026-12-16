import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from subprocess import Popen, check_output, run

with tempfile.TemporaryDirectory() as t:
    cmd = [sys.argv[1], "--data-dir", t]
    app = Popen(cmd)

    def wait_window(visible):
        end = time.monotonic() + 12
        while time.monotonic() < end:
            assert app.poll() is None
            windows = check_output(["xwininfo", "-root", "-tree"], text=True)
            found = False
            for line in windows.splitlines():
                if '"Orbit":' in line and '("Orbit" "Orbit")' in line:
                    info = check_output(["xwininfo", "-id", line.split()[0]], text=True)
                    if "IsViewable" in info:
                        found = True
            if found == visible:
                return
            time.sleep(0.1)
        raise RuntimeError(windows[:1600])

    try:
        wait_window(True)
        for request, visible in [
            (["--toggle"], False),
            (["--quick-note"], True),
            (["--date", "2024-02-29"], True),
            (["--tool", "Time"], True),
        ]:
            run(cmd + request, check=True, timeout=8)
            wait_window(visible)
            print("IPC passed", request)
        with sqlite3.connect(Path(t) / "orbit.sqlite3") as db:
            assert db.execute("pragma integrity_check").fetchone() == ("ok",)
    finally:
        app.terminate()
        app.wait(timeout=10)
