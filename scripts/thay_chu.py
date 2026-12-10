#!/usr/bin/env python3
"""Thay chữ trong file Word (.docx) mà giữ định dạng biểu mẫu.

Dùng: python thay_chu.py <nguon.docx> <dich.docx> <thay.json>
  thay.json: [["chữ cũ", "chữ mới"], ...]  (chữ cũ phải nằm trọn trong một đoạn văn)
Chữ mới có "\\n" -> xuống dòng trong đoạn. Đoạn văn được ghép chữ từ các run; phần thay
mang định dạng của run chứa ký tự đầu tiên của chữ cũ.
Đích không được đã tồn tại (không ghi đè). In JSON: số lần thay của từng cặp.
"""
import json, re, sys, zipfile
from pathlib import Path
from xml.sax.saxutils import escape

RUN = re.compile(r"(<w:r(?:\s[^>]*)?>)(.*?)(</w:r>)", re.S)
TEXT = re.compile(r"(<w:t(?:\s[^>]*)?>)(.*?)(</w:t>)", re.S)


def unesc(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


def xu_ly_doan(p, cap, dem):
    runs = [m for m in RUN.finditer(p) if TEXT.search(m.group(2))]
    if not runs:
        return p
    texts = [unesc("".join(t.group(2) for t in TEXT.finditer(r.group(2)))) for r in runs]
    full = "".join(texts)
    if not any(c[0] in full for c in cap):
        return p
    # vị trí bắt đầu mỗi run
    starts, pos = [], 0
    for t in texts:
        starts.append(pos); pos += len(t)
    new_texts = list(texts)
    for i, (cu, moi) in enumerate(cap):
        while True:
            full = "".join(new_texts)
            k = full.find(cu)
            if k < 0 or not cu:
                break
            dem[i] += 1
            # tính lại starts
            starts, pos = [], 0
            for t in new_texts:
                starts.append(pos); pos += len(t)
            end = k + len(cu)
            first = next(j for j in range(len(new_texts)) if starts[j] <= k < starts[j] + len(new_texts[j]))
            for j in range(len(new_texts)):
                s, e = starts[j], starts[j] + len(new_texts[j])
                if e <= k or s >= end:
                    continue
                a, b = max(k, s) - s, min(end, e) - s
                t = new_texts[j]
                new_texts[j] = t[:a] + (moi if j == first else "") + t[b:]
            if moi.find(cu) >= 0:
                break  # tránh lặp vô hạn
    out, last = [], 0
    for r, t in zip(runs, new_texts):
        head, body, tail = r.group(1), r.group(2), r.group(3)
        first_t = True

        def sub_t(m):
            nonlocal first_t
            if not first_t:
                return ""
            first_t = False
            parts = escape(t).split("\n")
            return '<w:t xml:space="preserve">' + '</w:t><w:br/><w:t xml:space="preserve">'.join(parts) + "</w:t>"
        body = TEXT.sub(sub_t, body)
        out.append(p[last:r.start()] + head + body + tail)
        last = r.end()
    out.append(p[last:])
    return "".join(out)


def main():
    src, dst, js = map(Path, sys.argv[1:4])
    if dst.exists():
        raise SystemExit("File đích đã có: đặt tên mới (fixNN), không ghi đè")
    cap = json.loads(js.read_text(encoding="utf-8"))
    dem = [0] * len(cap)
    with zipfile.ZipFile(src) as z:
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, d in items:
            if re.fullmatch(r"word/(document|header\d*|footer\d*)\.xml", info.filename):
                x = d.decode("utf-8")
                x = re.sub(r"<w:p(?:\s[^>]*)?>.*?</w:p>", lambda m: xu_ly_doan(m.group(0), cap, dem), x, flags=re.S)
                d = x.encode("utf-8")
            zo.writestr(info, d)
    print(json.dumps({"ok": True, "file": str(dst), "so_lan_thay": {c[0][:60]: n for c, n in zip(cap, dem)}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
