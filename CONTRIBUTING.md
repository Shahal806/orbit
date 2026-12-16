# Working on Orbit

Use Python 3.12 or 3.13 with a virtual environment activated at the repository root. Install the development dependencies with `python -m pip install -r requirements-build.txt`. Run `python -m orbit --data-dir ./build/scratch` to keep experiments separate from your normal workspace.

On Ubuntu 24.04, the desktop libraries include `libxcb-cursor0 libegl1 libxkbcommon-x11-0 libgl1 libdbus-1-3`. The Debian package builder also needs `desktop-file-utils` and `dpkg`.

## Where to make changes

- Add ratio-based units to `orbit/units.py`. Use strings for decimal coefficients. Add conversion and round-trip cases in `tests/test_core.py`.
- Keep civil-date rules in `orbit/dates.py` and drawing in `orbit/ui/dial.py`. Check leap years, month ends and both ends of the dial.
- The formula parser in `orbit/maths.py` accepts expressions as data. Keep imports declarative. Preserve existing version 1 exports when changing a format.
- Keep observations sorted and unique by date. Update `orbit/series.py` for comparison logic and `orbit/store.py` for persistence. Use a transaction for replacements and a migration for schema changes.
- Keep Qt dependencies in the interface and launch code. A new interface can import the calculation and storage modules independently.

## Test

```sh
python -m unittest discover -s tests -t .
python -m orbit --smoke
```

For headless runs set `QT_QPA_PLATFORM=offscreen`. The smoke test uses an in-memory workspace. Run `python -m tools.gallery` to regenerate the screenshots from the example files. Check keyboard navigation and both themes at 340 × 420, 448 × 760 and a wide size. For style checks install Ruff and run `ruff check .` and `ruff format --check .`.

## Package

Run `python -m tools.package` on the matching x86-64 Linux or Windows host. It builds and checks the executable, then writes the archive to `releases/`. Keep the licenses and shared libraries with each executable. On Linux, run `python -m tools.build_deb` to make the Debian 13 package.

To verify launch commands on Linux, use an isolated X display with xwininfo installed. Run `xvfb-run -a python tools/check_x11.py dist/linux/Orbit/Orbit` with QT_QPA_PLATFORM unset. The check starts and stops its own window in a temporary workspace.
