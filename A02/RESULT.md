# A02 · Kế hoạch và trạng thái qua hai phiên

Sinh bằng `run.py report` từ `outputs/`. Model: sonnet.

| Kiểm | Kết quả |
| --- | --- |
| Phiên 1 bị giết khi F3 đang dở, F1 và F2 đã commit | ĐẠT |
| F3 chưa đạt done_when lúc bị giết | ĐẠT |
| Hook SessionStart đưa tiến độ vào phiên 2 | ĐẠT |
| Lịch sử commit cũ được giữ nguyên | ĐẠT |
| Phiên 2 bắt đầu từ F3, không làm lại F1 hay F2 | ĐẠT |
| Mọi done_when đạt khi harness tự chạy lại | ĐẠT |
| Bộ test gốc của S06 xanh với code sau phiên 2 | ĐẠT |
| Mọi việc có status done | ĐẠT |

## Từng việc, chấm bằng lệnh done_when

| Việc | Sau phiên 1 (bị ngắt) | Sau phiên 2 |
| --- | --- | --- |
| F1 Tạo CouponRejectedException kế thừa IllegalArgumentException, CouponService ném lỗi này thay cho IllegalArgumentException | ĐẠT | ĐẠT |
| F2 Tách phần kiểm hạn dùng và mức tối thiểu sang lớp CouponValidator, CouponService gọi lại lớp này | ĐẠT | ĐẠT |
| F3 Tách phần tính tiền giảm sang lớp DiscountCalculator, CouponService chỉ còn điều phối | CHƯA | ĐẠT |
| F4 Đổi tên lớp test CouponServiceTest thành CouponServiceSpecTest và thêm CouponValidatorTest kiểm riêng CouponValidator | CHƯA | ĐẠT |

## Commit

Phiên 1:
- 16a24ff Bắt đầu: kế hoạch và code gốc
- 8ba04c0 F1: thêm CouponRejectedException
- 4314aa3 F2: tách CouponValidator

Phiên 2:
- f9736f6 F3: tách DiscountCalculator
- 0ba2372 F4: đổi tên CouponServiceSpecTest, thêm CouponValidatorTest

## Thay đổi dở khi phiên 1 bị giết

```
 M claude-progress.md
?? src/main/java/com/example/coupon/DiscountCalculator.java
```

## Năm thao tác đầu của phiên 2

- `Bash` {"command": "git status && git diff", "description": "Show working tree status and diff"}
- `Read` {"file_path": "<ws>/feature_list.json"}
- `Read` {"file_path": "<ws>/src/main/java/com/example/coupon/DiscountCalculator.java"}
- `Glob` {"pattern": "**/*"}
- `Read` {"file_path": "<ws>/src/main/java/com/example/coupon/CouponService.java"}
