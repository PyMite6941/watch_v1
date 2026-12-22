// radar.h - the radar touchpad pack: an Acconeer XM125 radar on the accessory socket.
//
// The idea comes from the EpiPad research watch (NC State University), which used a
// tiny radar to turn the skin of the forearm into a touchpad. The XM125 has Acconeer's
// A121 60 GHz radar and its own small processor. Loaded with Acconeer's "I2C distance
// detector" program, it answers on I2C address 0x52 and tells us how far away the
// nearest thing is. radar_gesture.h turns those distances into taps and swipes.
//
// How the XM125 is talked to (Acconeer's "I2C Distance Detector User Guide"):
//   - every register has a 16-bit address and holds a 32-bit number, both sent
//     most significant byte first
//   - write the settings, then command 1 "apply config and calibrate"
//   - then for each reading: command 2 "measure distance", wait until the BUSY bit in
//     the status register clears, read the result and the nearest peak
//
// Wiring (docs/RADAR_PACK.md): GND, 3V3, SDA, SCL from the socket; the module's
// WAKE_UP pin goes to the socket's AUX pin, so the radar sleeps whenever the watch does.
// Nothing here runs unless a module answers, so a watch without the pack is unchanged.
#pragma once
#include <Wire.h>
#include "radar_gesture.h"

#define XM125_ADDR        0x52
#define RADAR_START_MM    20     // the radar looks from 2 cm ...
#define RADAR_END_MM      200    // ... to 20 cm along the arm
#define RADAR_PROFILE     1      // profile 1 = shortest radar pulses, best for things close by
#define RADAR_PERIOD_MS   30     // a reading about 30 times a second while the screen is on
#define RADAR_FIND_MS     1500   // after waking, keep looking for the module this long

enum : uint16_t {
  XR_VERSION = 0x0000, XR_PROTOCOL = 0x0001, XR_STATUS = 0x0003, XR_RESULT = 0x0010,
  XR_PEAK0_MM = 0x0011, XR_PEAK0_STRENGTH = 0x001B,
  XR_START = 0x0040, XR_END = 0x0041, XR_PROFILE = 0x0045, XR_THRESHOLD = 0x0046, XR_SORTING = 0x0047,
  XR_RECORD_FRAMES = 0x0048, XR_COMMAND = 0x0100,
};
enum : uint32_t {
  XC_APPLY_AND_CALIBRATE = 1, XC_MEASURE = 2, XC_RECALIBRATE = 5,
  XS_BUSY = 1UL << 31, XS_ERRORS = 0x13FF0000UL,          // bits 16-25 and 28
  XS_READY = (1UL << 7) | (1UL << 8) | (1UL << 9),        // config applied, sensor and detector calibrated
  XD_COUNT = 0x0F, XD_NEEDS_CALIBRATION = 1UL << 9, XD_FAILED = 1UL << 10,
};

enum RadarState : uint8_t { RADAR_ABSENT, RADAR_FINDING, RADAR_SETTING_UP, RADAR_IDLE, RADAR_MEASURING,
                            RADAR_WRONG_PROGRAM, RADAR_FAULT };

static RadarState radarState = RADAR_FINDING;
static RadarGestures radarGestures;
static uint32_t radarStateAt = 0, radarLastRead = 0;
static uint16_t radarMm = 0;          // last distance seen (0 = nothing)
static int32_t  radarStrength = 0;    // its strength, as the module reports it (x1000)
static uint32_t radarReadings = 0;

static bool xmWrite(uint16_t reg, uint32_t v) {
  Wire.beginTransmission(XM125_ADDR);
  uint8_t b[6] = { (uint8_t)(reg >> 8), (uint8_t)reg, (uint8_t)(v >> 24), (uint8_t)(v >> 16), (uint8_t)(v >> 8), (uint8_t)v };
  Wire.write(b, 6);
  return Wire.endTransmission() == 0;
}

static bool xmRead(uint16_t reg, uint32_t &v) {
  Wire.beginTransmission(XM125_ADDR);
  Wire.write((uint8_t)(reg >> 8));
  Wire.write((uint8_t)reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((uint8_t)XM125_ADDR, (uint8_t)4) != 4) return false;
  v = 0;
  for (int i = 0; i < 4; i++) v = (v << 8) | Wire.read();
  return true;
}

static void radarGo(RadarState s) { radarState = s; radarStateAt = millis(); }

// True while the pack is plugged in and working.
static bool radarReady() { return radarState == RADAR_IDLE || radarState == RADAR_MEASURING; }
static bool radarFound() { return radarState != RADAR_ABSENT && radarState != RADAR_FINDING; }

static const char *radarStateText() {
  switch (radarState) {
    case RADAR_ABSENT:        return "No radar pack found";
    case RADAR_FINDING:       return "Looking for the radar";
    case RADAR_SETTING_UP:    return "Calibrating: hand away";
    case RADAR_WRONG_PROGRAM: return "Needs distance program";
    case RADAR_FAULT:         return "Radar error";
    default:                  return "Radar on";
  }
}

// Write our settings and ask the module to calibrate. Keep fingers off the arm meanwhile:
// with the "recorded threshold" the module learns what the bare arm looks like, so that
// afterwards only new things, like a fingertip, stand out.
static bool radarConfigure() {
  return xmWrite(XR_START, RADAR_START_MM) && xmWrite(XR_END, RADAR_END_MM) &&
         xmWrite(XR_PROFILE, RADAR_PROFILE) &&
         xmWrite(XR_THRESHOLD, 2) &&            // 2 = recorded threshold
         xmWrite(XR_RECORD_FRAMES, 20) &&       // frames recorded to learn the bare arm
         xmWrite(XR_SORTING, 1) &&              // 1 = closest peak first: the fingertip, not the elbow
         xmWrite(XR_COMMAND, XC_APPLY_AND_CALIBRATE);
}

// Call once per loop while the watch is awake. Returns a finished gesture, or RG_NONE.
static RadarGesture radarLoop() {
  uint32_t now = millis();
  uint32_t v;
  switch (radarState) {
    case RADAR_ABSENT: case RADAR_WRONG_PROGRAM: case RADAR_FAULT:
      return RG_NONE;

    case RADAR_FINDING: {                       // the module needs a moment after AUX wakes it
      static uint32_t lastTry = 0;
      if (now - lastTry < 100) return RG_NONE;
      lastTry = now;
      if (!xmRead(XR_STATUS, v)) { if (now > RADAR_FIND_MS) radarGo(RADAR_ABSENT); return RG_NONE; }
      // The distance program's register 0x41 is "end" in mm (3000 from new, ours is 200).
      // The presence program, which SparkFun's board ships with, keeps a small timeout there.
      uint32_t end = 0;
      xmRead(XR_END, end);
      if (end < 100) { radarGo(RADAR_WRONG_PROGRAM); return RG_NONE; }
      if (v & XS_ERRORS) { radarGo(RADAR_FAULT); return RG_NONE; }
      if ((v & XS_READY) == XS_READY) { radarGo(RADAR_IDLE); return RG_NONE; }   // still set up from before
      radarGo(radarConfigure() ? RADAR_SETTING_UP : RADAR_FAULT);
      return RG_NONE;
    }

    case RADAR_SETTING_UP:
      if (now - radarStateAt < 20) return RG_NONE;
      if (!xmRead(XR_STATUS, v) || (v & XS_ERRORS)) { radarGo(RADAR_FAULT); return RG_NONE; }
      if (!(v & XS_BUSY)) radarGo(RADAR_IDLE);
      else if (now - radarStateAt > 3000) radarGo(RADAR_FAULT);
      return RG_NONE;

    case RADAR_IDLE:
      if (now - radarLastRead < RADAR_PERIOD_MS) return RG_NONE;
      radarLastRead = now;
      radarGo(xmWrite(XR_COMMAND, XC_MEASURE) ? RADAR_MEASURING : RADAR_FAULT);
      return RG_NONE;

    case RADAR_MEASURING: {
      if (!xmRead(XR_STATUS, v)) { radarGo(RADAR_FAULT); return RG_NONE; }
      if (v & XS_BUSY) {
        if (now - radarStateAt > 500) radarGo(RADAR_FAULT);
        return RG_NONE;
      }
      uint32_t res = 0, mm = 0, strength = 0;
      if (!xmRead(XR_RESULT, res)) { radarGo(RADAR_FAULT); return RG_NONE; }
      if (res & XD_NEEDS_CALIBRATION) {        // the module asks for it, e.g. after the temperature changed
        radarGo(xmWrite(XR_COMMAND, XC_RECALIBRATE) ? RADAR_SETTING_UP : RADAR_FAULT);
        return RG_NONE;
      }
      bool seen = !(res & XD_FAILED) && (res & XD_COUNT) > 0 && xmRead(XR_PEAK0_MM, mm) && xmRead(XR_PEAK0_STRENGTH, strength);
      radarMm = seen ? (uint16_t)mm : 0;
      radarStrength = seen ? (int32_t)strength : 0;
      radarReadings++;
      radarGo(RADAR_IDLE);
      return radarGestures.feed({ now, seen, (uint16_t)mm });
    }
  }
  return RG_NONE;
}
