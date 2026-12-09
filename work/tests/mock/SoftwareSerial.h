#pragma once
#include "Arduino.h"
struct SoftwareSerial : MockStream {
  int rxPin, txPin;
  SoftwareSerial(int r, int t) : rxPin(r), txPin(t) {}
};
