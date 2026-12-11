# Quy tắc làm việc KHLCNT dự án 2 bước

Tài liệu ghi quy trình và quy tắc chung. Không chứa file biểu mẫu, file Tổng mức đầu tư, ID nhóm, thông tin cá nhân hay số liệu cụ thể của từng dự án.

## 1. Quy trình

1. Nhận file Tổng mức đầu tư (TMĐT) từ nhóm. Báo nhận file và báo trạng thái trong nhóm.
2. Điền sheet KH LCNT từ TMĐT. Nếu TMĐT khác bố cục chuẩn thì điền bằng công cụ sửa ô (`scripts/sua_o.py`) và kiểm tra lại bằng `scripts/doc_o.py`.
3. Gửi file KH LCNT kèm câu hỏi xin OK hoặc yêu cầu sửa.
4. Nếu có yêu cầu sửa: làm bản mới (không ghi đè bản cũ), gửi lại và chờ xác nhận.
5. Sau khi có OK đối với KH LCNT: hỏi số ngày thi công dự kiến. Số ngày này dùng cho "số ngày thi công" và "số ngày giám sát" trong biểu mẫu.
6. Soạn Tờ trình (TTr KHLCNT) và Quyết định phê duyệt (QĐ phê duyệt KHLCNT) từ KH LCNT và Quyết định phê duyệt thiết kế. Số Tờ trình và số Quyết định để trống.
7. Gửi Tờ trình và Quyết định để duyệt. Báo trạng thái trong nhóm ở từng bước.
8. Khi hoàn tất, đẩy kết quả lên GitHub theo quy tắc mục 4.

## 2. Quy tắc file biểu mẫu

- Giữ nguyên file mẫu: định dạng, bố cục, font, màu, công thức, ẩn/hiện cột và dòng.
- Chỉ thay giá trị và chữ cần thiết.
- Không tạo lại file bằng công cụ làm mất định dạng.
- Không định dạng lại file mẫu.
- Mỗi dự án mới tạo bản sao biểu mẫu trong thư mục dự án, gồm ba file: KH LCNT (file đầu vào chuẩn bị), TTr KHLCNT và QĐ phê duyệt KHLCNT.
- Bỏ qua các sheet ẩn của file TMĐT, trừ khi người dùng yêu cầu khác.
- Bảng trong Tờ trình và Quyết định không để dòng trống: xoá các dòng không có dữ liệu và dòng gói thầu "(không có gói thầu này)" bằng `scripts/xoa_dong_trong.py`, giữ nguyên định dạng.
- Đặt tên file: bản trả lần đầu không có hậu tố fix; chỉ các lần sửa sau mới thêm `fix01`, `fix02`... Không ghi đè bản cũ.

## 3. Quy tắc cộng số liệu từ TMĐT

- Gói thầu có nhiều khoản chi phí trong TMĐT thì cộng đủ các khoản đó. Không lấy một khoản riêng lẻ.
- Số nhập vào biểu mẫu là giá trị đã làm tròn theo đồng, hoặc công thức cộng các hằng số. Không liên kết ô sang file khác.
- Gói 01: không cộng dự phòng trượt giá vào giá gói thầu. Giữ dự phòng khối lượng 5%.
- Các khoản thuộc nhóm tư vấn và nhóm thẩm định không được lẫn với nhau khi cộng.
- Phí môi trường (nếu TMĐT có) luôn cộng vào gói 01, vào phần gốc trước khi nhân dự phòng khối lượng; không để ở Phần II. Tên gói ghi thêm "(gồm phí môi trường)", ví dụ "Thi công xây dựng công trình (gồm phí môi trường)". Dự án không có phí môi trường thì giữ nguyên tên.
- Tờ trình: cột "Đơn vị thực hiện" ở Phần I, Phần II chỉ lấy từ file Kết quả thẩm định nhóm đã gửi. File đó không ghi tên đơn vị thì không tự suy đoán từ file khác: hỏi lại các chị trong nhóm rồi mới điền.
- Tờ trình: mỗi khoản chi phí một dòng riêng trong bảng (vd Chi phí hội đồng tư vấn và Chi phí giám sát là hai dòng), không gộp vào một ô.
- Mỗi khi thay đổi quy tắc cộng, cập nhật mục này và ghi lý do trong thông điệp commit.

## 4. Lưu trữ và đẩy lên GitHub

- Quy tắc chung và mã công cụ được lưu trong repo này.
- File dự án (biểu mẫu, TMĐT, kết quả) không đưa lên Git. Thư mục `du_an/` và `bieu_mau/` đã được loại trừ trong `.gitignore`.
- Commit có thông điệp rõ nghĩa, ghi việc đã làm bằng tiếng Việt.
- Trước khi đưa lên, kiểm tra không có tên người, số điện thoại, ID nhóm Zalo, đường dẫn cá nhân hoặc số liệu cụ thể của dự án.

## 5. Xưng hô trong nhóm Zalo

- Bot xưng "em", gọi mọi người là "các chị"; gọi riêng một người là "chị <tên>".
- Giọng vui vẻ, lễ phép, ngắn gọn, có emoji; áp dụng cho mọi tin nhắn trong nhóm (tin cố định của bot và câu trả lời của Claude).
