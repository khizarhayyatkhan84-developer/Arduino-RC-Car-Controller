# Test Report

**Date:** 2026-12-09
**Overall status: Software Validated — Hardware Testing Pending**

No phone, Arduino board or car was connected to the computer during this work. Everything below marked "simulated" ran on the PC only.

## 1. Summary

| Test | Method | Result |
|---|---|---|
| A. App project structure | Script (`validate_aia.py`) | Passed |
| A. Import into MIT App Inventor, 0 block errors | Manual, by you | **Not yet done for FINAL** (v3 imported with 0 errors, as you reported) |
| B. Firmware compiles for Arduino Uno | Arduino CLI 1.6.0, core `arduino:avr` 1.8.8 | Passed, no warnings in the sketch |
| C. Firmware behaviour | Simulated: real sketch source compiled for the PC against a mock Arduino core | 46 runs, 46 passed |
| C. App block logic | Simulated: an interpreter running the real blocks from the `.aia` | 18 passed |
| C. App and firmware together | Simulated | 4 passed |
| D. APK build, install, phone tests | | **Not done.** No build server access or phone |
| E. Hardware tests | | **Not done.** Checklist in section 7 |

Files tested (SHA-256):

| File | Hash |
|---|---|
| `ArduinoRCCarController_FINAL.aia` | `0f04be1b46db553e047dc9d33c94373103ff0eb82c106c1babfed28bc2858598` |
| `RCCar_FINAL\RCCar_FINAL.ino` | `4912bed0738216b2f950d850d156d35cca9b40a5fa28ef5934545f4c05778d7d` |

## 2. Test A — App project validation

`work\validate_aia.py` result: `ALL STATIC CHECKS PASSED`.

What it checks:

- The archive opens and has the four expected entries; the project name, main screen path and folder name agree.
- 34 components, no duplicate names or IDs.
- 261 blocks, 30 top-level, no duplicate block IDs.
- Every component block refers to a component that exists, with the right type.
- Every procedure call matches a defined procedure and its parameter list.
- Every global variable used is declared. No duplicate event handlers.
- The only command letters in the blocks are `B D F L N R S`.

What it cannot check: whether App Inventor accepts every block and property. Only an import shows that. The four changes since v3 use two block types that v3 did not contain (subtraction, and the Clock's `SystemTime` call), so FINAL needs its own import check.

## 3. Test B — Arduino compilation

Command: `arduino-cli compile --fqbn arduino:avr:uno --warnings all RCCar_FINAL`

| Build | Result | Program size | RAM used |
|---|---|---|---|
| As delivered (Bluetooth on D10/D11) | Success | 3950 bytes (12 %) | 317 bytes (15 %) |
| With `USE_SOFTWARE_SERIAL 0` (Bluetooth on D0/D1) | Success | 2494 bytes (7 %) | 196 bytes (9 %) |

- Warnings in the sketch: 0.
- Warnings elsewhere: 4 "unused parameter" warnings inside the Arduino core's own `new.cpp`. They are not from this project.
- Libraries: only `SoftwareSerial`, which ships with the Arduino core.
- Full logs: `work\tests\logs\arduino_compile.log` and `arduino_compile_hwserial.log`.

The compiled firmware was not uploaded to a board.

## 4. Test C — Simulated firmware tests

The simulator compiles the unmodified sketch for the PC with stand-in versions of `pinMode`, `digitalWrite`, `analogWrite`, `millis` and the serial port, then runs `setup()` and `loop()` on a simulated 1 ms clock. It checks what the sketch writes to each pin. It does not model motors, the L298N, real Bluetooth timing or electrical behaviour.

23 tests, each run on both serial builds (46 runs), all passed:

| Area | What was checked |
|---|---|
| Start-up | All six pins set as outputs and off; stays off with no commands; 9600 baud |
| `F`, `B` | Correct drive pins and lights; `F` then `B` switches direction |
| `L`, `R` | Correct steering pins; on for 250 ms, then off; `L` then `R` switches direction |
| `S` | Drive and steering both off |
| Lower case | `f b l r s n d` behave like upper case |
| `N`, `D` | Lights match the table in the README in every state; changing mode while moving does not stop the car |
| Invalid input | Unknown characters and newlines are ignored and do not keep the car alive |
| Timeout | Still driving 599 ms after the last command; stopped at 602 ms; mode commands do not reset the timeout; night mode keeps dim headlights after a timeout |
| Heartbeat | A command every 200 ms keeps the car driving; steering held this way never drops out; it releases 250 ms after the last `L` |
| Combined | Steering pulse ends while drive continues; `SF` releases steering and keeps driving; `SL` stops drive and keeps steering |
| Clock wrap | Pulse and timeout still work when the millisecond counter overflows |
| Random input | 20 runs of 200 random characters: the two pins of a motor are never high together, and the motors are always off after 700 ms of silence |

**Do the tests detect faults?** I broke a copy of the sketch three ways and reran the suite:

| Deliberate fault | Result |
|---|---|
| Timeout changed to 6000 ms | 18 failures |
| Dim light level set to 0 | 9 failures |
| `S` made to stop only the steering | 9 failures |

## 5. Test C — Simulated app tests

A small interpreter (`work\tests\blocksim.py`) runs the actual blocks stored in the `.aia`, with stand-ins for Bluetooth, the notifier, the clock and the screen. It follows App Inventor's behaviour as read from its source code (for example: a failed send disconnects and raises error 516). It is not App Inventor, so it cannot show how a real phone behaves.

18 tests, all passed:

| Area | What was checked |
|---|---|
| Start-up | Status "Disconnected" in red, "Mode: Day", Bluetooth permission requested once each, denial shows a message |
| Disconnected | No button, switch or timer sends anything; each press shows "not connected" |
| Device list | Messages for no Bluetooth, Bluetooth off, and no paired devices; the list is filled when devices exist |
| Connect | Success shows "Connected" and sends `S` then `D` or `N`; failure shows "Connection Failed" once and is never treated as connected |
| Driving | Hold sends the letter and repeats it; release sends `S`; idle repeats `S` |
| Drive and steer together | Both letters repeat; releasing one sends `S` plus the other |
| Stop, Day/Night, Disconnect | Correct letters and labels; nothing sent after disconnecting |
| Link loss | Detected while driving and while idle; reported once; held commands cleared |
| Reconnect | Starts with `S`; no old `F` or `L` is sent |
| App paused while holding | Held command dropped when the timer resumes |
| Other errors | Shown to the user |
| Random use | 3000 random actions: only the seven protocol letters are ever sent, one per write |

## 6. Simulated app and firmware together

The letters the simulated app sends, with their times, were replayed into the firmware simulator. 4 tests, all passed:

| Scenario | Result |
|---|---|
| Hold FORWARD for 2.1 s, release | Drives the whole time; stops on release |
| Steer while driving, release steering | Steering releases at once; drive continues |
| Phone goes out of range while reversing in night mode | Car stops 600 ms after the last received command; app shows "Disconnected" |
| App paused while holding FORWARD, resumed later | Car stops by timeout and does not restart |

Full output: `work\tests\logs\run_tests.log` (68 runs, 68 passed, 0 failed).

## 7. Tests for you to do

Do them in order and stop at the first one that fails. Keep the drive wheels off the ground until step 16.

### App Inventor and phone

| # | Step | Expected | Result |
|---|---|---|---|
| 1 | Import `ArduinoRCCarController_FINAL.aia` | New project opens | |
| 2 | Open Blocks | 0 errors | |
| 3 | Build → Android App (.apk) | Build completes | |
| 4 | Install and open on the phone | Navy screen, "Disconnected" in red, no crash | |
| 5 | Permission prompt (Android 12+) | "Nearby devices" requested; allow it | |
| 6 | Press each button before connecting | "Not connected" message | |

### Hardware

| # | Step | Expected | Result |
|---|---|---|---|
| 7 | Confirm the items in section 7 of `HARDWARE_WIRING_GUIDE.md` | Wiring matches | |
| 8 | Upload the firmware; Serial Monitor at 9600 | `RC car ready`; no motor movement | |
| 9 | Pair, then Connect to Car | "Connected" in green; Monitor shows `S` and `D`, then `S` repeating | |
| 10 | Tap STOP | `S` in the Monitor; nothing moves | |
| 11 | Hold FORWARD, release | `F` repeating; drive wheels forward; front lights on; stops on release | |
| 12 | Hold BACK, release | `B` repeating; wheels reverse; rear lights on; stops on release | |
| 13 | Short press LEFT, then RIGHT | Steering moves each way and releases | |
| 14 | Day Mode then Night Mode, stopped and while driving | Lights match the README table; car does not stop when the mode changes | |
| 15 | Hold FORWARD and press LEFT, release LEFT | Car keeps driving; steering releases | |
| 16 | Tap Disconnect while holding FORWARD | Car stops; status "Disconnected" | |
| 17 | Reconnect, hold FORWARD, switch off the phone's Bluetooth | Wheels stop within about a second; Monitor prints `Timeout - stopped` | |
| 18 | Reconnect, hold FORWARD, press the phone's Home button | Wheels stop within about a second; on returning to the app the car stays stopped | |
| 19 | Steer for a few seconds, then feel the steering motor and L298N | Not hot | |
| 20 | Wheels on the ground, short drive in an open area | Drives, steers and stops as expected | |

If a motor turns the wrong way in steps 11–13, swap its two wires at the L298N.

## 8. Known limitations and open items

- The FINAL project has not been imported, built or run on a phone.
- The app's touch behaviour depends on Android delivering a release event for every press. The STOP button, the 1-second timer check and the firmware timeout cover the case where it does not.
- The app cannot tell whether the connected Bluetooth device is the car.
- A lost link is shown in the app only after a send fails, which can take a few seconds. The firmware timeout does not depend on that.
- Connecting freezes the screen until it succeeds or fails.
- Switching directly from forward to backward reverses the motor with no pause. The app normally sends a stop in between.
- Electrical safety, battery choice, LED current and the steering end stop have not been verified; see the wiring guide.
- Whether rounded buttons show a visible press effect on your phone is not confirmed.
- The Switch component's version number in the project file is a guess (set to 1). v3 used the same value and imported without errors.
