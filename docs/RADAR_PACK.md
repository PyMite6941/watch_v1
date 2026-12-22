# Radar pack: a touchpad on your forearm

This pack turns the skin of your forearm into a touchpad, the idea behind **EpiPad**, a research watch from NC State University that used a tiny radar chip to follow a fingertip on the arm. Here the radar is Acconeer's **XM125** module (their A121 60 GHz radar chip plus a small processor of its own), on SparkFun's ready-made board. It stands against the left end of the watch and looks along your arm towards the elbow.

```
   hand ── [ watch ][radar] ─────── your forearm ─────── elbow
                       )))  fingertip ●  ← slide →
```

What it can do today, on the watch you are already building (no new board, no new case):

| On your arm | Watch does |
|---|---|
| Tap | SET press |
| Swipe towards the watch | MODE press: next page, or down a list |
| Swipe towards the elbow | Page back, or up a list |
| Rest a finger still for ~1 s | MODE hold: the page list |

How it works, in three steps:

1. The XM125, loaded with Acconeer's **I2C distance detector** program, sends out short radar pulses and reports how far away the closest thing is, in millimetres, about 30 times a second.
2. When it starts, it records what your bare arm looks like ("recorded threshold"), so afterwards only something new, like a fingertip, stands out.
3. [`radar_gesture.h`](../firmware/watch_v1/radar_gesture.h) watches that distance over time: a short visit is a tap, a fast change is a swipe, no change for a second is a hold.

This gives you a one-line touchpad (along the arm). EpiPad tracked a finger in two directions and recognised drawn shapes by running machine learning on the raw radar signal; that is a good next project once this one works, and the logging tool below is the first step towards it.

## Two ways to build it

1. **Inside the case (cheapest):** our own small radar board in a bay at the left end of the case. About $27 of parts per watch, plus $5 for ten bare boards. Details in [hardware/addons/radar_board](../hardware/addons/radar_board/README.md). Designed, not yet built.
2. **SparkFun's board on the outside:** quickest to try, $49.95, no soldering of the radar itself. The rest of this page describes it.

## What to buy

| Part | Where | Price | Notes |
|---|---|---|---|
| SparkFun Pulsed Coherent Radar Sensor, Acconeer XM125 (Qwiic), **SEN-24540** | sparkfun.com, or a SparkFun reseller | **$49.95** (sparkfun.com, checked 21 Dec 2026) | 25.4 × 50.8 mm. Has its own USB-C socket for loading the program. Ships with the *presence* program; you load the *distance* program once (below). |
| 2×3 male pin header, 2.54 mm | any electronics shop | a few baht | Plugs into the watch's accessory socket |
| 5 thin wires, about 6 cm | | | |
| `enclosure/stl/radar_holder.stl` | printed with the case | | Holds the board against the watch |

The bare XM125 module is cheaper (DigiKey listed **$22.20** each, from a stored copy of its page dated 24 Oct 2026, when it showed none in stock), but it runs on 1.8 V, has solder pads underneath (no pins) and comes with no program at all, only a loader. It needs a small board of its own, made by a factory. That is the plan for a built-in radar on a later board; the SparkFun board is the way to try it now.

## Prepare the radar board

1. **Load the distance program.** SparkFun's board ships with the presence program, and the watch needs the distance one. Get `i2c_distance_detector.bin` from Acconeer's XM125 software download (SparkFun's hookup guide links to it). Plug the radar board into the computer with USB-C. Hold its **BOOT** button, press and release **RST**, then let go of BOOT. Load the file with **STM32CubeProgrammer** (UART, 115200 baud, parity *even*, start address `0x8000000`) or with the *Flash* tab of **Acconeer Exploration Tool**. Without this step the watch's *Radar test* says "Needs distance program".
2. **Cut the WU jumper** (top side). From the factory it ties the radar's WAKE_UP pin to 3.3 V, so it never sleeps. Cut it and wire WU to the watch's AUX pin instead, and the radar sleeps whenever the watch does.
3. **Cut the LED jumper** (bottom side). Otherwise the board's power light stays lit day and night and empties the watch battery.
4. Leave the **I2C** jumper as it is.

## Wiring

The watch's accessory socket J4 lies flat behind the upper opening in the left-hand wall (see [ADDONS.md](ADDONS.md) for its pins and limits). Solder five wires to a 2×3 male header and run them to the radar board's pins:

| J4 pin | Name | Radar board pin |
|---|---|---|
| 1 | GND | GND |
| 2 | 3V3 (always on) | 3V3 |
| 3 | SDA | SDA |
| 4 | SCL | SCL |
| 5 | AUX (on only while the watch is awake) | WU (wake-up) |
| 6 | AIN | not used |

Mark pin 1 on the header with a dot of paint and line it up with pin 1 of the socket. Before the first plug-in, check with a multimeter that pins 1 and 2 of your header are **not** connected to each other.

Then slide the radar board down into the holder's rails, **components facing out** (away from the watch), wires through the window, and push the holder's arms over the left end of the watch until the hooks click over the lid edge. The holder covers the charging socket: slide it off to charge.

## Try it

1. Wake the watch, hold **MODE** for the page list, go to the last line, **Radar test**, and press **SET**.
2. Keep your hand away for a second while it calibrates. The screen then says `Radar on - touch your arm`.
3. Touch your forearm two fingers' width from the watch. The big digits show how far away the radar sees your finger, in mm. Slide towards the elbow and watch the number rise.
4. Tap, swipe both ways and rest your finger. The watch names each one (`tAP`, `In`, `Out`, `HoLd`) and buzzes.
5. Leave with any MODE press. On every other page the gestures now act like the buttons.

## Make it yours: record, replay, tune

Everything that decides what counts as a tap or a swipe is in `RadarTuning`, at the top of [`radar_gesture.h`](../firmware/watch_v1/radar_gesture.h): distances in mm, times in ms. To tune them to your own arm:

```
python3 -m pip install pyserial matplotlib
python3 tools/radar/radar_log.py record /dev/ttyACM0 my_taps.csv   # Mac: /dev/cu.usbmodem..., Windows: COM5
python3 tools/radar/radar_log.py plot my_taps.csv

cd tools/radar
g++ -std=c++17 -I../../firmware/watch_v1 replay.cpp -o replay
./replay my_taps.csv                     # the watch's settings
./replay my_taps.csv swipeMm=25          # what if a swipe only needed 25 mm?
```

`replay` runs your recording through the very same code the watch runs, so when it gets the gestures right, copy those numbers into `RadarTuning` and load the firmware. `tools/radar/sample_recording.csv` is a made-up recording (a tap, a swipe in and a hold) to try the tools before you have the radar.

`sh tools/radar/test.sh` runs the PC tests: the gesture rules on made-up finger movements, and the radar driver against a pretend XM125 that follows Acconeer's register rules.

## Limits, honestly

- **Not tested on real hardware yet.** The code follows Acconeer's I2C distance detector guide and passes the PC tests, but the first real radar may need its settings tuned (start and end distance, and the RadarTuning numbers). The Radar test screen and the recording tool are there for exactly that.
- **Sleep current is unmeasured.** With WU on AUX the radar sleeps with the watch, but the SparkFun board's regulators stay connected to the always-on 3.3 V. Measure the current with a multimeter between the battery and the charger, watch asleep, before wearing it overnight. A few hundredths of a milliamp is fine; 1 mA would empty the 100 mAh battery in about four days.
- **Waking by hand-wave is not possible on this board.** The accessory socket has no spare line that can wake the processor, so a button still wakes the watch. A later board can give the radar its own wake line.
- **One direction only.** Distance along the arm, not position across it. Two-direction tracking needs the raw radar signal and a trained model, as EpiPad did.
- It covers the charging socket and adds about 12 mm to the watch's length. A built-in version belongs on a later board.
