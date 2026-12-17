# What each add-on module costs

Estimates for one module, in US dollars, from online listings checked in November 2026. They are **snapshots**: AliExpress prices move every week, and many listings show a crossed-out "standard" price next to the real one. Get a live price before buying many.

Shipping is not included. JLCPCB and AliExpress work it out from the parcel's weight and your country, and neither publishes a rate for Thailand. Put everything in as few parcels as possible ([ORDERING.md](ORDERING.md)).

## The boards

| Item | Price | Source |
|---|---|---|
| A bare add-on board (Pack Base or Screen Pack), 2 layers, under 100 × 100 mm | from **$2 for 5**, so about **$0.40 each** | [JLCPCB](https://jlcpcb.com/) home page offer; the price depends on the options chosen |
| Pin headers and sockets (2×3 male, 1×4 female) | **not looked up**: they are sold in strips and usually cost cents | — |
| A printed holder or cover, SLA resin | from **$0.30 a part**, no minimum | [JLC3DP](https://jlc3dp.com/) price floor; real parts cost more with size |

Each board design is its own minimum order of 5, so a Pack Base order and a Screen Pack order are two lots of "$2 for 5".

## Per module

"Total" = the sensor or screen + one board at $0.40. It leaves out headers and shipping.

| Module | What you buy | Sensor / screen price | Total, about | Works now? |
|---|---|---|---|---|
| **Screen Pack** (OLED clock faces, words, pictures) | 0.91" 128×32 SSD1306 I²C OLED + Screen Pack strip (+ the printed screen clip) | $0.99–1.09 ([AliExpress](https://www.aliexpress.com/i/2251832650376908.html)) | **$1.40–1.50** | Yes (fw 2.4.0; clock faces 2.5.0) |
| Screen Pack, larger | 0.96" 128×64 SSD1306 I²C OLED, on a cable (too tall for the strip) | not looked up yet | — | Yes |
| **Environment Pack** (temperature, humidity, pressure, logging) | BME280 breakout + Pack Base | $1.09–4.36 ([AliExpress](https://www.aliexpress.com/item/1005001621866431.html), [search](https://www.aliexpress.com/w/wholesale-bme280.html)) | **$1.50–4.80** | Yes |
| Environment, cheaper sensor | AHT20 + BMP280 combo board + Pack Base | $0.80–1.80 ([AliExpress](https://www.aliexpress.us/item/3256805134962180.html), [10-pack](https://www.aliexpress.us/item/3256809365206177.html)) | **$1.20–2.20** | Not yet: needs an AHT20 driver |
| **Light Pack** (lux meter) | BH1750 (GY-302) + Pack Base | about $1.09 ([AliExpress](https://www.aliexpress.com/w/wholesale-bh1750-sensor-module.html)) | **about $1.50** | Not yet: needs a BH1750 driver |
| **Sound Pack** (tuner) | MAX4466 microphone board + Pack Base | $2.50–2.95 ([Smart-Prototyping](https://www.smart-prototyping.com/MAX4466-Electret-Microphone-Amplifier-Module), [ProtoSupplies](https://protosupplies.com/product/max4466-microphone-preamplifier-module/)) | **$2.90–3.40** | Yes |

## Buying the parts in Thailand (Lazada)

Checked on lazada.co.th on 17 November 2026, in Thai baht. For each part I chose the listing that ships **from inside Thailand** and has the **most sales and reviews**, from a shop rated 98% or higher, rather than the cheapest listing. The cheapest listings usually ship from overseas with no sales history. Shipping is per shop: Lazada showed **฿29–45 standard delivery** to its default Bangkok address, so buy from as few shops as you can.

| Module | Part to buy | Price | Shop (rating, sales) | Works now? |
|---|---|---|---|---|
| **Screen Pack** | 0.91" 128×32 I²C OLED, white ([listing](https://www.lazada.co.th/products/pdp-i5196772066.html)) | **฿71**\* | BP Smart Shop (100%, 15.5K sold; this listing 416 sold, 58 reviews) | Yes |
| Screen Pack, larger | 0.96" 128×64 I²C OLED (same listing, 0.96" option) | not confirmed\* | same | Yes |
| **Environment Pack** | BME280 breakout, 5V or 3.3V ([listing](https://www.lazada.co.th/products/pdp-i16170541579.html)) | **฿115** | myElectron (99%, 683 sold) | Yes |
| Environment, cheaper | AHT20 + BMP280 board, option "AHT20 + BMP280_5V" ([listing](https://www.lazada.co.th/products/pdp-i4457501546.html)) | **฿50** | Karin Bot32 (98%, 5.8K sold, 4 years) | Needs an AHT20 driver |
| **Light Pack** | BH1750 / GY-302 ([listing](https://www.lazada.co.th/products/pdp-i1879688467.html)) | **฿53.59** | AEI.th (99%, 97.1K sold, 7 years) | Needs a BH1750 driver |
| **Sound Pack** | GY-MAX4466 microphone board ([listing](https://www.lazada.co.th/products/pdp-i5798998082.html)) | **฿55** | โอ.อาร์. เทคโนโลยี (99%, 288.1K sold) | Yes |
| Headers, every module | 40-pin 2.54 mm strips, ฿11 each ([listing](https://www.lazada.co.th/products/pdp-i6046877965.html)); 2×40 male, ฿16 ([listing](https://www.lazada.co.th/products/pdp-i326790101.html)) | about **฿3 a module** | เซอร์กิตทูเดย์ (99%, 57.9K sold) | — |

\* The search results showed ฿71 for this listing, but the product page opened on its 1.3" option (฿131) and stopped loading before I could select 0.91". Check the price for the 0.91" option before buying. Other 0.91" listings shipping from Thailand were ฿75–90 with no sales yet.

**Per module, parts only** (sensor or screen + about ฿3 of headers, without the board and shipping):

| Module | Parts | Cheapest reliable choice |
|---|---|---|
| Screen Pack | about **฿74** | the cheapest add-on that works today |
| Light Pack | about **฿57** | once the BH1750 driver exists |
| Environment Pack | about **฿118** with the BME280, about **฿53** with the AHT20 + BMP280 | the AHT20 board halves the cost once it has a driver |
| Sound Pack | about **฿58** | |

**Not chosen, and why:**
- ฿20 on the AHT20 listing is its bare BMP280 option, which has no humidity sensor.
- The ฿28–30 "MAX4466 sound detection sensor" listings may be a different board.
- The ฿48–65 "BME280" listings ship from overseas with almost no sales. Cheap "BME280" listings are often BMP280s (see below).

AliExpress (the table above) is cheaper per piece but ships from China and takes longer. Lazada is the reliable choice when you need a few parts quickly with an easy return (all of these listings offered 7-day free returns, no warranty).

## Boards from Elecrow instead of JLCPCB

[Elecrow](https://www.elecrow.com/pcb-manufacturing.html) also makes the boards: 2 layers, minimum 5, default 1.6 mm, green, HASL, normal lead time 4–7 working days. Its quote page only shows a price after you fill in the form, so **no price here**. Its home page advertises boards up to 10 × 10 cm "for $1", without saying how many boards that covers. Upload the Gerber zip from [ORDERING.md](ORDERING.md) to both Elecrow and JLCPCB with Thailand as the country, then compare the totals *with shipping*.

[Elecrow assembly](https://www.elecrow.com/pcb-assembly.html) is not worth it for these boards. They only carry pin headers, which take minutes to solder by hand, and the example quote alone shows a USD 12 stencil.

**Check before ordering BME280s.** The cheapest "BME280" listings are often the BMP280, which looks the same but has no humidity sensor. A real BME280 chip is square (about 2.5 × 2.5 mm). A BMP280 is longer than it is wide. The watch works with either, but with a BMP280 it never shows humidity.

## One whole watch, with a screen

Every watch gets a Screen Pack: a 0.91" OLED on a strip that lies on the lid, held by the printed screen clip ([hardware/addons](../hardware/addons/README.md#the-screen-pack-board)). Rough figures per watch, for a batch of about five, **before shipping and import tax**:

| Item | USD | Where the figure comes from |
|---|---|---|
| Watch board, 58 × 44 mm | under 1 | "$2 for 5" class offers (JLCPCB above); Elecrow not quoted, see below |
| Screen Pack strip, 40.5 × 10.9 mm | about 0.40 | the same offer; a second design is a second lot of 5 |
| 0.91" OLED | 0.99–1.09 (AliExpress) or ฿71 (Lazada, ships from Thailand) | tables above |
| Headers for the strip (2×3 male; the OLED's own 4-pin header comes with it) | a few cents (about ฿3) | Lazada strip prices above |
| Watch parts: SuperMini, display, chips, clock module, charger, battery, motor | 8–12 | [ORDERING.md](ORDERING.md#rough-cost-per-watch) |
| Passives, switches, LED, socket, screws | 2 | the same |
| Printed parts: base, lid, LED dome and spacer, screen clip | 1 (own printer) to 8 (ordered resin) | the same; sizes below |
| Strap | 2–4 | the same |
| **Total** | **about 15–30** | the parts list dominates; the screen adds about 1.50–2.50 |

**What gets printed, and how much material.** Measured from the STL files in `enclosure/stl/` (solid volume; a print service quoting by material weight works from this):

| Part | Volume |
|---|---|
| `base.stl` | 15.8 cm³ |
| `lid.stl` (or a patterned lid) | 5.2 cm³ |
| `screen_stand.stl` | 0.6 cm³ |
| `battery_cover.stl` | 0.6 cm³ |
| `led_dome.stl` + `led_spacer.stl` | 0.4 cm³ |
| **All six** | **22.6 cm³** |

### Elecrow: the quote is still to get

Elecrow makes both the boards ([PCB](https://www.elecrow.com/pcb-manufacturing.html)) and the printed parts ([3D printing](https://www.elecrow.com/3d-printing-service.html), quoted by material weight from the uploaded STL), so a whole watch could come in one parcel. **Neither price is here.** Both quote pages only show a price once the form is filled in, and on 17 November 2026 the PCB page froze the browser twice while loading its form, before any price showed. To get the quote yourself:

1. **Boards:** on the PCB page enter 2 layers, 1.6 mm, HASL, then the size and quantity of each design: watch board **58 × 44 mm**, Screen Pack strip **40.5 × 10.9 mm**, Pack Base (size in [ORDERING.md](ORDERING.md)). Pick 5 or 10, and Thailand for shipping. Uploading the Gerber zip fills in the size by itself.
2. **Printed parts:** on the 3D-printing page upload `base.stl`, `lid.stl`, `screen_stand.stl`, `battery_cover.stl`, `led_dome.stl` and `led_spacer.stl`, and pick the material.
3. Put the same files into JLCPCB / JLC3DP with Thailand as the country and compare the **totals with shipping**: for one small parcel, shipping decides it, not the board price.


## Getting a whole watch to ฿300

> **Written for the earlier board with the 4-digit LED display.** The colour screen costs ฿180 on its own ([Cybertice](https://www.cybertice.com/product/2517/tft-display-ips-1-3-inch-7p-spi-hd-65k-full-color-lcd-module-st7789-for-arduino), checked 16 December 2026), against about ฿25 for the display and two shift registers it replaced, so a colour-screen watch lands nearer **฿440** with everything else below. The same 1.3" module is often under $3 on AliExpress in 5-packs (not checked), which would bring it back towards ฿350. The full, sourced price list for the current board is in [BOM.md](BOM.md#what-one-watch-costs-prices-checked-14-to-16-december-2026).

**Target: about ฿300 a watch, screen included.** Checked 10 December 2026. Thai shop prices are from the shops' own pages (Lazada showed a robot check, so it is not used here). AliExpress and Alibaba figures are in US dollars, converted at **฿33 per US$ (assumed, check the day's rate)**. Rows marked *estimate* have no listing behind them yet: get a real price before relying on them.

| Part | Cheapest Thai shop found | Overseas | Budget per watch |
|---|---|---|---|
| ESP32-C3 SuperMini | ฿80 ([mcucity](https://www.mcucity.com/product/4437/esp32-c3-super-mini-wifibluetooth-5-0-module-2)); ฿110–160 elsewhere ([Ortech](https://www.ortech-online.com/product/2594/cb020-%E0%B8%9A%E0%B8%AD%E0%B8%A3%E0%B9%8C%E0%B8%94-esp32-c3-%E0%B9%81%E0%B8%9A%E0%B8%9A%E0%B9%84%E0%B8%A1%E0%B9%88%E0%B8%9A%E0%B8%B1%E0%B8%94%E0%B8%81%E0%B8%A3%E0%B8%B5%E0%B8%82%E0%B8%B2-esp32-super-mini-wifi-bluetooth-board-esp-32), [ArtronShop](https://www.artronshop.co.th/product/601/esp32-c3-super-mini-%E0%B8%9A%E0%B8%AD%E0%B8%A3%E0%B9%8C%E0%B8%94-esp32-c3-%E0%B8%88%E0%B8%B4%E0%B9%8B%E0%B8%A7)) | about $1.14–4 on AliExpress ([atomic14 roundup](https://www.atomic14.com/esp32/boards/esp32-c3-supermini/)) | **฿60** |
| 0.91" OLED 128×32 | ฿53 ([mcucity](https://www.mcucity.com/product/2117/oled-0-91-inch-128x32-i2c-white-module-ssd1306)) | $0.99–1.09 (table above) | **฿40** |
| Li-Po 3.7 V ~150 mAh with protection | ฿29 on Shopee (April 2025, size not stated; [ThaiPick](https://thaipick.com/product/shopee/5273164)) | 5-pack ≈ $1.82 each ([AliExpress](http://www.aliexpress.com/store/product/5pcs-lot-Rechargeable-Li-Polymer-Battery-LIPO-3-7v-150mah-Li-Po-2C-51-Discharging-Current/924810_32498196058.html)) | **฿35** |
| TP4056 USB-C charger board + 12 kΩ resistor | ฿8 ([mcucity](https://www.mcucity.com/product/4203/type-c-5v-1a-18650-tp4056-lithium-battery-charger-module-charging-board-with-protection-dual-functio-2)) | — | **฿9** |
| DS3231 clock module, small Raspberry Pi type | ฿55 ([mcucity](https://www.mcucity.com/product/2741/ds3231sn-real-time-clock-module-for-raspberry-pi)) | $1.09–2.73 ([AliExpress](https://www.aliexpress.com/item/1005001875764383.html)) | **฿0 or ฿55**, see below |
| 0.56" 4-digit display, common cathode | not found | RM 3.90 ≈ ฿28 ([Einstronic](https://einstronic.com/product/7-segment-display-tube-0-56-4-digit-clock-common-cathode/)); $0.33 wholesale | **฿15** *estimate* |
| 2 × 74HC595 | not looked up | — | **฿10** *estimate* |
| Coin motor 10 mm | not found | $0.20–0.28 in 100s ([Alibaba](https://www.alibaba.com/showroom/1027-coin-vibration-motor.html)), $0.99 in 100s ([NFP](https://nfpshop.com/product/10mm-coin-vibration-motor-2-7mm-type-model-nfp-c1027-coin-vibration-motor)) | **฿10** *estimate* |
| Transistors, diodes, resistors, capacitors, LDR, RGB LED (packs of 100) | not looked up | — | **฿15** *estimate* |
| 2 tall switches, 2×3 socket, headers, 4 screws, wire | not looked up | — | **฿15** *estimate* |
| Watch board + Screen Pack strip, 10 of each in one parcel | — | "$2 for 5" each; shipping to Thailand not published ([JLCPCB](https://jlcpcb.com/)) | **฿60** *estimate: boards ฿25 + shipping and 7% VAT shared out* |
| Printed base, lid, LED dome, spacer, screen clip in PETG | PETG ฿229–245 a kg ([Happy3D](https://www.happy3d-thailand.com/category/33/hytech-filament-1-75mm-1-kg-3kg/hytech-petg-1kg), [Print3DPro](https://www.print3dpro.net/product/3748/kingroon-petg-3d-printer-filament-1-75mm-1kg-high-quality-toughness-3d-printing-material-standard)) | — | **฿10** (25.6 cm³ solid, about 20–30 g printed, plus a failed print or two) |
| Strap | not found | — | **฿5** printed in TPU, or **฿25** *estimate* for a cheap nylon strap |

**Totals, per watch, for a batch of 10:**

| Build | Total |
|---|---|
| Everything above, no clock module, printed strap | **about ฿285** |
| The same with a nylon strap | about ฿305 |
| With the DS3231 clock module | about ฿340–360 |
| SuperMini, OLED and DS3231 from the Thai shops above (฿80, ฿53, ฿55), the rest as budgeted | about ฿375–395 |

So **฿300 is reachable**, but only with all of these:

1. **Skip the DS3231 module (−฿55).** The firmware already works without it: the watch re-syncs over Wi-Fi every 3 hours (`resync_h`), at about 0.1 mAh a sync, under 1 mAh a day from a 100 mAh cell. The cost: the time can drift by a minute or so between syncs, and a watch that cannot reach Wi-Fi keeps drifting. Keep the module only for a teacher whose bell schedule must be exact, or who has no usable Wi-Fi.
2. **Buy the SuperMini, OLED, battery, display and motors from AliExpress in one parcel**, in 10-packs. Thailand adds 7% VAT to every parcel since 1 January 2026, so one parcel, not five. Thai shops cost ฿20–40 more per watch but arrive in days.
3. **Print the case yourself in PETG** (about ฿10). Ordered resin prints can cost up to about $8 (฿260) a watch ([ORDERING.md](ORDERING.md)), which alone would break the budget.
4. **Order 10 watch boards and 10 strips in one PCB parcel.** Shipping is the biggest unknown here, and on a 5-board order it can cost more than the boards.
5. **Print a TPU strap**, or buy nylon straps in a 10-pack.

**Ideas that would save more, but need design work first:**

- A 32.768 kHz crystal on the processor's own clock pins (about ฿2) could replace the clock module and keep time to a few seconds a day. On the SuperMini those pins are GPIO0 and GPIO1, which the battery and light sensors use now, so it needs a board revision and a firmware test.
- Panelising the Screen Pack strip into the watch board's order would save one design lot and some parcel weight.

## Keeping it cheap

1. **The Screen Pack is the cheapest way to give a teacher something new:** about $1.50 a module, and the clock faces, schedules and pictures cost nothing more.
2. **Buy screens and sensors in 5- or 10-packs.** Several listings above are cheaper per piece in packs.
3. **One basket, one parcel:** watch boards, Pack Bases and Screen Packs from JLCPCB together, so you pay shipping and any import tax once.
4. **The AHT20 + BMP280 board would be the cheapest environment sensor** once it has a driver (on the to-do list). Until then, use the BME280.
5. **Perfboard still works** for the sensor packs ([ADDONS.md](ADDONS.md)) and costs less than a board order if you only need one or two.
