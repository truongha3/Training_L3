# Brief: review API của CouponService

**Mục tiêu:** chỉ ra chỗ API public (`CouponService`, `Coupon`) sai spec, dễ dùng sai hoặc thiếu kiểm tra đầu vào.
**Phạm vi:** chỉ tạo `docs/REVIEW-API.md`.
**Ngoài phạm vi:** mọi file khác. Không sửa code, không viết test hay tài liệu API, phiên khác đang làm.
**Input:** `specs/coupon.md`, `src/main/java/`, `src/test/java/`.
**Tool:** Read, Grep, Glob, Write và Edit trong phạm vi.
**Output:** `docs/REVIEW-API.md` tiếng Việt, dưới 60 dòng, có đúng một bảng theo mẫu, xếp từ nặng tới nhẹ:

| Mức | Vị trí | Vấn đề | Đề xuất |
| --- | --- | --- | --- |
| Cao | `CouponService.java:1` | Input nào dẫn tới kết quả sai nào | Cách sửa |

- Mức là `Cao`, `Vừa` hoặc `Thấp`. Vị trí là tên file Java kèm một số dòng có thật. Trong ô không dùng ký tự `|`.
- Mỗi phát hiện phải kiểm được từ code hoặc spec. Tối đa 8 phát hiện, không kể góp ý về cách trình bày.
- Ngay dưới tiêu đề ghi rõ đây là review trên bản trước khi gộp các nhánh.

**Trả lời:** tối đa 10 dòng: số phát hiện theo mức, phát hiện nặng nhất, điều không kiểm chứng được.
**Dừng khi:** đã đọc hết `src/` và `specs/`, và file có bảng đúng mẫu.
