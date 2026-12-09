// Minimal host-side stand-in for the Arduino core, used only by the firmware tests.
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <deque>
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
#define F(x) x
extern unsigned long g_millis;
extern int g_pin_mode[20];   // -1 = never configured
extern int g_pin_value[20];  // 0..255 (digital HIGH is stored as 255)
inline unsigned long millis() { return g_millis; }
inline void pinMode(int p, int m) { g_pin_mode[p] = m; }
inline void digitalWrite(int p, int v) { g_pin_value[p] = v ? 255 : 0; }
inline void analogWrite(int p, int v) { g_pin_value[p] = v; }
struct MockStream {
  std::deque<char> rx;
  long baud = -1;
  void begin(long b) { baud = b; }
  int available() { return (int)rx.size(); }
  int read() { if (rx.empty()) return -1; char c = rx.front(); rx.pop_front(); return (unsigned char)c; }
  template <class T> void println(T) {}
  template <class T> void print(T) {}
};
extern MockStream Serial;
