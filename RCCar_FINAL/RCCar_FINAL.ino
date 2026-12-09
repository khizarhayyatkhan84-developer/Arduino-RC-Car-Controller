/*
  Arduino RC Car - Bluetooth receiver (HC-05, 9600 baud)
  Based on the original sketch (kept unchanged as RCCar.ino.txt in the project folder).

  Car layout: ONE drive motor (forward/backward) and ONE steering motor
  (left/right), both on an L298N. The L298N ENA/ENB jumpers stay fitted;
  this sketch does not use speed control.

  Commands (upper or lower case):
    F forward    B backward    S stop everything
    L steer left R steer right
    N night mode D day mode

  Changes from the original sketch:
    - Bluetooth moved from hardware Serial (D0/D1) to SoftwareSerial on
      D10/D11 (set USE_SOFTWARE_SERIAL to 0 to keep D0/D1).
    - Steering no longer uses delay(); the 250 ms pulse is timed with millis().
    - Safety timeout: everything stops if no movement command arrives
      for COMMAND_TIMEOUT_MS.
    - isMoving() placeholder replaced by a real drive state, so changing
      Day/Night mode updates the lights without stopping the car.
    - Lighting behaviour is the same as the original.
*/

// 1 = HC-05 on D10/D11 (SoftwareSerial). 0 = HC-05 on D0/D1 (hardware Serial,
// as in the original sketch; unplug the HC-05 while uploading).
#define USE_SOFTWARE_SERIAL 1

#if USE_SOFTWARE_SERIAL
#include <SoftwareSerial.h>
const uint8_t BT_RX_PIN = 10;  // Arduino receives  <- HC-05 TXD (direct)
const uint8_t BT_TX_PIN = 11;  // Arduino transmits -> HC-05 RXD (through 1k/2k divider)
SoftwareSerial btSerial(BT_RX_PIN, BT_TX_PIN);
#define BT btSerial
#else
#define BT Serial
#endif

// --- Pin Definitions (unchanged from the original sketch) ---
// Motors (L298N)
const int driveIN3 = 5;  // D5
const int driveIN4 = 6;  // D6
const int steerIN1 = 7;  // D7
const int steerIN2 = 8;  // D8

// Lights (PWM pins)
const int headLights = 9;  // D9 (white LEDs)
const int backLights = 3;  // D3 (red LEDs)

// --- Tuning ---
const unsigned long STEER_PULSE_MS = 250;      // steering stays on this long after each L/R
const unsigned long COMMAND_TIMEOUT_MS = 600;  // the app repeats its command every 200 ms
const uint8_t LIGHT_FULL = 255;                // 100 %
const uint8_t LIGHT_LOW = 50;                  // about 20 %

// --- State ---
enum DriveState { DRIVE_STOPPED, DRIVE_FORWARD, DRIVE_BACKWARD };
DriveState driveState = DRIVE_STOPPED;
bool isNightMode = false;  // default Day Mode
bool steeringActive = false;
unsigned long steerStartTime = 0;
unsigned long lastCommandTime = 0;

// ================= Lights =================
// Same rules as the original sketch:
//              DAY                     NIGHT
//   stopped    head off,  back off     head 20 %,  back off
//   forward    head 100 %, back off    head 100 %, back 20 %
//   backward   head off,  back 100 %   head 20 %,  back 100 %
void updateLights() {
  uint8_t head = 0;
  uint8_t back = 0;
  switch (driveState) {
    case DRIVE_FORWARD:
      head = LIGHT_FULL;
      back = isNightMode ? LIGHT_LOW : 0;
      break;
    case DRIVE_BACKWARD:
      head = isNightMode ? LIGHT_LOW : 0;
      back = LIGHT_FULL;
      break;
    default:
      head = isNightMode ? LIGHT_LOW : 0;
      back = 0;
      break;
  }
  analogWrite(headLights, head);
  analogWrite(backLights, back);
}

// ================= Drive motor =================
void forward() {
  digitalWrite(driveIN3, HIGH);
  digitalWrite(driveIN4, LOW);
  driveState = DRIVE_FORWARD;
  updateLights();
}

void backward() {
  digitalWrite(driveIN3, LOW);
  digitalWrite(driveIN4, HIGH);
  driveState = DRIVE_BACKWARD;
  updateLights();
}

// ================= Steering motor =================
void steerOff() {
  digitalWrite(steerIN1, LOW);
  digitalWrite(steerIN2, LOW);
  steeringActive = false;
}

void turnLeft() {
  digitalWrite(steerIN1, HIGH);
  digitalWrite(steerIN2, LOW);
  steeringActive = true;
  steerStartTime = millis();
}

void turnRight() {
  digitalWrite(steerIN1, LOW);
  digitalWrite(steerIN2, HIGH);
  steeringActive = true;
  steerStartTime = millis();
}

// ================= Stop =================
void stopAll() {
  digitalWrite(driveIN3, LOW);
  digitalWrite(driveIN4, LOW);
  steerOff();
  driveState = DRIVE_STOPPED;
  updateLights();
}

// ================= Command handling =================
void handleCommand(char command) {
  switch (command) {
    case 'F': case 'f': forward();   lastCommandTime = millis(); break;
    case 'B': case 'b': backward();  lastCommandTime = millis(); break;
    case 'L': case 'l': turnLeft();  lastCommandTime = millis(); break;
    case 'R': case 'r': turnRight(); lastCommandTime = millis(); break;
    case 'S': case 's': stopAll();   lastCommandTime = millis(); break;
    case 'D': case 'd': isNightMode = false; updateLights(); break;
    case 'N': case 'n': isNightMode = true;  updateLights(); break;
    default: break;  // ignore anything else (newlines, noise)
  }
}

void setup() {
  pinMode(driveIN3, OUTPUT);
  pinMode(driveIN4, OUTPUT);
  pinMode(steerIN1, OUTPUT);
  pinMode(steerIN2, OUTPUT);
  pinMode(headLights, OUTPUT);
  pinMode(backLights, OUTPUT);

  stopAll();  // everything off at power-up

  BT.begin(9600);  // HC-05 default data-mode baud rate
#if USE_SOFTWARE_SERIAL
  Serial.begin(9600);  // USB Serial Monitor, debugging only
  Serial.println(F("RC car ready"));
#endif
}

void loop() {
  while (BT.available() > 0) {
    char command = (char)BT.read();
#if USE_SOFTWARE_SERIAL
    Serial.println(command);
#endif
    handleCommand(command);
  }

  unsigned long now = millis();

  // End of the steering pulse (replaces the old delay(250)).
  if (steeringActive && (now - steerStartTime >= STEER_PULSE_MS)) {
    steerOff();
  }

  // Safety: no movement command for a while -> the link is gone, so stop.
  if ((driveState != DRIVE_STOPPED || steeringActive) &&
      (now - lastCommandTime > COMMAND_TIMEOUT_MS)) {
    stopAll();
#if USE_SOFTWARE_SERIAL
    Serial.println(F("Timeout - stopped"));
#endif
  }
}
