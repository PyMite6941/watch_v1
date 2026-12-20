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
2. The cell plugs in, so it can be swapped later without soldering. Solder the **socket** half of the 1.25 mm 2-pin pair to **B+** and **B−**, with about 25 mm of wire. Fit the **plug** half to the cell's leads, if it doesn't come with one, and cover each joint with heat-shrink. Before you plug in, check with a multimeter that the cell's red wire meets the socket wire that goes to B+. Reversing a lithium cell destroys the board and can start a fire.
3. Plug a USB charger into the board: its "charging" light comes on, then the "full" light when done. With a multimeter, OUT+ to OUT− reads 3.7–4.2 V.

## 2. Flash and test the processor board on its own

Easier to do before it is soldered down.

1. Install [Arduino IDE 2](https://www.arduino.cc/en/software). In *Boards Manager* install **esp32 by Espressif Systems** (version 3.x; version 4 changed the Bluetooth library and will not build this firmware yet). In *Library Manager* install **ArduinoJson** (version 7), **Adafruit ST7735 and ST7789 Library** (for the 1.3" colour screen; it asks to add **Adafruit GFX** too: say yes) and **Adafruit SSD1306** (for the optional OLED screen pack).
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
| 2 | Front | Resistors (16 of them, in rows in the middle) | Lying **flat** against the board, not standing: the screen sits 4.5 mm above them. Values are in [BOM.md](BOM.md); read the bands or measure each one. |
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
2. Print `led_dome.stl`, `led_spacer.stl` and `screen_stand.stl` (the spacer and stand on their flat side; the dome upside down on its flat top, fingers pointing up; print the dome in clear or translucent white, 0.12–0.16 mm layers so the facets come out crisp). Print `base.stl` as it is and `lid.stl` as it is (already flipped so the outer face is on the bed). For a personal case, use a patterned lid (`lid_honeycomb.stl`, `lid_binary.stl`, `lid_staff.stl`, `lid_sine.stl`) or set *Personal touches* in `enclosure.scad` (lid pattern, text under the base) and export your own; see [`kits/`](../kits/README.md). 0.2 mm layers, 3 walls, no supports. In clear PETG, print slow and hot with the fan low for the best transparency.
3. Before anything goes in the case, check these sizes, because the fit check in [`enclosure/FIT_CHECK.md`](../enclosure/FIT_CHECK.md) found these are the tight spots:
   - **Battery:** with its protection board and foam tape on, the cell must be no bigger than 25.5 × 12.6 × 5.2 mm. Measure it; a listing that says "50 mm thick" means 5 mm.
   - **Clock module (DS3231):** unsolder or cut off its 5-pin socket, so it is about 4 mm thick. Stick it flat on the floor with foam tape, coin cell up, in the top-left corner under J1.
   - **Motor:** stick it flat on the floor under the SuperMini, below the middle of the right half of the board, clear of the charger and the battery bay.
   - **Screen window:** measure where the lit area sits on your screen module. If its centre is not about 13.9 mm from the module's left edge and 22.2 mm from its pin edge, set `display_center` in `enclosure.scad` and export the lid again. With a clear lid this only moves the frame round the picture.
   Then trim every leg on the underside of the PCB flush with the solder joints: a long leg is the thing most likely to poke the battery. Trim Q5's legs short too, because they end next to the SuperMini's header. Put a strip of foam tape on the cell. Drop it into the battery bay (the low box at the top right of the floor), with its wires running out through the notch at the bottom corner of its left-hand wall. Run the wires down past the bay and plug them into the charger's socket wires. Lay the joined plug flat on the floor between the bay and the motor, just right of the charger board, against its low rail. Press the battery cover (`battery_cover.stl`) into the top of the box, pillars up. Then lay the charger board on the floor between its two rails, USB socket in the lower opening of the left wall; a square of foam tape holds it. The cell is now boxed in on every side: floor under it, walls round it, and 1.6 mm of cover over it. Once the PCB is screwed on, the cover's two pillars stop just under the board, so the cover cannot lift out.
4. Lower the PCB onto the four posts, wires tucked along the floor, not over the battery cover. J4's opening lines up with the upper opening in the left wall.
5. Lid on: the LED stands up inside the hexagonal hole; buttons and light sensor line up with their holes, and the screen shows through its window.
6. Four M2 × 16 screws from underneath. Snug only; the plastic strips easily.
7. Snap the LED dome on from the outside: line its two fingers up with the left and right flats of the hexagonal hole and push straight down until it clicks (about 7 N, a firm thumb press). Its foot then sits flat on the lid, so pressing on the dome pushes on the lid, not on the LED. To take it off, put a fingernail or a coin in the small notch beside the dome's right foot and lift (about 15 N). Hold SET on the clock page for party mode: the dome walks smoothly through the rainbow.
8. Thread the strap through both lugs.

## Changing the battery

The cell is not soldered in, so when it stops holding a charge you can fit a new one with a screwdriver:

1. Take out the four screws from underneath and lift the lid off.
2. Lift the board out. It stays joined to the floor parts by its wires, so tip it to one side.
3. Unplug the cell from the 2-pin plug next to the charger board.
4. Press the battery cover off with a fingernail (it has no screws), and lift the cell out by its foam tape.
5. Put the new cell in, wires through the notch, then press the cover back on and plug it in.
6. Board back on the posts, lid on, four screws.

Use the same size of cell, 25 × 12 × 5 mm ("501225") with a protection circuit, and check its plug's red wire lines up with B+ before you plug it in. Some cells are sold with the plug wired the other way round.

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
| Screen stays dark, motor works | The screen's power switch: Q1 (NPN) and Q2 (PNP, a 2N3906) the right way round, and R1, R2, R3. GPIO21 must go high when the watch wakes |
| Screen lights but shows nothing, or garbage | J5 joints, or the module's pin order is not GND, VCC, SCL, SDA, RES, DC, BLK. Check R8 and C1 on the reset pin |
| Colours look wrong (red and blue swapped, or a shifted picture) | A different screen driver. Try `TFT_ROTATION` in `config.h`; a module sold as 240 × 240 ST7789 should work as it is |
| Party LED stays dark | Q3 (NPN) and Q4 (PNP) the right way round, R4, R5, R6, and R7 on its data pin. The LED's flat side must match the outline |
| Party LED flickers or shows the wrong colour on a low battery | Normal below about 3.6 V: the LED runs straight from the cell. Charge it |
| Time resets | DS3231 not detected (`"rtc":false`) — check its four wires and its coin cell |
| Battery screen reads far off | R18 / R19 values swapped with something else; both must be 100 kΩ |
| Will not upload | Hold BOOT, tap RST, release BOOT; use a data cable, not a charge-only one |
| Uploads, then "Sketch too big" | Partition Scheme is not set to Minimal SPIFFS |
| Watch seems dead after a bad setting | Connect by USB and send `{"cmd":"factory_reset"}` |
