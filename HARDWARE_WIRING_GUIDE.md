# Hardware Wiring Guide

This guide describes the wiring the firmware expects. **None of it has been checked against your actual car.** Section 7 lists what you need to confirm.

Disconnect the motor battery and USB before changing any wiring.

## 1. Arduino pin map

| Arduino pin | Connects to | Direction | Source |
|---|---|---|---|
| D3 | Rear lights (red LEDs) | Output, PWM | Your original sketch |
| D5 | L298N IN3, drive motor | Output | Your original sketch |
| D6 | L298N IN4, drive motor | Output | Your original sketch |
| D7 | L298N IN1, steering motor | Output | Your original sketch |
| D8 | L298N IN2, steering motor | Output | Your original sketch |
| D9 | Front headlights (white LEDs) | Output, PWM | Your original sketch |
| D10 | HC-05 TXD | Input | New in this firmware |
| D11 | HC-05 RXD through divider | Output | New in this firmware |
| D0, D1 | Left free for USB upload and Serial Monitor | | |

There is no pin conflict: SoftwareSerial on D10/D11 does not disturb the PWM outputs on D3 and D9.

## 2. L298N motor driver

| L298N terminal | Connects to |
|---|---|
| IN1 | Arduino D7 |
| IN2 | Arduino D8 |
| IN3 | Arduino D5 |
| IN4 | Arduino D6 |
| OUT1, OUT2 | Steering motor |
| OUT3, OUT4 | Drive motor |
| ENA, ENB | Leave both jumpers fitted |
| 12V (motor supply) | Motor battery positive |
| GND | Motor battery negative **and** Arduino GND |
| 5V | See section 5 |

The firmware switches the motors fully on or off. It does not use the enable pins for speed control.

How the pins drive the motors:

| Command | D5 | D6 | D7 | D8 |
|---|---|---|---|---|
| Forward | HIGH | LOW | | |
| Backward | LOW | HIGH | | |
| Left | | | HIGH | LOW |
| Right | | | LOW | HIGH |
| Stop | LOW | LOW | LOW | LOW |

If a motor turns the wrong way, swap its two wires at the L298N output. Do not change the code.

## 3. HC-05 Bluetooth module

| HC-05 pin | Connects to |
|---|---|
| VCC | Arduino 5V (for breakout boards marked 3.6–6 V) |
| GND | Arduino GND |
| TXD | Arduino D10, direct |
| RXD | Arduino D11 through the voltage divider below |
| STATE, EN/KEY | Not connected |

**If your HC-05 is currently on D0/D1** (as the original sketch assumed), choose one:

- Move TXD to D10 and RXD (through the divider) to D11. Recommended, because uploads and the Serial Monitor then work with the module attached.
- Or keep D0/D1: open the sketch, change `#define USE_SOFTWARE_SERIAL 1` to `0`, and unplug the HC-05 every time you upload. The divider is still needed on the HC-05 RXD line.

## 4. Voltage divider for HC-05 RXD

The Arduino sends 5 V signals. The HC-05 RXD pin expects 3.3 V.

```
Arduino D11 ──[ 1 kΩ ]──┬── HC-05 RXD
                        │
                     [ 2 kΩ ]
                        │
                       GND
```

This gives about 3.3 V at RXD. No divider is needed on TXD → D10: the Arduino reads 3.3 V as HIGH.

Two 1 kΩ resistors in series can replace the 2 kΩ.

## 5. Power supply

- The motors must be powered from the motor battery through the L298N, never from the Arduino 5V pin.
- All grounds must be joined: battery negative, L298N GND, Arduino GND, HC-05 GND.
- The L298N loses roughly 2 V internally, so the motors see less than the battery voltage.
- Many L298N modules have a 5 V regulator, enabled by a jumper, that can power the Arduino through its 5V pin when the battery is 12 V or less. Check your module's markings before relying on this. Do not feed the Arduino from USB and the L298N 5 V output at the same time.
- If the Arduino resets or Bluetooth drops when a motor starts, the battery cannot supply the start-up current. Use a stronger battery, or power the Arduino separately while keeping the grounds joined.

Battery voltage and current depend on your motors, which are not specified in this project. Confirm them from the motor or car documentation.

## 6. LED resistors

- Every LED needs its own series resistor. About 220 Ω is a common value for a single LED on 5 V.
- An Arduino Uno pin should supply about 20 mA at most. One LED with 220 Ω is within that.
- For several LEDs on one pin, or high-power LEDs, switch them with a transistor (for example a 2N2222 with a 1 kΩ base resistor) instead of driving them directly from D3 or D9.

```
D9 ──[ 220 Ω ]──►|── GND      (same for D3)
```

## 7. What you need to confirm on the real car

| # | Check | Why |
|---|---|---|
| 1 | Which Arduino pins the HC-05 is actually wired to | The firmware assumes D10/D11; the original sketch used D0/D1 |
| 2 | The divider is fitted on the HC-05 RXD line | Protects the module's 3.3 V input |
| 3 | Drive motor is on OUT3/OUT4, steering motor on OUT1/OUT2 | Matches the pin map |
| 4 | Both ENA and ENB jumpers are fitted | Without them the motors never run |
| 5 | All grounds are joined | Without a common ground, commands are unreliable |
| 6 | Battery voltage suits your motors and L298N module | Not specified anywhere in this project |
| 7 | How many LEDs are on D3 and on D9, and their resistors | More than one per pin may need a transistor |
| 8 | Whether the steering mechanism has a hard end stop | See the warning below |

## 8. Steering end-stop warning

Holding LEFT or RIGHT keeps the steering motor powered for as long as the button is held. If the mechanism reaches a hard mechanical stop, the motor stalls and draws its highest current. That can overheat the motor and the L298N and can strip plastic gears.

- Many toy-style steering units are built to be held against the stop and return by a spring. Others are not.
- Until you know which you have, use short presses and feel the motor and the L298N heat sink after a few seconds of steering.
- The firmware releases steering 250 ms after the last steering command, and at once on Stop.

## 9. First power-up

1. Lift the car so the drive wheels are off the ground.
2. Connect USB only, with the motor battery disconnected. Open the Serial Monitor at 9600 baud and check for `RC car ready`.
3. Connect the motor battery. Neither motor should move.
4. Continue with the hardware checklist in `TEST_REPORT.md`.

The L298N inputs are undriven for about a second while the Arduino starts. If a motor twitches at power-on, fit a 10 kΩ resistor from each of IN1–IN4 to GND.
