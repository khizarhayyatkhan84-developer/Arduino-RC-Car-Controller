# Changelog

Newest first. "Original" means the project as exported from MIT App Inventor and the sketch supplied as `RCCar.ino.txt`. Both are preserved unmodified in `backup\`.

## FINAL — 2026-12-09

### App (`ArduinoRCCarController_FINAL.aia`)

Changes from v3, each from the audit:

| Change | Reason |
|---|---|
| Releasing LEFT/RIGHT while driving now sends `S` followed by the held drive letter | In v3 the steering motor stayed on for up to 250 ms after release, until the firmware pulse ran out. Steering now releases at once. |
| The app sends `S` immediately after connecting, before the Day/Night letter | Puts the car in a known stopped state on every connection. |
| Choosing a device while already connected sends `S` before closing the old connection | v3 closed the link without stopping first. |
| New timer check: if the 200 ms timer has not run for over 1 second, all held commands are cleared and `S` is sent | If the app was in the background while a button was held and Android never reported the release, v3 would have resumed sending the old drive command when the app came back. |
| New variable `lastTick` | Used by the timer check above. |
| Project renamed to `ArduinoRCCarController_FINAL` | So it imports beside the earlier versions without a name clash. |

Unchanged from v3: all 34 components, their names and properties, the command letters, and the remaining blocks.

### Firmware (`RCCar_FINAL\RCCar_FINAL.ino`)

- One comment line changed. The code is identical to the v3 firmware.
- Now compiled for Arduino Uno and covered by simulated tests (see `TEST_REPORT.md`).

### Tests and documentation

- Added `work\tests\` (firmware simulator, block interpreter, 45 test cases, 68 runs).
- Added `HARDWARE_WIRING_GUIDE.md`, `TEST_REPORT.md`, this file; rewrote `README.md`.
- Moved v3 files into `backup\previous_versions\`.

## v3 — 2026-12-09

Written after the original sketch showed the car has one drive motor and one steering motor.

### Firmware, compared with the original sketch

| Change | Reason |
|---|---|
| Bluetooth moved from hardware serial (D0/D1) to SoftwareSerial on D10/D11, with a switch (`USE_SOFTWARE_SERIAL`) to go back | Keeps USB upload and the Serial Monitor usable. D10/D11 were unused. |
| `delay(250)` in `turnLeft()`/`turnRight()` replaced by a timed 250 ms pulse | `delay` blocked all command handling during every steering pulse. |
| Added a 600 ms communication timeout that stops both motors | The original kept driving forever if Bluetooth dropped. |
| `isMoving()` removed; a real drive state added | The placeholder always returned false, so changing Day/Night mode stopped the car. |
| Lights set by one `updateLights()` function | Same lighting rules as the original, applied from one place so a mode change while moving updates them correctly. |
| Unknown characters are ignored | Same as the original. |

Unchanged: motor pins (D5, D6, D7, D8), light pins (D9, D3), command letters, upper- and lower-case handling, the lighting rules, 9600 baud.

### App

- Separate drive and steering state, so a drive button and a steering button can be held together.
- New procedures `Steer`, `ReleaseDrive`, `ReleaseSteer`.

## v2 — 2026-12-09

First completed app, built from the original export. Superseded by v3 because it assumed two drive motors.

Changes to the original export:

| Change | Reason |
|---|---|
| Added the connection row, status row, five driving buttons, Night Mode switch, `BluetoothClient1`, `Clock1`, `Notifier1` | The export contained only `vaMain`, `lblTitle` and `lblSubtitle`. |
| Added all blocks | The export had no blocks. |
| `lblSubtitle` moved inside `vaMain` | It was a direct child of `Screen1`. |
| Removed the project's toolkit subset setting | It hid the whole Connectivity palette, including `BluetoothClient`. |
| `vaMain` height changed from "Fill parent" to automatic | "Fill parent" height is not applied on a scrollable screen. |
| Theme colours set to navy and teal; app name set to "Arduino RC Car Controller" | Design specification. |

Kept: `Screen1`, `vaMain`, `lblTitle`, `lblSubtitle` and their existing properties.
