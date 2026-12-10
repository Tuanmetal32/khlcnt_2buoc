#!/usr/bin/env python3
"""Sửa ô Excel mà giữ nguyên định dạng (sửa thẳng XML), rồi tính lại giá trị các công thức.

Dùng: python sua_o.py <nguon.xlsx> <dich.xlsx> "KH LCNT (3)!E34=241428029" "KH LCNT (3)!E30==9227679+94777891" "Sheet!D28=chữ"
  - Giá trị bắt đầu bằng "=" là công thức (vd "E30==A1+B1" -> công thức A1+B1).
  - Số -> ô số; còn lại -> ô chữ (inline string).
Ô phải đã có trong biểu mẫu (có định dạng); không thêm dòng/cột.
Đích không được trùng nguồn và không được đã tồn tại (không ghi đè).
"""
import json, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import openpyxl


def sheet_paths(z):
    wb = z.read("xl/workbook.xml").decode()
    rels = z.read("xl/_rels/workbook.xml.rels").decode()
    rmap = dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"', rels)) | {a: b for b, a in re.findall(r'Target="([^"]+)"[^>]*Id="([^"]+)"', rels)}
    out = {}
    for m in re.finditer(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb):
        name = m.group(1).replace("&amp;", "&")
        t = rmap[m.group(2)].lstrip("/")
        out[name] = t if t.startswith("xl/") else "xl/" + t
    return out


def la_so(s):
    try:
        float(s.replace(",", "."))
        return re.fullmatch(r"-?\d+([.,]\d+)?", s.strip()) is not None
    except ValueError:
        return False


def dat(xml, ref, gia_tri):
    m = re.search(rf'<c r="{ref}"([^>]*?)(/>|>(.*?)</c>)', xml, re.S)
    if not m:
        raise SystemExit(f"Ô {ref} không có trong biểu mẫu (chỉ sửa được ô đã có)")
    attrs = re.sub(r'\s+t="[^"]*"', "", m.group(1))
    if gia_tri.startswith("="):
        new = f'<c r="{ref}"{attrs}><f>{escape(gia_tri[1:])}</f></c>'
    elif gia_tri == "":
        new = f'<c r="{ref}"{attrs}/>'
    elif la_so(gia_tri):
        new = f'<c r="{ref}"{attrs}><v>{gia_tri.strip().replace(",", ".")}</v></c>'
    else:
        new = f'<c r="{ref}"{attrs} t="inlineStr"><is><t xml:space="preserve">{escape(gia_tri)}</t></is></c>'
    return xml[: m.start()] + new + xml[m.end():]


def main():
    src, dst, *ops = sys.argv[1:]
    src, dst = Path(src), Path(dst)
    if dst.exists() or dst.resolve() == src.resolve():
        raise SystemExit("File đích đã có: đặt tên mới (fixNN), không ghi đè")
    with zipfile.ZipFile(src) as z:
        sp = sheet_paths(z)
        items = [(i, z.read(i.filename)) for i in z.infolist()]
    data = {i.filename: d for i, d in items}
    doi = []
    for op in ops:
        m = re.fullmatch(r"(.+)!([A-Z]{1,3}\d+)=(.*)", op, re.S)
        if not m:
            raise SystemExit(f"Sai cú pháp: {op}")
        sh, ref, val = m.groups()
        if sh not in sp:
            raise SystemExit(f"Không có sheet {sh}. Các sheet: {list(sp)}")
        data[sp[sh]] = dat(data[sp[sh]].decode(), ref, val).encode()
        doi.append((sh, ref))
    wbx = data["xl/workbook.xml"].decode()
    if "fullCalcOnLoad" not in wbx:
        wbx = wbx.replace("<calcPr ", '<calcPr fullCalcOnLoad="1" ', 1)
    data["xl/workbook.xml"] = wbx.encode()
    data.pop("xl/calcChain.xml", None)

    def ghi(path):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zo:
            for info, _ in items:
                if info.filename in data:
                    zo.writestr(info, data[info.filename])

    # Tính lại bằng LibreOffice trên bản tạm, lấy giá trị điền vào <v> của các ô công thức
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "a.xlsx"
        goc = dict(data)
        for sh, path in sp.items():  # bỏ giá trị cũ của công thức để LibreOffice buộc phải tính lại
            if path in data:
                data[path] = re.sub(r"(<f[^>]*>.*?</f>|<f[^>]*/>)<v>.*?</v>", r"\1", data[path].decode(), flags=re.S).encode()
        ghi(tmp)
        data.update(goc)
        subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{td}/lo", "--convert-to", "xlsx", "--outdir", f"{td}/out", str(tmp)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
        tinh = openpyxl.load_workbook(f"{td}/out/a.xlsx", data_only=True)
    ket_qua = {}
    for sh, path in sp.items():
        if path not in data or sh not in tinh.sheetnames:
            continue
        ws, xml = tinh[sh], data[path].decode()

        def nap(m):
            ref, attrs, f = m.group(1), m.group(2), m.group(3)
            v = ws[ref].value
            if isinstance(v, bool) or v is None:
                return m.group(0)
            if isinstance(v, (int, float)):
                attrs2 = re.sub(r'\s+t="[^"]*"', "", attrs)
                return f'<c r="{ref}"{attrs2}><f{f}</f><v>{repr(float(v)) if v != int(v) else int(v)}</v></c>'
            attrs2 = re.sub(r'\s+t="[^"]*"', "", attrs) + ' t="str"'
            return f'<c r="{ref}"{attrs2}><f{f}</f><v>{escape(str(v))}</v></c>'
        xml = re.sub(r'<c r="([A-Z]+\d+)"([^>]*?)><f(.*?)</f>(?:<v>.*?</v>)?</c>', nap, xml, flags=re.S)
        data[path] = xml.encode()
        for s2, ref in doi:
            if s2 == sh:
                ket_qua[f"{sh}!{ref}"] = ws[ref].value
    dst.parent.mkdir(parents=True, exist_ok=True)
    ghi(dst)
    print(json.dumps({"ok": True, "file": str(dst), "o_da_sua": ket_qua}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
