# Parts list

Quantities are for **one watch**. Everything is through-hole and hand-solderable. The reference designators (R1, U2…) match the schematic and the board's printing; the authority is [`hardware/scripts/design.py`](../hardware/scripts/design.py) — if this list and that file ever disagree, the file is right.

Buy a few spares of the cheap parts: resistors and transistors come in strips anyway.

## On the board

| Ref | Qty | Part | Notes |
|---|---|---|---|
| U1 | 1 | ESP32-C3 SuperMini | The processor board, USB-C. Soldered to the **back** of the PCB, USB-C towards the right edge. |
| J5 + screen | 1 | 1.3" IPS colour screen, ST7789, 240 × 240, the common **7-pin** module (GND VCC SCL SDA RES DC BLK) | About 27.8 × 39.2 mm. Its own pin header solders straight into J5. It sits 4.5 mm up on the printed `screen_stand.stl`. Check the pin order printed on the module matches before soldering. |
| Q1, Q3, Q5 | 3 | NPN transistor 2N2222A, TO-92, pins E-B-C | Q1 switches the screen's power, Q3 the party LED, Q5 the motor. Check the pin order of what you buy: flat side facing you, left to right, must be emitter, base, collector. |
| Q2, Q4 | 2 | PNP transistor 2N3906, TO-92, pins E-B-C | High-side switches for the screen and the party LED. |
| D1 | 1 | 1N5819 Schottky diode | Battery → processor board |
| D2 | 1 | 1N4148 diode | Protects Q5 from the motor |
| D3 | 1 | WS2812D-F5-V6, 5 mm addressable RGB LED, 4 legs | The party mode LED under the dome. One data wire sets any colour. |
| R1, R4, R22, R23 | 4 | 4.7 kΩ resistor, ¼ W | R1, R4: bases of Q1 and Q3. R22, R23: I²C pull-ups |
| R2, R5, R13 | 3 | 1 kΩ | Bases of Q2, Q4 and Q5 |
| R3, R6, R8, R20 | 4 | 10 kΩ | R3, R6 keep Q2 and Q4 off; R8 screen reset; R20 light sensor divider |
| R7 | 1 | 330 Ω | LED data line |
| R9, R10, R18, R19 | 4 | 100 kΩ | R9, R10 keep the switches and motor off while the processor boots; R18, R19 battery measurement |
| R21 | 1 | Photoresistor (LDR) GL5528 | Light sensor |
| C1–C5 | 5 | 100 nF ceramic disc capacitor, 2.5 mm pitch | C1 and C2 stand **on edge** next to the screen stand, as drawn on the board. |
| SW1, SW2 | 2 | 6 × 6 mm tactile switch, **13 mm tall** | MODE and SET. The height matters: the stem has to reach through the lid. |
| J4 | 1 | 2×3 female pin socket, 2.54 mm, **right-angle** | Accessory socket. It points out through the left side of the case, next to the charging port. |
| — | 1 | Watch V1 PCB, 58 × 44 mm | See [ORDERING.md](ORDERING.md) |

All 16 resistors lie flat on the board, under the screen.

J1, J2 and J3 on the board are rows of solder pads for wires, not connectors to buy. J5 is the row of holes the screen's own header goes into.

## Off the board, wired to it

| Qty | Part | Connects to | Notes |
|---|---|---|---|
| 1 | Li-Po cell, 3.7 V, about 100 mAh, **25 × 12 × 5 mm or smaller**, **with protection circuit** | Charger board B+ / B−, through the battery plug | Size "501225". It lives in a closed battery bay at the bottom of the case, 25.5 × 12.6 × 5.6 mm inside. Measure before printing: a cell more than 12.6 mm wide (such as a 551521) does not fit. |
| 1 | 2-pin 1.25 mm plug and socket pair on short wires (Molex PicoBlade style, sold as "JST 1.25" or "MX1.25" pigtails) | Cell leads to charger B+ / B− | Makes the cell swappable with no soldering. Plugged together the pair is about 4.3 × 3.3 mm across and lies in a 4.6 × 13 × 3.6 mm space on the floor beside the charger. Many small cells come with the plug half already on their leads. |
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
| 1 | Printed LED dome | `led_dome.stl` (clear or translucent white, the half-hexagon party mode dome; it snaps on from outside). `led_spacer.stl` is no longer needed: the LED sits flat on the board |
| 1 | Printed screen stand | `screen_stand.stl`, any colour. Holds the screen 4.5 mm above the board, over the resistors. |
| 1 | Printed battery cover | `battery_cover.stl`. Closes the battery bay so no pin can touch the cell. |
| 4 | M2 × 16 mm pan-head screws | Self-tap into the lid; or M2 heat-set inserts and `screw_tap_d = 3.2` |
| 1 | 22 mm one-piece strap (NATO or hook-and-loop) | Threads through both lugs |

## What one watch costs (prices checked 14 to 16 December 2026)

Every line of the lists above, priced. Every price links to the page it came from, with the date I read it. Thai shop prices (mcucity, Cybertice, O.R. Technology) were read from each shop's own product page. LCSC prices are LCSC's lowest listed price; the copy of LCSC's page I could read may be a few weeks older than the date shown, so check before ordering. The board, case and post prices are quotes I got on those dates from JLCPCB and JLC3DP, before tax; the quote links open the empty quote form, where uploading the Gerber zip or the case STL files gives the same quote. "Estimate" means no checked source. US dollars are converted at ฿34.02. The same prices are in [`bom_prices.csv`](bom_prices.csv); run `python3 tools/bom_cost.py` to add them up again after changing one.

| Part | Qty | Each | Line | Source | Checked | Notes |
|---|---|---|---|---|---|---|
| ESP32-C3 SuperMini | 1 | ฿80 | ฿80 | [mcucity 4437](https://www.mcucity.com/product/4437) | 14 Dec | In stock |
| 1.3" colour screen, ST7789, 240 × 240, 7-pin | 1 | ฿180 | ฿180 | [Cybertice 2517](https://www.cybertice.com/product/2517/tft-display-ips-1-3-inch-7p-spi-hd-65k-full-color-lcd-module-st7789-for-arduino) | 16 Dec | In stock. Its spec list says "10Pin" but the title and pictures say 7 pins: check before buying |
| 2N2222A NPN transistor, TO-92, E-B-C | 3 | $0.016 | ฿1.59 | [LCSC C358533](https://www.lcsc.com/product-detail/C358533.html) | 14 Dec | Out of stock at LCSC; mcucity 2N2222 ฿0.75 |
| 1N4148 | 1 | $0.004 | ฿0.12 | [LCSC C14516](https://www.lcsc.com/product-detail/C14516.html) | 14 Dec |  |
| 1N5819 | 1 | $0.037 | ฿1.25 | [LCSC C2474](https://www.lcsc.com/product-detail/C2474.html) | 14 Dec | Sold in 20s |
| 2N3906 PNP transistor, TO-92, E-B-C | 2 | $0.017 | ฿1.14 | [LCSC C118539](https://www.lcsc.com/product-detail/C118539.html) | 16 Dec | In stock (LCSC page copy dated 9 Nov) |
| WS2812D-F5-V6 addressable LED, 5 mm | 1 | $0.18 | ฿6.24 | LCSC C55629711 | 28 Dec | 5,685 in stock (LCSC, through OEMsTrade). Same pins as the WS2812D-F5 it replaces (1 DOUT, 2 VDD, 3 GND, 4 DIN, Worldsemi V6 datasheet) and works from 3.3 V, so it is happy on the battery. The WS2812D-F5 is out of stock at LCSC and TME. No Thai shop I checked sells a 5 mm addressable LED. |
| Resistors, ¼ W, all values | 16 | $0.0075 | ฿4.08 | [LCSC C410657](https://www.lcsc.com/product-detail/C410657.html) | 14 Dec | 220 Ω listing; other values cost the same |
| 100 nF ceramic capacitor | 5 | $0.0095 | ฿1.62 | [LCSC C254094](https://www.lcsc.com/product-detail/C254094.html) | 14 Dec | That listing is 5.08 mm pitch: pick its 2.5 mm twin |
| Tactile switch 6 × 6 mm, 13 mm tall | 2 | $0.03 | ฿2 | [LCSC C7528719](https://www.lcsc.com/product-detail/C7528719.html) | 14 Dec | Sold in 5s. mcucity stops at 11 mm |
| GL5528 photoresistor | 1 | $0.023 | ฿0.77 | [LCSC C10081](https://www.lcsc.com/product-detail/C10081.html) | 14 Dec |  |
| 2×3 female socket, right-angle | 1 | $0.09 | ฿3.10 | [LCSC C2897423](https://www.lcsc.com/product-detail/C2897423.html) | 16 Dec | Through hole, right angle; 7458 in stock |
| Watch V1 PCB | ⅕ of 5 | $4.00 for 5 | ฿27 | [JLCPCB quote](https://cart.jlcpcb.com/quote) | 13 Dec | PCBWay is $5 for 5 |
| Li-Po 100 mAh 501225 with protection | 1 | ฿50 | ฿50 | [Cybertice 3018](https://www.cybertice.com/product/3018) | 15 Dec | In stock; the listing says it has a protection circuit. Fits the battery bay |
| 1.25 mm 2-pin plug and socket pair | 1 | about ฿40 | ฿40 | [The Pi Hut, Adafruit 4720](https://www.thepihut.com/products/adafruit-1-25mm-pitch-2-pin-cable-matching-pair-40cm-long) | 17 Dec | £0.90 there, in stock; converted roughly. Thai shops sell the same "JST 1.25 2 pin" pairs, price not checked |
| TP4056 USB-C charger board with protection | 1 | ฿8 | ฿8 | [mcucity 4203](https://www.mcucity.com/product/4203) | 14 Dec | In stock |
| 12 kΩ 0805 resistor for the charger | 1 | about ฿1 | ฿1 | Estimate | — |  |
| DS3231 clock module (optional) | 1 | ฿70 | ฿70 | [mcucity 2741](https://www.mcucity.com/product/2741) | 14 Dec | In stock. The repo notes said ฿55 |
| Coin vibration motor, 1027 | 1 | ฿35 | ฿35 | [O.R. Technology AC119](https://www.ortech-online.com/product/1223) | 14 Dec | Flash-sale price |
| Wire and foam tape | — | about ฿10 | ฿10 | Estimate | — |  |
| Base and lid, clear resin (JLC3DP 8001 transparent, clear-coat finish) | 1 set | $7.73 | ฿263 | [JLC3DP quote](https://jlc3dp.com/3d-printing-quote) | 17 Dec | Base $5.19, lid $2.54, for the current case files. White 9600 resin is $1.64 for both |
| Battery cover, LED dome, screen stand, same clear resin | 3 | $1.97 | ฿201 | [JLC3DP quote](https://jlc3dp.com/3d-printing-quote) | 17 Dec | $1.97 is JLC3DP's smallest price for one clear part. Clear resin takes 5 days to build (4 days for $21.46 in total) |
| LED spacer | 0 | — | — | Not needed | 20 Dec | With the snap-on dome (December 2026) the LED sits flat on the board, so the spacer is left out |
| M2 × 16 mm screws | 4 | about ฿2.50 | ฿10 | Estimate | — |  |
| 22 mm strap | 1 | about ฿25 | ฿25 | Estimate from [COSTS.md](COSTS.md) | — |  |
| Slow post to Thailand, case parcel | 1 | $1.50 | ฿51 | [JLC3DP quote](https://jlc3dp.com/3d-printing-quote) | 17 Dec | Economical Global Direct, 7–9 business days |
| Slow post to Thailand, board parcel | 1 | $1.50 | ฿51 | [JLCPCB quote](https://cart.jlcpcb.com/quote) | 13 Dec | Same service |
| 7 % Thai VAT on the imported parcels |  |  | ฿43 | Thai Revenue Department rule | — | Charged on every parcel since 1 January 2026 |

| Group | Total |
|---|---|
| Parts on the board | ฿306 |
| Parts wired to it | ฿214 |
| Case, screws and strap | ฿499 |
| Post and VAT | ฿145 |
| **One watch** | **about ฿1,164 ($34.20)** |
| **Cash for the first watch** (you pay for all 5 boards) | **about ฿1,280** |

Cheaper for a batch: print the case yourself in PETG (about ฿10 instead of ฿464), or order it in white 9600 resin ($2.60 for the same five parts), skip the DS3231 (−฿70), and share one board parcel between many watches. [COSTS.md › Getting a whole watch to ฿300](COSTS.md#getting-a-whole-watch-to-300) has the full plan.

**Having the board soldered at the factory.** On 17 December 2026 PCBWay's quote for the colour-screen board (58 × 44 mm, 2 layers, 15 kinds of part, 33 through-hole parts on both sides (the right count is 34; the $29 promotion price is the same), no surface-mount parts), with one board soldered, five bare boards and DHL post to Thailand (3–5 business days), was **$34.00**: $5 for the boards and $29 for the soldering (a promotion; the normal price shown was $208.95). The $28.84 DHL charge was cancelled out by a discount. PCBWay buys the parts and bills them separately after it reviews the order; the board's own parts cost about ฿100 at shop prices, so expect a few dollars more. The quote page gives no soldering time; PCBWay confirms it after the review. Customs duty and VAT are extra. The screen is easiest to solder yourself after the board arrives. The wired-on parts, case and strap are still bought separately. The full cost of a first watch, soldered at PCBWay or bare, is in [ORDER_NOW.md](ORDER_NOW.md); the parts list PCBWay needs is [`hardware/fab/watch_v1_bom_pcbway.csv`](../hardware/fab/watch_v1_bom_pcbway.csv).

## Packs (optional, per teacher)

| Pack | Parts | For |
|---|---|---|
| Environment | BME280 3.3 V I²C breakout, 2×3 male header, perfboard scrap | Temperature, humidity, pressure, logging |
| Sound | MAX4466 microphone amplifier board, 2×3 male header, perfboard scrap | Tuner |
| Screen | Not needed any more: the watch now has its own colour screen. The firmware still drives an SSD1306 OLED on J4 for someone who builds one outside the case, but there is no room for it on the lid. | |

Wiring is in [ADDONS.md](ADDONS.md). What each pack costs: [COSTS.md](COSTS.md).

## Tools and consumables

Soldering iron with a fine tip, solder, flush cutters, tweezers, multimeter, USB-C **data** cable, small Phillips screwdriver, a little double-sided foam tape for the battery and charger board.

## Prototyping without the PCB

The whole circuit fits on a breadboard using the same parts and the pin table at the top of [`firmware/watch_v1/config.h`](../firmware/watch_v1/config.h). It is worth building one on a breadboard first to prove the firmware before the boards arrive.
