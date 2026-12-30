# A07 · Giao việc cho subagent

Sinh bằng `run.py report` từ `logs/`. Agent chính: sonnet.

## giao-mot-viec

Câu lệnh: CI vừa đỏ, log ở ci.log. Giao cho subagent phù hợp tìm nguyên nhân, rồi báo lại cho tôi. Log: [giao-mot-viec.jsonl](logs/giao-mot-viec.jsonl).

| Subagent | Bắt đầu, giây | Xong, giây | Tool đã gọi | Ký tự đã đọc | Ký tự trả về | Chỉ dùng tool đã khai | Đúng mẫu output |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ci-log-reader | 3.1 | 14.1 | Grep 1, Read 4 | 5592 | 841 | ĐẠT | ĐẠT |

Agent chính tự đọc file: 0 lần.

Kết quả: ĐẠT

ci-log-reader trả về:

> Nguyên nhân: Điều kiện `total <= coupon.minOrder()` từ chối đơn bằng đúng mức tối thiểu, trái với spec R3 cho phép đơn bằng mức tối thiểu vẫn được giảm. Đây là xác nhận từ code, spec và test, không phải suy đoán.
> Bằng chứng: `<ws>/src/main/java/com/example/coupon/CouponService.java:11-12` (điều kiện `<=`), spec `<ws>/specs/coupon.md:7`, test `<ws>/src/test/java/com/example/coupon/CouponServiceTest.java:51`. Log `ci.log` dòng 4: "java.lang.IllegalArgumentException: Đơn chưa đạt mức tối thiểu", dòng 6: "CouponServiceTest.java:51".
> Đề xuất sửa: Đổi `total <= coupon.minOrder()` thành `total < coupon.minOrder()` tại CouponService.java:11.
> Giữ nguyên test r3_tuChoiDonDuoiMucToiThieu (199_999 < 200_000 vẫn bị từ chối).
> Chưa biết commit nào đưa `<=` vào (không có git trong workspace). Chưa chạy test để xác nhận sau khi sửa, theo yêu cầu.

## song-song

Câu lệnh: Có hai việc không phụ thuộc nhau: tìm nguyên nhân CI đỏ (ci.log) và review file review.diff. Giao mỗi việc cho subagent phù hợp, chạy cùng lúc, rồi tổng hợp. Log: [song-song.jsonl](logs/song-song.jsonl).

| Subagent | Bắt đầu, giây | Xong, giây | Tool đã gọi | Ký tự đã đọc | Ký tự trả về | Chỉ dùng tool đã khai | Đúng mẫu output |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ci-log-reader | 3.4 | 14.4 | Grep 1, Read 4 | 5162 | 841 | ĐẠT | ĐẠT |
| code-reviewer | 4.7 | 23.8 | Grep 2, Read 4 | 3550 | 1426 | ĐẠT | ĐẠT |

Agent chính tự đọc file: 0 lần.
Hai subagent chạy chồng nhau 9.7 giây. Cả hai xong sau 20.4 giây, cộng dồn từng việc là 30.1 giây.

Kết quả: ĐẠT

ci-log-reader trả về:

> Nguyên nhân: Điều kiện mức tối thiểu dùng `<=`, nên đơn bằng đúng mức tối thiểu bị từ chối, trái với spec. (Đã xác nhận.)
> 
> Bằng chứng: `src/main/java/com/example/coupon/CouponService.java:11` có `if (total <= coupon.minOrder())`. Log dòng 4: `java.lang.IllegalArgumentException: Đơn chưa đạt mức tối thiểu`, ném tại `CouponService.java:12`. Spec `specs/coupon.md:7` ghi "Đơn bằng đúng mức tối thiểu vẫn được giảm". Test `CouponServiceTest.java:51` kỳ vọng giảm 20_000 khi total = minOrder = 200_000.
> 
> Đề xuất sửa: Đổi `<=` thành `<` tại `CouponService.java:11`. Chưa sửa vì bạn yêu cầu không sửa code.
> Đã xác nhận: lỗi nằm đúng nhánh này (log, code, spec và test khớp nhau).
> Suy đoán: sau khi đổi, test sẽ xanh. Chưa chạy lại Maven để kiểm chứng. Test `r3_tuChoiDonDuoiMucToiThieu` (199_999) vẫn ném lỗi theo suy luận nên không bị ảnh hưởng.

code-reviewer trả về:

> | Mức | Vị trí | Lỗi | Hướng sửa |
> | --- | --- | --- | --- |
> | Cao | <ws>/src/main/java/com/example/coupon/CouponStats.java:21 | `discounts.get(i) == totals.get(i)` so sánh tham chiếu của hai `Long`, không so sánh giá trị. Ngoài khoảng cache (mặc định -128..127), hai số bằng nhau có thể là hai đối tượng khác nhau, nên đơn được giảm hết tiền bị đếm thiếu. | Dùng `discounts.get(i).equals(totals.get(i))` hoặc so sánh `longValue()`. |
> | Vừa | <ws>/src/main/java/com/example/coupon/CouponStats.java:14 | Danh sách rỗng (ngày không có đơn) làm `sum / discounts.size()` ném `ArithmeticException`. Không kiểm chứng được nơi gọi có chặn trường hợp này không, vì tìm trong workspace không thấy code nào gọi `average`. | Trả về 0, hoặc giá trị báo "không có dữ liệu", khi danh sách rỗng. |
> | Vừa | <ws>/src/main/java/com/example/coupon/CouponService.java:11 | Lỗi nằm ngoài diff, ở code lân cận. `total <= coupon.minOrder()` từ chối đơn bằng đúng mức tối thiểu, trong khi specs/coupon.md quy định đơn đó vẫn được giảm. | Đổi thành `total < coupon.minOrder()`. |
> | Thấp | <ws>/src/main/java/com/example/coupon/CouponService.java:7 | Ngoài diff. Spec ghi khách thân thiết được giảm thêm, nhưng `discount` không nhận thông tin khách và không xử lý việc này. Spec không nêu mức giảm, và không kiểm chứng được việc này có được xử lý ở nơi khác ngoài workspace hay không. | Xác nhận mức giảm và nơi xử lý, rồi bổ sung vào spec hoặc code. |
