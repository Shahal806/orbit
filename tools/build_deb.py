"""Package the shared-library build for Debian 13. No root or install hooks needed."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from orbit import __version__

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "releases"
VERSION = __version__.replace("rc", "~rc")


def build():
    OUT.mkdir(exist_ok=True)
    package = OUT / f"orbit-desk_{VERSION}_all.deb"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        base.chmod(0o755)
        files = base / "usr/share/orbit-desk"
        docs = base / "usr/share/doc/orbit-desk"
        icon = base / "usr/share/icons/hicolor/512x512/apps/orbit.png"
        desktop = base / "usr/share/applications/orbit.desktop"
        exe = base / "usr/bin/orbit-desk"
        control = base / "DEBIAN/control"
        for path in [files, docs, icon.parent, desktop.parent, exe.parent, control.parent]:
            path.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            ROOT / "orbit", files / "orbit", ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        shutil.copyfile(ROOT / "run_orbit.py", files / "run_orbit.py")
        shutil.copyfile(ROOT / "packaging/orbit.desktop", desktop)
        shutil.copyfile(ROOT / "assets/orbit.png", icon)
        shutil.copyfile(ROOT / "LICENSE", docs / "copyright")
        shutil.copyfile(ROOT / "docs/GUIDE.md", docs / "GUIDE.md")
        shutil.copytree(ROOT / "examples", docs / "examples")
        exe.write_text('#!/bin/sh\nexec /usr/bin/python3 -B /usr/share/orbit-desk/run_orbit.py "$@"\n')
        control.write_text(f"""Package: orbit-desk
Version: {VERSION}
Architecture: all
Maintainer: Orbit contributors <174179467+Shahal806@users.noreply.github.com>
Section: utils
Priority: optional
Depends: python3 (>= 3.12), python3-pyside6.qtcore (>= 6.8), python3-pyside6.qtgui, python3-pyside6.qtwidgets, python3-pyside6.qtnetwork, python3-pyside6.qtsvg, qt6-qpa-plugins
Description: Desktop calendar dial, calculator and notebook
 Keep dated observations alongside notes, compare measurements
 across years, and reuse your own formulas on the desktop.
""")
        for path in base.rglob("*"):
            path.chmod(0o755 if path.is_dir() or path == exe else 0o644)
        subprocess.run(["desktop-file-validate", str(desktop)], check=True)
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "--build", str(base), str(package)], check=True
        )
    print(package)


if __name__ == "__main__":
    build()
