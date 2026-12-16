# Using Orbit

## Window and shortcuts

The tool name at the upper left opens the switcher. The four controls on the right select an accent, switch light and dark, pin the window and open the application menu. Your desktop supplies the title bar and window buttons. Some Wayland compositors decide which windows may stay on top or request focus.

Resize the window by its edges. Orbit remembers the normal window size when you quit. In a short window the dial becomes a horizontal scale. Click a graduation or slide the scale to select a year. Click the date to enter the year directly. In a wide window the calendar moves beside the dial. At shorter heights the scientific keypad rearranges its keys, and longer pages scroll vertically.

| Action | Keys |
| --- | --- |
| Switch tools | Ctrl+K, then ↑ or ↓ and Enter |
| Calendar, Calculator, Scientific, Units | Alt+1, Alt+2, Alt+3, Alt+4 |
| Time, Formulas, History, Notes | Alt+5, Alt+6, Alt+7, Alt+8 |
| New note, find notes | Alt+N, Ctrl+F |
| Save the current note or formula, or send a calculation to Notes | Ctrl+S |
| Return to today | Ctrl+T |
| Pin the window | Ctrl+Shift+P |
| Light or dark | Ctrl+Shift+D |
| Quit | Ctrl+Q |

### Bring Orbit up from another app

Choose your own key in your operating system's shortcut settings. Orbit registers no global keys itself. Run the same executable with one of these arguments.

| Argument | Effect |
| --- | --- |
| `--toggle` | Show or hide the window. Running Orbit again without arguments brings it back. |
| `--quick-note` | Start a note and focus its title. |
| `--tool Scientific` | Open any tool by the name shown above. |
| `--date 2040-07-27` | Select Friday, 27 July 2040. |
| `--data-dir PATH` | Use a separate folder for this workspace. Can accompany any action. |

On GNOME, open **Settings → Keyboard → View and Customize Shortcuts → Custom Shortcuts**. On KDE, use **System Settings → Shortcuts**. For the Debian package the command is `orbit-desk --toggle`. For a portable copy use the full executable path, for example `"/home/sam/Applications/Orbit/Orbit" --toggle`.

On Windows, create a shortcut to Orbit.exe. Put it on the Desktop or in the Start menu. In **Properties → Shortcut**, append ` --toggle` to **Target** after the closing quote, select **Shortcut key**, press a free combination and apply. A second shortcut can use `--quick-note`.

An open file picker or confirmation dialog takes priority. Finish it before using a launch shortcut. Each workspace keeps a single window.

## Calendar

The dial covers Gregorian dates from 1600 through 2400. One full turn is 60 years. Click the center to enter a year. The mouse wheel moves one year per step, or ten with Shift. With the dial focused, use ← or → for a year, Page Up or Page Down for a decade, Enter to type a year and Home for the current year.

Select a day in the grid. Its arrows move one day horizontally or one week vertically. The month name opens the month list. When you turn from 29 February to a common year, the dial shows 28 February and remembers the 29th for the next leap year. A new day selection changes that preference.

**Compare with** sets the reference date. The swap button exchanges the dates. The day count excludes the starting day. Years and months count from the earlier date, with the day clamped to the end of shorter months. Civil dates have no time zone or daylight-saving adjustment.

A dot marks a day with notes. Small marks on the dial point to other years with notes for the same month and day. **Add note** inserts a date link. If several notes match, the button opens their list.

## History

A history is one named series with an optional unit and at most one reading per date. Choose **Record a value**, **Import CSV** or **Connect HTTPS feed**. Once you have a history, **+** adds another. The graph icon on a calculation, conversion, time interval or formula opens the same recording dialog. Check the unit when adding to an existing history. Recording a reading does no unit conversion.

Use **From** and **To** to compare dates in either order. Click or drag across the chart to set **From**, or use the arrow keys while the graph has focus. Ranges end at the latest available reading. The calendar icon sends **From** to the reference date and **To** to the dial. Click the reading on the calendar to inspect the same comparison. To clear it, choose **⋯ → Remove from calendar** in that history.

For a missing date Orbit uses the most recent reading on or before that date. It shows the actual dates used. If the series starts later, there is no result. Percentage change divides the signed difference by the absolute starting value. A zero starting value leaves the percentage blank. The line between readings is a visual guide. **Save note** records the two actual dates, readings and difference.

### Files and feeds

Use UTF-8 CSV, a decimal point and dates in YYYY-MM-DD order. The first line is optional.

```csv
date,value
2016-07-27,42
2026-07-27,294
```

Orbit accepts unsorted input and rejects duplicate dates. A CSV can contain up to 50,000 readings and 5,000,000 bytes. Export a local copy through **⋯ → Export CSV**. The series name and unit belong to the workspace. Keep them with the file separately.

A connected series reads a complete CSV from a public HTTPS address you enter. Only enter addresses intended for public use. The URL is stored locally and included in workspace backups. The server sees a normal network request. Orbit accepts same-origin redirects and sends no notes or measurements. Selecting that feed in History starts a check, repeated every five minutes while the view is active. The refresh icon requests a check now. Switching tools stops the checks.

A successful refresh replaces the whole series. A failed request or invalid file leaves the last good readings available. If the source publishes a moving window, export a copy before older rows disappear. Connected readings are read-only. Reimport an exported CSV to edit a local copy. Removing a series deletes its stored readings after confirmation.

## Notes

Use **Alt+N** for a blank note. Type a title and press Enter to move to the body. Pausing for 300 milliseconds, leaving Notes or pressing Ctrl+S saves changes. The pin inside the editor puts a note first in its list. The pin in the top bar applies to the window.

Write `@2026-07-27` anywhere, or use the calendar button to insert the date on the dial. The date button below the text jumps to the calendar. For several dates it opens a list. **Ctrl+F** searches title and body.

Use **‹ Notes** to return to the library. The library's **⋯** menu includes **Recently deleted**, **Import notes** and **Export all notes**. Open a deleted note to restore it. Permanent deletion requires confirmation.

Export one note as plain text, or all active notes as a version 1 JSON file. A note's first line is the title. Text and JSON imports merge into the library and skip identical active notes. Pins, edit times and deleted notes belong to full workspace backups. Notes imports accept up to 50 MB of UTF-8 text.

```json
{"version":1,"notes":["Planting day\n@2016-07-27\n42 cm by the gate."]}
```

## Calculator and Scientific

Type an expression or use the keys. Enter or = evaluates it. Click the expression beside the result to edit it again. Escape clears the entry. Calculator and Scientific share the expression and a tape of the last 100 evaluations. In the tape choose **Edit** for the expression or **Result** for its value. **Clear** removes the tape after confirmation.

- Use `+`, `-`, `*`, `/`, `^`, parentheses, factorial `!` and postfix percent `%`. For example, `200 * 15%` is 30 and `200 + 15%` is 200.15. Multiplication needs an explicit sign.
- Constants are `pi`, `π` and `e`. Functions are `sqrt`, `abs`, `log` (base 10), `ln`, `exp`, `floor`, `ceil`, `sin`, `cos`, `tan`, `asin`, `acos` and `atan`. Switch between degrees and radians in Scientific.
- Arithmetic uses 28 significant decimal digits. Displayed results normally round to 15 significant digits. Trigonometry uses double precision. Expressions are limited to 512 characters. Real values only. Factorials take integers from 0 through 166.

## Formulas

Name an expression such as `(height - initial) / years`. Each distinct variable creates an input, in order of first appearance. A variable starts with an English letter and can contain digits and underscores. Use up to 16 inputs. The result updates as you type. Save keeps the formula and its current values. In **⋯**, import or export one formula as JSON. An imported formula opens for review. Press **Save** to keep it.

```json
{"version":1,"name":"Average growth per year","expression":"(height - initial) / years","values":["294","42","10"],"degrees":true}
```

Formula files contain data only. The same expression parser handles them and the keypad. Use decimal strings for long values.

## Units and Time

Units lists equivalent lengths, masses, temperatures, volumes, areas, speeds, durations, energies, powers, pressures or data sizes. Select an equivalent to use it as the target. The swap button reverses the conversion.

Time measures the interval between two clock times. Drag either handle on the 24-hour ring in five-minute steps, or hold Shift for one-minute steps. The fields allow seconds. An earlier end crosses midnight once. Equal times give zero. Add one day to measure a full 24 hours. Additional days are always 86,400 seconds. The graph icon records elapsed seconds.

## Color and data

Click the colored circle for a continuous picker or enter a six-digit hex value. Arrow keys adjust saturation and brightness. Shift with arrows changes hue. **Apply** saves the choice. The palette import and export format is `{"version":1,"accent":"#F56A32"}`. **Reset** restores that single default.

Orbit stores a SQLite file called `orbit.sqlite3` in the OS application data directory, usually `~/.local/share/Orbit/` on Linux or `%LOCALAPPDATA%\Orbit\` on Windows. A custom `--data-dir` takes precedence. Moving or deleting a portable executable leaves this folder intact.

Use the top **⋯ → Back up workspace** and choose a new file. Save formula drafts first. The snapshot contains saved formulas, active and deleted notes, readings, connected URLs, settings and calculator history. It is unencrypted. Share individual exports when you want to share only selected work.

To check or restore your own snapshot, quit Orbit, make a new folder and copy the snapshot there as `orbit.sqlite3`. Start Orbit with `--data-dir` and the new folder's path. Check your work before making that folder your regular workspace. Preserve the original until you have verified the copy.
