"""Independent audit of the wiring. Run after gen_sch.py and gen_pcb.py:

    python check_wiring.py

It does not trust design.py. It reads the netlist KiCad itself extracts from
the generated schematic, and the pad nets of the generated board, and checks
them against the pinouts in the parts' datasheets (written out below) and
against what the firmware expects. Anything that disagrees is printed as FAIL.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from sexpr import find, first, parse

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, "..", "kicad")
CONFIG_H = os.path.join(HERE, "..", "..", "firmware", "watch_v1", "config.h")
CLI = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or os.path.expandvars(
    r"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\kicad-cli.exe")

# ---- datasheet pinouts ------------------------------------------------------
# ESP32-C3 SuperMini, component side up, USB-C at the top. Pads numbered like a DIP.
SUPERMINI = {1: "GPIO5", 2: "GPIO6", 3: "GPIO7", 4: "GPIO8", 5: "GPIO9", 6: "GPIO10", 7: "GPIO20", 8: "GPIO21",
             9: "GPIO0", 10: "GPIO1", 11: "GPIO2", 12: "GPIO3", 13: "GPIO4", 14: "3V3", 15: "GND", 16: "5V"}
# 1.3" IPS colour screen module (ST7789, 240x240), header printed GND VCC SCL SDA RES DC BLK.
# SCL/SDA on this module are the SPI clock and data lines, not I2C.
SCREEN = {"GND": 1, "VCC": 2, "SCL": 3, "SDA": 4, "RES": 5, "DC": 6, "BLK": 7}
# WS2812B 5 x 5 mm addressable LED (Worldsemi datasheet): 1 VDD, 2 DOUT, 3 VSS (GND), 4 DIN.
WS2812B = {"VDD": 1, "DOUT": 2, "GND": 3, "DIN": 4}
# SOT-23 transistors as the footprint numbers them: 1 B, 2 E, 3 C (MMBT3904 / MMBT3906 are B-E-C).
B, E, C = 1, 2, 3

failures = 0


def check(ok, text):
    global failures
    print(("  ok    " if ok else "  FAIL  ") + text)
    failures += not ok


def schematic_nets():
    """{net name: {(ref, pin)}} as KiCad extracts it from the schematic."""
    out_file = os.path.join(tempfile.mkdtemp(), "watch_v1.net")
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", out_file,
                    os.path.join(KICAD, "watch_v1.kicad_sch")], check=True, stdout=subprocess.DEVNULL)
    tree = parse(open(out_file, encoding="utf-8").read())
    nets = {}
    for net in find(first(tree, "nets"), "net"):
        name = first(net, "name")[1].lstrip("/")
        nets[name] = {(first(n, "ref")[1], first(n, "pin")[1]) for n in find(net, "node")}
    return nets


def main():
    nets = schematic_nets()
    where = {}                                        # (ref, pin) -> net
    for name, nodes in nets.items():
        for node in nodes:
            where[node] = name

    def net(ref, pin):
        return where.get((ref, str(pin)), "(not connected)")

    def joined(a, b):
        return net(*a) == net(*b) and not net(*a).startswith("unconnected") and net(*a) != "(not connected)"

    def through(a, part, b):
        """a - [two-pin part] - b: the part sits between the two points."""
        ends = {net(part, 1), net(part, 2)}
        return ends == {net(*a), net(*b)} and len(ends) == 2

    print("Firmware pins (config.h) against the SuperMini pads")
    gpio_pad = {int(v[4:]): k for k, v in SUPERMINI.items() if v.startswith("GPIO")}
    pins = dict(re.findall(r"#define\s+(PIN_\w+)\s+(\d+)", open(CONFIG_H, encoding="utf-8").read()))
    expected = {"PIN_VBAT_SENSE": "VBAT_SENSE", "PIN_LDR_SENSE": "LDR_SENSE", "PIN_BTN_MODE": "BTN_MODE",
                "PIN_BTN_SET": "BTN_SET", "PIN_CHRG": "CHRG", "PIN_TFT_SCK": "TFT_SCK", "PIN_TFT_MOSI": "TFT_MOSI",
                "PIN_SDA": "SDA", "PIN_SCL": "SCL", "PIN_TFT_DC": "TFT_DC", "PIN_HAPTIC": "HAPTIC_DRV",
                "PIN_LDR_PWR": "LDR_PWR", "PIN_LED_DATA": "LED_DATA"}
    for define, want in expected.items():
        if define not in pins:
            check(False, f"{define} is defined in config.h")
            continue
        gpio = int(pins[define])
        check(net("U1", gpio_pad[gpio]) == want, f"{define} = GPIO{gpio} = U1 pad {gpio_pad[gpio]} is on net {want}")
    check(net("U1", 14) == "+3V3" and net("U1", 15) == "GND" and net("U1", 16) == "VBUS", "U1 power pads: 3V3, GND, 5V")
    check(len(nets.get("LED_DATA", ())) == 2, "GPIO2 (boot strapping pin) only meets R7: nothing pulls it up or down")

    print("Screen (J5 takes the module's own header)")
    for pin, want in (("GND", "GND"), ("VCC", "TFT_VCC"), ("SCL", "TFT_SCK"), ("SDA", "TFT_MOSI"),
                      ("RES", "TFT_RES"), ("DC", "TFT_DC"), ("BLK", "TFT_VCC")):
        check(net("J5", SCREEN[pin]) == want, f"screen {pin} (J5 pin {SCREEN[pin]}) is on {want}")
    check(through(("U1", gpio_pad[21]), "R1", ("Q1", B)) and net("Q1", E) == "GND",
          "screen switch: GPIO21 - R1 - Q1 base, Q1 emitter to ground")
    check(through(("Q1", C), "R2", ("Q2", B)) and through(("Q2", B), "R3", ("U1", 14)),
          "Q1 collector - R2 - Q2 base, R3 holds Q2 off (base to 3V3)")
    check(net("Q2", E) == "+3V3" and net("Q2", C) == "TFT_VCC", "Q2 (PNP): emitter on 3V3, collector feeds the screen")
    check({net("C2", 1), net("C2", 2)} == {"TFT_VCC", "GND"}, "C2 decouples the screen supply")
    check(through(("J5", SCREEN["VCC"]), "R8", ("J5", SCREEN["RES"])) and {net("C1", 1), net("C1", 2)} == {"TFT_RES", "GND"},
          "screen reset: R8 from its supply, C1 to ground (reset pulse at every power-up)")

    print("Party-mode LED (WS2812B on the battery)")
    check(through(("U1", gpio_pad[2]), "R7", ("D3", WS2812B["DIN"])), "GPIO2 - R7 - LED data in")
    check(net("D3", WS2812B["DOUT"]).startswith("unconnected") or net("D3", WS2812B["DOUT"]) == "(not connected)",
          "LED data out is left open")
    check(net("D3", WS2812B["GND"]) == "GND" and net("D3", WS2812B["VDD"]) == "LED_VDD", "LED powered from LED_VDD")
    check(through(("U1", gpio_pad[21]), "R4", ("Q3", B)) and net("Q3", E) == "GND",
          "LED switch: GPIO21 - R4 - Q3 base, Q3 emitter to ground")
    check(through(("Q3", C), "R5", ("Q4", B)) and through(("Q4", B), "R6", ("J2", 2)),
          "Q3 collector - R5 - Q4 base, R6 holds Q4 off (base to the battery)")
    check(net("Q4", E) == "VBAT" and net("Q4", C) == "LED_VDD", "Q4 (PNP): emitter on the battery, collector feeds the LED")
    check({net("C5", 1), net("C5", 2)} == {"LED_VDD", "GND"}, "C5 decouples the LED supply")
    check(through(("U1", gpio_pad[21]), "R9", ("U1", 15)), "R9 keeps GPIO21 low (screen and LED off) while the chip sleeps or boots")

    print("Vibration motor")
    check(through(("U1", gpio_pad[20]), "R13", ("Q5", B)) and net("Q5", E) == "GND", "motor: GPIO20 - R13 - Q5 base, emitter to ground")
    check(through(("U1", gpio_pad[20]), "R10", ("U1", 15)), "R10 keeps the motor off while GPIO20 floats")
    check(net("J3", 1) == "+3V3" and joined(("J3", 2), ("Q5", C)), "motor between 3V3 (J3 +) and Q5 collector (J3 -)")
    check(net("D2", 1) == "+3V3" and joined(("D2", 2), ("Q5", C)), "D2 across the motor, cathode to 3V3 (flyback)")

    print("Power")
    check(net("D1", 1) == "VBUS" and net("D1", 2) == "VBAT", "D1: anode on the battery, cathode on the SuperMini 5V pin")
    check(net("J2", 1) == "GND" and net("J2", 2) == "VBAT" and net("J2", 3) == "CHRG", "J2 charger pads: GND, battery, charge signal")
    check(nets["VBUS"] == {("U1", "16"), ("D1", "1")}, "nothing but D1 touches the USB 5V pin (the charger is separate)")
    check(through(("J2", 2), "R18", ("U1", gpio_pad[0])) and through(("U1", gpio_pad[0]), "R19", ("U1", 15)),
          "battery sense: battery - R18 - GPIO0 - R19 - ground")
    check({net("C3", 1), net("C3", 2)} == {"VBAT_SENSE", "GND"}, "C3 smooths the battery-sense pin")

    print("Buttons, light sensor, I2C, accessory socket")
    for sw, name in (("SW1", "BTN_MODE"), ("SW2", "BTN_SET")):
        check({net(sw, 1), net(sw, 2)} == {name, "GND"}, f"{sw} between {name} and ground")
    check(through(("U1", gpio_pad[21]), "R21", ("U1", gpio_pad[1])) and through(("U1", gpio_pad[1]), "R20", ("U1", 15)),
          "light sensor: GPIO21 - LDR - GPIO1 - R20 - ground")
    check(through(("U1", gpio_pad[8]), "R22", ("U1", 14)) and through(("U1", gpio_pad[9]), "R23", ("U1", 14)),
          "I2C pull-ups R22 (SDA) and R23 (SCL) to 3V3")
    check([net("J1", n) for n in (1, 2, 3, 5)] == ["+3V3", "SDA", "SCL", "GND"], "J1 clock module pads: 3V3, SDA, SCL, -, GND")
    check([net("J4", n) for n in range(1, 7)] == ["GND", "+3V3", "SDA", "SCL", "LDR_PWR", "AIN"],
          "J4 accessory socket: 1 GND, 2 3V3, 3 SDA, 4 SCL, 5 AUX, 6 AIN")
    check(through(("J4", 6), "C4", ("U1", gpio_pad[0])), "C4 couples AIN onto the battery-sense pin")

    print("Board against schematic")
    with open(os.path.join(KICAD, "watch_v1.pads.json"), encoding="utf-8") as f:
        pads = json.load(f)["pads"]
    board = {}
    for p in pads:
        if p["net"]:
            board.setdefault(p["net"], set()).add((p["ref"], p["num"]))
    schematic = {k: v for k, v in nets.items() if not k.startswith("unconnected")}
    check(board == schematic, f"every pad on the board is on the same net as in the schematic ({len(schematic)} nets)")
    check(all(len(v) >= 2 for v in schematic.values()), "no net has only one pin")

    print(f"\n{'ALL CHECKS PASSED' if not failures else str(failures) + ' CHECK(S) FAILED'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
