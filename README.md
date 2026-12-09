# Arduino RC Car Controller

An Android app (built with MIT App Inventor) that drives an Arduino Uno RC car over an HC-05 Bluetooth module, with the matching Arduino firmware.

**Status: Software Validated — Hardware Testing Pending.**
The firmware compiles for Arduino Uno and passes simulated tests. The app project passes structural checks and simulated logic tests. Nothing has yet been run on a phone or on the car, and the APK has not been built. Details are in `TEST_REPORT.md`.

## 1. What is in this folder

| File or folder | What it is |
|---|---|
| `ArduinoRCCarController_FINAL.aia` | The app project. Import this into MIT App Inventor. |
| `RCCar_FINAL\RCCar_FINAL.ino` | The Arduino firmware. |
| `HARDWARE_WIRING_GUIDE.md` | Wiring tables, power, resistors and what to check before powering up. |
| `TEST_REPORT.md` | What was tested, how, and the results. Includes the hardware checklist for you. |
| `CHANGELOG.md` | Every change made to the app and firmware, and why. |
| `backup\` | Your original export, your original sketch, and earlier versions. Never modified. |
| `work\` | Build script, validation script, tests and the downloaded compilers. |

## 2. Required hardware

| Part | Notes |
|---|---|
| Arduino Uno | |
| L298N motor driver module | Both enable jumpers (ENA, ENB) stay fitted |
| HC-05 Bluetooth module | Classic Bluetooth, on a breakout board with VCC/GND/TXD/RXD pins |
| Drive motor | Forward and backward |
| Steering motor | Left and right |
| White LEDs (front), red LEDs (rear) | Each with its own resistor |
| Resistors | 1 kΩ and 2 kΩ for the HC-05 divider; about 220 Ω per LED |
| Motor battery | Sized for your motors and within your L298N module's rating |
| Android phone | Classic Bluetooth; iPhones are not supported by this app |

## 3. Wiring summary

Full details and safety notes are in `HARDWARE_WIRING_GUIDE.md`.

| Arduino pin | Goes to |
|---|---|
| D3 | Rear lights (through resistor) |
| D5 | L298N IN3 (drive motor) |
| D6 | L298N IN4 (drive motor) |
| D7 | L298N IN1 (steering motor) |
| D8 | L298N IN2 (steering motor) |
| D9 | Front headlights (through resistor) |
| D10 | HC-05 TXD |
| D11 | HC-05 RXD, through the 1 kΩ / 2 kΩ divider |
| 5V, GND | HC-05 VCC and GND |
| GND | L298N GND and battery negative (common ground) |

The original sketch read Bluetooth on pins D0/D1. If your HC-05 is still wired there, see section 3 of the wiring guide before uploading.

## 4. Upload the firmware

1. Install the Arduino IDE from arduino.cc and open it.
2. Click **File → Open** and choose `RCCar_FINAL\RCCar_FINAL.ino`.
3. Connect the Uno by USB.
4. Click **Tools → Board → Arduino AVR Boards → Arduino Uno**.
5. Click **Tools → Port** and pick the port that shows "Arduino Uno".
6. Click **Upload** (the right-arrow button). Wait for "Done uploading".
7. Click **Tools → Serial Monitor** and set the speed to **9600 baud**. You should see `RC car ready`.

No extra libraries are needed. `SoftwareSerial` comes with the Arduino IDE.

## 5. Import the app into MIT App Inventor

1. Open MIT App Inventor in your browser and sign in.
2. Click **Projects → Import project (.aia) from my computer…**.
3. Choose `ArduinoRCCarController_FINAL.aia` and click **OK**.
4. Click **Blocks** and check that the counter at the bottom left shows 0 errors.

This creates a new project named `ArduinoRCCarController_FINAL`. Your other projects are not changed.

## 6. Build and install the APK

1. In App Inventor, click **Build → Android App (.apk)**.
2. When the QR code appears, scan it with the phone, or click the download button and copy the file to the phone.
3. Open the downloaded file on the phone and allow installation from that source when Android asks.

## 7. Pair the HC-05 with the phone

Pairing is done once, in Android settings.

1. Power the car. The HC-05 LED blinks quickly.
2. On the phone, open **Settings → Bluetooth** and turn it on.
3. Tap **HC-05** in the list of available devices. Some modules use a different name.
4. Enter PIN `1234`. If it is rejected, try `0000`.

## 8. Connect the app to the car

1. Open **Arduino RC Car Controller**.
2. Allow the **Nearby devices** permission when asked (Android 12 and later).
3. Tap **Connect to Car** and pick the HC-05.
4. The status line turns green and says **Connected**. The HC-05 LED changes to a slow blink.

The list shows devices already paired with the phone. It does not scan for new ones.

## 9. Operating the car

| Control | What it does | Sent to the car |
|---|---|---|
| Hold FORWARD | Drives forward while held | `F` |
| Hold BACK | Drives backward while held | `B` |
| Hold LEFT | Steers left while held | `L` |
| Hold RIGHT | Steers right while held | `R` |
| Release a button | That motor stops | `S` (plus the other held letter, if any) |
| STOP | Both motors stop | `S` |
| Night Mode switch | On = night, off = day | `N` / `D` |
| Disconnect | Stops the car, then closes Bluetooth | `S` |

- You can hold a drive button and a steering button together.
- While connected, the app repeats the held commands every 0.2 seconds.
- The car stops by itself if it hears no movement command for 0.6 seconds.

**Lights**

| Car state | Day mode | Night mode |
|---|---|---|
| Stopped | Front off, rear off | Front dim, rear off |
| Forward | Front full, rear off | Front full, rear dim |
| Backward | Front off, rear full | Front dim, rear full |

**Steering warning:** holding LEFT or RIGHT keeps the steering motor powered. If your steering has no spring or clutch and hits a hard end stop, a stalled motor can overheat itself or the L298N. Use short presses until you have checked that nothing gets hot.

## 10. Troubleshooting

| Problem | What to check |
|---|---|
| The device list is empty | Pair the HC-05 in Android settings first. Check Bluetooth is on and the Nearby devices permission is allowed (Settings → Apps → this app → Permissions). |
| "Connection Failed" | Car powered? HC-05 LED blinking? Another phone already connected to it? Correct device chosen? |
| Connected, but the Serial Monitor shows nothing | HC-05 TXD must go to D10 and RXD to D11. Check the module is at 9600 baud. |
| Serial Monitor shows strange characters | Baud rate mismatch. Set the Serial Monitor to 9600. |
| Letters appear in the Serial Monitor but motors do not move | Motor battery connected? Common ground joined? ENA/ENB jumpers fitted? |
| Car drives in short jerks | The phone is not sending the repeat commands. Keep the app in the foreground and stay within range. |
| Car drives or steers the wrong way | Swap that motor's two wires at the L298N. |
| Arduino resets when a motor starts | The battery voltage is sagging. Use a stronger battery and check the ground wiring. |
| Upload fails with the HC-05 on D0/D1 | Unplug the HC-05 during upload. |
| Status stays "Connected" a few seconds after the car loses power | Normal. Android reports the loss only when a send fails. The car has already stopped itself. |
| App shows "Connected" but it is the wrong device | The app cannot tell what is on the other end. Disconnect and pick the HC-05. |

## 11. Re-running the checks

From this folder, in a terminal:

```
python work\build_aia.py work\src ArduinoRCCarController_FINAL.aia
python work\validate_aia.py ArduinoRCCarController_FINAL.aia
work\tools\venv\Scripts\python work\tests\run_tests.py
```

`work\src` is the extracted original export that the build script starts from.
