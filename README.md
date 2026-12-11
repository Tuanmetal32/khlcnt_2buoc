# khlcnt_2buoc

Bot nhóm Zalo "268_QY_KHLCNT_2buoc": Claude hỗ trợ lập kế hoạch lựa chọn nhà thầu (KHLCNT) dự án 2 bước.
Chạy chung phiên Zalo của bot `~/zalo-bot/listen.mjs` (gọi `handleKhlcnt` và `startKhlcnt` trong `zalo/nhom.mjs`).

## Lệnh trong nhóm
- `/moi <tên việc>`: tạo công việc mới (thư mục `du_an/NN. Ten/` gồm `01. Goc`, `02. Lam viec`, `03. Ket qua`)
- `/tiep <tên|số>`: mở lại công việc cũ
- `/folder`: gửi folder công việc hiện tại
- `/try`: làm lại yêu cầu gần nhất
- `/list`: thống kê các việc, mới tới cũ
- `/mau`: gửi mẫu hồ sơ (`/mau them` lưu file vừa gửi làm mẫu)
- `/?`: danh sách lệnh

## Quy trình
1. Gửi file Tổng mức đầu tư (.xlsx có sheet "Tổng mức đầu tư") → bot tự điền biểu mẫu `bieu_mau/Ke hoach LCNT.xlsx` (không có trong repo, tự đặt vào; tương tự `To trinh KHLCNT.docx`, `QD phe duyet KHLCNT.docx`) (`scripts/dien_kh_lcnt.py`) và gửi lại kèm câu hỏi duyệt.
2. Nhắn OK → Claude soạn Tờ trình và Quyết định phê duyệt KHLCNT từ KH LCNT + QĐ phê duyệt thiết kế sau TKCS, số TTr/QĐ để trống.
3. Nhắn nội dung sửa → bản mới `fixNN` (không ghi đè), gửi lại; OK lần cuối → tạm kết thúc phiên.

## Công cụ
- `scripts/dien_kh_lcnt.py`: nhặt số liệu TMDT → sheet "KH LCNT (3)" (sửa XML, giữ định dạng)
- `scripts/sua_o.py`: sửa ô Excel giữ định dạng, tự tính lại công thức (LibreOffice)
- `scripts/thay_chu.py`: thay chữ trong .docx giữ định dạng
- `scripts/doc_o.py`: in các ô có giá trị của một sheet

Cần: Node 18+, zca-js (từ bot chung), Python có openpyxl, LibreOffice (`soffice`).

Cấu hình: chép `zalo/config.example.json` thành `zalo/config.json` và điền ID nhóm.
