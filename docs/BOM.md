# Parts list

Quantities are for **one watch**. Everything is through-hole and hand-solderable. The reference designators (R1, U2…) match the schematic and the board's printing; the authority is [`hardware/scripts/design.py`](../hardware/scripts/design.py) — if this list and that file ever disagree, the file is right.

Buy a few spares of the cheap parts: resistors and transistors come in strips anyway.

## On the board

| Ref | Qty | Part | Notes |
|---|---|---|---|
| U1 | 1 | ESP32-C3 SuperMini | The processor board, USB-C. Soldered to the **back** of the PCB, USB-C towards the right edge. |
| U2, U3 | 2 | 74HC595 shift register, DIP-16 | Must be the **HC** family (works at 3.3 V). Back of the board. |
| DS1 | 1 | 0.56" 4-digit 7-segment display, **common cathode**, 12 pins | 5643AS / 5641AS / CC56-12. Check "common cathode" — the common-anode twin (5643BS) will not light. |
| Q1–Q5 | 5 | NPN transistor, TO-92, pins E-B-C | PN2222A / 2N2222A (TO-92) / 2N3904. Check the pin order of what you buy: flat side facing you, left to right, must be emitter, base, collector. BC547 is C-B-E and would go in backwards. |
| D1 | 1 | 1N5819 Schottky diode | Battery → processor board |
| D2 | 1 | 1N4148 diode | Protects Q5 from the motor |
| D3 | 1 | 5 mm RGB LED, **common cathode**, 4 legs | Leg order red, cathode (longest), green, blue |
| R1–R8, R14 | 9 | 220 Ω resistor, ¼ W | Display segments, red LED |
| R9–R13 | 5 | 1 kΩ | Transistor bases |
| R15, R16 | 2 | 100 Ω | Green and blue LED |
| R17, R20 | 2 | 10 kΩ | Display-off-at-boot pull-up; light sensor divider |
| R18, R19 | 2 | 100 kΩ | Battery measurement |
| R22, R23 | 2 | 4.7 kΩ | I²C pull-ups |
| R21 | 1 | Photoresistor (LDR) GL5528 | Light sensor |
| C1–C4 | 4 | 100 nF ceramic capacitor, 2.5 mm pitch | |
| SW1, SW2 | 2 | 6 × 6 mm tactile switch, **13 mm tall** | The height matters: the stem has to reach through the lid |
| J4 | 1 | 2×3 female pin socket, 2.54 mm, 8.5 mm tall | Accessory socket |
| — | 1 | Watch V1 PCB, 58 × 44 mm | See [ORDERING.md](ORDERING.md) |

Resistors stand upright (one leg folded over) to save space.

J1, J2 and J3 on the board are rows of solder pads for wires, not connectors to buy.

## Off the board, wired to it

| Qty | Part | Connects to | Notes |
|---|---|---|---|
| 1 | Li-Po cell, 3.7 V, about 100 mAh, **25 × 12 × 5 mm or smaller**, **with protection circuit** | Charger board B+ / B− | Size "501225". It lives in a closed battery bay at the bottom of the case, 25.5 × 12.6 × 5.6 mm inside. Measure before printing: a cell more than 12.6 mm wide (such as a 551521) does not fit. |
| 1 | TP4056 charger board **with protection** (the kind with six pads: IN+, IN−, B+, B−, OUT+, OUT−) | J2: GND, BAT, CHG | Its own USB socket is the watch's charging port. USB-C boards are about 28 × 17.5 mm, micro-USB ones 26 × 17 mm — set `charger` in the enclosure file to match. |
| 1 | 12 kΩ resistor, **0805 surface-mount** (or see note) | Replaces the charger board's R<sub>PROG</sub> | **Required.** The board ships set for 1000 mA, far too much for a 100 mAh cell. 12 kΩ gives about 100 mA, the most a 100 mAh cell should take; 20 kΩ gives about 60 mA if you want slower, gentler charging. |
| 1 | DS3231 real-time-clock module, small type ("DS3231 for Raspberry Pi", about 14 × 14 mm) | J1: 3V3, SDA, SCL, GND | Optional but recommended: without it the watch must re-sync over Wi-Fi every 3 hours to stay accurate. |
| 1 | Coin vibration motor, 10 mm, 3 V | J3: +, − | |
| — | Thin stranded wire | | |

About the charge-current resistor: on the TP4056 board, find the small resistor marked `122` (1.2 kΩ) next to the chip, remove it and fit 12 kΩ (`123`). Charge current = 1200 ÷ kΩ, in mA: 12 kΩ → 100 mA, 15 kΩ → 80 mA. Charging a small cell at the board's default rate overheats it — do not skip this.

## Case and strap

| Qty | Part | Notes |
|---|---|---|
| 1 | Printed base and lid | Clear PETG or clear resin — [ORDERING.md](ORDERING.md) |
| 1 | Printed LED dome and LED spacer | `led_dome.stl` (clear or translucent white) and `led_spacer.stl` (any colour); a few grams together |
| 4 | M2 × 16 mm pan-head screws | Self-tap into the lid; or M2 heat-set inserts and `screw_tap_d = 3.2` |
| 1 | 22 mm one-piece strap (NATO or hook-and-loop) | Threads through both lugs |

## What one watch costs (prices checked 14 December 2026)

Every line of the lists above, priced. Every price links to the page it came from, with the date I read it. Thai shop prices (mcucity, Cybertice, O.R. Technology) were read from each shop's own product page. LCSC prices are LCSC's lowest listed price; the copy of LCSC's page I could read may be a few weeks older than the date shown, so check before ordering. The board, case and post prices are quotes I got on those dates from JLCPCB and JLC3DP, before tax; the quote links open the empty quote form, where uploading the Gerber zip or the case STL files gives the same quote. "Estimate" means no checked source. US dollars are converted at ฿34.02. The same prices are in [`bom_prices.csv`](bom_prices.csv); run `python3 tools/bom_cost.py` to add them up again after changing one.

| Part | Qty | Each | Line | Source | Checked | Notes |
|---|---|---|---|---|---|---|
| ESP32-C3 SuperMini | 1 | ฿80 | ฿80 | [mcucity 4437](https://www.mcucity.com/product/4437) | 14 Dec | In stock |
| 74HC595, DIP-16 | 2 | $0.30 | ฿20 | [LCSC C669328](https://www.lcsc.com/product-detail/C669328.html) | 14 Dec | Out of stock at LCSC; mcucity SN74HC595 ฿3 |
| 0.56" 4-digit display, common cathode | 1 | $0.63 | ฿22 | [LCSC C10709](https://www.lcsc.com/product-detail/C10709.html) | 14 Dec | FJ5461AH. mcucity 5641AS ฿12, sold out. Check pinout matches 5643AS |
| NPN transistor, TO-92, E-B-C | 5 | $0.016 | ฿3 | [LCSC C358533](https://www.lcsc.com/product-detail/C358533.html) | 14 Dec | Out of stock at LCSC; mcucity 2N2222 ฿0.75 |
| 1N4148 | 1 | $0.004 | ฿0.12 | [LCSC C14516](https://www.lcsc.com/product-detail/C14516.html) | 14 Dec |  |
| 1N5819 | 1 | $0.037 | ฿1.25 | [LCSC C2474](https://www.lcsc.com/product-detail/C2474.html) | 14 Dec | Sold in 20s |
| 5 mm RGB LED, common cathode | 1 | $0.07 | ฿2.45 | [LCSC C2837020](https://www.lcsc.com/product-detail/C2837020.html) | 14 Dec | mcucity ฿2.50 |
| Resistors, ¼ W, all values | 22 | $0.0075 | ฿5.61 | [LCSC C410657](https://www.lcsc.com/product-detail/C410657.html) | 14 Dec | 220 Ω listing; other values cost the same |
| 100 nF ceramic capacitor | 4 | $0.0095 | ฿1.29 | [LCSC C254094](https://www.lcsc.com/product-detail/C254094.html) | 14 Dec | That listing is 5.08 mm pitch: pick its 2.5 mm twin |
| Tactile switch 6 × 6 mm, 13 mm tall | 2 | $0.03 | ฿2 | [LCSC C7528719](https://www.lcsc.com/product-detail/C7528719.html) | 14 Dec | Sold in 5s. mcucity stops at 11 mm |
| GL5528 photoresistor | 1 | $0.023 | ฿0.77 | [LCSC C10081](https://www.lcsc.com/product-detail/C10081.html) | 14 Dec |  |
| 2×3 female socket, 8.5 mm | 1 | $0.09 | ฿3.10 | [LCSC C2897423](https://www.lcsc.com/product-detail/C2897423.html) | 14 Dec |  |
| Watch V1 PCB | ⅕ of 5 | $4.00 for 5 | ฿27 | [JLCPCB quote](https://cart.jlcpcb.com/quote) | 13 Dec | PCBWay is $5 for 5 |
| Li-Po 100 mAh 501225 with protection | 1 | ฿50 | ฿50 | [Cybertice 3018](https://www.cybertice.com/product/3018) | 15 Dec | In stock; the listing says it has a protection circuit. Fits the battery bay |
| TP4056 USB-C charger board with protection | 1 | ฿8 | ฿8 | [mcucity 4203](https://www.mcucity.com/product/4203) | 14 Dec | In stock |
| 12 kΩ 0805 resistor for the charger | 1 | about ฿1 | ฿1 | Estimate | — |  |
| DS3231 clock module (optional) | 1 | ฿70 | ฿70 | [mcucity 2741](https://www.mcucity.com/product/2741) | 14 Dec | In stock. The repo notes said ฿55 |
| Coin vibration motor, 1027 | 1 | ฿35 | ฿35 | [O.R. Technology AC119](https://www.ortech-online.com/product/1223) | 14 Dec | Flash-sale price |
| Wire and foam tape | — | about ฿10 | ฿10 | Estimate | — |  |
| Base and lid, clear resin (JLC3DP 8001, clear-coat finish) | 1 set | $7.51 | ฿255 | [JLC3DP quote](https://jlc3dp.com/3d-printing-quote) | 14 Dec | Base $5.10, lid $2.41. White 9600 resin is $1.58 for both |
| LED dome and spacer | 1 set | — | — | Not priced | — | A few grams; add to the same upload |
| M2 × 16 mm screws | 4 | about ฿2.50 | ฿10 | Estimate | — |  |
| 22 mm strap | 1 | about ฿25 | ฿25 | Estimate from [COSTS.md](COSTS.md) | — |  |
| Slow post to Thailand, case parcel | 1 | $1.50 | ฿51 | [JLC3DP quote](https://jlc3dp.com/3d-printing-quote) | 14 Dec | Economical Global Direct, 7–9 business days |
| Slow post to Thailand, board parcel | 1 | $1.50 | ฿51 | [JLCPCB quote](https://cart.jlcpcb.com/quote) | 13 Dec | Same service |
| 7 % Thai VAT on the imported parcels |  |  | ฿31 | Thai Revenue Department rule | — | Charged on every parcel since 1 January 2026 |

| Group | Total |
|---|---|
| Parts on the board | ฿168 |
| Parts wired to it | ฿174 |
| Case, screws and strap | ฿290 |
| Post and VAT | ฿133 |
| **One watch** | **about ฿766 ($22.51)** |
| **Cash for the first watch** (you pay for all 5 boards) | **about ฿882** |

Cheaper for a batch: print the case yourself in PETG (about ฿10 instead of ฿255), skip the DS3231 (−฿70), and share one board parcel between many watches. [COSTS.md › Getting a whole watch to ฿300](COSTS.md#getting-a-whole-watch-to-300) has the full plan.

**Having the board soldered at the factory.** On 14 December 2026 PCBWay's quote for one board soldered on both sides (17 kinds of part, 42 through-hole parts), five bare boards and DHL shipping was $34.00: $5 for the boards, $29 for the soldering (a promotion; the normal price shown was $214.78), and the shipping cancelled out by a discount. PCBWay buys the parts and bills them separately after reviewing the order; at the LCSC prices above they are worth about $4.15. The wired-on parts, case and strap are still bought separately.

## Packs (optional, per teacher)

| Pack | Parts | For |
|---|---|---|
| Environment | BME280 3.3 V I²C breakout, 2×3 male header, perfboard scrap | Temperature, humidity, pressure, logging |
| Sound | MAX4466 microphone amplifier board, 2×3 male header, perfboard scrap | Tuner |
| Screen | SSD1306 I²C OLED (0.91" 128×32 is the default) soldered by its own pins onto a Screen Pack strip, with a 2×3 male header, held on the lid by the printed `screen_clip.stl`; or a Qwiic OLED on a Pack Base's Qwiic socket | The current screen in words and pictures: full date, weather, messages, teacher-designed screens ([OLED_SCREENS.md](OLED_SCREENS.md)) |

Wiring is in [ADDONS.md](ADDONS.md). What each pack costs: [COSTS.md](COSTS.md).

## Tools and consumables

Soldering iron with a fine tip, solder, flush cutters, tweezers, multimeter, USB-C **data** cable, small Phillips screwdriver, a little double-sided foam tape for the battery and charger board.

## Prototyping without the PCB

The whole circuit fits on a breadboard using the same parts and the pin table at the top of [`firmware/watch_v1/config.h`](../firmware/watch_v1/config.h). It is worth building one on a breadboard first to prove the firmware before the boards arrive.
