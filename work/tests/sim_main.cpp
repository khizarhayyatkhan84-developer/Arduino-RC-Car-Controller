// Host simulator: compiles the real .ino (passed with -include) against the mock
// Arduino core and runs setup()/loop() on a simulated 1 ms clock.
// stdin commands:  start <ms> | rx <ms> <chars> | at <ms>
#include <string.h>
#include <iostream>
#include <string>
unsigned long g_millis = 0;
int g_pin_mode[20];
int g_pin_value[20];
MockStream Serial;
static MockStream &bt() {
#if USE_SOFTWARE_SERIAL
  return btSerial;
#else
  return Serial;
#endif
}
static void run_to(unsigned long t) {  // t is elapsed ms since start
  static unsigned long elapsed = 0;
  while (elapsed < t) { ++elapsed; ++g_millis; loop(); }
}
int main() {
  for (int i = 0; i < 20; i++) { g_pin_mode[i] = -1; g_pin_value[i] = -1; }
  std::string cmd;
  bool started = false;
  auto ensure = [&] { if (!started) { setup(); loop(); started = true; } };
  while (std::cin >> cmd) {
    if (cmd == "start") { std::cin >> g_millis; }
    else if (cmd == "rx") {
      unsigned long t; std::string s; std::cin >> t >> s; ensure(); run_to(t);
      for (char c : s) bt().rx.push_back(c == '_' ? '\n' : c);
      loop();
    } else if (cmd == "at") {
      unsigned long t; std::cin >> t; ensure(); run_to(t);
      printf("t=%lu D5=%d D6=%d D7=%d D8=%d D9=%d D3=%d modes=%d%d%d%d%d%d baud=%ld\n", t,
             g_pin_value[5], g_pin_value[6], g_pin_value[7], g_pin_value[8], g_pin_value[9], g_pin_value[3],
             g_pin_mode[5], g_pin_mode[6], g_pin_mode[7], g_pin_mode[8], g_pin_mode[9], g_pin_mode[3],
             bt().baud);
    }
  }
  return 0;
}
