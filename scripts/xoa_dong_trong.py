#!/usr/bin/env python3
"""Xoá các dòng trống (không có dữ liệu) trong bảng của file Word .docx, giữ nguyên định dạng còn lại.

Dùng: python xoa_dong_trong.py <nguon.docx> <dich.docx> [--danh-dau "(không có gói thầu này)" ...]
Một dòng bảng bị xoá khi:
  - mọi ô, trừ ô đầu (cột STT), đều không có chữ; hoặc
  - dòng có chứa một trong các cụm --danh-dau (mặc định: "(không có gói thầu này)").
Không xoá dòng tiêu đề (dòng đầu của bảng) và dòng có chữ "Tổng".
Ô gộp dọc (vMerge) được nối lại cho đúng khi xoá dòng bắt đầu nhóm gộp.
Đích không được đã tồn tại (không ghi đè). In JSON số dòng đã xoá.
"""
import json, re, sys, zipfile
from pathlib import Path

TR = re.compile(r"<w:tr[ >].*?</w:tr>", re.S)
TC = re.compile(r"<w:tc[ >].*?</w:tc>", re.S)
TXT = re.compile(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", re.S)


def chu(x):
    return "".join(TXT.findall(x)).strip()


def xu_ly_bang(tbl, danh_dau, dem):
    rows = list(TR.finditer(tbl))
    if len(rows) < 2:
        return tbl
    keep = []
    for i, r in enumerate(rows):
        x = r.group(0)
        cells = TC.findall(x)
        texts = [chu(c) for c in cells]
        full = " ".join(texts)
        xoa = False
        if i > 0 and "Tổng" not in full and "TỔNG" not in full:
            if any(d in full for d in danh_dau):
                xoa = True
            elif len(cells) >= 2 and not any(texts[1:]):
                xoa = True
        keep.append(not xoa)
    if all(keep):
        return tbl
    # nối lại ô gộp dọc: nếu dòng bị xoá có ô restart thì ô continue ngay dưới thành restart
    new_rows = [r.group(0) for r in rows]
    for i, k in enumerate(keep):
        if k:
            continue
        dem[0] += 1
        cells = TC.findall(new_rows[i])
        for ci, c in enumerate(cells):
            if 'w:vMerge w:val="restart"' in c:
                for j in range(i + 1, len(new_rows)):
                    if not keep[j]:
                        continue
                    cj = TC.findall(new_rows[j])
                    if ci < len(cj) and re.search(r"<w:vMerge/>|<w:vMerge\s*/>", cj[ci]):
                        cnew = re.sub(r"<w:vMerge\s*/>", '<w:vMerge w:val="restart"/>', cj[ci], count=1)
                        new_rows[j] = new_rows[j].replace(cj[ci], cnew, 1)
                    break
    out, last = [], 0
    for r, k, nr in zip(rows, keep, new_rows):
        out.append(tbl[last:r.start()])
        if k:
            out.append(nr)
        last = r.end()
    out.append(tbl[last:])
    return "".join(out)


def main():
    a = sys.argv[1:]
    src, dst = Path(a[0]), Path(a[1])
    danh_dau = [a[i + 1] for i, x in enumerate(a) if x == "--danh-dau"] or ["(không có gói thầu này)"]
    if dst.exists():
        raise SystemExit("File đích đã có: đặt tên mới (fixNN), không ghi đè")
    dem = [0]
    with zipfile.ZipFile(src) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, d in items:
            if info.filename == "word/document.xml":
                x = d.decode("utf-8")
                x = re.sub(r"<w:tbl>.*?</w:tbl>", lambda m: xu_ly_bang(m.group(0), danh_dau, dem), x, flags=re.S)
                d = x.encode("utf-8")
            zo.writestr(info, d)
    print(json.dumps({"ok": True, "file": str(dst), "so_dong_da_xoa": dem[0]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
