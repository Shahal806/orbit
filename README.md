# Orbit

A compact desktop calendar, calculator and notebook for Linux and Windows. Spin the year dial, mark dates with notes, or compare your own measurements over time.

## Run

Extract the entire desktop archive. Launch Orbit on Linux or Orbit.exe on Windows. Keep the _internal directory beside the executable. Python and Qt are bundled. The UI runs inside Qt WebEngine. No browser setup or local server is required.

Use Pin on top where supported by your window manager. Bind the executable with the argument `--toggle` to a keyboard shortcut in your desktop settings. Alt+N starts a note inside Orbit.

Notes and formulas stay in local storage. Export before moving the installation. A note containing @YYYY-MM-DD appears on that day. History accepts date,value CSV files or public HTTPS CSV feeds with cross-origin access. URLs and data are stored locally. Use public URLs without credentials.

## Build

With Python 3.12 in a virtual environment on the target system, run

    python -m pip install -r requirements.txt pyinstaller==6.22.3
    python build.py
    python -m PyInstaller --windowed --name Orbit --add-data "index.html:." orbit.py

The distributable folder is dist/Orbit. Run the executable with --smoke for a startup and pin check. The workflow in .github/workflows builds each OS independently. The optional Linux UI test requires Playwright, Chromium and the generated page.

Orbit source is licensed under 0BSD. Third-party libraries retain their respective licenses. Qt and PySide6 are dynamically linked. See https://www.qt.io/licensing/open-source-lgpl-obligations for redistribution obligations.

Choose the header swatch to open the picker or enter a hex value. Import and export use the format in palette.json. Reset restores the original accent. The accent is independent of the calendar and light/dark preference.

Open the active tool name to switch views. Arrow keys and Enter work in the list. Alt+1 through Alt+8 switch directly where the desktop permits.
