# Orbit 1.0.0 · Release candidate 2

The year dial connects calendar dates to personal measurements and notes. Choose a date, record a result, then turn the wheel to compare it with another year. The example files recreate a decade of growth for one pear tree.

## Changes since the first candidate

- Short windows display a horizontal year scale with the same date and anniversary markers as the full wheel.
- The window remembers its normal size. The compact calendar fits six weeks at 340 × 420 with no history pinned.
- Clicking a completed expression reopens it for editing. Digits and operators have distinct key shapes and contrast.
- The full dial marks the selected month on its inner ring. Year changes settle into place without delaying the calculation.

## Downloads

- **Linux x86-64** — extract the tar.xz and run Orbit/Orbit. Requires a graphical desktop and glibc 2.39 or later.
- **Debian 13** — install the .deb with apt to use system Qt libraries and add an application menu entry.
- **Windows x64** — extract the ZIP and run Orbit.exe. Keep the entire folder together.
- **Source** — Python 3.12 or 3.13. See README.md and CONTRIBUTING.md.

Compare the SHA-256 digest of a download with SHA256SUMS.txt using sha256sum on Linux or Get-FileHash on Windows. These builds are unsigned.

## Verification and limits

The suite passed on Debian Linux with bundled and system Qt versions and on the Windows Python runtime under Wine. Testing on Windows hardware remains open. Desktop focus, pinning and shortcut behavior can vary with the window manager. Global shortcuts are assigned in the operating system.

Workspace data stays in a local, unencrypted SQLite file. The optional HTTPS feature accepts a public CSV supplied by the user. Test coverage for refresh and failure handling uses simulated network replies. Export a backup before changing versions. Earlier prototype exports can be imported from files.
