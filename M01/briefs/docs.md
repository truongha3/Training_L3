# Brief: tài liệu API cho CouponService

**Mục tiêu:** người gọi dùng đúng `CouponService.discount` mà không phải đọc code.
**Phạm vi:** chỉ tạo `docs/API.md`.
**Ngoài phạm vi:** mọi file khác. Không sửa code hay test, phiên khác đang làm.
**Input:** `specs/coupon.md` là hợp đồng, code để lấy chữ ký và kiểu dữ liệu.
**Tool:** Read, Grep, Glob, Write và Edit trong phạm vi.
**Output:** `docs/API.md` tiếng Việt, dưới 80 dòng, gồm chữ ký, ý nghĩa tham số, quy tắc tính, lỗi ném ra, và đúng một bảng ví dụ theo mẫu:

| Loại | Giá trị | Mức tối thiểu | Tổng tiền | Hết hạn | Ngày dùng | Kết quả |
| --- | --- | --- | --- | --- | --- | --- |
| PERCENT | 10 | 0 | 1000000 | 2026-12-31 | 2026-12-30 | 100000 |

- Bảng có ít nhất 6 dòng. Số viết liền, không dấu chấm hay gạch dưới. Ngày dạng `yyyy-mm-dd`. Cột Kết quả là số tiền giảm hoặc `IllegalArgumentException`.
- Phải có ca tổng tiền bằng đúng mức tối thiểu (mức tối thiểu lớn hơn 0) và ca dùng đúng ngày hết hạn.
- Bảng sẽ được script chạy thật trên code sau khi gộp.
- Viết theo spec. Code đang khác spec thì không ghi vào `docs/API.md`, chỉ nêu trong câu trả lời, vì phiên khác có thể đang sửa chỗ đó.
- Câu nào trong spec chưa rõ thì ghi "chưa xác định", không tự đặt ra quy tắc.

**Trả lời:** tối đa 10 dòng: đã viết gì, chỗ code khác spec (file:dòng), điều chưa rõ.
**Dừng khi:** file có đủ các phần trên. Spec tự mâu thuẫn thì dừng và báo.
