"""Watch V1 (board r8, colour screen, surface-mount) - the single source of truth for the circuit.

r8 swaps the 29 small through-hole parts (resistors, capacitors, transistors, diodes,
party LED) for surface-mount ones on the top side, so they can be placed on solder paste
and reflowed in one pass. The SuperMini, screen header, accessory socket, wire pads,
light sensor and the two tall buttons stay through-hole. The circuit is unchanged.

gen_sch.py turns this into the KiCad schematic, gen_pcb.py into the board.
Each part: reference, library symbol, value, footprint, {pin number: net}.
A net of None means "deliberately not connected".
"""

R_V = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical"
R_H = "Resistor_SMD:R_0805_2012Metric"      # 0805: the easiest size to place by hand; sits under the screen
SOT23 = "Package_TO_SOT_SMD:SOT-23"     # MMBT3904 / MMBT3906: pin 1 base, 2 emitter, 3 collector
CAP = "Capacitor_SMD:C_0805_2012Metric"

PARTS = []


def part(ref, symbol, value, footprint, pins, note=""):
    PARTS.append(dict(ref=ref, symbol=symbol, value=value, footprint=footprint, pins=pins, note=note))


# ---- MCU module. Pad numbers run like a DIP seen from the module's top, USB up.
part("U1", "watch_v1:ESP32-C3_SuperMini", "ESP32-C3 SuperMini", "watch_v1:ESP32-C3_SuperMini", {
    "1": "CHRG",        # GPIO5
    "2": "TFT_SCK",     # GPIO6  screen SPI clock
    "3": "TFT_MOSI",    # GPIO7  screen SPI data
    "4": "SDA",         # GPIO8
    "5": "SCL",         # GPIO9
    "6": "TFT_DC",      # GPIO10 screen data / command
    "7": "HAPTIC_DRV",  # GPIO20 vibration motor
    "8": "LDR_PWR",     # GPIO21 high while awake: light sensor, accessory AUX_PWR, screen and LED power
    "9": "VBAT_SENSE",  # GPIO0
    "10": "LDR_SENSE",  # GPIO1
    "11": "LED_DATA",   # GPIO2  party-mode LED data (strapping pin: nothing here pulls it either way)
    "12": "BTN_MODE",   # GPIO3
    "13": "BTN_SET",    # GPIO4
    "14": "+3V3",
    "15": "GND",
    "16": "VBUS",       # "5V" pin
})

# ---- Screen: 1.3" IPS colour LCD, 240 x 240, ST7789, the common 7-pin module
# (27.78 x 39.22 mm, pins GND VCC SCL SDA RES DC BLK, no CS). Its own pin header
# solders straight into J5; the printed screen stand holds it level, 4.5 mm up.
part("J5", "Connector_Generic:Conn_01x07", "SCREEN (GND VCC SCL SDA RES DC BLK)",
     "Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical", {
         "1": "GND", "2": "TFT_VCC", "3": "TFT_SCK", "4": "TFT_MOSI",
         "5": "TFT_RES", "6": "TFT_DC", "7": "TFT_VCC",   # BLK high = backlight on whenever the screen has power
     })
# The screen only has power while the watch is awake (its backlight alone draws about
# 30 mA): LDR_PWR switches Q1, which switches the high-side PNP Q2.
part("R1", "Device:R", "4.7k", R_H, {"1": "LDR_PWR", "2": "SCR_BASE"})
part("Q1", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "SCR_BASE", "2": "GND", "3": "SCR_SW"})
part("R2", "Device:R", "1k", R_H, {"1": "SCR_SW", "2": "SCR_PBASE"})
part("R3", "Device:R", "10k", R_H, {"1": "+3V3", "2": "SCR_PBASE"})
part("Q2", "Transistor_BJT:MMBT3906", "MMBT3906", SOT23, {"1": "SCR_PBASE", "2": "+3V3", "3": "TFT_VCC"})
part("C2", "Device:C", "100nF", CAP, {"1": "TFT_VCC", "2": "GND"})
# Reset: held low for about a millisecond each time the screen is powered up.
part("R8", "Device:R", "10k", R_H, {"1": "TFT_VCC", "2": "TFT_RES"})
part("C1", "Device:C", "100nF", CAP, {"1": "TFT_RES", "2": "GND"})

# ---- Party-mode LED: WS2812B, a 5 x 5 mm surface-mount LED with its own colour chip, one data wire.
# Pads: 1 VDD, 2 DOUT, 3 VSS (GND), 4 DIN. It needs 3.5-5.3 V, so it runs from the battery,
# switched like the screen (Q3, Q4) so it draws nothing while the watch sleeps.
part("D3", "LED:WS2812B", "WS2812B", "LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm",
     {"1": "LED_VDD", "2": None, "3": "GND", "4": "LED_DIN"})
part("R7", "Device:R", "330", R_H, {"1": "LED_DATA", "2": "LED_DIN"})
part("R4", "Device:R", "4.7k", R_H, {"1": "LDR_PWR", "2": "LED_BASE"})
part("Q3", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "LED_BASE", "2": "GND", "3": "LED_SW"})
part("R5", "Device:R", "1k", R_H, {"1": "LED_SW", "2": "LED_PBASE"})
part("R6", "Device:R", "10k", R_H, {"1": "VBAT", "2": "LED_PBASE"})
part("Q4", "Transistor_BJT:MMBT3906", "MMBT3906", SOT23, {"1": "LED_PBASE", "2": "VBAT", "3": "LED_VDD"})
part("C5", "Device:C", "100nF", CAP, {"1": "LED_VDD", "2": "GND"})
# Keeps both switches off while the MCU is asleep or booting (its pins float then).
part("R9", "Device:R", "100k", R_H, {"1": "LDR_PWR", "2": "GND"})

# ---- Haptic motor (low-side switch + flyback diode).
part("R13", "Device:R", "1k", R_H, {"1": "HAPTIC_DRV", "2": "HAPTIC_BASE"})
part("R10", "Device:R", "100k", R_H, {"1": "HAPTIC_DRV", "2": "GND"})   # motor stays off while the pin floats
part("Q5", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "HAPTIC_BASE", "2": "GND", "3": "MOTOR_N"})
part("D2", "Device:D", "1N4148WS", "Diode_SMD:D_SOD-323", {"1": "+3V3", "2": "MOTOR_N"})
part("J3", "Connector_Generic:Conn_01x02", "MOTOR (+, -)", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
     {"1": "+3V3", "2": "MOTOR_N"})

# ---- Buttons (to GND, MCU internal pull-ups).
BTN = "Button_Switch_THT:SW_PUSH_6mm_H13mm"
part("SW1", "Switch:SW_Push", "MODE", BTN, {"1": "BTN_MODE", "2": "GND"})
part("SW2", "Switch:SW_Push", "SET", BTN, {"1": "BTN_SET", "2": "GND"})

# ---- Battery voltage divider.
part("R18", "Device:R", "100k", R_H, {"1": "VBAT", "2": "VBAT_SENSE"})
part("R19", "Device:R", "100k", R_H, {"1": "VBAT_SENSE", "2": "GND"})
part("C3", "Device:C", "100nF", CAP, {"1": "VBAT_SENSE", "2": "GND"})

# ---- Ambient light sensor, powered from a GPIO so it draws nothing in sleep.
part("R21", "Device:R_Photo", "LDR GL5528", "OptoDevice:R_LDR_5.1x4.3mm_P3.4mm_Vertical",
     {"1": "LDR_PWR", "2": "LDR_SENSE"})
part("R20", "Device:R", "10k", R_H, {"1": "LDR_SENSE", "2": "GND"})

# ---- Power. The battery feeds the SuperMini's 5V pin through a Schottky diode.
# Charging has its OWN port: the TP4056 module's USB socket. The module's input
# is deliberately NOT tied to VBUS, so the SuperMini's USB-C is for data only
# and nothing plugged in there can back-feed the charger.
part("D1", "Device:D_Schottky", "B5819W", "Diode_SMD:D_SOD-123",
     {"1": "VBUS", "2": "VBAT"})
part("J2", "Connector_Generic:Conn_01x03", "TP4056 (GND, OUT+, CHRG)",
     "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
     {"1": "GND", "2": "VBAT", "3": "CHRG"})

# ---- Accessory port: a 2x3 socket lying flat at the left edge, facing out through the
# case's left side, just above the charging port. Add-on "packs" plug in from the side.
#   1 GND      2 +3V3
#   3 SDA      4 SCL        I2C bus (shared with the DS3231): sensors, displays
#   5 AUX_PWR  6 AIN        AUX_PWR is 3.3 V that is only on while the watch is awake
#                           (the same GPIO that powers the light sensor, max ~20 mA).
#                           AIN is an audio-rate analogue input: C4 couples it onto
#                           the battery-sense ADC pin, so no extra GPIO is needed.
part("J4", "Connector_Generic:Conn_02x03_Odd_Even", "ACCESSORY 2x3 socket",
     "Connector_PinSocket_2.54mm:PinSocket_2x03_P2.54mm_Horizontal",
     {"1": "GND", "2": "+3V3", "3": "SDA", "4": "SCL", "5": "LDR_PWR", "6": "AIN"})
part("C4", "Device:C", "100nF", CAP, {"1": "AIN", "2": "VBAT_SENSE"})

# ---- I2C pull-ups. The bus must idle high even when neither the clock module
# nor a pack (both usually bring their own pull-ups) is fitted.
part("R22", "Device:R", "4.7k", R_H, {"1": "+3V3", "2": "SDA"})
part("R23", "Device:R", "4.7k", R_H, {"1": "+3V3", "2": "SCL"})

# ---- Real-time clock module (wire pads).
part("J1", "Connector_Generic:Conn_01x05", "DS3231 (VCC, SDA, SCL, NC, GND)",
     "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
     {"1": "+3V3", "2": "SDA", "3": "SCL", "4": None, "5": "GND"})

for i in range(4):
    part(f"H{i + 1}", "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", {})
# Two plain holes that the printed screen stand's pegs drop into.
for i in range(2):
    part(f"H{5 + i}", "Mechanical:MountingHole", "stand peg", "MountingHole:MountingHole_2.2mm_M2", {})
# Three fiducials: copper dots that a stencil jig or a pick-and-place camera lines up on.
for i in range(3):
    part(f"FID{i + 1}", "Mechanical:Fiducial", "fiducial", "Fiducial:Fiducial_1mm_Mask2mm", {})

POWER_NETS = ["GND", "+3V3", "VBUS", "VBAT"]

SUPERMINI_PINS = {
    "1": "GPIO5", "2": "GPIO6", "3": "GPIO7", "4": "GPIO8", "5": "GPIO9", "6": "GPIO10",
    "7": "GPIO20", "8": "GPIO21", "9": "GPIO0", "10": "GPIO1", "11": "GPIO2", "12": "GPIO3",
    "13": "GPIO4", "14": "3V3", "15": "GND", "16": "5V",
}


def nets():
    out = {}
    for p in PARTS:
        for pin, net in p["pins"].items():
            if net:
                out.setdefault(net, []).append((p["ref"], pin))
    return out


if __name__ == "__main__":
    n = nets()
    for name in sorted(n):
        print(f"{name:12s} " + " ".join(f"{r}.{p}" for r, p in n[name]))
    single = [k for k, v in n.items() if len(v) < 2]
    print("single-pin nets:", single)
