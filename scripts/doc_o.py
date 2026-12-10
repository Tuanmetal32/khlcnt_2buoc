#!/usr/bin/env python3
"""In các ô có giá trị của một sheet: python doc_o.py <file.xlsx> [<sheet>]  (kèm công thức nếu có)."""
import sys, warnings
import openpyxl
warnings.filterwarnings("ignore")
f = sys.argv[1]
v = openpyxl.load_workbook(f, data_only=True)
c = openpyxl.load_workbook(f)
sh = sys.argv[2] if len(sys.argv) > 2 else v.sheetnames[0]
if sh not in v.sheetnames:
    sys.exit(f"Không có sheet {sh}. Các sheet: {v.sheetnames}")
for row in c[sh].iter_rows():
    for o in row:
        if o.value is None:
            continue
        val = v[sh][o.coordinate].value
        print(o.coordinate, repr(val) + (f"   [={o.value[1:]}]" if isinstance(o.value, str) and o.value.startswith("=") else ""))
