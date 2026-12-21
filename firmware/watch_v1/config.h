// Watch V1 - hardware pins and factory defaults.
//
// Pins must match hardware/scripts/design.py (the source of the schematic).
// Everything under "Factory defaults" is only the starting point: each watch
// keeps its own settings in flash, and the owner changes them from the
// Watch Studio app (app/index.html) over USB or Bluetooth.
// See docs/CONFIGURATION.md.
#pragma once

#define FW_VERSION "3.1.0"

// ---------- Pins (ESP32-C3 SuperMini exposes ONLY GPIO0-10, 20, 21) ----------
// Board r7: 1.3" colour screen (ST7789, 240 x 240) and a WS2812D-F5 party-mode LED.
#define PIN_VBAT_SENSE 0   // ADC1_CH0, battery through 100k/100k divider; accessory AIN rides on it via C4
#define PIN_AIN        PIN_VBAT_SENSE
#define PIN_LDR_SENSE  1   // ADC1_CH1, LDR / 10k divider midpoint
#define PIN_LED_DATA   2   // WS2812D-F5 data in (through R7). Strapping pin: nothing on the board pulls it
#define PIN_BTN_MODE   3   // tactile button to GND (deep-sleep wake capable)
#define PIN_BTN_SET    4   // tactile button to GND (deep-sleep wake capable)
#define PIN_CHRG       5   // TP4056 CHRG pad (LOW = charging)
#define PIN_TFT_SCK    6   // screen SPI clock (the module's "SCL" pin)
#define PIN_TFT_MOSI   7   // screen SPI data  (the module's "SDA" pin)
#define PIN_SDA        8   // I2C SDA -> DS3231 + accessory socket J4 (also the on-board LED)
#define PIN_SCL        9   // I2C SCL -> DS3231 + accessory socket J4 (also the BOOT button)
#define PIN_TFT_DC     10  // screen data / command
#define PIN_HAPTIC     20  // vibration motor driver (Q5), HIGH = buzz; R10 keeps it off while the pin floats
#define PIN_LDR_PWR    21  // HIGH while awake: light sensor, accessory AUX_PWR, and (through Q1-Q4) the
                           // screen and the LED. LOW = all of them off. R9 holds it low in deep sleep.

// The screen has no chip-select pin and is reset by R8/C1 each time it is powered,
// so only clock, data and D/C go to the processor.
#define TFT_W          240
#define TFT_H          240
#define TFT_SPI_HZ     40000000
#define TFT_POWER_MS   20      // after LDR_PWR goes high: let the supply and the reset pulse settle
#define TFT_ROTATION   0       // 0-3; turn the picture if the module is fitted the other way round

// Software colour bits the screens use for the LED (any mix of the three).
#define AUX_LED_R  0x10
#define AUX_LED_G  0x20
#define AUX_LED_B  0x40
#define LED_LEVEL  48          // LED brightness out of 255: bright enough indoors, kind to the battery

// Which digit's decimal point is wired to the colon. On 5641AS-style displays
// there is no colon and this simply lights the dot between hours and minutes.
#define COLON_DIGIT 1          // 0-based: digit 2

// ---------- Factory defaults (changeable later without reflashing) ----------
#define DEFAULT_NAME        "Watch"
// POSIX TZ string. The default is plain UTC; Watch Studio's Quick setup sets the
// owner's zone from the computer's clock. Examples:
//   "JST-9" Tokyo, "GMT0BST,M3.5.0/1,M10.5.0" London, "EST5EDT,M3.2.0,M11.1.0" New York
#define DEFAULT_TZ          "UTC0"
#define DEFAULT_NTP         "pool.ntp.org"
// The project's time + weather service (https://pymite6941.is-a.bot/api/watch).
// The time comes from it first and from NTP if it does not answer. It allows
// about 30 requests a minute in total, which is plenty for a class set of
// watches syncing weekly and fetching weather hourly. If you build many watches,
// or your own fork, point these at your own service or set DEFAULT_TIME_SRC "ntp".
#define SERVICE_URL         "https://pymite6941.is-a.bot/api/watch"
#define DEFAULT_TIME_SRC    "http"
#define DEFAULT_TIME_URL    SERVICE_URL
#define DEFAULT_TIME_KEY    "unix"
#define DEFAULT_WX_URL      SERVICE_URL
#define DEFAULT_WX_MIN      60     // weather every hour while the weather screen is in use
#define WX_MIN_MINUTES      10     // the service only refreshes weather this often
#define DEFAULT_AWAKE_S     5      // display stays on this long after the last button press
#define DEFAULT_RESYNC_H    168    // with a DS3231 fitted: weekly is plenty
#define RESYNC_S_NO_RTC     (3UL * 3600)   // internal clock only: drifts, so every 3 h
#define DEFAULT_TIMER_S     300
#define DEFAULT_DICE        6
#define DEFAULT_MESH_CH     1
#define DEFAULT_MESH_GROUP  "class"

#define LOG_CAPACITY 240         // environment samples kept (in sleep-proof RAM; lost if the battery dies)

// ---------- Limits ----------
#define MAX_WIFI     5
#define MAX_ALERTS   16

// ---------- Fixed behaviour ----------
#define WIFI_TIMEOUT_MS  8000
#define NTP_TIMEOUT_MS   6000
#define HTTP_TIMEOUT_MS  6000
#define SET_TIMEOUT_MS   20000   // leave set mode if nothing is pressed
#define APP_AWAKE_MS     120000  // a running stopwatch / timer / mesh view keeps the display on this long
#define LINK_AWAKE_MS    180000  // link (Bluetooth) mode lasts this long after the last command
#define LED_MAX_MS       60000   // RGB LED / party mode auto-off
#define PARTY_STEP_MS    20      // party mode (hold SET on a clock screen): the LED walks the rainbow, one step per 20 ms
#define LONG_PRESS_MS    800
#define DOUBLE_PRESS_MS  350     // SET twice within this on a clock page = party mode
#define WAKE_HOLD_MS     2000    // after "Shut off" or "Off for ... min", hold a button this long to turn the screen on
#define DEBOUNCE_MS      25
#define TFT_FRAME_MS     50      // the screen is redrawn (only what changed) at most 20 times a second
#define MENU_TIMEOUT_MS  15000   // the page list closes by itself
#define LDR_DARK_MV      150     // divider reading in a dark room
#define LDR_BRIGHT_MV    2400    // divider reading in bright light
#define VBAT_EMPTY_MV    3500
#define VBAT_FULL_MV     4150
#define VBAT_DIVIDER     2.0f    // (R18 + R19) / R19
