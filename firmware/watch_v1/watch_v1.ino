/*
 * Watch V1 firmware - ESP32-C3 SuperMini
 *
 * Files
 *   config.h      pins and factory defaults
 *   types.h       shared types, the Settings struct
 *   settings.h    settings <-> JSON <-> flash
 *   timesource.h  Wi-Fi + where the time comes from (NTP or an HTTP API)
 *   weather.h     weather from the project's web service
 *   mesh.h        watch-to-watch messages (ESP-NOW)
 *   env.h         environment sensor (BME280) and the sample log
 *   tuner.h       instrument tuner (microphone on the accessory socket)
 *   apps.h        files on the watch, and custom apps made from /apps/*.json
 *   link.h        configuration commands over USB and Bluetooth
 *   watch_v1.ino  this file: display, buttons, screens, sleep
 *
 * Display : 1.3" colour IPS screen, 240 x 240, ST7789 on SPI (board r7). The
 *           screens still describe themselves as four seven-segment digits;
 *           tftRender() draws them large in each page's colour, with the page
 *           name, battery, words and button hints around them.
 * LED     : WS2812D-F5 party-mode LED under the dome (any colour, one data pin).
 * Power   : deep sleep almost all the time. A button wakes the watch, it shows
 *           a screen for a few seconds and sleeps again. It also wakes by
 *           itself for bells, a finished timer, a log sample or a time sync.
 *
 * Buttons : MODE short   next page
 *           MODE long    page list: MODE moves down, SET opens, hold SET moves up,
 *                        hold MODE closes. The list ends with "Set the clock" and
 *                        "Link to Studio".
 *           SET          depends on the page (the screen's bottom-right corner says
 *                        what) - see docs/USER_GUIDE.md. On the clock pages:
 *                        press = screen off now, double press = party mode,
 *                        hold = next LED colour.
 *           both, 2 s    link mode: Bluetooth on for Watch Studio
 *           page list > "Power": screen off for 15/30/60 min, restart, shut off.
 * Radar   : optional radar touchpad pack on the accessory socket (radar.h):
 *           tap = SET, swipe towards the watch = next page, swipe away = page back,
 *           hold = page list. See docs/RADAR_PACK.md.
 * Library : Adafruit ST7735 and ST7789 Library (+ Adafruit GFX) for the screen.
 *
 * Build   : Arduino core "esp32" 3.x, board "ESP32C3 Dev Module",
 *           USB CDC On Boot = Enabled, Partition Scheme = "Minimal SPIFFS".
 *           Library: ArduinoJson 7. See docs/BUILD_GUIDE.md.
 */

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <time.h>
#include <sys/time.h>
#include "esp_sleep.h"
#include "esp_timer.h"
#include "esp_random.h"
#include "driver/usb_serial_jtag.h"
#include "config.h"
#include "types.h"
#include "settings.h"
#include "timesource.h"
#include "weather.h"
#include "mesh.h"
#include "env.h"
#include "tuner.h"
#include "apps.h"
#include "oled.h"
#include "link.h"
#include "radar.h"
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>

// ------------------------------------------------------------------ glyphs
// bit0 = a, bit1 = b, ... bit6 = g, bit7 = dp
static const uint8_t DIGITS[10] = {
  0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F
};
#define SEG_DP    0x80
#define SEG_BLANK 0x00
#define SEG_DASH  0x40

// Best-effort seven-segment alphabet (some letters only exist in one case).
static uint8_t glyph(char c) {
  if (c >= '0' && c <= '9') return DIGITS[c - '0'];
  switch (c) {
    case 'A': case 'a': return 0x77;
    case 'B': case 'b': return 0x7C;
    case 'C': return 0x39;
    case 'c': return 0x58;
    case 'D': case 'd': return 0x5E;
    case 'E': case 'e': return 0x79;
    case 'F': case 'f': return 0x71;
    case 'G': case 'g': return 0x3D;
    case 'H': return 0x76;
    case 'h': return 0x74;
    case 'I': return 0x06;
    case 'i': return 0x04;
    case 'J': case 'j': return 0x1E;
    case 'L': case 'l': return 0x38;
    case 'N': case 'n': return 0x54;
    case 'O': return 0x3F;
    case 'o': return 0x5C;
    case 'P': case 'p': return 0x73;
    case 'Q': case 'q': return 0x67;
    case 'R': case 'r': return 0x50;
    case 'S': case 's': return 0x6D;
    case 'T': case 't': return 0x78;
    case 'U': return 0x3E;
    case 'u': return 0x1C;
    case 'Y': case 'y': return 0x6E;
    case '-': return SEG_DASH;
    case '_': return 0x08;
    case '*': return 0x63;      // degree sign
    default:  return SEG_BLANK;
  }
}

// ------------------------------------------------------- state kept in sleep
RTC_DATA_ATTR time_t          lastSyncEpoch  = 0;
RTC_DATA_ATTR static uint8_t  savedView      = 0;     // index into settings.views
RTC_DATA_ATTR static bool     swRunning      = false; // stopwatch
RTC_DATA_ATTR static int64_t  swStartMs      = 0;
RTC_DATA_ATTR static int64_t  swHeldMs       = 0;
RTC_DATA_ATTR static int64_t  timerEndMs     = 0;     // countdown; 0 = not running
RTC_DATA_ATTR static uint16_t tally          = 0;     // counter
RTC_DATA_ATTR static uint8_t  lastRoll       = 0;     // dice
RTC_DATA_ATTR static uint32_t lastBellMinute = 0;     // so a bell rings once
RTC_DATA_ATTR static uint32_t lastWarnMinute = 0;
RTC_DATA_ATTR static time_t   restUntil      = 0;     // "screen off for a while": a quick press stays dark until then
RTC_DATA_ATTR static bool     powerOff       = false; // "shut off": no wake-ups at all until a button is held 2 s

// ------------------------------------------------------------ colour screen
// Every screen still describes itself as four seven-segment "digits" (frame[]),
// so all the screen code below is unchanged from the LED-digit watch. The colour
// screen draws those four digits large, in the page's colour, and adds what the
// little digits could not say: the page's name, the words underneath (the same
// words the OLED add-on shows), the battery, page dots and what each button does.
// Only what changed since the last picture is drawn again, so nothing flickers.
static uint8_t  frame[4]  = {0, 0, 0, 0};  // segment pattern per digit (bit0 = a ... bit6 = g, bit7 = dp)
static uint8_t  auxBits   = 0;             // software state: LED colour bits (AUX_LED_*)
static bool     hapticOn  = false;
static uint8_t  dimLevel  = 255;           // 0-255 from the light sensor: colours are scaled by it
static bool     tftOn     = false;
static Adafruit_ST7789 tft(&SPI, -1, PIN_TFT_DC, -1);   // no CS pin, reset by R8/C1 at power-up

static void setBrightness(uint8_t level) {   // 0-255
  // The backlight is on whenever the screen has power (its BLK pin is tied to VCC), so
  // "brightness" dims the colours instead. A floor keeps it readable in the dark.
  dimLevel = level < 40 ? 40 : level;
}

static void hapticWrite(bool on) {
  hapticOn = on;
  digitalWrite(PIN_HAPTIC, on ? HIGH : LOW);
}

static void displayBegin() {               // first thing at wake-up: outputs into a known state
  pinMode(PIN_HAPTIC, OUTPUT);
  hapticWrite(false);
  pinMode(PIN_LDR_PWR, OUTPUT);
  digitalWrite(PIN_LDR_PWR, HIGH);          // light sensor, accessory AUX_PWR, screen and LED on
}

static void tftStart() {                   // only when the wearer will look: wake-ups for a chore stay dark
  if (tftOn) return;
  delay(TFT_POWER_MS);
  SPI.begin(PIN_TFT_SCK, -1, PIN_TFT_MOSI, -1);
  tft.init(TFT_W, TFT_H, SPI_MODE3);        // these modules without CS need SPI mode 3
  tft.setSPISpeed(TFT_SPI_HZ);
  tft.setRotation(TFT_ROTATION);
  tft.fillScreen(ST77XX_BLACK);
  tftOn = true;
}

static void displayEnd() {
  hapticWrite(false);
  if (tftOn) { tft.enableDisplay(false); tft.enableSleep(true); }
  tftOn = false;
  // LDR_PWR goes low in goToSleep(): that switches the screen and the LED off completely.
}

static void show(uint8_t a, uint8_t b, uint8_t c, uint8_t d) {
  frame[0] = a; frame[1] = b; frame[2] = c; frame[3] = d;
}

static void showNumberPair(uint8_t left, uint8_t right, bool colon,
                           bool blankLeft = false, bool blankRight = false) {
  uint8_t s[4] = {
    DIGITS[(left / 10) % 10], DIGITS[left % 10], DIGITS[(right / 10) % 10], DIGITS[right % 10]
  };
  if (blankLeft)  { s[0] = SEG_BLANK; s[1] = SEG_BLANK; }
  if (blankRight) { s[2] = SEG_BLANK; s[3] = SEG_BLANK; }
  if (colon) s[COLON_DIGIT] |= SEG_DP;
  show(s[0], s[1], s[2], s[3]);
}

// Right-aligned number 0-9999, optional letter in the first digit.
static void showNumber(int value, char prefix = 0) {
  uint8_t s[4] = { SEG_BLANK, SEG_BLANK, SEG_BLANK, DIGITS[value % 10] };
  if (value >= 10)   s[2] = DIGITS[(value / 10) % 10];
  if (value >= 100)  s[1] = DIGITS[(value / 100) % 10];
  if (value >= 1000) s[0] = DIGITS[(value / 1000) % 10];
  if (prefix && value < 1000) s[0] = glyph(prefix);
  show(s[0], s[1], s[2], s[3]);
}

static void showString(const char *text) {
  uint8_t s[4] = { SEG_BLANK, SEG_BLANK, SEG_BLANK, SEG_BLANK };
  for (uint8_t i = 0; i < 4 && text[i]; i++) s[i] = glyph(text[i]);
  show(s[0], s[1], s[2], s[3]);
}

// A message that covers whatever screen is showing, for a moment.
static char     overlay[5] = "";
static uint32_t overlayUntil = 0;

void showText(const char *text, uint16_t ms) {
  strlcpy(overlay, text, sizeof(overlay));
  overlayUntil = millis() + ms;
  showString(overlay);
}

// Seconds as MM:SS, or HH:MM once it no longer fits.
static void showDuration(int64_t seconds, bool colon) {
  if (seconds < 0) seconds = 0;
  if (seconds < 6000) showNumberPair(seconds / 60, seconds % 60, colon);
  else showNumberPair((seconds / 3600) % 100, (seconds / 60) % 60, colon);
}

// -------------------------------------------------------------------- DS3231
#define DS3231_ADDR 0x68
bool rtcPresent = false;

static uint8_t bcd2bin(uint8_t v) { return (v >> 4) * 10 + (v & 0x0F); }
static uint8_t bin2bcd(uint8_t v) { return ((v / 10) << 4) | (v % 10); }

// Days since 1970-01-01 for a UTC calendar date (Howard Hinnant's algorithm).
static int32_t daysFromCivil(int y, int m, int d) {
  y -= m <= 2;
  int era = (y >= 0 ? y : y - 399) / 400;
  int yoe = y - era * 400;
  int doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  int doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + doe - 719468;
}

static bool rtcDetect() {
  Wire.beginTransmission(DS3231_ADDR);
  return Wire.endTransmission() == 0;
}

// Reads the DS3231 (kept in UTC). Returns false if its oscillator has stopped,
// which means the backup cell died and the time is garbage.
static bool rtcRead(time_t &out) {
  Wire.beginTransmission(DS3231_ADDR);
  Wire.write(0x0F);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom(DS3231_ADDR, 1) != 1) return false;
  if (Wire.read() & 0x80) return false;     // OSF flag

  Wire.beginTransmission(DS3231_ADDR);
  Wire.write(0x00);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom(DS3231_ADDR, 7) != 7) return false;
  uint8_t ss = bcd2bin(Wire.read() & 0x7F);
  uint8_t mm = bcd2bin(Wire.read() & 0x7F);
  uint8_t hh = bcd2bin(Wire.read() & 0x3F);
  Wire.read();                              // day of week, unused
  uint8_t d  = bcd2bin(Wire.read() & 0x3F);
  uint8_t mo = bcd2bin(Wire.read() & 0x1F);
  int     y  = 2000 + bcd2bin(Wire.read());
  if (y < 2025 || mo < 1 || mo > 12 || d < 1 || d > 31) return false;
  out = (time_t)daysFromCivil(y, mo, d) * 86400 + hh * 3600UL + mm * 60UL + ss;
  return true;
}

static void rtcWrite(time_t t) {
  struct tm u;
  gmtime_r(&t, &u);
  Wire.beginTransmission(DS3231_ADDR);
  Wire.write(0x00);
  Wire.write(bin2bcd(u.tm_sec));
  Wire.write(bin2bcd(u.tm_min));
  Wire.write(bin2bcd(u.tm_hour));           // bit6 = 0 -> 24 h mode
  Wire.write(u.tm_wday + 1);
  Wire.write(bin2bcd(u.tm_mday));
  Wire.write(bin2bcd(u.tm_mon + 1));
  Wire.write(bin2bcd(u.tm_year % 100));
  Wire.endTransmission();
  // Clear the oscillator-stop flag, disable the 32 kHz output to save power.
  Wire.beginTransmission(DS3231_ADDR);
  Wire.write(0x0F);
  Wire.write(0x00);
  Wire.endTransmission();
}

// ---------------------------------------------------------------- time logic
bool timeValid() { return time(nullptr) > 1735689600; }  // after 2025-01-01

static void setSystemTime(time_t t) {
  struct timeval tv = { .tv_sec = t, .tv_usec = 0 };
  settimeofday(&tv, nullptr);
}

// Sets the system clock and the DS3231. A running stopwatch or timer is
// shifted by the same amount, so correcting the clock does not disturb it.
void setClock(time_t utc) {
  int64_t shift = ((int64_t)utc - (int64_t)time(nullptr)) * 1000;
  if (swRunning) swStartMs += shift;
  if (timerEndMs) timerEndMs += shift;
  if (seqApp >= 0) seqEndMs += shift;
  if (logNextEpoch) logNextEpoch += shift / 1000;
  setSystemTime(utc);
  if (rtcPresent) rtcWrite(utc);
}

static void localNow(struct tm &out) {
  time_t t = time(nullptr);
  localtime_r(&t, &out);
}

// ------------------------------------------------------------------ sensors
uint16_t batteryMilliVolts() {
  uint32_t sum = 0;                          // long average: audio from the accessory
  for (uint8_t i = 0; i < 32; i++) sum += analogReadMilliVolts(PIN_VBAT_SENSE);   // port rides on this pin
  return (uint16_t)((sum / 32) * VBAT_DIVIDER);
}

uint8_t batteryPercent(uint16_t mv) {
  if (mv <= VBAT_EMPTY_MV) return 0;
  if (mv >= VBAT_FULL_MV) return 100;
  return (uint8_t)(((uint32_t)(mv - VBAT_EMPTY_MV) * 100) / (VBAT_FULL_MV - VBAT_EMPTY_MV));
}

bool isCharging() { return digitalRead(PIN_CHRG) == LOW; }

// True while a computer (a USB host) is talking to the USB-C port.
bool usbConnected() { return usb_serial_jtag_is_connected(); }

static int lightMilliVolts() { return analogReadMilliVolts(PIN_LDR_SENSE); }

static uint8_t ambientBrightness() {
  if (!settings.auto_bright) return settings.bright_max;
  long level = map(constrain(lightMilliVolts(), LDR_DARK_MV, LDR_BRIGHT_MV),
                   LDR_DARK_MV, LDR_BRIGHT_MV, settings.bright_min, settings.bright_max);
  return (uint8_t)level;
}

// ------------------------------------------------------------ haptic and LED
static uint32_t hapticUntil = 0;
static uint8_t  patLeft = 0;                 // buzz pattern still to play
static uint16_t patOn = 0, patOff = 0;
static uint32_t patNext = 0;
static uint8_t  ledColour   = 0;             // 0 = off, 1..7 = colour index
static bool     partyMode   = false;
static uint32_t ledSince    = 0;
static uint8_t  ledOverride = 0xFF;          // a screen (tuner) borrowing the LED; 0xFF = no
static const uint8_t COLOURS[8] = {
  0, AUX_LED_R, AUX_LED_G, AUX_LED_B,
  AUX_LED_R | AUX_LED_G, AUX_LED_G | AUX_LED_B, AUX_LED_R | AUX_LED_B,
  AUX_LED_R | AUX_LED_G | AUX_LED_B
};

void buzz(uint16_t ms) {
  hapticUntil = millis() + ms;
  hapticWrite(true);
}

void buzzPattern(uint8_t count, uint16_t onMs, uint16_t offMs) {
  patLeft = count;
  patOn = onMs;
  patOff = offMs;
  patNext = millis();
}

// Colour wheel for party mode: 0-255 -> red, green, blue.
static void wheel(uint8_t pos, uint8_t &r, uint8_t &g, uint8_t &b) {
  if (pos < 85)       { r = 255 - pos * 3; g = pos * 3;       b = 0; }
  else if (pos < 170) { pos -= 85;  r = 0;       g = 255 - pos * 3; b = pos * 3; }
  else                { pos -= 170; r = pos * 3; g = 0;       b = 255 - pos * 3; }
}

// The WS2812D-F5 takes a full colour; it is only sent a new one when the colour changes.
static void applyLed() {
  uint8_t bits = COLOURS[ledColour];
  if (ledOverride != 0xFF) bits = ledOverride;
  auxBits = bits;
  uint8_t r = (bits & AUX_LED_R) ? 255 : 0, g = (bits & AUX_LED_G) ? 255 : 0, b = (bits & AUX_LED_B) ? 255 : 0;
  if (partyMode && ledOverride == 0xFF) wheel((millis() / PARTY_STEP_MS) & 0xFF, r, g, b);
  r = (uint16_t)r * LED_LEVEL / 255; g = (uint16_t)g * LED_LEVEL / 255; b = (uint16_t)b * LED_LEVEL / 255;
  static int32_t last = -1;
  int32_t now = ((int32_t)r << 16) | (g << 8) | b;
  if (now == last) return;
  last = now;
  rgbLedWrite(PIN_LED_DATA, r, g, b);        // Arduino-ESP32 3.x: WS2812 on any pin (sends green, red, blue)
}

static bool ledActive() { return ledColour != 0 || partyMode; }

// ------------------------------------------------------------------ buttons
static Button btnMode = { PIN_BTN_MODE, false, false, false, 0, 0 };
static Button btnSet  = { PIN_BTN_SET,  false, false, false, 0, 0 };

static void buttonBegin(Button &b) {
  pinMode(b.pin, INPUT_PULLUP);
  b.down = digitalRead(b.pin) == LOW;
  b.ignore = b.down;
  b.downAt = b.changedAt = millis();
}

static Event buttonPoll(Button &b) {
  uint32_t now = millis();
  bool raw = digitalRead(b.pin) == LOW;
  if (raw != b.down && now - b.changedAt >= DEBOUNCE_MS) {
    b.down = raw;
    b.changedAt = now;
    if (raw) {
      b.downAt = now;
      b.longFired = false;
    } else {
      bool wasIgnored = b.ignore, wasLong = b.longFired;
      b.ignore = false;
      if (!wasIgnored && !wasLong) return EV_SHORT;
    }
  }
  if (b.down && !b.ignore && !b.longFired && now - b.downAt >= LONG_PRESS_MS) {
    b.longFired = true;
    return EV_LONG;
  }
  return EV_NONE;
}

// ------------------------------------------------------------------- screens
static uint8_t  viewIndex = 0;               // index into settings.views
static bool     setMode = false;
static uint8_t  field = F_HOUR;
static struct tm editTm;
static uint32_t lastActivity = 0;
static uint32_t lastRepeat = 0;
static bool     linkMode = false;
static bool     metroOn = false;
static uint32_t metroNext = 0;
static EnvReading envNow = {};
static uint32_t envReadAt = 0;
static Pitch    pitchNow = {};
static uint32_t pitchAt = 0;
static uint32_t rollUntil = 0;
static uint32_t msgStart = 0;                // custom "message" app: when the scroll began
static uint8_t  wxPage = 0;                  // weather screen: which number is showing
enum { WX_TEMP, WX_SKY, WX_HIGH, WX_LOW, WX_RAIN, WX_SUNRISE, WX_SUNSET, WX_AIR, WX_PAGES };
static const char *const WX_LABELS[WX_PAGES] = { nullptr, nullptr, nullptr, nullptr, "rAIn", "rISE", "SEt ", "AQI " };

void keepAwake() { lastActivity = millis(); }

// MODE steps through the built-in screens chosen in settings, then the custom apps.
static uint8_t totalViews() { return settings.views_n + appCount; }
static int8_t  appIndex() { return viewIndex >= settings.views_n ? (int8_t)(viewIndex - settings.views_n) : -1; }
static uint8_t view() {
  if (viewIndex >= totalViews()) viewIndex = 0;
  return viewIndex < settings.views_n ? settings.views[viewIndex] : (uint8_t)VIEW_APP;
}

// Pages are reached with MODE (next page) or from the page list (hold MODE).
static bool    menuMode = false;
static uint8_t menuSel = 0;
static bool    radarTest = false;            // the "Radar test" screen: shows what the radar pack sees
// Every page, then "Set the clock", "Link to Studio", "Power" and, with the radar pack in, "Radar test".
static uint8_t menuCount() { return totalViews() + 3 + (radarFound() ? 1 : 0); }

// The Power list, opened from the page list.
enum { PW_REST15, PW_REST30, PW_REST60, PW_RESTART, PW_SHUT_OFF, PW_BACK, PW_COUNT };
static const char *const POWER_ITEMS[PW_COUNT] = {
  "Off for 15 min", "Off for 30 min", "Off for 60 min", "Restart", "Shut off", "Back"
};
static bool    powerMenu = false;
static uint8_t powerSel = 0;
static uint32_t sleepAt = 0;                 // go to sleep at this time (0 = not asked)
static uint32_t restartAt = 0;               // restart at this time (0 = not asked)
static uint32_t setTapAt = 0;                // first SET press on a clock page, waiting to see if a second follows

static void goToView(uint8_t i) {
  viewIndex = i % totalViews();
  msgStart = millis();
  metroOn = false;
  pitchNow.ok = false;
  wxPage = WX_TEMP;
}

// Shows the loaded "message" app's text sliding across the four digits.
static bool renderMessage(uint32_t ms) {
  int len = strlen(app.text);
  int step = (ms - msgStart) / 320;
  if (step > len + 4) { showString(app.title); return false; }
  char win[5] = "    ";
  for (int i = 0; i < 4; i++) {
    int at = step - 4 + i;
    if (at >= 0 && at < len) win[i] = app.text[at];
  }
  showString(win);
  return true;
}

static void renderApp(uint32_t ms, bool blink) {
  int8_t idx = appIndex();
  appLoad(idx);
  switch (app.type) {
    case APP_SEQUENCE:
      if (seqApp == idx) showDuration((seqEndMs - nowMs() + 999) / 1000, blink);
      else showString(app.title);
      break;
    case APP_PICKER:
      if (ms < rollUntil) showNumber(1 + esp_random() % 99);                 // tumbling
      else if (pickApp == idx && pickLast >= 0) {
        if (app.n && pickLast < app.n && app.items[pickLast].label[0]) showString(app.items[pickLast].label);
        else showNumber(pickLast + 1);
      } else showString(app.title);
      break;
    case APP_COUNTDOWN: {
      long left = (long)(app.date - time(nullptr));
      if (!timeValid()) showString("----");
      else if (left <= 0) showString("donE");
      else if (left >= 86400) showNumber((left + 86399) / 86400, 'd');
      else showNumberPair(left / 3600, (left / 60) % 60, blink);
      break;
    }
    case APP_MESSAGE:
      if (renderMessage(ms)) keepAwake();
      break;
    default: showString(app.title);
  }
}

// Whole degrees, converted if the owner switched units since the last fetch.
static int wxDegrees(int16_t v) {
  if (wx.imperial == settings.fahrenheit) return v;
  return settings.fahrenheit ? (int)lroundf(v * 9.0f / 5 + 32) : (int)lroundf((v - 32) * 5.0f / 9);
}

static void renderWeather() {
  if (!wxConfigured()) { showString(" LOC"); return; }     // no place set: Watch Studio > Weather
  if (!wxFresh()) { showString("----"); return; }          // hold SET to fetch
  char buf[8];
  char unit = settings.fahrenheit ? 'F' : 'C';
  switch (wxPage) {
    case WX_TEMP: {
      int t = wxDegrees(wx.temp);
      if (t >= -9 && t <= 99) snprintf(buf, sizeof(buf), "%2d*%c", t, unit);
      else snprintf(buf, sizeof(buf), "%3d%c", t, unit);
      showString(buf);
      break;
    }
    case WX_SKY: showString(wxWord(wx.code)); break;
    case WX_HIGH: case WX_LOW: {
      int16_t v = wxPage == WX_HIGH ? wx.high : wx.low;
      if (v == WX_NONE) { showString("----"); break; }
      snprintf(buf, sizeof(buf), "%c%3d", wxPage == WX_HIGH ? 'H' : 'L', wxDegrees(v));
      showString(buf);
      break;
    }
    case WX_RAIN: showNumber(wx.rain > 100 ? 100 : wx.rain, 'r'); break;
    case WX_SUNRISE: case WX_SUNSET: {
      int16_t m = wxPage == WX_SUNRISE ? wx.sunrise : wx.sunset;
      if (m == WX_NONE) { showString("----"); break; }
      uint8_t h = m / 60;
      if (!settings.h24) h = h % 12 ? h % 12 : 12;
      showNumberPair(h, m % 60, true);
      if (!settings.h24 && h < 10) frame[0] = SEG_BLANK;
      break;
    }
    case WX_AIR:
      if (wx.aqi == WX_NONE || wx.aqi < 0) showString("----");
      else showNumber(wx.aqi > 9999 ? 9999 : wx.aqi);
      break;
  }
}

static int64_t stopwatchMs() { return swHeldMs + (swRunning ? nowMs() - swStartMs : 0); }

// Seconds until the next bell on an enabled day, or -1. With warn = true the
// early-warning times count as well (used to decide when to wake up).
static long secondsToNextBell(bool warn) {
  if (!timeValid() || settings.alerts_n == 0) return -1;
  struct tm t;
  localNow(t);
  long secsToday = t.tm_hour * 3600L + t.tm_min * 60L + t.tm_sec;
  long best = -1;
  for (int day = 0; day <= 7; day++) {
    if (!(settings.alert_days & (1 << ((t.tm_wday + day) % 7)))) continue;
    for (uint8_t i = 0; i < settings.alerts_n; i++) {
      for (int pass = 0; pass < (warn && settings.alert_warn_min ? 2 : 1); pass++) {
        long minutes = (long)settings.alerts[i] - (pass ? settings.alert_warn_min : 0);
        long delta = day * 86400L + minutes * 60L - secsToday;
        if (delta > 0 && (best < 0 || delta < best)) best = delta;
      }
    }
    if (best >= 0) break;
  }
  return best;
}

// Rings the bell / early warning when the clock reaches one. Safe to call often.
static bool bellCheck() {
  if (!timeValid() || settings.alerts_n == 0) return false;
  struct tm t;
  localNow(t);
  if (!(settings.alert_days & (1 << t.tm_wday))) return false;
  uint32_t minuteStamp = (uint32_t)(time(nullptr) / 60);
  int minutes = t.tm_hour * 60 + t.tm_min;
  for (uint8_t i = 0; i < settings.alerts_n; i++) {
    if (minutes == settings.alerts[i] && lastBellMinute != minuteStamp) {
      lastBellMinute = minuteStamp;
      buzzPattern(3, 250, 150);
      showText("bELL", 3000);
      keepAwake();
      return true;
    }
    if (settings.alert_warn_min && minutes == (int)settings.alerts[i] - settings.alert_warn_min &&
        lastWarnMinute != minuteStamp) {
      lastWarnMinute = minuteStamp;
      buzzPattern(1, 400, 0);
      char msg[5];
      snprintf(msg, sizeof(msg), "%2u_ ", settings.alert_warn_min);   // "5_ " = five minutes left
      showText(msg, 3000);
      keepAwake();
      return true;
    }
  }
  return false;
}

static bool timerCheck() {
  if (!timerEndMs || nowMs() < timerEndMs) return false;
  timerEndMs = 0;
  buzzPattern(4, 200, 120);
  showText("End ", 3000);
  keepAwake();
  return true;
}

static void logSample() {
  EnvReading r = envRead();
  logAdd(r, lightMilliVolts());
  logNextEpoch = time(nullptr) + (time_t)settings.log_min * 60;
}

static void renderView() {
  struct tm t;
  localNow(t);
  uint32_t ms = millis();
  bool blink = (ms / 500) & 1;
  uint8_t v = view();
  bool needsClock = v == VIEW_TIME || v == VIEW_SECONDS || v == VIEW_DATE || v == VIEW_PERIOD;
  if (needsClock && !timeValid()) {
    show(SEG_DASH, SEG_DASH | (blink ? SEG_DP : 0), SEG_DASH, SEG_DASH);
    return;
  }
  ledOverride = 0xFF;
  switch (v) {
    case VIEW_APP: renderApp(ms, blink); break;
    case VIEW_TIME: {
      uint8_t hour = settings.h24 ? t.tm_hour : (t.tm_hour % 12 ? t.tm_hour % 12 : 12);
      showNumberPair(hour, t.tm_min, blink, false, false);
      if (!settings.h24 && hour < 10) frame[0] = SEG_BLANK;
      if (!settings.h24 && t.tm_hour >= 12) frame[3] = frame[3] | SEG_DP;   // last dot = PM
      break;
    }
    case VIEW_SECONDS: showNumberPair(t.tm_min, t.tm_sec, true);  break;
    case VIEW_DATE:    showNumberPair(t.tm_mon + 1, t.tm_mday, true); break;
    case VIEW_BATTERY: {
      uint8_t pct = batteryPercent(batteryMilliVolts());
      showNumber(pct, 'b');
      if (isCharging() && blink) frame[3] = frame[3] | SEG_DP;   // dot blinks while charging
      break;
    }
    case VIEW_STOPWATCH: showDuration(stopwatchMs() / 1000, !swRunning || blink); break;
    case VIEW_TIMER:
      if (timerEndMs) showDuration((timerEndMs - nowMs() + 999) / 1000, blink);
      else showDuration(settings.timer_s, true);
      break;
    case VIEW_COUNTER: showNumber(tally); break;
    case VIEW_DICE:
      if (ms < rollUntil) showNumber(1 + esp_random() % settings.dice, 'd');   // tumbling
      else if (lastRoll) showNumber(lastRoll, 'd');
      else showString("dICE");
      break;
    case VIEW_PERIOD: {
      long left = secondsToNextBell(false);
      if (left < 0) showString("----"); else showDuration(left, blink);
      break;
    }
    case VIEW_MESH:
      if (!settings.mesh) showString(" OFF");
      else showNumber(meshPeerCount(), 'P');
      break;
    case VIEW_TEMP: case VIEW_HUMIDITY: case VIEW_PRESSURE: {
      if (ms - envReadAt > 2000 || envReadAt == 0) {
        envNow = envRead();
        envReadAt = ms ? ms : 1;
      }
      if (!envNow.ok || (v == VIEW_HUMIDITY && !envNow.hasHumidity)) { showString("----"); break; }
      if (v == VIEW_TEMP) {
        float temp = settings.fahrenheit ? envNow.tempC * 9 / 5 + 32 : envNow.tempC;
        int tenths = (int)lroundf(fabsf(temp) * 10);
        if (tenths > 999) tenths = 999;
        show(temp < 0 && tenths < 100 ? SEG_DASH : DIGITS[(tenths / 100) % 10], DIGITS[(tenths / 10) % 10] | SEG_DP,
             DIGITS[tenths % 10], glyph(settings.fahrenheit ? 'F' : 'C'));
        if (temp >= 0 && tenths < 100) frame[0] = SEG_BLANK;
      } else if (v == VIEW_HUMIDITY) {
        showNumber((int)lroundf(envNow.humidity), 'H');
      } else {
        showNumber((int)lroundf(envNow.hPa));
      }
      break;
    }
    case VIEW_TUNER: {
      // Listening blocks for ~150 ms, so do it a few times a second, not every pass.
      if (ms - pitchAt > 250) {
        Pitch p = tunerListen();
        if (p.ok) { pitchNow = p; keepAwake(); }
        else if (ms - pitchAt > 1500) pitchNow.ok = false;
        if (p.ok || !pitchNow.ok) pitchAt = millis();
      }
      if (!pitchNow.ok) { showString("tunE"); break; }
      static const char NAMES[12] = { 'C', 'C', 'd', 'd', 'E', 'F', 'F', 'G', 'G', 'A', 'A', 'b' };
      static const bool SHARP[12] = { 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0 };
      int cents = abs(pitchNow.cents);
      show(glyph(NAMES[pitchNow.note]) | (SHARP[pitchNow.note] ? SEG_DP : 0),
           DIGITS[constrain(pitchNow.octave, 0, 9)], DIGITS[cents / 10], DIGITS[cents % 10]);
      // LED: green = in tune, red = flat (tighten), blue = sharp (loosen)
      ledOverride = cents <= 5 ? AUX_LED_G : (pitchNow.cents < 0 ? AUX_LED_R : AUX_LED_B);
      break;
    }
    case VIEW_METRONOME:
      showNumber(settings.bpm, metroOn ? 0 : 'b');
      break;
    case VIEW_WEATHER: renderWeather(); break;
  }
}

// ------------------------------------------------------------- OLED (oled.h)
#define DEGREE "\xC2\xB0"                  // UTF-8 for the degree sign; the OLED fonts draw it

// WMO weather code -> icon name (tools/oled/icons.txt).
static const char *wxIcon(uint8_t code, bool day) {
  if (code <= 1) return day ? "sun" : "moon";
  if (code == 2) return "partly";
  if (code == 3) return "cloud";
  if (code == 45 || code == 48) return "fog";
  if ((code >= 71 && code <= 77) || code == 85 || code == 86) return "snow";
  if (code >= 95) return "storm";
  if (code >= 51 && code <= 82) return "rain";
  return "cloud";
}

// Day and month names in the OLED's language (oled.h, /oled/_lang.json keys d0-d6, s0-s6, m0-m11, n0-n11):
// 'd' Sunday..., 's' Sun..., 'm' January..., 'n' Jan...
static const char *oledName(char kind, int i) {
  static const char *const D[7] = { "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday" };
  static const char *const M[12] = { "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December" };
  char key[4], en[10];
  snprintf(key, sizeof(key), "%c%d", kind, i);
  if (kind == 'd' || kind == 'm') return oledTr(key, kind == 'd' ? D[i] : M[i]);
  snprintf(en, sizeof(en), "%.3s", kind == 's' ? D[i] : M[i]);
  const char *t = oledTr(key, nullptr);
  if (t) return t;
  static char shortName[2][4];                       // "Mon" and "Nov" can be needed in the same text
  char *buf = shortName[kind == 'n'];
  strlcpy(buf, en, 4);
  return buf;
}
// A date in the OLED's language from a pattern such as "{dy} {dd} {mon}". The language
// file can give its own pattern under `key`, to put the parts in its own order.
static void oledDate(char *out, size_t n, const char *key, const char *pattern, const struct tm &t) {
  const char *p = oledTr(key, pattern);
  size_t o = 0;
  while (*p && o + 1 < n) {
    if (*p == '{') {
      const char *e = strchr(p, '}');
      char name[8], num[8];
      const char *v = nullptr;
      if (e && (size_t)(e - p - 1) < sizeof(name)) {
        memcpy(name, p + 1, e - p - 1);
        name[e - p - 1] = 0;
        if (!strcmp(name, "day")) v = oledName('d', t.tm_wday);
        else if (!strcmp(name, "dy")) v = oledName('s', t.tm_wday);
        else if (!strcmp(name, "month")) v = oledName('m', t.tm_mon);
        else if (!strcmp(name, "mon")) v = oledName('n', t.tm_mon);
        else if (!strcmp(name, "dd")) { snprintf(num, sizeof(num), "%d", t.tm_mday); v = num; }
        else if (!strcmp(name, "year")) { snprintf(num, sizeof(num), "%d", 1900 + t.tm_year); v = num; }
      }
      if (v) {
        while (*v && o + 1 < n) out[o++] = *v++;
        p = e + 1;
        continue;
      }
    }
    out[o++] = *p++;
  }
  out[o] = 0;
}

// The current screen in words: `big` is the value, `small` says what it is, `icon` a picture.
// Words go through oledPrintf / oledTr, so they follow the OLED language (oled.h).
static void oledCompose(char *big, size_t nb, char *small, size_t ns, const char **icon) {
  static const char *const ICONS[VIEW_COUNT] = { "clock", "clock", "calendar", "bolt", "stopwatch", "hourglass", "tally",
    "dice", "bell", "people", "thermo", "drop", "gauge", "note", "metronome", "sun" };
  struct tm t;
  localNow(t);
  char date[96];
  oledDate(date, sizeof(date), "@date_long", "{day} {dd} {mon}", t);
  char unit = settings.fahrenheit ? 'F' : 'C';
  big[0] = small[0] = 0;
  uint8_t v = view();
  *icon = v < VIEW_COUNT ? ICONS[v] : "list";
  bool clockView = v == VIEW_TIME || v == VIEW_SECONDS || v == VIEW_DATE || v == VIEW_PERIOD;
  if (clockView && !timeValid()) {
    snprintf(big, nb, "--:--");
    oledPrintf(small, ns, "Time not set: hold SET to sync");
    return;
  }
  switch (v) {
    case VIEW_TIME: {
      int h = settings.h24 ? t.tm_hour : (t.tm_hour % 12 ? t.tm_hour % 12 : 12);
      if (settings.h24) snprintf(big, nb, "%02d:%02d", h, t.tm_min);
      else snprintf(big, nb, "%d:%02d %s", h, t.tm_min, oledTr(t.tm_hour >= 12 ? "PM" : "AM"));
      snprintf(small, ns, "%s", date);
      break;
    }
    case VIEW_SECONDS:
      snprintf(big, nb, "%02d:%02d:%02d", t.tm_hour, t.tm_min, t.tm_sec);
      snprintf(small, ns, "%s", date);
      break;
    case VIEW_DATE:
      oledDate(big, nb, "@date_big", "{dd} {mon}", t);
      oledDate(small, ns, "@date_small", "{day} {year}", t);
      break;
    case VIEW_BATTERY: {
      uint32_t mv = batteryMilliVolts();
      snprintf(big, nb, "%u%%", (unsigned)batteryPercent(mv));
      oledPrintf(small, ns, isCharging() ? "Battery %.2f V, charging" : "Battery %.2f V", mv / 1000.0f);
      break;
    }
    case VIEW_STOPWATCH: {
      int64_t ms = stopwatchMs();
      snprintf(big, nb, "%02d:%02d.%d", (int)(ms / 60000), (int)(ms / 1000 % 60), (int)(ms / 100 % 10));
      oledPrintf(small, ns, swRunning ? "Stopwatch running" : "Stopwatch");
      break;
    }
    case VIEW_TIMER: {
      long sec = timerEndMs ? (long)((timerEndMs - nowMs() + 999) / 1000) : (long)settings.timer_s;
      snprintf(big, nb, "%02ld:%02ld", sec / 60, sec % 60);
      oledPrintf(small, ns, timerEndMs ? "Timer running" : "Timer: press SET to start");
      break;
    }
    case VIEW_COUNTER:
      snprintf(big, nb, "%d", (int)tally);
      oledPrintf(small, ns, "Tally");
      break;
    case VIEW_DICE:
      if (lastRoll) snprintf(big, nb, "%d", (int)lastRoll);
      else snprintf(big, nb, "?");
      oledPrintf(small, ns, "Dice, %d sides", (int)settings.dice);
      break;
    case VIEW_PERIOD: {
      long left = secondsToNextBell(false);
      if (left < 0) { snprintf(big, nb, "--"); oledPrintf(small, ns, "No more bells"); break; }
      if (left >= 3600) snprintf(big, nb, "%ld:%02ld:%02ld", left / 3600, left / 60 % 60, left % 60);
      else snprintf(big, nb, "%02ld:%02ld", left / 60, left % 60);
      oledPrintf(small, ns, "Until the next bell");
      break;
    }
    case VIEW_MESH:
      if (!settings.mesh) { oledPrintf(big, nb, "Off"); oledPrintf(small, ns, "Watch-to-watch is off"); }
      else { snprintf(big, nb, "%d", (int)meshPeerCount()); oledPrintf(small, ns, "Watches nearby"); }
      break;
    case VIEW_TEMP: case VIEW_HUMIDITY: case VIEW_PRESSURE: {
      if (!envNow.ok) { snprintf(big, nb, "--"); oledPrintf(small, ns, "No sensor on the socket"); break; }
      float temp = settings.fahrenheit ? envNow.tempC * 9 / 5 + 32 : envNow.tempC;
      if (v == VIEW_TEMP) snprintf(big, nb, "%.1f" DEGREE "%c", temp, unit);
      else if (v == VIEW_HUMIDITY && envNow.hasHumidity) snprintf(big, nb, "%.0f%%", envNow.humidity);
      else if (v == VIEW_HUMIDITY) snprintf(big, nb, "--");
      else snprintf(big, nb, "%.0f hPa", envNow.hPa);
      if (envNow.hasHumidity)
        oledPrintf(small, ns, "%.1f" DEGREE "%c  %.0f%% humidity  %.0f hPa", temp, unit, envNow.humidity, envNow.hPa);
      else oledPrintf(small, ns, "%.1f" DEGREE "%c  %.0f hPa", temp, unit, envNow.hPa);
      break;
    }
    case VIEW_TUNER: {
      static const char *const NOTES[12] = { "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B" };
      if (!pitchNow.ok) {
        oledPrintf(big, nb, "Tuner");
        oledPrintf(small, ns, "Play a note (A4 = %u Hz)", (unsigned)settings.tune_a4);
        break;
      }
      snprintf(big, nb, "%s%d %+d", NOTES[pitchNow.note % 12], (int)pitchNow.octave, (int)pitchNow.cents);
      snprintf(small, ns, "%.1f Hz  %s", pitchNow.hz,
               oledTr(abs(pitchNow.cents) <= 5 ? "in tune" : (pitchNow.cents < 0 ? "flat: tighten" : "sharp: loosen")));
      break;
    }
    case VIEW_METRONOME:
      snprintf(big, nb, "%u bpm", (unsigned)settings.bpm);
      oledPrintf(small, ns, metroOn ? "Metronome on" : "Metronome: press SET");
      break;
    case VIEW_WEATHER:
      *icon = wxFresh() ? wxIcon(wx.code, wx.isDay) : "cloud";
      if (!wxConfigured()) { oledPrintf(big, nb, "Weather"); oledPrintf(small, ns, "Set a place in Watch Studio"); break; }
      if (!wxFresh()) { snprintf(big, nb, "--"); oledPrintf(small, ns, "Hold SET to fetch the weather"); break; }
      snprintf(big, nb, "%d" DEGREE "%c", wxDegrees(wx.temp), unit);
      if (wx.high != WX_NONE && wx.low != WX_NONE)
        oledPrintf(small, ns, "%s, high %d low %d, rain %u%%", oledTr(wxPhrase(wx.code)), wxDegrees(wx.high),
                 wxDegrees(wx.low), (unsigned)wx.rain);
      else snprintf(small, ns, "%s", oledTr(wxPhrase(wx.code)));
      break;
    case VIEW_APP: {
      int8_t idx = appIndex();
      appLoad(idx);
      if (app.type == APP_MESSAGE) {
        *icon = "chat";
        snprintf(big, nb, "%s", app.title);
        snprintf(small, ns, "%s", app.text);
      } else if (app.type == APP_SEQUENCE && seqApp == idx) {
        long sec = (long)((seqEndMs - nowMs() + 999) / 1000);
        snprintf(big, nb, "%02ld:%02ld", sec / 60, sec % 60);
        oledPrintf(small, ns, "%s: step %u of %u", app.title, (unsigned)seqStep + 1, (unsigned)app.n);
      } else if (app.type == APP_PICKER && pickApp == idx && pickLast >= 0) {
        *icon = "star";
        if (app.n && pickLast < app.n && app.items[pickLast].label[0]) snprintf(big, nb, "%s", app.items[pickLast].label);
        else snprintf(big, nb, "%d", (int)pickLast + 1);
        snprintf(small, ns, "%s", app.title);
      } else if (app.type == APP_COUNTDOWN && timeValid()) {
        *icon = "calendar";
        long left = (long)(app.date - time(nullptr));
        if (left <= 0) oledPrintf(big, nb, "Done");
        else oledPrintf(big, nb, "%ld days", (left + 86399) / 86400);
        snprintf(small, ns, "%s", app.title);
      } else {
        snprintf(big, nb, "%s", app.title);
        oledPrintf(small, ns, "Press SET");
      }
      break;
    }
  }
}

// Which screen design the OLED should use now (oled.h).
static void oledKey(char *key, size_t n) {
  if (setMode) { snprintf(key, n, "set"); return; }
  if (millis() < overlayUntil) { snprintf(key, n, "overlay"); return; }
  uint8_t v = view();
  if (v < VIEW_COUNT) { snprintf(key, n, "%s", VIEW_NAMES[v]); return; }
  int8_t idx = appIndex();
  const char *path = idx >= 0 && idx < appCount ? appFiles[idx] : "";
  const char *stem = strrchr(path, '/');
  stem = stem ? stem + 1 : path;
  const char *dot = strrchr(stem, '.');
  int len = dot ? (int)(dot - stem) : (int)strlen(stem);
  snprintf(key, n, "app:%.*s", len, stem);
}

// The clock written as a sum, for the maths face: 42 -> "6x7", "36+6", "6^2+6", "84/2", "50-8".
// It changes every minute (seed) but stays put within one. ASCII only: the fonts have no x or root signs.
static void oledMath(int n, uint32_t seed, char *out, size_t sz) {
  seed = seed * 2654435761u + (uint32_t)n * 40503u;
  uint32_t r = seed >> 8;
  for (uint8_t tries = 0; tries < 5; tries++, r = r * 1103515245u + 12345u) {
    switch ((r >> 16) % 5) {
      case 0: if (n >= 2) { int a = 1 + (int)(r % (n - 1)); snprintf(out, sz, "%d+%d", a, n - a); return; } break;
      case 1: {
        int f[8], k = 0;
        for (int d = 2; d * d <= n && k < 8; d++) if (n % d == 0) f[k++] = d;
        if (k) { int d = f[r % k]; snprintf(out, sz, "%dx%d", d, n / d); return; }
      } break;
      case 2: { int s = 1; while ((s + 1) * (s + 1) <= n) s++;
        if (s >= 2) { if (n - s * s) snprintf(out, sz, "%d^2+%d", s, n - s * s); else snprintf(out, sz, "%d^2", s); return; } } break;
      case 3: { int b = 1 + (int)(r % 9); snprintf(out, sz, "%d-%d", n + b, b); return; }
      case 4: { int d = 2 + (int)(r % 4); snprintf(out, sz, "%d/%d", n * d, d); return; }
    }
  }
  snprintf(out, sz, "%d-%d", n + 3, 3);
}

static void oledRoman(int n, char *out, size_t sz) {
  static const int V[] = { 50, 40, 10, 9, 5, 4, 1 };
  static const char *const S[] = { "L", "XL", "X", "IX", "V", "IV", "I" };
  out[0] = 0;
  if (n <= 0) { snprintf(out, sz, "N"); return; }        // nulla: the Roman word for nothing
  for (int i = 0; i < 7; i++) while (n >= V[i]) { strlcat(out, S[i], sz); n -= V[i]; }
}

static void oledBinary(int n, int bits, char *out, size_t sz) {
  int i = 0;
  for (int b = bits - 1; b >= 0 && i + 1 < (int)sz; b--) out[i++] = (n >> b) & 1 ? '1' : '0';
  out[i] = 0;
}

// The value of a {field} in a screen design. false = no such field (it then shows as typed).
// The full list is in docs/OLED_SCREENS.md; keep it and Watch Studio's demo values in step.
static bool oledField(const char *k, char *out, size_t n) {
  static uint32_t frame = 0xFFFFFFFF;
  static char big[48], small[160];
  static const char *icon = "";
  static struct tm t;
  if (frame != oledFrame) {                          // once per picture
    frame = oledFrame;
    localNow(t);
    if (setMode) {
      oledPrintf(big, sizeof(big), "Set");
      oledPrintf(small, sizeof(small), "SET changes, MODE moves on, hold MODE saves");
      icon = "pencil";
    } else if (millis() < overlayUntil) {
      snprintf(big, sizeof(big), "%s", overlay);
      small[0] = 0;
      icon = "";
    } else {
      oledCompose(big, sizeof(big), small, sizeof(small), &icon);
    }
  }
  bool tv = timeValid();
  char unit = settings.fahrenheit ? 'F' : 'C';
  bool inApp = view() == VIEW_APP;
  int8_t idx = appIndex();
  out[0] = 0;
#define IS(name) (!strcmp(k, name))
  if (IS("value")) snprintf(out, n, "%s", big);
  else if (IS("label")) snprintf(out, n, "%s", small);
  else if (IS("icon")) snprintf(out, n, "%s", icon);
  else if (IS("view")) snprintf(out, n, "%s", view() < VIEW_COUNT ? VIEW_NAMES[view()] : "app");
  else if (IS("name")) snprintf(out, n, "%s", settings.name);
  else if (IS("time")) {
    int h = settings.h24 ? t.tm_hour : (t.tm_hour % 12 ? t.tm_hour % 12 : 12);
    if (!tv) snprintf(out, n, "--:--");
    else snprintf(out, n, settings.h24 ? "%02d:%02d" : "%d:%02d", h, t.tm_min);
  }
  else if (IS("hh")) { if (tv) snprintf(out, n, "%02d", settings.h24 ? t.tm_hour : (t.tm_hour % 12 ? t.tm_hour % 12 : 12)); }
  else if (IS("mm")) { if (tv) snprintf(out, n, "%02d", t.tm_min); }
  else if (IS("ss")) { if (tv) snprintf(out, n, "%02d", t.tm_sec); }
  else if (IS("ampm")) { if (tv && !settings.h24) snprintf(out, n, "%s", oledTr(t.tm_hour >= 12 ? "PM" : "AM")); }
  else if (IS("sec_pct")) { if (tv) snprintf(out, n, "%d", t.tm_sec * 100 / 60); }
  else if (IS("day")) { if (tv) snprintf(out, n, "%s", oledName('d', t.tm_wday)); }
  else if (IS("dy")) { if (tv) snprintf(out, n, "%s", oledName('s', t.tm_wday)); }
  else if (IS("dd")) { if (tv) snprintf(out, n, "%d", t.tm_mday); }
  else if (IS("mon")) { if (tv) snprintf(out, n, "%s", oledName('n', t.tm_mon)); }
  else if (IS("month")) { if (tv) snprintf(out, n, "%s", oledName('m', t.tm_mon)); }
  else if (IS("year")) { if (tv) snprintf(out, n, "%d", 1900 + t.tm_year); }
  else if (IS("date")) { if (tv) oledDate(out, n, "@date", "{dy} {dd} {mon}", t); }
  else if (IS("tick")) { if ((millis() / 1000) & 1) snprintf(out, n, "1"); }            // every other second
  else if (IS("blink")) { if (millis() % 7000 < 450) snprintf(out, n, "1"); }          // a short blink every 7 s
  else if (IS("greet")) { if (tv) snprintf(out, n, "%s", oledTr(t.tm_hour < 12 ? "Good morning" : t.tm_hour < 17 ? "Good afternoon" : "Good evening")); }
  else if (!strncmp(k, "hh_", 3) || !strncmp(k, "mm_", 3)) {
    if (!tv) return true;
    bool hr = k[0] == 'h';
    int v = hr ? (settings.h24 ? t.tm_hour : (t.tm_hour % 12 ? t.tm_hour % 12 : 12)) : t.tm_min;
    const char *kind = k + 3;
    if (!strcmp(kind, "math")) oledMath(v, (uint32_t)(t.tm_yday * 1440 + t.tm_hour * 60 + t.tm_min) + (hr ? 7 : 0), out, n);
    else if (!strcmp(kind, "bin")) oledBinary(v, hr ? (settings.h24 ? 5 : 4) : 6, out, n);
    else if (!strcmp(kind, "hex")) snprintf(out, n, "%02X", v);
    else if (!strcmp(kind, "rom")) oledRoman(v, out, n);
    else return false;
  }
  else if (IS("batt")) snprintf(out, n, "%u", (unsigned)batteryPercent(batteryMilliVolts()));
  else if (IS("charging")) snprintf(out, n, "%d", isCharging() ? 1 : 0);
  else if (IS("unit")) snprintf(out, n, "%c", unit);
  else if (IS("wx_temp")) { if (wxFresh()) snprintf(out, n, "%d" DEGREE "%c", wxDegrees(wx.temp), unit); }
  else if (IS("wx")) { if (wxFresh()) snprintf(out, n, "%s", oledTr(wxPhrase(wx.code))); }
  else if (IS("wx_icon")) snprintf(out, n, "%s", wxFresh() ? wxIcon(wx.code, wx.isDay) : "cloud");
  else if (IS("hi")) { if (wxFresh() && wx.high != WX_NONE) snprintf(out, n, "%d", wxDegrees(wx.high)); }
  else if (IS("lo")) { if (wxFresh() && wx.low != WX_NONE) snprintf(out, n, "%d", wxDegrees(wx.low)); }
  else if (IS("rain")) { if (wxFresh()) snprintf(out, n, "%u", (unsigned)wx.rain); }
  else if (IS("temp")) { if (envNow.ok) snprintf(out, n, "%.1f" DEGREE "%c", settings.fahrenheit ? envNow.tempC * 9 / 5 + 32 : envNow.tempC, unit); }
  else if (IS("hum")) { if (envNow.ok && envNow.hasHumidity) snprintf(out, n, "%.0f%%", envNow.humidity); }
  else if (IS("hpa")) { if (envNow.ok) snprintf(out, n, "%.0f", envNow.hPa); }
  else if (IS("bell")) {
    long left = tv ? secondsToNextBell(false) : -1;
    if (left >= 3600) snprintf(out, n, "%ld:%02ld:%02ld", left / 3600, left / 60 % 60, left % 60);
    else if (left >= 0) snprintf(out, n, "%02ld:%02ld", left / 60, left % 60);
  }
  else if (IS("timer")) {
    long sec = timerEndMs ? (long)((timerEndMs - nowMs() + 999) / 1000) : (long)settings.timer_s;
    snprintf(out, n, "%02ld:%02ld", sec / 60, sec % 60);
  }
  else if (IS("timer_pct")) {
    long ms = timerEndMs ? (long)(timerEndMs - nowMs()) : 0;
    snprintf(out, n, "%ld", timerEndMs && settings.timer_s ? 100 - ms / (10L * settings.timer_s) : 0L);
  }
  else if (IS("sw")) {
    int64_t ms = stopwatchMs();
    snprintf(out, n, "%02d:%02d.%d", (int)(ms / 60000), (int)(ms / 1000 % 60), (int)(ms / 100 % 10));
  }
  else if (IS("tally")) snprintf(out, n, "%d", (int)tally);
  else if (IS("dice")) { if (lastRoll) snprintf(out, n, "%d", (int)lastRoll); }
  else if (IS("bpm")) snprintf(out, n, "%u", (unsigned)settings.bpm);
  else if (IS("note") || IS("cents")) {
    static const char *const NOTES[12] = { "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B" };
    if (pitchNow.ok) {
      if (IS("note")) snprintf(out, n, "%s%d", NOTES[pitchNow.note % 12], (int)pitchNow.octave);
      else snprintf(out, n, "%+d", (int)pitchNow.cents);
    }
  }
  else if (IS("title")) { if (inApp) { appLoad(idx); snprintf(out, n, "%s", app.title); } }
  else if (IS("text")) { if (inApp) { appLoad(idx); if (app.type == APP_MESSAGE) snprintf(out, n, "%s", app.text); } }
  else if (IS("step") || IS("step_pct")) {
    if (inApp && seqApp == idx) {
      appLoad(idx);
      if (IS("step")) snprintf(out, n, "%u/%u", (unsigned)seqStep + 1, (unsigned)app.n);
      else {
        long total = seqStep < app.n ? app.items[seqStep].seconds * 1000L : 0;
        long left = (long)(seqEndMs - nowMs());
        snprintf(out, n, "%ld", total > 0 ? 100 - left * 100 / total : 0L);
      }
    }
  }
  else return false;
#undef IS
  return true;
}

// ------------------------------------------------------------- colour screen
// Layout (240 x 240): page name and battery at the top, page dots, the four big
// digits, two lines of words, and at the bottom what each button does here.
#define DIG_W   46
#define DIG_H   88
#define DIG_T   9
#define DIG_Y   58
static const int16_t DIG_X[4] = { 9, 65, 129, 185 };

// Each page's colour (red, green, blue), in the order of enum View.
static const uint8_t PAGE_RGB[VIEW_COUNT][3] = {
  {  0, 220, 255}, {  0, 220, 255}, {255, 160,  40}, { 80, 230,  90},   // time, seconds, date, battery
  {255, 220,   0}, {255,  80,  60}, {170, 120, 255}, {255, 255, 255},   // stopwatch, timer, counter, dice
  {120, 200, 255}, {255, 110, 200}, {255, 140,  60}, { 80, 170, 255},   // period, mesh, temp, humidity
  {180, 180, 200}, {120, 255, 160}, {255, 200, 120}, { 90, 200, 255},   // pressure, tuner, metronome, weather
};
static const char *const PAGE_TITLE[VIEW_COUNT] = {
  "Clock", "Seconds", "Date", "Battery", "Stopwatch", "Timer", "Counter", "Dice", "Bells", "Watches",
  "Temperature", "Humidity", "Pressure", "Tuner", "Metronome", "Weather"
};
// What SET does on each page (short press), shown bottom right.
static const char *const PAGE_SET[VIEW_COUNT] = {
  "off", "off", "off", "off", "start", "start", "+1", "roll", "off", "buzz",
  "hold:log", "hold:log", "hold:log", "off", "start", "more"
};

static uint16_t tftColour(const uint8_t rgb[3], uint8_t level) {
  return tft.color565(rgb[0] * level / 255, rgb[1] * level / 255, rgb[2] * level / 255);
}

// A fixed-width line of text: drawn with its background, so the old words vanish without a flash.
static void tftLine(int16_t x, int16_t y, const char *text, uint16_t fg, uint8_t width, bool right = false) {
  char buf[24], plain[24];
  int len = 0;                                // the built-in font has the degree sign as one character:
  for (const char *p = text; *p && len < (int)sizeof(plain) - 1; p++) {   // turn the 2-byte UTF-8 one into it
    if ((uint8_t)p[0] == 0xC2 && (uint8_t)p[1] == 0xB0) { plain[len++] = (char)0xF7; p++; }   // 0xF7 = degree in GFX's font
    else plain[len++] = *p;
  }
  plain[len] = 0;
  text = plain;
  if (len > width) len = width;
  int pad = width - len;
  int at = 0;
  if (right) for (int i = 0; i < pad; i++) buf[at++] = ' ';
  memcpy(buf + at, text, len); at += len;
  if (!right) for (int i = 0; i < pad; i++) buf[at++] = ' ';
  buf[at] = 0;
  tft.setTextSize(2);
  tft.setTextColor(fg, ST77XX_BLACK);
  tft.setCursor(x, y);
  tft.print(buf);
}

// Splits words onto two lines of up to 19 characters.
static void wrapWords(const char *in, char *l1, char *l2) {
  const int W = 19;
  l1[0] = l2[0] = 0;
  int len = strlen(in);
  if (len <= W) { strcpy(l1, in); return; }
  int cut = W;
  while (cut > 0 && in[cut] != ' ') cut--;
  if (cut == 0) cut = W;
  memcpy(l1, in, cut); l1[cut] = 0;
  const char *rest = in + cut + (in[cut] == ' ');
  strlcpy(l2, rest, W + 1);
  if ((int)strlen(rest) > W) { l2[W - 1] = '.'; l2[W - 2] = '.'; }
}

static void tftSegment(int16_t x, int16_t y, uint8_t seg, uint16_t c) {
  const int16_t W = DIG_W, H = DIG_H, T = DIG_T, h2 = H / 2, v = h2 - T - T / 2 - 2;
  switch (seg) {
    case 0: tft.fillRoundRect(x + T + 1, y, W - 2 * T - 2, T, 3, c); break;                  // a
    case 1: tft.fillRoundRect(x + W - T, y + T + 1, T, v, 3, c); break;                      // b
    case 2: tft.fillRoundRect(x + W - T, y + h2 + T / 2 + 1, T, v, 3, c); break;             // c
    case 3: tft.fillRoundRect(x + T + 1, y + H - T, W - 2 * T - 2, T, 3, c); break;          // d
    case 4: tft.fillRoundRect(x, y + h2 + T / 2 + 1, T, v, 3, c); break;                     // e
    case 5: tft.fillRoundRect(x, y + T + 1, T, v, 3, c); break;                              // f
    case 6: tft.fillRoundRect(x + T + 1, y + h2 - T / 2, W - 2 * T - 2, T, 3, c); break;     // g
  }
}

static void tftDigit(uint8_t i, uint8_t bits, uint16_t on, uint16_t off) {
  int16_t x = DIG_X[i];
  for (uint8_t seg = 0; seg < 7; seg++) tftSegment(x, DIG_Y, seg, (bits >> seg) & 1 ? on : off);
  bool dp = bits & SEG_DP;
  if (i == COLON_DIGIT) {                     // this digit's dot is the clock's colon
    int16_t cx = (DIG_X[i] + DIG_W + DIG_X[i + 1]) / 2 - 4;
    tft.fillRoundRect(cx, DIG_Y + DIG_H * 3 / 10, 8, 8, 2, dp ? on : off);
    tft.fillRoundRect(cx, DIG_Y + DIG_H * 6 / 10, 8, 8, 2, dp ? on : off);
  } else {
    tft.fillRoundRect(x + DIG_W + 1, DIG_Y + DIG_H - DIG_T, 7, DIG_T, 2, dp ? on : off);
  }
}

// Name of page i, for the page list.
static void pageName(uint8_t i, char *out, size_t n) {
  if (i < settings.views_n) { snprintf(out, n, "%s", PAGE_TITLE[settings.views[i]]); return; }
  int8_t idx = i - settings.views_n;
  const char *path = idx < appCount ? appFiles[idx] : "";
  const char *stem = strrchr(path, '/');
  stem = stem ? stem + 1 : path;
  const char *dot = strrchr(stem, '.');
  snprintf(out, n, "%.*s", dot ? (int)(dot - stem) : (int)strlen(stem), stem);
}

static void tftRender(uint32_t now) {
  if (!tftOn) return;
  static uint32_t lastAt = 0;
  if (now - lastAt < TFT_FRAME_MS) return;
  lastAt = now;

  // What is on show decides the layout; a new layout starts from a clear screen.
  static int8_t layout = -1;                  // 0 = page, 1 = page list
  static uint8_t lastFrame[4];
  static uint16_t lastOn = 0;
  static char lastTitle[16], lastBatt[8], lastL1[24], lastL2[24], lastLeft[12], lastRight[12];
  static int16_t lastDots = -1;
  static uint8_t lastMenu = 0xFF;
  int8_t want = menuMode || powerMenu ? 1 : 0;
  if (want != layout) {
    tft.fillScreen(ST77XX_BLACK);
    layout = want;
    lastOn = 0; lastDots = -1; lastMenu = 0xFF;
    lastTitle[0] = lastBatt[0] = lastL1[0] = lastL2[0] = lastLeft[0] = lastRight[0] = 1;   // never equal to real text
    lastTitle[1] = lastBatt[1] = lastL1[1] = lastL2[1] = lastLeft[1] = lastRight[1] = 0;
  }
  static const uint8_t RGB_WHITE[3] = {255, 255, 255}, RGB_GREY[3] = {140, 140, 140}, RGB_ORANGE[3] = {255, 150, 0};
  uint16_t grey = tftColour(RGB_GREY, dimLevel);

  if (layout == 1) {                          // ---- the page list, or the Power list
    uint8_t sel = powerMenu ? powerSel : menuSel;
    uint8_t key = powerMenu ? 128 + powerSel : menuSel;
    if (key == lastMenu) return;
    lastMenu = key;
    tftLine(8, 8, powerMenu ? "Power" : "Go to...", tftColour(RGB_WHITE, dimLevel), 19);
    uint8_t n = powerMenu ? PW_COUNT : menuCount(), rows = 7, tv = totalViews();
    uint8_t first = sel >= rows ? sel - rows + 1 : 0;
    for (uint8_t r = 0; r < rows; r++) {
      uint8_t i = first + r;
      char name[24] = "";
      if (powerMenu) { if (i < n) strcpy(name, POWER_ITEMS[i]); }
      else if (i < tv) pageName(i, name, sizeof(name));
      else if (i == tv) strcpy(name, "Set the clock");
      else if (i == tv + 1) strcpy(name, "Link to Studio");
      else if (i == tv + 2) strcpy(name, "Power");
      else if (i < n) strcpy(name, "Radar test");
      char row[24];
      snprintf(row, sizeof(row), "%s %s", i == sel ? ">" : " ", name);
      const uint8_t *rgb = powerMenu ? RGB_ORANGE
                         : i < settings.views_n ? PAGE_RGB[settings.views[i]] : (i < tv ? PAGE_RGB[VIEW_DICE] : RGB_ORANGE);
      tftLine(4, 40 + r * 24, i < n ? row : "", i == sel ? tftColour(rgb, dimLevel) : grey, 19);
    }
    tftLine(4, 216, "MODE:down", grey, 9);
    tftLine(116, 216, "SET:open", grey, 10, true);
    return;
  }

  // ---- a page
  uint8_t v = view();
  const uint8_t *rgb = setMode ? RGB_ORANGE : (now < overlayUntil ? RGB_WHITE : (v < VIEW_COUNT ? PAGE_RGB[v] : PAGE_RGB[VIEW_COUNTER]));
  uint16_t on = tftColour(rgb, dimLevel);
  uint16_t off = tftColour(rgb, dimLevel / 12);           // unlit segments glow faintly, like a real display

  char title[16];
  if (setMode) snprintf(title, sizeof(title), "Set the clock");
  else if (radarTest) snprintf(title, sizeof(title), "Radar test");
  else if (v < VIEW_COUNT) snprintf(title, sizeof(title), "%s", PAGE_TITLE[v]);
  else pageName(viewIndex, title, sizeof(title));
  if (strcmp(title, lastTitle)) { strcpy(lastTitle, title); tftLine(8, 8, title, on, 13); }
  else if (on != lastOn) tftLine(8, 8, title, on, 13);

  static uint32_t battAt = 0;
  static char batt[8] = "";
  if (!batt[0] || now - battAt > 2000) {
    battAt = now;
    snprintf(batt, sizeof(batt), "%s%u%%", isCharging() ? "+" : "", batteryPercent(batteryMilliVolts()));
  }
  if (strcmp(batt, lastBatt) || on != lastOn) { strcpy(lastBatt, batt); tftLine(172, 8, batt, grey, 5, true); }

  int16_t dots = setMode || radarTest ? -2 : viewIndex * 64 + totalViews();
  if (dots != lastDots) {
    lastDots = dots;
    tft.fillRect(0, 33, TFT_W, 11, ST77XX_BLACK);   // the filled dot reaches y 34 to 42
    uint8_t n = totalViews();
    if (dots != -2 && n > 1) {
      int16_t step = 14, x0 = TFT_W / 2 - (n - 1) * step / 2;
      for (uint8_t i = 0; i < n && i < 16; i++) {
        if (i == viewIndex) tft.fillCircle(x0 + i * step, 38, 4, on);
        else tft.drawCircle(x0 + i * step, 38, 3, grey);
      }
    }
  }

  for (uint8_t i = 0; i < 4; i++) {
    if (frame[i] != lastFrame[i] || on != lastOn) { lastFrame[i] = frame[i]; tftDigit(i, frame[i], on, off); }
  }

  char words[96] = "", l1[24], l2[24];
  if (setMode) {
    static const char *const FIELD[F_COUNT] = { "Hour", "Minute", "Month", "Day", "Year" };
    snprintf(words, sizeof(words), "%s - MODE next, hold MODE save", FIELD[field]);
  } else if (radarTest) {
    if (radarGestures.fingerDown()) snprintf(words, sizeof(words), "Finger at %u mm - tap, swipe or hold", radarGestures.fingerMm());
    else snprintf(words, sizeof(words), "%s - touch your arm", radarStateText());
  } else if (now >= overlayUntil) {
    char big[32];
    const char *icon = nullptr;
    oledCompose(big, sizeof(big), words, sizeof(words), &icon);
  }
  wrapWords(words, l1, l2);
  uint16_t wc = tftColour(RGB_WHITE, dimLevel);
  if (strcmp(l1, lastL1) || on != lastOn) { strcpy(lastL1, l1); tftLine(6, 160, l1, wc, 19); }
  if (strcmp(l2, lastL2) || on != lastOn) { strcpy(lastL2, l2); tftLine(6, 182, l2, wc, 19); }

  // What the buttons do here.
  char left[12], right[12];
  if (setMode) { strcpy(left, "MODE:next"); strcpy(right, "SET:+1"); }
  else if (radarTest) { strcpy(left, "MODE:back"); right[0] = 0; }
  else {
    strcpy(left, "MODE:next");
    const char *act = v < VIEW_COUNT ? PAGE_SET[v] : "go";
    if (!act[0]) right[0] = 0;
    else if (!strncmp(act, "hold:", 5)) snprintf(right, sizeof(right), "%s", act);
    else snprintf(right, sizeof(right), "SET:%s", act);
  }
  if (strcmp(left, lastLeft) || on != lastOn) { strcpy(lastLeft, left); tftLine(4, 216, left, grey, 9); }
  if (strcmp(right, lastRight) || on != lastOn) { strcpy(lastRight, right); tftLine(116, 216, right, grey, 10, true); }
  lastOn = on;
}

static void renderSet() {
  bool hide = ((millis() / 250) & 1) && !btnSet.down;   // edited field blinks
  switch (field) {
    case F_HOUR:   showNumberPair(editTm.tm_hour, editTm.tm_min, true, hide, false); break;
    case F_MINUTE: showNumberPair(editTm.tm_hour, editTm.tm_min, true, false, hide); break;
    case F_MONTH:  showNumberPair(editTm.tm_mon + 1, editTm.tm_mday, true, hide, false); break;
    case F_DAY:    showNumberPair(editTm.tm_mon + 1, editTm.tm_mday, true, false, hide); break;
    case F_YEAR: {
      int y = editTm.tm_year + 1900;
      if (hide) show(SEG_BLANK, SEG_BLANK, SEG_BLANK, SEG_BLANK);
      else show(DIGITS[y / 1000], DIGITS[(y / 100) % 10], DIGITS[(y / 10) % 10], DIGITS[y % 10]);
      break;
    }
  }
}

static uint8_t daysInMonth(int year, int month0) {
  static const uint8_t dm[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
  bool leap = (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
  return month0 == 1 && leap ? 29 : dm[month0];
}

static void bumpField() {
  int year = editTm.tm_year + 1900;
  switch (field) {
    case F_HOUR:   editTm.tm_hour = (editTm.tm_hour + 1) % 24; break;
    case F_MINUTE: editTm.tm_min = (editTm.tm_min + 1) % 60; editTm.tm_sec = 0; break;
    case F_MONTH:  editTm.tm_mon = (editTm.tm_mon + 1) % 12; break;
    case F_DAY:    editTm.tm_mday = editTm.tm_mday % daysInMonth(year, editTm.tm_mon) + 1; break;
    case F_YEAR:   editTm.tm_year = (year >= 2040 ? 2025 : year + 1) - 1900; break;
  }
  uint8_t maxDay = daysInMonth(editTm.tm_year + 1900, editTm.tm_mon);
  if (editTm.tm_mday > maxDay) editTm.tm_mday = maxDay;
}

static void enterSetMode() {
  localNow(editTm);
  if (!timeValid()) {                      // sensible starting point
    editTm = {};
    editTm.tm_year = 2026 - 1900;
    editTm.tm_mday = 1;
  }
  field = F_HOUR;
  setMode = true;
}

static void saveSetMode() {
  editTm.tm_isdst = -1;
  setClock(mktime(&editTm));               // local time -> UTC epoch
  setMode = false;
  showText(" SEt", 600);
}

static void doSync() {
  meshStop();
  showString("SYnC");
  overlayUntil = 0;
  bool ok = timeSync();
  showText(ok ? "  On" : " Err", 800);
  buzz(ok ? 40 : 200);
  keepAwake();
}

// What SET does on each screen. Clock screens: the RGB LED.
static void onSet(Event e) {
  uint32_t now = millis();
  static const uint16_t TIMER_PRESETS[] = { 60, 120, 180, 300, 600, 900, 1200, 1500, 1800, 2700, 3600 };
  static const uint16_t BPM_PRESETS[] = { 60, 72, 80, 90, 100, 120, 140, 160 };
  switch (view()) {
    case VIEW_APP: {
      int8_t idx = appIndex();
      appLoad(idx);
      if (app.type == APP_SEQUENCE) {
        if (e == EV_LONG) seqStop();
        else if (seqApp == idx) seqEndMs = nowMs();          // skip to the next step
        else seqStart(idx);
      } else if (app.type == APP_PICKER) {
        if (!pickNext(idx)) buzzPattern(2, 80, 80);          // list used up: everyone has had a turn
        rollUntil = now + 500;
      } else if (app.type == APP_MESSAGE) {
        msgStart = now;
      }
      break;
    }
    case VIEW_STOPWATCH:
      if (e == EV_SHORT) {
        if (swRunning) { swHeldMs += nowMs() - swStartMs; swRunning = false; }
        else { swStartMs = nowMs(); swRunning = true; }
      } else { swRunning = false; swHeldMs = 0; }
      break;
    case VIEW_TIMER:
      if (e == EV_SHORT) timerEndMs = timerEndMs ? 0 : nowMs() + (int64_t)settings.timer_s * 1000;
      else if (!timerEndMs) {                               // long press: next preset length
        uint8_t i = 0;
        while (i < 11 && TIMER_PRESETS[i] <= settings.timer_s) i++;
        settings.timer_s = TIMER_PRESETS[i % 11];
        settingsSave();
      }
      break;
    case VIEW_COUNTER:
      if (e == EV_SHORT) tally = (tally + 1) % 10000; else tally = 0;
      break;
    case VIEW_DICE:
      lastRoll = 1 + esp_random() % settings.dice;
      rollUntil = now + 500;
      break;
    case VIEW_MESH:
      if (meshSend(MESH_BUZZ)) showText("SEnt", 700);
      break;
    case VIEW_METRONOME:
      if (e == EV_SHORT) { metroOn = !metroOn; metroNext = now; }
      else {
        uint8_t i = 0;
        while (i < 8 && BPM_PRESETS[i] <= settings.bpm) i++;
        settings.bpm = BPM_PRESETS[i % 8];
        settingsSave();
      }
      break;
    case VIEW_TEMP: case VIEW_HUMIDITY: case VIEW_PRESSURE:
      if (e == EV_LONG) { logSample(); showText(" LOG", 700); }       // take a sample right now
      break;
    case VIEW_WEATHER:
      if (e == EV_LONG) {                                            // fetch now
        if (!wxConfigured() || !settings.wifi_n) { showText(!settings.wifi_n ? "nEt " : " LOC", 1200); break; }
        meshStop();
        showString("....");
        overlayUntil = 0;
        bool ok = wxFetch();
        showText(ok ? "  On" : " Err", 800);
        buzz(ok ? 40 : 200);
        wxPage = WX_TEMP;
        keepAwake();
      } else if (wxFresh()) {
        wxPage = (wxPage + 1) % WX_PAGES;
        if (WX_LABELS[wxPage]) showText(WX_LABELS[wxPage], 600);
      }
      break;
    case VIEW_DATE:
      if (e == EV_LONG) { doSync(); break; }
      // fall through: short press = LED, like the other clock screens
    default:                                                // clock pages
      if (e == EV_DOUBLE) { partyMode = !partyMode; ledColour = 0; ledSince = now; }
      else if (e == EV_LONG) { partyMode = false; ledColour = (ledColour + 1) % 8; ledSince = now; }
      else sleepAt = now;                                   // one press: screen off now
  }
}

// The Power list: what SET does on each line.
static void onPower(uint8_t item) {
  uint32_t now = millis();
  static const uint8_t REST_MIN[3] = { 15, 30, 60 };
  powerMenu = false;
  switch (item) {
    case PW_REST15: case PW_REST30: case PW_REST60:
      restUntil = time(nullptr) + REST_MIN[item] * 60;
      showText("OFF ", 900);
      sleepAt = now + 900;
      break;
    case PW_RESTART:
      showText("boot", 600);
      restartAt = now + 600;
      break;
    case PW_SHUT_OFF:
      powerOff = true;
      restUntil = 0;
      showText(" OFF", 900);
      sleepAt = now + 900;
      break;
    default: break;                                         // Back
  }
}

// --------------------------------------------------------------------- sleep
static bool weatherScreenOn() { return memchr(settings.views, VIEW_WEATHER, settings.views_n) != nullptr; }

static void goToSleep() {
  savedView = viewIndex;
  meshStop();
  displayEnd();
  oledOff();
  digitalWrite(PIN_LDR_PWR, LOW);           // light sensor and accessory AUX_PWR off
  Wire.end();
  esp_deep_sleep_enable_gpio_wakeup((1ULL << PIN_BTN_MODE) | (1ULL << PIN_BTN_SET),
                                    ESP_GPIO_WAKEUP_GPIO_LOW);
  // Wake by ourselves for whichever comes first: bell, timer, log sample, time sync.
  long due = -1;
  auto sooner = [&due](long s) { if (s >= 0 && (due < 0 || s < due)) due = s; };
  time_t now = time(nullptr);
  sooner(secondsToNextBell(true));
  if (timerEndMs) sooner((long)((timerEndMs - nowMs()) / 1000) + 1);
  if (seqApp >= 0) sooner((long)((seqEndMs - nowMs()) / 1000) + 1);
  if (settings.log_min && logNextEpoch) sooner((long)(logNextEpoch - now));
  if (timeValid() && wxAutoWanted(weatherScreenOn())) sooner(wxNextEpoch > now ? (long)(wxNextEpoch - now) : 60);
  uint32_t interval = rtcPresent ? settings.resync_h * 3600UL : RESYNC_S_NO_RTC;
  if (settings.wifi_n && interval) {
    long left = interval;
    if (timeValid() && lastSyncEpoch > 0 && now - lastSyncEpoch < (time_t)interval)
      left = interval - (long)(now - lastSyncEpoch);
    sooner(left < 60 ? 60 : left);
  }
  if (powerOff) due = -1;                   // shut off: nothing wakes it but a button
  if (due >= 0) esp_sleep_enable_timer_wakeup((uint64_t)(due < 1 ? 1 : due) * 1000000ULL);
  Serial.flush();
  esp_deep_sleep_start();
}

// --------------------------------------------------------------------- setup
void setup() {
  displayBegin();                           // first: get the outputs into a known state
  Serial.begin(115200);
  settingsLoad();

  pinMode(PIN_CHRG, INPUT_PULLUP);
  pinMode(PIN_LDR_PWR, OUTPUT);
  digitalWrite(PIN_LDR_PWR, HIGH);
  analogSetAttenuation(ADC_11db);
  buttonBegin(btnMode);
  buttonBegin(btnSet);

  setenv("TZ", settings.tz, 1);
  tzset();

  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  rtcPresent = rtcDetect();
  time_t t;
  if (rtcPresent && rtcRead(t)) setSystemTime(t);   // DS3231 is the source of truth
  envBegin();
  fsBegin();
  if (settings.log_min && !logNextEpoch) logNextEpoch = time(nullptr) + (time_t)settings.log_min * 60;

  esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
  Serial.printf("Watch V1 fw %s, wake cause %d, rtc %d, env %d, time valid %d\n",
                FW_VERSION, (int)cause, rtcPresent, envAddr != 0, timeValid());

  viewIndex = savedView < totalViews() ? savedView : 0;

  // After "Shut off" or "Off for ... min", a quick press (in a pocket, say) leaves the screen dark.
  // Holding a button for 2 s turns the watch back on.
  if (restUntil && time(nullptr) >= restUntil) restUntil = 0;
  if (cause == ESP_SLEEP_WAKEUP_GPIO && (powerOff || restUntil)) {
    uint32_t t0 = millis();
    bool held = true;
    while (millis() - t0 < WAKE_HOLD_MS) {
      if (digitalRead(PIN_BTN_MODE) == HIGH && digitalRead(PIN_BTN_SET) == HIGH) { held = false; break; }
      delay(10);
    }
    if (!held) goToSleep();                 // let go too soon: back to sleep
    powerOff = false;
    restUntil = 0;
  }

  if (cause == ESP_SLEEP_WAKEUP_TIMER) {    // woke by ourselves: do the chore, stay dark unless it is for the wearer
    setBrightness(0);
    bool forWearer = bellCheck() | timerCheck() | seqCheck();
    if (settings.log_min && logNextEpoch && time(nullptr) >= logNextEpoch) {
      delay(60);                            // let the light sensor and BME280 settle
      logSample();
    }
    uint32_t interval = rtcPresent ? settings.resync_h * 3600UL : RESYNC_S_NO_RTC;
    if (!forWearer && settings.wifi_n && interval &&
        (!timeValid() || time(nullptr) - lastSyncEpoch >= (time_t)interval - 5)) timeSync();
    if (!forWearer && wxAutoWanted(weatherScreenOn()) && timeValid() && time(nullptr) >= wxNextEpoch) wxFetch();
    if (!forWearer) goToSleep();
  }

  oledBegin();                              // only now: wake-ups for a chore stay dark
  tftStart();
  setBrightness(ambientBrightness());
  if (cause != ESP_SLEEP_WAKEUP_GPIO && cause != ESP_SLEEP_WAKEUP_TIMER) {   // power-on or reset
    if (!timeValid() && settings.wifi_n) doSync();
    viewIndex = 0;
    if (settings.hello[0]) showText(settings.hello, 1800);     // the owner's greeting
  }
  if (batteryMilliVolts() < VBAT_EMPTY_MV && !isCharging()) showText(" Lo ", 700);
  lastActivity = millis();
}

// ---------------------------------------------------------------------- loop
void loop() {
  uint32_t now = millis();
  Event em = buttonPoll(btnMode);
  Event es = buttonPoll(btnSet);
  bool buttonPressed = em != EV_NONE || es != EV_NONE;

  // The radar touchpad pack, if one is plugged in: a gesture on the arm acts like a button.
  RadarGesture g = radarLoop();
  bool pageBack = false;
  if (radarGestures.fingerDown()) lastActivity = now;
  if (g != RG_NONE) {
    if (radarTest) {                                  // on the test screen, just say what it was
      static const char *const SHOW[] = { "", "tAP ", " In ", " Out", "HoLd" };
      showText(SHOW[g], 700);
      buzz(25);
      lastActivity = now;
    } else if (g == RG_TAP && es == EV_NONE) es = EV_SHORT;
    else if (g == RG_SWIPE_IN && em == EV_NONE) em = EV_SHORT;
    else if (g == RG_HOLD && em == EV_NONE) em = EV_LONG;
    else if (g == RG_SWIPE_OUT) { pageBack = true; lastActivity = now; }
  }
  if (streamMs && radarReady()) {                     // live radar readings for tools/radar/radar_log.py
    static uint32_t sent = 0;
    if (radarReadings != sent) {
      sent = radarReadings;
      char msg[96];
      snprintf(msg, sizeof(msg), "{\"ev\":\"radar\",\"ms\":%lu,\"mm\":%u,\"str\":%ld,\"g\":\"%s\"}",
               (unsigned long)now, radarMm, (long)radarStrength, radarGestureName(g));
      linkEvent(msg);
    }
  }

  if (em != EV_NONE || es != EV_NONE) {
    lastActivity = now;
    overlayUntil = 0;
    if (settings.haptic) buzz(em == EV_LONG || es == EV_LONG ? 60 : 25);
    if (streamMs) {                                           // tell a listening computer which button it was
      char msg[64];
      snprintf(msg, sizeof(msg), "{\"ev\":\"btn\",\"b\":\"%s\",\"t\":\"%s\"}",
               em != EV_NONE ? "mode" : "set", (em == EV_LONG || es == EV_LONG) ? "long" : "short");
      linkEvent(msg);
    }
  }

  // Both buttons held for 2 s: link mode (Bluetooth on for Watch Studio).
  if (btnMode.down && btnSet.down && !btnMode.ignore && !btnSet.ignore &&
      now - max(btnMode.downAt, btnSet.downAt) > 2000) {
    btnMode.ignore = btnSet.ignore = true;
    setMode = false;
    menuMode = false;
    linkMode = true;
    bleStart();
    showText("LInk", 1500);
    lastActivity = millis();
  } else if (setMode) {
    if (em == EV_LONG) saveSetMode();
    else if (em == EV_SHORT) {
      field++;
      if (field >= F_COUNT) saveSetMode();
    }
    if (es == EV_SHORT) bumpField();
    if (btnSet.down && btnSet.longFired && now - lastRepeat > 120) {   // auto-repeat
      lastRepeat = now;
      lastActivity = now;
      bumpField();
    }
    if (now - lastActivity > SET_TIMEOUT_MS) setMode = false;          // cancel
  } else if (powerMenu) {
    // The Power list works like the page list: MODE down, SET choose, hold MODE back.
    if (em == EV_SHORT) powerSel = (powerSel + 1) % PW_COUNT;
    if (es == EV_LONG || pageBack) powerSel = (powerSel + PW_COUNT - 1) % PW_COUNT;
    if (es == EV_SHORT) onPower(powerSel);
    if (em == EV_LONG || now - lastActivity > MENU_TIMEOUT_MS) powerMenu = false;
  } else if (menuMode) {
    // The page list: MODE moves down it, SET opens the highlighted line, hold MODE closes it.
    uint8_t n = menuCount(), tv = totalViews();
    if (em == EV_SHORT) menuSel = (menuSel + 1) % n;
    if (es == EV_LONG || pageBack) menuSel = (menuSel + n - 1) % n;      // hold SET: move up
    if (es == EV_SHORT) {
      menuMode = false;
      if (menuSel < tv) goToView(menuSel);
      else if (menuSel == tv) enterSetMode();                            // "Set the clock"
      else if (menuSel == tv + 1) {                                      // "Link to Watch Studio"
        linkMode = true;
        bleStart();
        showText("LInk", 1500);
      }
      else if (menuSel == tv + 2) { powerMenu = true; powerSel = 0; }    // "Power"
      else { radarTest = true; radarGestures.reset(); }                  // "Radar test"
    }
    if (em == EV_LONG || now - lastActivity > MENU_TIMEOUT_MS) menuMode = false;
  } else if (radarTest) {
    if (buttonPressed && (em != EV_NONE || es == EV_LONG)) radarTest = false;   // any MODE press, or hold SET: leave
  } else {
    if (em != EV_NONE) setTapAt = 0;                                     // MODE cancels a waiting SET press
    if (em == EV_SHORT) goToView((viewIndex + 1) % totalViews());        // next page
    if (pageBack) goToView((viewIndex + totalViews() - 1) % totalViews());   // radar swipe away: page back
    if (em == EV_LONG) { menuMode = true; menuSel = viewIndex; }         // the page list
    uint8_t cv = view();
    bool clockPage = cv < VIEW_COUNT && !strcmp(PAGE_SET[cv], "off");
    if (es == EV_SHORT && clockPage) {                                   // wait: is a second press coming?
      if (setTapAt && now - setTapAt < DOUBLE_PRESS_MS) { setTapAt = 0; onSet(EV_DOUBLE); }
      else setTapAt = now ? now : 1;
    } else if (es != EV_NONE) onSet(es);
  }
  if (setTapAt && now - setTapAt >= DOUBLE_PRESS_MS) { setTapAt = 0; onSet(EV_SHORT); }

  // Things that happen on their own.
  static uint32_t lastSecond = 0;
  if (now - lastSecond >= 1000) {
    lastSecond = now;
    bellCheck();
    timerCheck();
    seqCheck();
    if (settings.log_min && logNextEpoch && time(nullptr) >= logNextEpoch) logSample();
  }
  if (metroOn && (int32_t)(now - metroNext) >= 0) {
    metroNext += 60000UL / settings.bpm;
    buzz(30);
    lastActivity = now;
  }
  if (patLeft && (int32_t)(now - patNext) >= 0) {
    patLeft--;
    buzz(patOn);
    patNext = now + patOn + patOff;
  }

  bool usbHold = settings.usb_awake && usbConnected();
  usbLoop();
  bleLoop();
  streamLoop();
  meshLoop(linkMode || usbHold || view() == VIEW_MESH);
  if (rebootWanted || (restartAt && now >= restartAt)) { delay(200); ESP.restart(); }

  if (ledActive() && now - ledSince > LED_MAX_MS) { ledColour = 0; partyMode = false; }

  if (setMode) renderSet();
  else if (now < overlayUntil) showString(overlay);
  else if (radarTest) {
    if (radarGestures.fingerDown()) showNumber(radarGestures.fingerMm());
    else showString(radarReady() ? "----" : " Err");
  }
  else renderView();
  if (setMode || now < overlayUntil) ledOverride = 0xFF;
  applyLed();
  oledUpdate(now);

  if (hapticOn && (int32_t)(now - hapticUntil) >= 0) hapticWrite(false);
  {
    static uint32_t lastLdr = 0;
    if (now - lastLdr > 200) { lastLdr = now; setBrightness(ambientBrightness()); }
  }
  tftRender(now);

  // Sleep when nothing needs the display.
  uint8_t v = view();
  bool appRunning = (v == VIEW_STOPWATCH && swRunning) || (v == VIEW_TIMER && timerEndMs) ||
                    v == VIEW_MESH || v == VIEW_TUNER || (v == VIEW_METRONOME && metroOn) ||
                    (v == VIEW_APP && seqApp >= 0 && seqApp == appIndex());
  if (sleepAt && now >= sleepAt) {                  // asked for: screen off now
    ledColour = 0;
    partyMode = false;
    applyLed();
    goToSleep();
  }
  bool busy = setMode || menuMode || powerMenu || ledActive() || btnMode.down || btnSet.down || patLeft ||
              now < overlayUntil || hapticOn || setTapAt || sleepAt || restartAt;
  uint32_t idle = now - lastActivity;
  bool stay = busy || usbHold || (appRunning && idle < APP_AWAKE_MS) || (linkMode && idle < LINK_AWAKE_MS) ||
              (radarTest && idle < APP_AWAKE_MS);
  if (!stay && idle > settings.awake_s * 1000UL) goToSleep();
  delay(5);
}
