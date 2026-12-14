"""Watch V1 costed parts list (BOM).

How it works, step by step:
  1. Read bom_prices.csv. Each row is one line of the parts list:
     how many you need (qty) and the price of ONE piece (unit_price).
  2. Turn every price into Thai baht, so all rows can be added together.
  3. line cost = qty x unit price.  Add the lines up per group and overall.
  4. Add 7% Thai VAT on the parts that come from overseas (USD rows),
     since every imported parcel is taxed since 1 January 2026.

Run it from the repo root:  python3 tools/bom_cost.py
Or point it at another price list:  python3 tools/bom_cost.py my_prices.csv
Change a price in docs/bom_prices.csv and run it again to see the new total.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

# The price list lives in docs/, next to BOM.md. Find it from this file's
# own folder so the script works from any directory.
DEFAULT_CSV = Path(__file__).resolve().parent.parent / "docs" / "bom_prices.csv"
CSV_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV

USD_TO_THB = 34.02   # rate used for the quotes, 12-14 December 2026
VAT = 0.07           # Thai VAT on imported parcels

def to_thb(price, currency):
    return price * USD_TO_THB if currency == "USD" else price

with open(CSV_PATH, encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
group_total = defaultdict(float)
imported = 0.0
print(f"{'Group':<17}{'Ref':<10}{'Part':<46}{'Qty':>5}{'Each ฿':>9}{'Line ฿':>9}")
for r in rows:
    qty, price = float(r["qty"]), float(r["unit_price"])
    each = to_thb(price, r["currency"])
    line = qty * each
    group_total[r["group"]] += line
    if r["currency"] == "USD":
        imported += line
    print(f"{r['group']:<17}{r['ref']:<10}{r['part'][:45]:<46}{qty:>5g}{each:>9.2f}{line:>9.2f}")

print()
for g, t in group_total.items():
    print(f"{g:<40}฿{t:8.0f}")
subtotal = sum(group_total.values())
vat = imported * VAT
print(f"{'7% VAT on the imported parts':<40}฿{vat:8.0f}")
print(f"{'TOTAL for one watch':<40}฿{subtotal + vat:8.0f}  (${(subtotal + vat) / USD_TO_THB:.2f})")

# The first watch costs more in cash than one watch's share:
# the factory makes boards in fives, so you pay for all 5 boards now
# (the other 4 are spares or the next watches).
board = next(r for r in rows if r["ref"] == "PCB")
extra_boards = (1 / float(board["qty"]) - 1) * float(board["qty"]) * to_thb(float(board["unit_price"]), board["currency"])
extra_vat = extra_boards * VAT
print(f"{'Cash for your FIRST watch (all 5 boards)':<40}฿{subtotal + vat + extra_boards + extra_vat:8.0f}")
