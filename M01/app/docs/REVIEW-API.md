# Review API: CouponService và Coupon

> Đây là review trên bản **trước khi gộp các nhánh** (nhánh `m01/review`). Số dòng và nhận xét có thể không còn đúng sau khi gộp.

Đối chiếu với `specs/coupon.md`. Kết luận rút ra từ việc đọc code, chưa chạy test.

| Mức | Vị trí | Vấn đề | Đề xuất |
| --- | --- | --- | --- |
| Cao | `CouponService.java:11` | `total = 200000`, `minOrder = 200000` bị ném `IllegalArgumentException`, trong khi spec nói bằng đúng mức tối thiểu vẫn được giảm. Test `r3_donBangDungMucToiThieuVanDuocGiam` mâu thuẫn với code này | Đổi điều kiện thành `total < coupon.minOrder()` |
| Cao | `Coupon.java:6` | `value` không được kiểm tra. `PERCENT` hoặc `FIXED` với `value = -10` cho số tiền giảm âm. `PERCENT` với `value = 1000` (gõ nhầm) giảm toàn bộ đơn mà không báo lỗi | Thêm compact constructor: `value >= 0`, và `value <= 100` khi là `PERCENT` |
| Vừa | `CouponService.java:7` | Spec yêu cầu khách thân thiết được giảm thêm, nhưng chữ ký không nhận thông tin khách nên khách thân thiết chỉ được giảm như khách thường | Chốt mức giảm thêm và cách nhận biết khách trong spec, rồi bổ sung tham số và logic |
| Thấp | `CouponService.java:15` | `total * value` tràn `long` mà không báo lỗi. Ví dụ `total = 1000000000000000000`, `value = 10` cho số tiền giảm âm. Chỉ xảy ra với số tiền lớn phi thực tế | Tính `total / 100 * value + total % 100 * value / 100` sau khi đã chặn `value` trong khoảng 0 đến 100 |
| Thấp | `CouponService.java:7` | `total` âm và `minOrder` âm không bị chặn. `total = -100`, `minOrder = -1000`, giảm 10% trả về `-10` | Từ chối `total < 0` trong `discount` và `minOrder < 0` trong constructor của `Coupon` |
| Thấp | `Coupon.java:6` | `type` và `expiresOn` nhận `null`, lỗi chỉ lộ ra dưới dạng `NullPointerException` khi gọi `discount`. `coupon` hoặc `today` bằng `null` cũng vậy | Dùng `Objects.requireNonNull` kèm tên trường trong constructor và đầu `discount` |
| Thấp | `Coupon.java:6` | `value` và `minOrder` cùng kiểu `long` và đứng cạnh nhau, `value` lại đổi nghĩa theo `type`. Đảo hai đối số vẫn biên dịch được và cho số tiền giảm sai | Thêm factory đặt tên rõ như `Coupon.percent(...)`, `Coupon.fixed(...)`, hoặc tách kiểu cho tiền và phần trăm |
