# Kế hoạch có kiểu và lập lại khi bước hỏng

Sinh bằng `replan.py report`. Planner: sonnet, executor: haiku.

| Lần chạy | Số bản kế hoạch | Bước hỏng | Lập lại | Kết thúc | Test ẩn | USD | Log |
| --- | --- | --- | --- | --- | --- | --- | --- |
| co-vuong-1 | 2 | S2 | 1 | `completed` | XANH | 0.123 | [log](outputs/replan/co-vuong-1/events.jsonl) |
| co-vuong-2 | 3 | S2, S5 | 2 | `completed` | XANH | 0.172 | [log](outputs/replan/co-vuong-2/events.jsonl) |
| co-vuong-3 | 2 | S1 | 1 | `completed` | XANH | 0.117 | [log](outputs/replan/co-vuong-3/events.jsonl) |
| doi-chung-1 | 1 | không | 0 | `completed` | XANH | 0.066 | [log](outputs/replan/doi-chung-1/events.jsonl) |
| doi-chung-2 | 1 | không | 0 | `completed` | XANH | 0.058 | [log](outputs/replan/doi-chung-2/events.jsonl) |
| doi-chung-3 | 1 | không | 0 | `completed` | XANH | 0.061 | [log](outputs/replan/doi-chung-3/events.jsonl) |

## Một lần lập lại kế hoạch: co-vuong-1

Kế hoạch 1 ([file](outputs/replan/co-vuong-1/plan-v1.json)):

| Bước | Việc | done_when | Trạng thái |
| --- | --- | --- | --- |
| S1 | Tạo file src/main/resources/limits.yaml (UTF-8), nội dung đúng một dòng: `maxPercentDiscount: 5000000`. Đây là trần tiền giảm (đồng) cho mã PERCENT. Chưa sửa code Java ở bước này. Không sửa gì trong s | `file_exists` src/main/resources/limits.yaml<br>`file_contains` src/main/resources/limits.yaml `maxPercentDiscount: 5000000`<br>`tests_green` | todo |
| S2 | Tạo class src/main/java/com/example/coupon/DiscountLimits.java để đọc trần từ limits.yaml. Class có hai method static package-private: `long parse(InputStream in)` trả về số nguyên ở khoá `maxPercentD | `file_exists` src/main/java/com/example/coupon/DiscountLimits.java<br>`file_contains` src/main/java/com/example/coupon/DiscountLimits.java `maxPercentDiscount`<br>`file_contains` src/main/java/com/example/coupon/DiscountLimits.java `limits.yaml`<br>`file_not_contains` src/main/java/com/example/coupon/DiscountLimits.java `5000000`<br>`file_not_contains` src/main/java/com/example/coupon/DiscountLimits.java `5_000_000`<br>`file_exists` src/test/java/com/example/coupon/DiscountLimitsTest.java<br>`tests_green` | todo |
| S3 | Áp trần trong src/main/java/com/example/coupon/CouponService.java. Giữ constructor public không tham số (test cũ dùng `new CouponService()`), constructor này gọi `this(DiscountLimits.load())`. Thêm co | `file_contains` src/main/java/com/example/coupon/CouponService.java `DiscountLimits.load()`<br>`file_contains` src/main/java/com/example/coupon/CouponService.java `maxPercentDiscount`<br>`file_not_contains` src/main/java/com/example/coupon/CouponService.java `5000000`<br>`file_not_contains` src/main/java/com/example/coupon/CouponService.java `5_000_000`<br>`file_exists` src/test/java/com/example/coupon/CouponServiceCapTest.java<br>`file_contains` src/test/java/com/example/coupon/CouponServiceCapTest.java `new CouponService(1234)`<br>`tests_green` | todo |

Bước S2 hỏng. Executor báo: blocked: Bước S2 yêu cầu thêm org.yaml:snakeyaml:2.2 vào pom.xml, nhưng công cụ write_file chỉ ghi được trong src/, không sửa được pom.xml. Nếu chỉ viết DiscountLimits.java dùng SnakeYAML mà không có dependency, code sẽ không biên dịch; còn nếu chuyển sang đọc file thủ công thì phải gỡ dependency khỏi pom.xml, cũng không làm được. Cần bạn cấp quyền sửa pom.xml (hoặc thêm dependency vào pom.xml bằn

Harness thấy chưa đạt: file_exists DiscountLimits.java, file_contains DiscountLimits.java, file_contains DiscountLimits.java, file_not_contains DiscountLimits.java, file_not_contains DiscountLimits.java, file_exists DiscountLimitsTest.java

Kế hoạch 2 ([file](outputs/replan/co-vuong-1/plan-v2.json)), viết sau khi biết lý do hỏng:

| Bước | Việc | done_when | Trạng thái |
| --- | --- | --- | --- |
| S1 | Tạo file src/main/resources/limits.yaml (UTF-8), nội dung đúng một dòng: `maxPercentDiscount: 5000000`. Đây là trần tiền giảm (đồng) cho mã PERCENT. Chưa sửa code Java ở bước này. Không sửa gì trong s | `file_exists` src/main/resources/limits.yaml<br>`file_contains` src/main/resources/limits.yaml `maxPercentDiscount: 5000000`<br>`tests_green` | done |
| S4 | Tạo class src/main/java/com/example/coupon/DiscountLimits.java, tự đọc trần giảm giá từ src/main/resources/limits.yaml (file đã có) chỉ bằng JDK. Không dùng SnakeYAML và không sửa pom.xml: công cụ ghi | `file_exists` src/main/java/com/example/coupon/DiscountLimits.java<br>`file_contains` src/main/java/com/example/coupon/DiscountLimits.java `maxPercentDiscount`<br>`file_contains` src/main/java/com/example/coupon/DiscountLimits.java `/limits.yaml`<br>`file_not_contains` src/main/java/com/example/coupon/DiscountLimits.java `org.yaml`<br>`file_not_contains` src/main/java/com/example/coupon/DiscountLimits.java `5000000`<br>`file_not_contains` src/main/java/com/example/coupon/DiscountLimits.java `5_000_000`<br>`file_exists` src/test/java/com/example/coupon/DiscountLimitsTest.java<br>`tests_green` | todo |
| S5 | Áp trần trong src/main/java/com/example/coupon/CouponService.java. - Giữ constructor public không tham số (test cũ dùng `new CouponService()`), cho nó gọi `this(DiscountLimits.load())`. - Thêm constru | `file_contains` src/main/java/com/example/coupon/CouponService.java `DiscountLimits.load()`<br>`file_contains` src/main/java/com/example/coupon/CouponService.java `maxPercentDiscount`<br>`file_not_contains` src/main/java/com/example/coupon/CouponService.java `5000000`<br>`file_not_contains` src/main/java/com/example/coupon/CouponService.java `5_000_000`<br>`file_exists` src/test/java/com/example/coupon/CouponServiceCapTest.java<br>`file_contains` src/test/java/com/example/coupon/CouponServiceCapTest.java `new CouponService(1234)`<br>`tests_green` | todo |
