# Third-party software

The 0BSD grant in LICENSE covers Orbit's own work. The reusable desktop bundles also contain the following components under their own terms. A Debian installation uses system packages and their notices under `/usr/share/doc`.

## Qt and Qt for Python

Orbit uses the open-source editions of Qt, PySide6 and Shiboken6 from The Qt Company Ltd. and contributors, under the GNU Lesser General Public License version 3. See `licenses/LGPL-3` and `licenses/GPL-3`. The core, GUI, network, widgets, SVG, platform and related support libraries remain separate shared objects. No modifications were made to their sources.

You may substitute compatible modified libraries and reverse engineer for debugging those modifications as permitted by the LGPL. Keep a copy of the original folder. Replace the corresponding libraries and plugins in `_internal/PySide6` and `_internal/shiboken6`, retaining their relative paths, matching the Python ABI and platform. On Linux the Qt libraries are under `PySide6/Qt/lib`. You can also rebuild Orbit from source with a compatible Qt for Python install.

The corresponding upstream sources are available here.

| Bundle | Qt | PySide6 and Shiboken6 |
| --- | --- | --- |
| Linux | [6.12.1 source](https://download.qt.io/archive/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz) | [6.12.1 source](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) |
| Windows | [6.9.3 source](https://download.qt.io/archive/qt/6.9/6.9.3/single/qt-everywhere-src-6.9.3.tar.xz) | [6.9.3 source](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.9.3-src/pyside-setup-everywhere-src-6.9.3.tar.xz) |

See [Qt licensing](https://doc.qt.io/qt-6/licensing.html) and [third-party code used in Qt](https://doc.qt.io/qt-6/third-party-licenses.html). Module source archives contain their respective notices. The Linux bundle includes ICU from Unicode, Inc. See `licenses/ICU.txt`.

## Interpreter and packaging

- [Python](https://www.python.org/downloads/source/) and its standard library are distributed under the PSF license and the accompanying component licenses. A copy is included at `licenses/Python.txt` in portable packages.
- [SQLite](https://sqlite.org/copyright.html) is dedicated to the public domain by its authors.
- [PyInstaller](https://pyinstaller.org/) supplies the bootloader under the GPL with the distribution exception in `licenses/PyInstaller.txt`.
- The OpenSSL Project provides [OpenSSL 3](https://openssl-library.org/source/) under Apache License 2.0. See `licenses/Apache-2.0`.
- Windows bundles include Microsoft Visual C++ runtime libraries distributed with Python and Qt. Microsoft retains its rights in those runtime components. See [Visual C++ runtime redistribution](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files).
- Linux bundles include additional runtime libraries from the build distribution. The matching Debian-family copyright files found at build time are in `licenses/system/`. Package source and license information are available from [Debian Sources](https://sources.debian.org/) and [Ubuntu Packages](https://packages.ubuntu.com/).
