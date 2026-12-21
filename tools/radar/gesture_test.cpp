// PC test for the radar touchpad code. Build and run:  sh tools/radar/test.sh
//
// Part 1 feeds made-up finger movements straight into radar_gesture.h.
// Part 2 runs the real driver (radar.h) against a pretend XM125 (mock/Wire.h),
// so the register reads, the calibration and the measuring loop are tested too.
#include <cstdio>
#include <cmath>
#include <vector>
#include "Wire.h"
#include "radar.h"

uint32_t fakeMs = 0;
FakeXM125 xm;
TwoWire Wire;

static int fails = 0;
static void check(bool ok, const char *what) { printf("%s  %s\n", ok ? "pass" : "FAIL", what); if (!ok) fails++; }

// A finger path: -1 = nothing there, otherwise mm from the watch. One reading every 30 ms.
static std::vector<RadarGesture> run(std::function<int(uint32_t)> path, uint32_t lengthMs, uint32_t noiseSeed = 0) {
  RadarGestures g;
  std::vector<RadarGesture> got;
  uint32_t seed = noiseSeed;
  for (uint32_t t = 0; t <= lengthMs; t += 30) {
    int mm = path(t);
    if (noiseSeed && mm >= 0) { seed = seed * 1103515245u + 12345u; mm += (int)((seed >> 16) % 7) - 3; }   // +-3 mm jitter
    RadarGesture r = g.feed({ t, mm >= 0, (uint16_t)(mm < 0 ? 0 : mm) });
    if (r != RG_NONE) got.push_back(r);
  }
  return got;
}
static bool only(const std::vector<RadarGesture> &v, RadarGesture want) { return v.size() == 1 && v[0] == want; }

int main() {
  printf("Part 1: gestures from made-up finger movements\n");
  auto tap      = [](uint32_t t) { return t >= 300 && t < 500 ? 90 : -1; };
  auto swipeIn  = [](uint32_t t) { return t >= 300 && t < 800 ? 150 - (int)(t - 300) / 5 : -1; };   // 150 -> 50 mm
  auto swipeOut = [](uint32_t t) { return t >= 300 && t < 800 ? 60 + (int)(t - 300) / 5 : -1; };    // 60 -> 160 mm
  auto hold     = [](uint32_t t) { return t >= 300 && t < 1800 ? 100 : -1; };
  auto slow     = [](uint32_t t) { return t >= 300 && t < 3300 ? 60 + (int)(t - 300) / 30 : -1; };  // 100 mm in 3 s
  auto strap    = [](uint32_t t) { return t >= 300 && t < 2000 ? 15 : -1; };                          // too close: the strap
  auto far      = [](uint32_t t) { return t >= 300 && t < 2000 ? 400 : -1; };                         // too far: not the arm
  auto blip     = [](uint32_t t) { return t >= 300 && t < 330 ? 90 : -1; };                           // one stray reading
  check(only(run(tap, 1500), RG_TAP), "a quick touch is a tap");
  check(only(run(tap, 1500, 7), RG_TAP), "a tap, with jitter");
  check(only(run(swipeIn, 1500), RG_SWIPE_IN), "sliding towards the watch is swipe in");
  check(only(run(swipeIn, 1500, 9), RG_SWIPE_IN), "swipe in, with jitter");
  check(only(run(swipeOut, 1500), RG_SWIPE_OUT), "sliding towards the elbow is swipe out");
  check(only(run(hold, 2500), RG_HOLD), "resting still is a hold");
  check(only(run(hold, 2500, 3), RG_HOLD), "a hold, with jitter");
  check(run(slow, 4000).empty(), "a slow slide is nothing");
  check(run(strap, 2500).empty(), "the strap (too close) is ignored");
  check(run(far, 2500).empty(), "something far away is ignored");
  check(run(blip, 1500).empty(), "one stray reading is ignored");
  auto two = [](uint32_t t) { return (t >= 300 && t < 500) || (t >= 1000 && t < 1500) ? (t < 600 ? 90 : 150 - (int)(t - 1000) / 5) : -1; };
  auto v = run(two, 2500);
  check(v.size() == 2 && v[0] == RG_TAP && v[1] == RG_SWIPE_IN, "a tap, then a swipe in");

  printf("\nPart 2: the driver against a pretend XM125\n");
  auto drive = [](uint32_t untilMs) {
    std::vector<RadarGesture> got;
    for (; fakeMs < untilMs; fakeMs += 5) { RadarGesture r = radarLoop(); if (r != RG_NONE) got.push_back(r); }
    return got;
  };
  xm.reset();
  xm.finger = [](uint32_t t) { return t >= 1000 && t < 1200 ? 85 : (t >= 2000 && t < 2500 ? 160 - (int)(t - 2000) / 5 : -1); };
  fakeMs = 0; radarState = RADAR_FINDING;
  auto got = drive(4000);
  check(radarReady(), "found the module, set it up and calibrated it");
  check(xm.reg[0x0040] == RADAR_START_MM && xm.reg[0x0041] == RADAR_END_MM, "wrote the start and end distances");
  check(xm.reg[0x0046] == 2 && xm.reg[0x0047] == 1, "recorded threshold, closest peak first");
  check(radarReadings > 80, "about 30 readings a second");
  check(got.size() == 2 && got[0] == RG_TAP && got[1] == RG_SWIPE_IN, "tap and swipe come through the driver");

  xm.distanceProgram = false; xm.reset(); fakeMs = 0; radarState = RADAR_FINDING;
  drive(500);
  check(radarState == RADAR_WRONG_PROGRAM, "notices SparkFun's presence program and asks for the distance one");

  xm.present = false; fakeMs = 0; radarState = RADAR_FINDING;
  drive(2000);
  check(radarState == RADAR_ABSENT, "no pack: gives up after 1.5 s and stays quiet");

  printf("\n%s (%d failed)\n", fails ? "SOME TESTS FAILED" : "all tests passed", fails);
  return fails ? 1 : 0;
}
