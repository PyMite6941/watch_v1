# Ordering the first test watch (December 2026)

The fastest way to get one watch built and tested, and what it costs with a factory-soldered board or a bare board you solder yourself. Prices are from quotes on 13 and 17 December 2026; on 19 December PCBWay's home page still showed the $29 assembly promotion and $5 boards. Check the live quote before paying.

## What it costs

US dollars converted at 34.02 baht.

| Part of the cost | Bare board (you solder) | Soldered board (PCBWay) |
|---|---|---|
| Clear case, JLC3DP, standard 5-day build + slow post ($13.64 + $1.50) | 515 baht | 515 baht |
| Parts bought in Thailand (list below) | 429 baht | 429 baht |
| Boards: JLCPCB 5 bare boards + slow post ($4 + $1.50, 13 Dec) | 187 baht | - |
| Boards: PCBWay 5 boards + 1 soldered + DHL ($34, 17 Dec) | - | 1,157 baht |
| Parts that go on the board: SuperMini 80 baht + small parts about 100 baht (estimate) | 180 baht | in PCBWay's parts bill |
| 7% Thai VAT on the parcels | 49 baht | 117 baht |
| **Total** | **about 1,360 baht** | **about 2,220 baht + PCBWay's parts bill** |

PCBWay bills the parts after it reviews the order; that bill is not known yet.

Fastest case (4-day build + UPS, $21.46 + $9) adds about 557 baht with VAT, to either column.

Bare board notes:
- You need a soldering iron, solder and about 1 to 2 hours.
- Three parts are hard to find in Thai shops: the 13 mm tall buttons, the 5 mm WS2812D-F5 party LED
  and the right-angle 2x3 socket. They come from LCSC or a similar shop with its own shipping,
  which is not counted above.

Soldered board notes:
- You still solder the screen's 7-pin header and the wired parts (battery, charger, clock, motor).
- PCBWay's DHL takes 3 to 5 business days; its slow board post would be cheaper but slower.

## How to order

Prices are from quotes on 17 Dec 2026 and can change.

### 1. Clear case at JLC3DP (jlc3dp.com, 3D printing quote)
1. Upload the 5 case STL files: base.stl, lid.stl, battery_cover.stl, led_dome.stl, screen_stand.stl.
   (The LED spacer is too small for JLC3DP. Make it by hand or print it locally.)
2. For every part pick: Material Resin, 8001 Transparent. Surface finish: Oil Spraying (the clear finish).
3. Product description, if it asks: Plastic Enclosure.
4. Fastest: pick the 4-day expedited build. On 17 Dec that made the 5 parts $21.46 instead of $13.64 (5 days).
5. Shipping to Thailand, on 17 Dec (about 0.16 kg):
   - Economical Global Direct Line $1.50, 7 to 9 business days
   - UPS $9.00, 3 to 4 business days
   - DHL $23.00, 1 to 3 business days
   UPS is the best value if you want it quickly.

### 2. Soldered board at PCBWay (pcbway.com, PCB Assembly quote)
1. Assembly: Turnkey, Single pieces, Both sides, Quantity 1.
2. Unique parts 15, SMD parts 0, BGA 0, Through-hole parts 34.
   (My 17 Dec quote used 33; the right count is 34. The price shown was a $29 promotion either way.)
3. PCB: 58 x 44 mm, 2 layers, quantity 5, 1.6 mm, any colour. Upload board/watch_v1_gerbers.zip.
   Pick the 24-hour board build for speed.
4. When it asks for the BOM, upload `hardware/fab/watch_v1_bom_pcbway.csv`.
   PCBWay then prices the parts and bills them after review.
5. DHL was included on 17 Dec (3 to 5 business days). Total shown: $34.00 plus parts.
6. In the order notes, ask them to leave D3 (the party LED) off if they can't get it, so it doesn't hold up the order.
   It was out of stock at the big part shops on 16 Dec. You can solder it yourself later.

### 3. Parts you buy in Thailand while you wait
The screen, battery, battery plug, charger board, clock module, motor, screws and strap.
The list with shops and prices is below.

### Sponsorship
PCBWay sponsors each student once. Apply with the gift batch and pay for the test watch yourself. See [SPONSORSHIP.md](SPONSORSHIP.md).

## Parts to buy in Thailand

PCBWay solders the parts that sit on the board. These are the parts it does NOT fit,
so you buy them yourself. Prices were read from each shop's page on 14-17 Dec 2026;
check stock before you pay. The links are the same ones as in [BOM.md](BOM.md).

### Cybertice (one order)
- 1.3" IPS colour screen, ST7789, 240 x 240, 7 pins: about 180 baht
  https://www.cybertice.com/product/2517/tft-display-ips-1-3-inch-7p-spi-hd-65k-full-color-lcd-module-st7789-for-arduino
  (its spec list says 10 pins but the title and pictures say 7: check the pictures)
- Li-Po 3.7 V 100 mAh, size 501225, with protection circuit: about 50 baht
  https://www.cybertice.com/product/3018
  (must be 12.6 mm wide or less to fit the battery bay)

### mcucity (one order)
- TP4056 USB-C charger board WITH protection (6 pads): about 8 baht
  https://www.mcucity.com/product/4203
- DS3231 clock module, small 14 x 14 mm type (optional, keeps time without Wi-Fi): about 70 baht
  https://www.mcucity.com/product/2741

### O.R. Technology
- Coin vibration motor, 10 mm, 3 V (1027): about 35 baht
  https://www.ortech-online.com/product/1223

### Any electronics or hardware shop
- 2-pin 1.25 mm plug and socket pair on short wires ("JST 1.25" or "MX1.25" pigtail): about 40 baht.
  Many small cells come with one half already on their leads.
- 12 kOhm resistor, 0805 surface-mount size: about 1 baht.
  REQUIRED: it replaces the charger's 1.2 kOhm resistor so it charges the small cell at 100 mA, not 1000 mA.
- 4 x M2 x 16 mm pan-head screws: about 10 baht
- 22 mm one-piece strap (NATO or hook-and-loop): about 25 baht
- Thin stranded wire and a little double-sided foam tape: about 10 baht

Total: about 430 baht (about 360 without the clock module).

### Still to sort out
- LED spacer: too small for JLC3DP. Cut it from clear plastic or have it printed locally.

### When the board arrives
Follow [BUILD_GUIDE.md](BUILD_GUIDE.md) section 2 to flash it from Arduino IDE 2: board ESP32C3 Dev Module,
USB CDC On Boot Enabled, Partition Scheme Minimal SPIFFS, esp32 core version 3.x.
