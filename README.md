# Orbit

A desktop calculator with a year wheel. Turn it to the same day in another year and see what you measured, what changed and what you wrote down.

![Three Orbit windows showing a ten-year comparison on the calendar, a plot of the readings and a dated note](docs/shots/orbit.png)

The tree in the picture grew from 42 cm to 294 cm in ten years. The [three example files](examples/) reproduce this view. A new workspace starts empty.

## Run Orbit

Orbit uses native Qt widgets on Linux and Windows. It opens in a resizable window, normally 448 × 760, and fits down to 340 × 420. The pin asks the desktop to keep it above other windows.

| Package | To open |
| --- | --- |
| Linux x86-64, glibc 2.39 or later | Extract the `.tar.xz` archive and run `Orbit/Orbit`. |
| Debian 13 | Run `sudo apt install ./orbit-desk_1.0.0~rc1_all.deb` in the download folder. Open Orbit from the applications menu. |
| Windows x64 | Extract the entire ZIP, then launch `Orbit\Orbit.exe`. The executable is unsigned. |

Keep the portable executable next to its `_internal` folder. The [release notes](docs/RELEASE.md) cover platform checks and known limits.

## Try it

1. Choose **History** from the tool name at the top left. Import [pear-tree.csv](examples/pear-tree.csv) with unit `cm`. Select **10Y** and the calendar icon.
2. Turn the rim of the dial. The small chart follows the selected date. Click the reading to return to the full comparison.
3. Choose **Notes**, then **‹ Notes** and **⋯ → Import notes**. Open [garden.json](examples/garden.json). Select the dates in *First harvest* to jump between planting and picking.
4. In **Formulas**, import [growth.json](examples/growth.json) and change a value. The result, 25.2 cm per year with the original figures, can go straight into a dated note or a new history.

**Ctrl+K** switches tools. **Alt+N** starts a note. A desktop shortcut can run `Orbit --toggle` to summon the same window from another application.

[User guide](docs/GUIDE.md) · [Scientific keypad](docs/shots/scientific.png) · [Time dial](docs/shots/time.png) · [Formula editor](docs/shots/formula.png)

## Build from source

Use 64-bit Python 3.12 or 3.13 in a virtual environment. On Linux install the Qt desktop libraries for your distribution. The [build guide](CONTRIBUTING.md) includes Linux packages, tests and packaging commands.

```sh
python -m venv .venv
# Linux
. .venv/bin/activate
# Windows PowerShell instead
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m orbit
```

## Reuse

The calendar, decimal expression parser, units, time series, file formats and SQLite store use Python's standard library. They live in [orbit/](orbit/) separately from the [desktop interface](orbit/ui/). You can reuse them, change the interface or port the ideas to another platform. Android builds are outside this release.

Orbit's source and examples use the [Zero-Clause BSD license](LICENSE). Libraries in the desktop packages retain [their own licenses](docs/THIRD_PARTY.md).
