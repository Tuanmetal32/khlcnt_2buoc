#!/usr/bin/env python3
"""Nhặt số liệu sheet "Tổng mức đầu tư" (TMDT) và điền vào sheet "KH LCNT (3)" của biểu mẫu Ke hoach LCNT.xlsx.

Dùng: python dien_kh_lcnt.py <TMDT.xlsx> <ra.xlsx> [--mau <Ke hoach LCNT.xlsx>]
In ra một dòng JSON kết quả. Mã thoát 3 = file không có sheet Tổng mức đầu tư.

Chỉ thay số liệu (giá trị / hằng số trong công thức) và giá trị đã tính của các ô,
không đụng tới định dạng: sửa thẳng XML của sheet, giữ nguyên mọi phần khác của file.
"""
import json, re, shutil, sys, unicodedata, zipfile
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parent.parent
MAU_MAC_DINH = ROOT / "bieu_mau" / "Ke hoach LCNT.xlsx"
SHEET_XML = "xl/worksheets/sheet2.xml"  # "KH LCNT (3)"


def kd(s):
    s = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


# Khoản mục TMDT: khoá -> regex trên nội dung (cột B, không dấu, chữ thường). Lấy dòng đầu tiên khớp.
KHOAN = {
    "xd": r"^chi phi xay dung$",
    "tb": r"^chi phi thiet bi$",
    "qlda": r"^chi phi quan ly du an",
    "ks_dc": r"khao sat dia chat",
    "ks_dh": r"khao sat dia hinh",
    "lap_nckt": r"^chi phi lap bao cao nghien cuu kha thi",
    "tt_nckt": r"tham tra bao cao nghien cuu kha thi",
    "tk_bvtc": r"thiet ke ban ve thi cong",
    "tt_tk": r"tham tra thiet ke xay dung",
    "tt_dt": r"tham tra du toan",
    "gs_tc": r"giam sat thi cong xay dung",
    "gs_tb": r"giam sat lap dat",
    "gs_ks": r"giam sat cong tac khao sat",
    "hsmt_xd": r"ho so moi thau.*danh gia.*thi cong xay dung$",
    "hsmt_tb": r"ho so moi thau.*danh gia.*thiet bi xay dung",
    "tdinh_hsmqt": r"tham dinh ho so moi quan tam",
    "tdinh_hsmt": r"tham dinh ho so moi thau",
    "tdinh_kq": r"tham dinh ket qua lua chon nha thau",
    "hdtv": r"hoi dong tu van",
    "tdg_tb": r"tham dinh gia thiet bi",
    "tn_coc": r"thi nghiem dau coc",
    "tn_dien": r"thi nghiem dien",
    "bh": r"^chi phi bao hiem",
    "td_nckt": r"tham dinh bao cao nghien cuu kha thi",
    "td_tkkt": r"tham dinh thiet ke ky thuat",
    "td_dt": r"tham dinh du toan xay dung",
    "td_pccc": r"phong chay va chua chay",
    "vsmt": r"ve sinh moi truong",
    "phi_mt": r"^phi (bao ve )?moi truong",
    "kiem_toan": r"kiem toan doc lap",
    "tt_qt": r"tham tra, phe duyet quyet toan|tham tra phe duyet quyet toan",
    "ngung_dien": r"ngung va cap dien",
    "nt_dien": r"nghiem thu, dong dien|nghiem thu dong dien",
    "dp": r"^chi phi du phong",
    "dp_kl": r"du phong cho yeu to khoi luong",
    "dp_tg": r"du phong cho yeu to truot gia",
    "tong": r"^tong cong$",
    "lam_tron": r"^lam tron$",
}


def doc_tmdt(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ten = next((n for n in wb.sheetnames if kd(n) == "tong muc dau tu"), None)
    if not ten:
        return None, None
    ws = wb[ten]
    kq, o = {}, {}
    # Mỗi khoản: ưu tiên dòng khớp đầu tiên có giá trị khác 0 (bỏ các dòng ẩn/bằng 0 trùng tên)
    for r in range(1, ws.max_row + 1):
        lab = kd(ws.cell(r, 2).value)
        if not lab:
            continue
        h = ws.cell(r, 8).value
        h = float(h) if isinstance(h, (int, float)) else 0.0
        for k, pat in KHOAN.items():
            if re.search(pat, lab) and (k not in kq or (kq[k] == 0 and h != 0)):
                kq[k] = h
                o[k] = f"H{r}"
                if k in ("dp_kl", "dp_tg"):
                    c = ws.cell(r, 3).value
                    kq[k + "_tl"] = float(c) if isinstance(c, (int, float)) else None
                break
    return kq, o


def fmt(x):
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return repr(float(x))


def main():
    a = sys.argv[1:]
    mau = Path(a[a.index("--mau") + 1]) if "--mau" in a else MAU_MAC_DINH
    tmdt, ra = Path(a[0]), Path(a[1])
    v, o = doc_tmdt(tmdt)
    if v is None:
        print(json.dumps({"ok": False, "loi": "Không có sheet 'Tổng mức đầu tư'"}, ensure_ascii=False))
        sys.exit(3)
    thieu = [k for k in KHOAN if k not in v and k != "phi_mt"]
    g = lambda k: round(v.get(k, 0.0))  # số nguyên như biểu mẫu
    tl1 = v.get("dp_kl_tl") or 0.0
    tl2 = v.get("dp_tg_tl") or 0.0
    tong = g("tong")

    # Ô nhập: (giá trị) hoặc (công thức với hằng số, giá trị)
    nhap = {
        "E3": g("ks_dc"), "E4": g("ks_dh"), "E5": g("lap_nckt"), "E6": g("tt_nckt"), "E7": g("td_dt"),
        "E8": g("tk_bvtc"), "E9": g("tt_tk"), "E10": g("tt_dt"), "E11": g("tdg_tb"), "E12": g("td_tkkt"),
        "E13": g("td_pccc"), "E17": g("gs_ks"), "E18": g("td_nckt"),
        "E20": g("qlda"), "E21": g("hdtv"), "E24": g("tt_qt"),
        "E34": g("kiem_toan"), "E36": g("tdinh_hsmqt"), "E38": g("bh"),
    }
    l27_parts = [g("xd"), g("tb"), g("tn_coc"), g("ngung_dien"), g("nt_dien"), g("tn_dien"), g("vsmt")]
    if g("phi_mt"):  # quy tắc 11/12/2026: phí môi trường luôn cộng vào gói 01
        l27_parts.append(g("phi_mt"))
    cong_thuc = {
        "L27": "+".join(map(str, l27_parts)),
        "E28": f"L27*(1+{fmt(tl1)})",  # quy tắc 11/12: gói 01 không cộng dự phòng trượt giá
        "E30": f"{g('hsmt_tb')}+{g('hsmt_xd')}",
        "E32": f"{g('tdinh_hsmt')}+{g('tdinh_kq')}",
        "E40": f"{g('gs_tc')}+{g('gs_tb')}",
        "E25": f"{tong}-E2-E20-E24-E27-E33-E31-E29-E21-E39-E35-E37-E22",
    }
    # Tính giá trị
    c = {k: float(x) for k, x in nhap.items()}
    c["E16"] = 0.0
    c["E22"] = 0.0
    c["L27"] = float(sum(l27_parts))
    c["E28"] = c["L27"] * (1 + tl1)
    c["E30"] = float(g("hsmt_tb") + g("hsmt_xd"))
    c["E32"] = float(g("tdinh_hsmt") + g("tdinh_kq"))
    c["E40"] = float(g("gs_tc") + g("gs_tb"))
    for a_, b_ in (("E27", "E28"), ("E29", "E30"), ("E31", "E32"), ("E33", "E34"), ("E35", "E36"), ("E37", "E38"), ("E39", "E40")):
        c[a_] = c[b_]
    c["E2"] = sum(c.get(f"E{r}", 0.0) for r in range(3, 19))
    c["E25"] = tong - c["E2"] - c["E20"] - c["E24"] - c["E27"] - c["E33"] - c["E31"] - c["E29"] - c["E21"] - c["E39"] - c["E35"] - c["E37"] - c["E22"]
    c["E19"] = sum(c.get(f"E{r}", 0.0) for r in range(20, 26))
    c["E26"] = c["E29"] + c["E31"] + c["E27"] + c["E33"] + c["E35"] + c["E37"] + c["E39"]
    c["E41"] = 0.0
    c["E42"] = c["E2"] + c["E19"] + c["E26"] + c["E41"]
    c["E43"] = float(round(c["E42"], -3))
    c["L3"] = c["E3"] + c["E4"]; c["L4"] = c["E5"] + c["E8"]; c["L6"] = c["E6"] + c["E9"] + c["E10"]
    c["L8"] = c["E7"] + c["E11"] + c["E13"] + c["E18"] + c["E12"] + c["E17"]

    # Sửa XML
    ra.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(mau) as z:
        xml = z.read(SHEET_XML).decode("utf-8")
        wbx = z.read("xl/workbook.xml").decode("utf-8")
        items = [(i, z.read(i.filename)) for i in z.infolist()]

    def dat(xml, ref, f=None, val=None):
        m = re.search(rf'<c r="{ref}"([^>]*?)(/>|>(.*?)</c>)', xml)
        if not m:
            raise SystemExit(f"Thiếu ô {ref} trong biểu mẫu")
        attrs = re.sub(r'\s+t="[^"]*"', "", m.group(1))
        inner = (f"<f>{f}</f>" if f else "") + f"<v>{fmt(val)}</v>"
        return xml[: m.start()] + f'<c r="{ref}"{attrs}>{inner}</c>' + xml[m.end():]

    for ref, x in nhap.items():
        xml = dat(xml, ref, val=x)
    # D28: gói 01 chỉ cộng dự phòng khối lượng, không cộng dự phòng trượt giá (quy tắc 11/12/2026)
    d28 = ("CP Thi công xây dựng" + (" công trình (gồm phí môi trường)" if g("phi_mt") else "") + ", chi phí thiết bị, CP TN đầu cọc, CPTN điện, CP ngừng và cấp điện trở lại, "
           "CP nghiệm thu đóng điện, CP vệ sinh MT đô  thị (Tại thành phố - trong đô thị) "
           f"(đã bao gồm {fmt(round(tl1 * 100, 4)).replace('.', ',')}% chi phí dự phòng phát sinh)")
    m28 = re.search(r'<c r="D28"([^>]*?)(/>|>(.*?)</c>)', xml, re.S)
    a28 = re.sub(r'\s+t="[^"]*"', "", m28.group(1))
    xml = xml[: m28.start()] + f'<c r="D28"{a28} t="inlineStr"><is><t xml:space="preserve">{d28}</t></is></c>' + xml[m28.end():]
    for ref, f in cong_thuc.items():
        xml = dat(xml, ref, f=f, val=c[ref])
    cu_f = {"E2": "SUM(E3:E18)", "E19": "SUM(E20:E25)", "E26": "E29+E31+E27+E33+E35+E37+E39", "E27": "E28", "E29": "E30",
            "E31": "E32", "E33": "E34", "E35": "E36", "E37": "E38", "E39": "E40", "E42": "E2+E19+E26+E41",
            "E43": "+ROUND(E42, -3)", "L3": "E3+E4", "L4": "E5+E8", "L6": "E6+E9+E10", "L8": "E7+E11+E13+E18+E12+E17"}
    for ref, f in cu_f.items():
        xml = dat(xml, ref, f=f, val=c[ref])
    # Excel tự tính lại khi mở
    if "fullCalcOnLoad" not in wbx:
        wbx = wbx.replace("<calcPr ", '<calcPr fullCalcOnLoad="1" ', 1)
    with zipfile.ZipFile(ra, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, data in items:
            if info.filename == SHEET_XML:
                data = xml.encode("utf-8")
            elif info.filename == "xl/workbook.xml":
                data = wbx.encode("utf-8")
            zo.writestr(info, data)

    # Kiểm tra
    dp_con = v.get("dp", 0) - (c["E28"] - c["L27"])
    canh_bao = []
    if abs(c["E42"] - v.get("tong", 0)) > 1:
        canh_bao.append(f"E42 lệch tổng TMDT ({fmt(v.get('tong', 0))})")
    if abs(c["E43"] - v.get("lam_tron", 0)) > 0.5:
        canh_bao.append(f"E43 lệch số làm tròn TMDT ({fmt(v.get('lam_tron', 0))})")
    if c["E25"] < 0:
        canh_bao.append("E25 (dự phòng còn lại) âm")
    if abs(c["E25"] - dp_con) > 2:
        canh_bao.append(f"E25 = {c['E25']:,.0f} khác Gdp − dự phòng gói 01 = {dp_con:,.0f}: có khoản bị sót hoặc tính trùng")
    if abs(tl1 - 0.05) > 1e-9:
        canh_bao.append(f"Tỷ lệ dự phòng khối lượng TMDT là {tl1*100:g}%, khác chữ trong ô D28 (5%): sửa lời ô D28")
    if thieu:
        canh_bao.append("Không tìm thấy trong TMDT: " + ", ".join(thieu))
    print(json.dumps({"ok": True, "file": str(ra), "E42": c["E42"], "E43": c["E43"], "E25": c["E25"], "E28": c["E28"],
                      "tong_tmdt": v.get("tong"), "lam_tron_tmdt": v.get("lam_tron"), "goi": {
                          "01": c["E28"], "02": c["E30"], "03": c["E32"], "04": c["E34"], "05": c["E36"], "06": c["E38"], "07": c["E40"]},
                      "canh_bao": canh_bao, "o_nguon": o}, ensure_ascii=False))


if __name__ == "__main__":
    main()
