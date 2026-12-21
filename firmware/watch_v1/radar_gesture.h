// radar_gesture.h - turns radar readings into touches on your forearm.
//
// The radar pack looks along your forearm, from the watch towards your elbow.
// Each reading says whether something is there and how far away it is (mm).
// A fingertip resting on the skin shows up as a distance; sliding it changes
// the distance. That makes the forearm a one-line touchpad, like the slider
// strip on some laptops:
//
//      watch |  <- swipe in -   finger   - swipe out ->  | elbow
//
//   tap        finger down and up again quickly, without sliding
//   swipe in   finger slides towards the watch            (next page)
//   swipe out  finger slides towards the elbow            (previous page)
//   hold       finger rests still for about a second      (page list)
//
// This file is plain C++ with no Arduino calls, so the same code runs on the
// watch and in the PC test (tools/radar/gesture_test.cpp). Every number that
// decides what counts as a gesture is in RadarTuning, so you can try other
// values with the replay tool before changing the watch.
#pragma once
#include <stdint.h>

enum RadarGesture : uint8_t { RG_NONE, RG_TAP, RG_SWIPE_IN, RG_SWIPE_OUT, RG_HOLD };

static inline const char *radarGestureName(RadarGesture g) {
  switch (g) {
    case RG_TAP:       return "tap";
    case RG_SWIPE_IN:  return "in";
    case RG_SWIPE_OUT: return "out";
    case RG_HOLD:      return "hold";
    default:           return "";
  }
}

struct RadarTuning {
  uint16_t nearMm     = 30;    // closer than this is the watch's own strap or wrist bone: ignored
  uint16_t farMm      = 180;   // further than this is not a finger on the arm: ignored
  uint16_t swipeMm    = 35;    // a slide this long is a swipe
  uint16_t swipeMs    = 700;   // ...if it happens this quickly
  uint16_t stillMm    = 12;    // moving less than this counts as keeping still
  uint16_t tapMs      = 350;   // down and up within this is a tap
  uint16_t holdMs     = 900;   // still for this long is a hold
  uint8_t  downFrames = 2;     // readings in a row that must see a finger before it counts as down
  uint8_t  upFrames   = 3;     // readings in a row that must see nothing before it counts as lifted
};

// One reading from the radar.
struct RadarFrame {
  uint32_t ms;        // when it was taken (milliseconds)
  bool     seen;      // something was found
  uint16_t mm;        // how far away, if seen
};

class RadarGestures {
 public:
  RadarTuning tune;

  // Feed one reading. Returns the gesture it completes, or RG_NONE.
  RadarGesture feed(const RadarFrame &f) {
    bool inside = f.seen && f.mm >= tune.nearMm && f.mm <= tune.farMm;
    if (inside) { if (seenRun < 255) seenRun++; missRun = 0; } else { if (missRun < 255) missRun++; seenRun = 0; }

    switch (state) {
      case IDLE:
        if (seenRun >= tune.downFrames) {          // a finger has landed
          state = DOWN;
          touchMs = downMs = lastSeenMs = f.ms;
          slid = false;
          startMm = minMm = maxMm = smooth = f.mm;
        }
        return RG_NONE;

      case DOWN: {
        if (inside) {
          smooth = (smooth + f.mm) / 2;            // halfway towards each new reading: steadies the jitter
          lastSeenMs = f.ms;
          if (smooth < minMm) minMm = smooth;
          if (smooth > maxMm) maxMm = smooth;
          int moved = (int)smooth - (int)startMm;
          uint32_t held = f.ms - downMs;
          if (held <= tune.swipeMs && moved <= -(int)tune.swipeMm) return done(RG_SWIPE_IN);
          if (held <= tune.swipeMs && moved >= (int)tune.swipeMm)  return done(RG_SWIPE_OUT);
          if (held >= tune.holdMs && maxMm - minMm < tune.stillMm) return done(RG_HOLD);
          if (held > tune.swipeMs && maxMm - minMm >= tune.stillMm) {
            startMm = smooth;                      // slow slide: no gesture, start measuring again from here
            downMs = f.ms;
            minMm = maxMm = smooth;
            slid = true;
          }
          return RG_NONE;
        }
        if (missRun >= tune.upFrames) {            // lifted
          bool quick = lastSeenMs - touchMs <= tune.tapMs;
          bool still = !slid && maxMm - minMm < tune.stillMm;
          state = IDLE;
          return quick && still ? RG_TAP : RG_NONE;
        }
        return RG_NONE;
      }

      case WAIT_UP:                                // a gesture fired: wait for the finger to leave
        if (missRun >= tune.upFrames) state = IDLE;
        return RG_NONE;
    }
    return RG_NONE;
  }

  bool fingerDown() const { return state == DOWN; }
  uint16_t fingerMm() const { return state == DOWN ? smooth : 0; }
  void reset() { state = IDLE; seenRun = missRun = 0; }

 private:
  enum State : uint8_t { IDLE, DOWN, WAIT_UP };
  State    state = IDLE;
  uint8_t  seenRun = 0, missRun = 0;
  uint32_t touchMs = 0, downMs = 0, lastSeenMs = 0;   // finger landed / measuring from / last seen
  bool     slid = false;                              // it has slid slowly since landing: not a tap
  uint16_t startMm = 0, minMm = 0, maxMm = 0, smooth = 0;

  RadarGesture done(RadarGesture g) { state = WAIT_UP; return g; }
};
