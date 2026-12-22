# Radar board: the radar touchpad inside the case

Our own small board for Acconeer's **XM125** radar module, standing upright in a **radar bay** at the left end of the case. It replaces SparkFun's $49.95 board from [docs/RADAR_PACK.md](../../../docs/RADAR_PACK.md) and runs the same firmware (`radar.h`, I²C address 0x52, WAKE_UP on the socket's AUX pin).

**Status: designed, not built.** The board passes KiCad's design-rule check (0 problems, 0 unconnected pads) and its factory files are exported. It has not been ordered, soldered or tested with a real radar.

![front and back](pictures/board_front_back.png)
![radar bay cut open](pictures/bay_cutaway.png)

| File | What it is |
|---|---|
| `gen_radar_board.py` | Builds the board, routes it (tracks listed by hand), checks it; `--fab` exports the factory files |
| `kicad/radar_board.kicad_pcb` | The board. Open it in KiCad 7 or later |
| `watch_v1_radar.pretty/` | The XM125 footprint, so you can reuse it |
| `fab/radar_board_gerbers.zip` | Upload this to the PCB factory |
| `fab/radar_board_bom.csv`, `fab/radar_board_cpl.csv` | Parts list and part positions, for factory assembly |
| `../../../enclosure/stl/base_radar.stl` | The case base with the radar bay (the lid is unchanged) |

## The board

18 × 21.4 mm, 2 layers, 1.6 mm thick.

- **Front:** only the XM125 (15 × 18.6 mm). Its 28 pads are made long, so it can be soldered by hand with a hot-air tool or a fine iron and plenty of flux. Factory assembly is easier.
- **Back:** an RT9080-18 regulator (3.3 V in, 1.8 V for the radar), three capacitors, two resistors, and two rows of wire pads.
  - **Top row, `3V3 TX RX G BT INT`:** for loading the radar's program once, and the watch's 3.3 V wire.
  - **Bottom row, `RS G G SDA SCL WU`:** the watch's other wires.
- The circuit follows Acconeer's datasheet and SparkFun's open breakout (whose XM125 footprint this uses, CC BY-SA 4.0): VIN = 3.3 V, I²C address pin left open (0x52), 100 nF on reset, 10 kΩ holding BOOT0 low, 100 kΩ holding WAKE_UP low while the watch sleeps.
- Asleep, the module draws 17.7 µA (Acconeer's figure), about 0.4 mAh a day from the 100 mAh battery.

## Wiring to the watch (socket J4)

| J4 pin | Board pad |
|---|---|
| 1 GND | `G` (either row) |
| 2 3V3 | `3V3` (top row) |
| 3 SDA | `SDA` |
| 4 SCL | `SCL` |
| 5 AUX | `WU` |

Five short wires from a 2×3 male header plugged into J4 through the left wall, into the bay. The board slides down into the bay's two slots, radar side facing out, so the radar chip sits behind a 14 × 14 mm hole in the bay's end wall.

## Loading the program (once)

The bare XM125 arrives with only Acconeer's loader. Before fitting the board, connect a 3.3 V USB-serial adapter (CH340 or CP2102 type):
adapter GND → `G`, 3.3 V → `3V3`, TX → `RX`, RX → `TX`, and a wire from `BT` to `3V3` while it powers up. Then load `i2c_distance_detector.bin` with STM32CubeProgrammer (UART, 115200 baud, parity even, address `0x8000000`) or Acconeer Exploration Tool, as in [RADAR_PACK.md](../../../docs/RADAR_PACK.md). Remove the `BT` wire afterwards.

## Rebuild

```
python3 hardware/addons/radar_board/gen_radar_board.py --fab
openscad -D radar_bay=true -D 'part="base"' -o enclosure/stl/base_radar.stl enclosure/enclosure.scad
openscad -D radar_bay=true -D 'part="radar_bay_clash"' -o /tmp/clash.stl enclosure/enclosure.scad   # must say "empty"
```

## Measurements this is built on

- **Module:** 18.6 × 15 mm, 1.0 mm board plus up to 1.0 mm of parts, so about 2.0 mm thick (Acconeer XM125 datasheet v1.2, figure 6.1). The bay allows 2.2 mm (`radar_module_h` in `enclosure.scad`).
- **Footprint:** Acconeer's recommended one (figure 6.3): pads 0.95 × 2.4 mm at 1.27 mm, rows 12.09 mm apart inside and 16.89 mm outside.
- **Radar chip:** 7.8 mm from the module's pin-1 end and centred across it (figure 6.1), so 9.2 mm below the board's top edge. The hole in the bay's end wall is centred on it.
- **The hole:** 14 × 14 mm, 2.1 mm in front of the chip (0.5 mm gap + 1.6 mm wall). The chip is 5.5 × 5.2 mm, so the wall's edges stay out of a cone up to 60° either side of straight ahead. With nothing in front of it, the case material does not affect the radar.

## Not checked yet

- **Sweat and dust** can reach the module through the hole. A strip of thin polyimide (Kapton) tape over the hole, about 0.05 mm, is far thinner than a radar wavelength and should not matter; untested.
- **Hand soldering an LGA module** is hard. Factory assembly avoids it.
- **The radar itself** has not been tried yet; the Radar test screen is there for it.
