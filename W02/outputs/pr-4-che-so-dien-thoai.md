# Kết quả kiểm PR: pr-4-che-so-dien-thoai

**Kết luận: `pass`**

## Vấn đề

1. **3 ký tự cuối được ghi nguyên văn, có thể chứa ký tự điều khiển làm ngắt dòng log** (medium × possible = 4 điểm, nhánh security)
   - Chấm: PhoneMask.java dòng 14 nối thẳng phone.substring(phone.length() - VISIBLE) và không lọc ký tự. Với "0912\nAB" (7 ký tự), hàm trả "***\nAB", nên ký tự xuống dòng lọt ra ngoài. Hàm vẫn đúng yêu cầu của PR là giữ 3 ký tự cuối, đây chỉ là thiếu một lớp phòng thủ. Kẻ tấn công chèn được tối đa 2 ký tự sau dấu xuống dòng nên khó giả một dòng log có nghĩa. Ảnh hưởng thật còn tuỳ nơi gọi có kiểm tra định dạng số và logger có escape hay không, cả hai đều không có trong diff.
   - S1 `PhoneMask.java:14` (tự khai medium): 3 ký tự cuối được đưa ra nguyên văn, kể cả ký tự điều khiển. Ví dụ mask("0912\nAB") trả "***\nAB", làm dòng log bị ngắt và có thể chèn thêm tối đa 2 ký tự vào đầu dòng mới. Mức khai thác rất hạn chế, và còn tuỳ nơi gọi (không có trong diff) đã kiểm tra định dạng số trước hay chưa, cũng như logger có tự escape hay không. Cách sửa: Trước khi trả về, thay ký tự điều khiển trong phần đuôi, ví dụ tail.replaceAll("\\p{Cntrl}", "?"). Cách khác là trả "***" khi 3 ký tự cuối không phải toàn chữ số.

## Mâu thuẫn giữa hai bên

Không có.
