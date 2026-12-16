# Orbit

A desktop calculator with a year wheel. Turn it to the same day in another year and see what you measured, what changed and what you wrote down.

![Three Orbit windows showing a ten-year comparison on the calendar, a plot of the readings and a dated note](docs/shots/orbit.png)

The tree in the picture grew from 42 cm to 294 cm in ten years. The [three example files](examples/) reproduce this view. A new workspace starts empty.

[Compact calendar](docs/shots/compact.png) · [Calculator](docs/shots/calculator.png) · [Desktop releases](https://github.com/Shahal806/orbit/releases)

## What you can do

| Tool | Try this |
| --- | --- |
| Calendar | Pick 27 July, then turn the wheel from 1990 to 2040. Both dates fall on a Friday, 18,263 days apart. |
| Calculator and Scientific | Evaluate `sqrt(144) * cos(60)` in degrees, then send the result to a note or record it on the selected date. |
| Units | Convert one measurement into several units at once across 11 categories. |
| Time | Set the handles to 22:30 and 06:15. The dial measures 7 hours and 45 minutes across midnight. |
| Formulas | Save a calculation with named inputs and share it as JSON. |
| History | Compare dated readings from your own CSV or a public HTTPS feed. |
| Notes | Write a date like `@2026-07-27` in a note to mark the calendar. |

## Run Orbit

Orbit uses native Qt widgets on Linux and Windows. It opens in a resizable window, normally 448 × 760, and fits down to 340 × 420. The pin asks the desktop to keep it above other windows.

| Package | To open |
| --- | --- |
| Linux x86-64, glibc 2.39 or later | Extract the `.tar.xz` archive and run `Orbit/Orbit`. |
| Debian 13 | Run `sudo apt install ./orbit-desk_*_all.deb` in the download folder. Open Orbit from the applications menu. |
| Windows x64 | Extract the entire ZIP, then launch `Orbit\Orbit.exe`. The executable is unsigned. |

Keep the portable executable next to its `_internal` folder. The [release notes](docs/RELEASE.md) cover platform checks and known limits.

## Try it

1. Choose **History** from the tool name at the top left. Import [pear-tree.csv](examples/pear-tree.csv) with unit `cm`. Select **10Y** and the calendar icon.
2. Turn the rim of the dial. The small chart follows the selected date. Click the reading to return to the full comparison.
3. Choose **Notes**, then **‹ Notes** and **⋯ → Import notes**. Open [garden.json](examples/garden.json). Select the dates in *First harvest* to jump between planting and picking.
4. In **Formulas**, import [growth.json](examples/growth.json) and change a value. The result, 25.2 cm per year with the original figures, can go straight into a dated note or a new history.

**Ctrl+K** switches tools. **Alt+N** starts a note. A desktop shortcut can run `Orbit --toggle` to summon the same window from another application.

[User guide](docs/GUIDE.md) · [Scientific keypad](docs/shots/scientific.png) · [Time dial](docs/shots/time.png) · [Formula editor](docs/shots/formula.png)

## Your workspace

Notes, formulas, readings and settings live in a local, unencrypted SQLite file. Choose **⋯ → Back up workspace** to take a snapshot. Connected histories check the public CSV address you provide while History is active. The [guide](docs/GUIDE.md) covers restoring a backup, assigning a system shortcut and sharing a color palette.

## Build from source

Use 64-bit Python 3.12 or 3.13 in a virtual environment. On Linux install the Qt desktop libraries for your distribution. The [build guide](CONTRIBUTING.md) includes Linux packages, tests and packaging commands.

### Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m orbit
```

### Windows PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m orbit
```

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and testing. The [release notes](docs/RELEASE.md) list areas that still need hardware testing. Please use fictional examples in public reports and follow the [security guide](SECURITY.md) for sensitive findings.

## Reuse

The calendar, decimal expression parser, units, time series, file formats and SQLite store use Python's standard library. They live in [orbit/](orbit/) separately from the [desktop interface](orbit/ui/). You can reuse them, change the interface or port the ideas to another platform. Android builds are outside this release.

Orbit's source and examples use the [Zero-Clause BSD license](LICENSE). Libraries in the desktop packages retain [their own licenses](docs/THIRD_PARTY.md).
