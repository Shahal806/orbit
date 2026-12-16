"""Build and archive a single native distribution on the matching operating system."""

import argparse
import os
import platform
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import zipfile
from pathlib import Path

from orbit import __version__

ROOT = Path(__file__).resolve().parents[1]


def build(system):
    if system != platform.system().lower() or platform.machine().lower() not in ("x86_64", "amd64"):
        raise SystemExit("Build on the matching x86-64 operating system.")
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--windowed",
        "--noconfirm",
        "--name",
        "Orbit",
        "--distpath",
        f"dist/{system}",
        "--workpath",
        f"build/{system}",
    ]
    if system == "windows":
        cmd.extend(["--icon", "assets/orbit.ico"])
    subprocess.run(cmd + ["run_orbit.py"], cwd=ROOT, check=True)
    exe = ROOT / "dist" / system / "Orbit" / ("Orbit.exe" if system == "windows" else "Orbit")
    subprocess.run(
        [str(exe), "--smoke"],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        check=True,
        timeout=60,
    )


def debian_notices(folder, licenses):
    """Carry through the copyright notices of bundled system libraries when available."""
    found = set()
    needed = {p.name for p in folder.glob("*.so*") if not p.is_symlink()}
    for listing in Path("/var/lib/dpkg/info").glob("*.list"):
        package = listing.name.split(":")[0].removesuffix(".list")
        notice = Path("/usr/share/doc") / package / "copyright"
        if not notice.is_file():
            continue
        for item in listing.read_text(encoding="utf8", errors="replace").splitlines():
            if item.split("/")[-1] in needed:
                found.add(package)
                break
    output = licenses / "system"
    output.mkdir(exist_ok=True)
    for package in found:
        shutil.copyfile(Path("/usr/share/doc") / package / "copyright", output / f"{package}.txt")


def pack(system, python_license=None):
    root = ROOT / "dist" / system / "Orbit"
    internal = root / "_internal"
    assert (root / ("Orbit.exe" if system == "windows" else "Orbit")).is_file()
    assert not list(internal.rglob("*WebEngine*"))
    output = ROOT / "releases"
    output.mkdir(exist_ok=True)
    for name in ["LICENSE", "palette.json", "docs/GUIDE.md", "docs/THIRD_PARTY.md"]:
        shutil.copyfile(ROOT / name, root / Path(name).name)
    for directory in ("examples", "licenses"):
        shutil.copytree(
            ROOT / directory,
            root / directory,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("Python-*.txt", "__pycache__"),
        )
    if not python_license:
        prefix = Path(sys.base_prefix)
        python_license = next(
            p
            for p in [
                prefix / "LICENSE.txt",
                Path(sysconfig.get_path("stdlib")) / "LICENSE.txt",
                prefix
                / "lib"
                / f"python{sys.version_info.major}.{sys.version_info.minor}"
                / "LICENSE.txt",
                ROOT / "licenses" / f"Python-{sys.version_info.major}.{sys.version_info.minor}.txt",
            ]
            if p.is_file()
        )
    shutil.copyfile(python_license, root / "licenses" / "Python.txt")
    if system == "linux":
        debian_notices(internal, root / "licenses")
        shutil.copyfile(ROOT / "assets/orbit.png", root / "orbit.png")
    stem = f"Orbit-{__version__}-{system}-x86_64"
    if system == "windows":
        dest = output / (stem + ".zip")
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=8) as z:
            for p in sorted(root.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(root.parent).as_posix())
    else:
        dest = output / (stem + ".tar.xz")

        def permissions(info):
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            if not info.issym():
                info.mode = 0o755 if info.isdir() or info.mode & 0o100 else 0o644
            return info

        with tarfile.open(dest, "w:xz", preset=5) as tar:
            tar.add(root, arcname="Orbit", filter=permissions)
    print(f"{dest.name}  {dest.stat().st_size / 2**20:.1f} MiB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack-only", choices=["windows", "linux"])
    parser.add_argument("--python-license", type=Path)
    args = parser.parse_args()
    if not args.pack_only:
        build(platform.system().lower())
    pack(args.pack_only or platform.system().lower(), args.python_license)
