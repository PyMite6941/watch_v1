// A pretend XM125 radar on a pretend I2C bus, so radar.h can be tested on a PC.
// It follows Acconeer's register rules: 16-bit register address, 32-bit values,
// most significant byte first; BUSY for a few polls after each command.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <map>
#include <functional>

extern uint32_t fakeMs;
static inline uint32_t millis() { return fakeMs; }

struct FakeXM125 {
  bool present = true;
  bool distanceProgram = true;        // false = SparkFun's presence program
  std::map<uint16_t, uint32_t> reg;
  int busyPolls = 0;
  bool calibrated = false;
  std::function<int(uint32_t)> finger;   // mm at a given time, or -1 for nothing there
  void reset() {
    reg.clear();
    calibrated = false;
    reg[0x0041] = distanceProgram ? 3000 : 3;   // "end" in the distance program, a timeout in the presence one
  }
  void command(uint32_t c) {
    busyPolls = 3;
    if (c == 1 || c == 5) calibrated = true;
    if (c == 2) {
      int mm = finger ? finger(fakeMs) : -1;
      reg[0x0010] = mm >= 0 ? 1 : 0;           // number of distances
      reg[0x0011] = mm >= 0 ? (uint32_t)mm : 0;
      reg[0x001B] = 5000;
    }
  }
  uint32_t status() {
    uint32_t s = calibrated ? (1u << 7 | 1u << 8 | 1u << 9) : 0;
    if (busyPolls > 0) { busyPolls--; s |= 1u << 31; }
    return s;
  }
};
extern FakeXM125 xm;

class TwoWire {
  uint8_t addr = 0, buf[8] = {}, n = 0, out[4] = {}, outN = 0, outAt = 0;
 public:
  void beginTransmission(uint8_t a) { addr = a; n = 0; }
  size_t write(uint8_t b) { if (n < 8) buf[n++] = b; return 1; }
  size_t write(const uint8_t *b, size_t len) { for (size_t i = 0; i < len; i++) write(b[i]); return len; }
  uint8_t endTransmission(bool = true) {
    if (addr != 0x52 || !xm.present) return 2;           // no answer
    uint16_t r = (uint16_t)(buf[0] << 8 | buf[1]);
    if (n == 6) {
      uint32_t v = (uint32_t)buf[2] << 24 | (uint32_t)buf[3] << 16 | (uint32_t)buf[4] << 8 | buf[5];
      if (r == 0x0100) xm.command(v); else xm.reg[r] = v;
    } else {
      uint32_t v = r == 0x0003 ? xm.status() : xm.reg[r];
      for (int i = 0; i < 4; i++) out[i] = (uint8_t)(v >> (24 - 8 * i));
      outN = 4; outAt = 0;
    }
    return 0;
  }
  uint8_t requestFrom(uint8_t a, uint8_t len) { return (a == 0x52 && xm.present && len == 4) ? 4 : 0; }
  int read() { return outAt < outN ? out[outAt++] : -1; }
};
extern TwoWire Wire;
