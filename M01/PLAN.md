# Kế hoạch chia việc

Chốt và commit trước khi chạy. `run.py` đọc thẳng bảng này: cấp quyền sửa file theo cột "File được sửa", và dừng ngay nếu một file nằm ở hai phiên. Đường dẫn tính từ `M01/app/`.

| Phiên | Branch | File được sửa | Xong khi |
| --- | --- | --- | --- |
| test | m01/test | `src/main/java/com/example/coupon/CouponService.java`, `src/test/java/com/example/coupon/CouponServiceTest.java` | `mvn test` xanh |
| docs | m01/docs | `docs/API.md` | Có bảng ví dụ đúng mẫu, đủ hai ca biên |
| review | m01/review | `docs/REVIEW-API.md` | Có bảng phát hiện, mỗi vị trí trỏ tới dòng có thật |

- Không phiên nào được đụng: `specs/`, `pom.xml`, `Coupon.java` và mọi thứ ngoài `M01/app/`.
- Ba việc độc lập vì cùng dựa vào `specs/coupon.md`, không việc nào cần kết quả của việc kia.
- Gộp vào `m01/gop` theo thứ tự test, docs, review. Người điều phối chịu trách nhiệm bước gộp.
- Test chung sau khi gộp: `mvn test`, bộ test gốc chạy trên code đã gộp, và từng ví dụ trong `docs/API.md` chạy trên code đã gộp.
