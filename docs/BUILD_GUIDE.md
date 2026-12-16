# Build guide

From a bag of parts to a working watch. Read it through once before starting; allow an evening for the first one.

> **Honest status.** No watch has been built from revision 5 yet. The steps below are the plan; the first build is also the test of this guide. Note anything that did not match and fix it here.

## 0. Before ordering anything

1. Get the board: the Gerbers (`hardware/fab/watch_v1_gerbers.zip`) are made in the cloud — nothing to route yourself ([`hardware/README.md`](../hardware/README.md)). Ordering: [`ORDERING.md`](ORDERING.md).
2. Build the circuit on a breadboard and run the firmware on it (sections 2 and 5 work the same on a breadboard). This proves the design before money is spent on boards.
3. Order boards, cases and parts — [ORDERING.md](ORDERING.md), [BOM.md](BOM.md).

## 1. Prepare the charger board

Do this first; it is the one fiddly surface-mount job.

1. Replace the charge-current resistor on the TP4056 board with 12 kΩ ([BOM.md](BOM.md) explains which one and why).
2. Solder the battery leads to **B+** and **B−**. Red to B+. Check twice: reversing a lithium cell destroys the board and can start a fire.
3. Plug a USB charger into the board: its "charging" light comes on, then the "full" light when done. With a multimeter, OUT+ to OUT− reads 3.7–4.2 V.

## 2. Flash and test the processor board on its own

Easier to do before it is soldered down.

1. Install [Arduino IDE 2](https://www.arduino.cc/en/software). In *Boards Manager* install **esp32 by Espressif Systems** (version 3.x). In *Library Manager* install **ArduinoJson** (version 7), **Adafruit ST7735 and ST7789 Library** (for the 1.3" colour screen; it asks to add **Adafruit GFX** too: say yes) and **Adafruit SSD1306** (for the optional OLED screen pack).
2. Open `firmware/watch_v1/watch_v1.ino`.
3. *Tools* menu:
   - Board: **ESP32C3 Dev Module**
   - USB CDC On Boot: **Enabled**
   - Partition Scheme: **Minimal SPIFFS (1.9MB APP with OTA/190KB SPIFFS)** — the default scheme is too small for Wi-Fi plus Bluetooth
   - Port: the SuperMini's port
4. Click *Upload*. If it will not connect: hold the board's **BOOT** button, tap **RST**, release BOOT, upload again.
5. Open the Serial Monitor at 115200. You should see a line starting `Watch V1 fw 3.0.0`. Type `{"cmd":"info"}` and send; a line of JSON comes back. The processor and firmware are alive.

Command-line alternative:

```bash
arduino-cli compile --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc,PartitionScheme=min_spiffs firmware/watch_v1
arduino-cli upload  --fqbn esp32:esp32:esp32c3:CDCOnBoot=cdc,PartitionScheme=min_spiffs -p COM5 firmware/watch_v1
```

## 3. Solder the board (board r7, colour screen)

If PCBWay soldered the board for you, skip to the wires at the end of this section.

The screen module stands on a printed stand on the front; the processor board hangs from the back. Only flat parts go under the screen, so the order is: **back first, then everything low on the front, screen last.**

| Step | Side | Parts | Watch out for |
|---|---|---|---|
| 1 | Back | U1 (SuperMini) | Components and USB socket facing **away** from the PCB, USB-C towards the right edge. Check each printed pad name (5V, GND, 3V3, 4, 3 …) against the SuperMini's own labels before soldering. Plastic spacer against the PCB; trim the legs flush on the front, because the screen stand sits over some of them. |
| 2 | Front | Resistors (18 of them, in three rows in the middle) | Lying **flat** against the board, not standing: the screen sits 4.5 mm above them. Values are in [BOM.md](BOM.md); read the bands or measure each one. |
| 3 | Front | Diodes D1, D2 | Band (cathode) matches the printed band. |
| 4 | Front | Capacitors C1–C5 | Either way round. |
| 5 | Front | Transistors Q1–Q5 | Q1, Q3, Q5 are **2N2222**; Q2, Q4 are **2N3906**. Do not swap them. Flat side matches the outline. |
| 6 | Front | LDR R21 | About 8 mm tall, lined up with its hole in the lid. |
| 7 | Front | D3 party LED (WS2812D-F5) | Flat side of the rim matches the outline. Push it down onto the board, standing straight up, under where the dome goes (top right). |
| 8 | Front | Switches SW1, SW2 | They click in. |
| 9 | Front | J4 accessory socket | Lies **flat**, its opening facing the left edge. Pin 1 is the square pad. |
| 10 | Front | J5 screen header (7 pins) | Short side of the pins in the board. Trim the pins flush on the back. |
| 11 | — | **Stop and test** (section 4) | |
| 12 | Front | Screen | Slide the printed screen stand's pegs into holes H5 and H6, then lower the screen module onto J5 so it rests on the stand. Solder its 7 pins. Pin order on the module: GND, VCC, SCL, SDA, RES, DC, BLK. |

Wires:

| Pads | To |
|---|---|
| J2 `G` / `BAT` / `CHG` | Charger board OUT− / OUT+ / the pad of its *charging* LED nearest the chip (the TP4056's CHRG pin). CHG is optional: without it the watch never shows the `+` charging mark. |
| J1 `3V3` / `SDA` / `SCL` / `GND` | DS3231 module (leave `NC` empty) |
| J3 `+` / `−` | Vibration motor (it is stuck to the case floor, not the board) |

## 4. Test before the screen goes on

With the battery **not** connected, power from the SuperMini's USB-C.

1. Multimeter: 3.3 V between the `3V3` and `G` pads of J1.
2. Press each button: the motor should tick (once it is wired).
3. Send `{"cmd":"buzz","ms":500}`: the motor runs for half a second.
4. Send `{"cmd":"info"}`: `"rtc":true` if the clock module is wired.
5. Hold SET on the clock page: the party LED walks through the rainbow.
6. Hold the screen module on its header at a slight angle so the pins touch (do not solder yet): the clock appears in big blue digits. A white screen with nothing on it usually means DC or SDA is not touching; a picture shifted by a strip of noise means the module needs a different offset (tell Claude, it is one line in the firmware).

Then solder the screen, connect the charger board, and unplug USB: the watch should wake from the battery when a button is pressed.

## 5. Set it up

[CONFIGURATION.md](CONFIGURATION.md): open Watch Studio, connect by USB, go through Quick setup, choose the screens for this teacher, save. Press *Sync time over Wi-Fi*; the watch shows `SYnC` then `On`.

## 6. Case

1. Print `fit_test.stl` first (about twenty minutes). Check that an M2 screw passes the post, bites in the boss, and that the PCB corner drops onto the post. Adjust `screw_tap_d`, `gap` in `enclosure/enclosure.scad` if not, and re-export. The third piece is the battery bay with its cover beside it: your cell, with its foam tape on, should drop into the box without forcing, and the cover's plug should press in on top of it and sit flat. If it doesn't, measure the cell and set `battery` to match.
2. Print `led_dome.stl` and `led_spacer.stl` (both stand on their flat side; print the dome in clear or translucent white, 0.12–0.16 mm layers so the facets come out crisp). Print `base.stl` as it is and `lid.stl` as it is (already flipped so the outer face is on the bed). For a personal case, use a patterned lid (`lid_honeycomb.stl`, `lid_binary.stl`, `lid_staff.stl`, `lid_sine.stl`) or set *Personal touches* in `enclosure.scad` (lid pattern, text under the base) and export your own; see [`kits/`](../kits/README.md). 0.2 mm layers, 3 walls, no supports. In clear PETG, print slow and hot with the fan low for the best transparency.
3. Before anything goes in the case, check three sizes, because the fit check in [`enclosure/FIT_CHECK.md`](../enclosure/FIT_CHECK.md) found these are the tight spots:
   - **Battery:** with its protection board and foam tape on, the cell must be no bigger than 25.5 × 12.6 × 5.2 mm. Measure it; a listing that says "50 mm thick" means 5 mm.
   - **Clock module (DS3231):** unsolder or cut off its 5-pin socket, so it is about 4 mm thick. Stick it flat on the floor with foam tape, coin cell up, below the middle of the board's top edge, next to J1.
   - **Motor:** stick it flat on the floor under U2, in the gap between the charger rail and the clock module.
   - **Resistors:** stand them no taller than 9 mm above the board, or the tall ones near the LED touch the dome's ring.
   Then trim every leg on the underside of the PCB flush with the solder joints: a long leg is the thing most likely to poke the battery. Put a strip of foam tape on the cell and solder its leads to the charger board. Drop the cell into the battery bay (the low box to the right of the charger rails), with its wires running out through the notch at the foot of the left-hand wall. Press the battery cover (`battery_cover.stl`) into the top of the box, pillars up. Then lay the charger board on the floor between its two rails, USB socket in the left-hand opening; a square of foam tape holds it. The cell is now boxed in on every side: floor under it, walls round it, and 1.6 mm of cover over it. Once the PCB is screwed on, the cover's two pillars stop just under the board, so the cover cannot lift out.
4. Lower the PCB onto the four posts, wires tucked into the space under the display, not over the battery cover.
5. Push the LED dome up through the hexagonal hole from the inside of the lid, so its ring lies flat against the lid's underside (it only fits one way round: the ring's straight edge faces the display). Lid on: the LED slides up into the dome's bore; buttons, light sensor and accessory socket line up with their openings. The lid clamps the ring, so the dome cannot fall out or turn. Hold SET on a clock page for party mode: the dome walks smoothly through the rainbow.
6. Four M2 × 16 screws from underneath. Snug only; the plastic strips easily.
7. Thread the strap through both lugs.

## 7. Final check

- [ ] Wakes on each button, sleeps after a few seconds
- [ ] Time is right after a sync; still right the next morning
- [ ] Screen dims when the light sensor is covered
- [ ] Vibrates on presses
- [ ] Charges from the left socket (charger light visible through the case) and runs with nothing plugged in
- [ ] Watch Studio connects over USB (right socket) and over Bluetooth (both buttons, 2 s)
- [ ] Each pack this teacher is getting works: sensor screens show numbers; the tuner follows a hummed note

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Nothing at all on battery, fine on USB | D1 backwards, or the charger board's protection has tripped — plug the charger in for a second to reset it |
| Whole display dark, motor works | R17 pulling the display off is normal until the firmware starts; if it stays dark, check the wire from GPIO20 to pin 13 of both chips |
| One segment missing on every digit | That segment's resistor (R1–R8) or a joint on U2 |
| One digit missing | That digit's transistor (Q1–Q4) or its 1 kΩ resistor |
| Digits ghost into each other | A transistor in backwards (check E-B-C) |
| Time resets | DS3231 not detected (`"rtc":false`) — check its four wires and its coin cell |
| Battery screen reads far off | R18 / R19 values swapped with something else; both must be 100 kΩ |
| Will not upload | Hold BOOT, tap RST, release BOOT; use a data cable, not a charge-only one |
| Uploads, then "Sketch too big" | Partition Scheme is not set to Minimal SPIFFS |
| Watch seems dead after a bad setting | Connect by USB and send `{"cmd":"factory_reset"}` |
