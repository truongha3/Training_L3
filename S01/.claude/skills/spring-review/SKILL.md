---
name: spring-review
description: Review code Java Spring Boot để tìm lỗi bảo mật, sai logic, lỗi transaction và JPA. Dùng khi người dùng nhờ review, soát lỗi hoặc kiểm tra một file Java, một diff hay code trước khi commit. Không dùng để viết tính năng mới, sửa code hoặc giải thích khái niệm.
---

# Review code Spring Boot

## Quy trình

1. Xác định phạm vi:
   - Người dùng nêu file: đọc file đó.
   - Không nêu file: chạy `git diff HEAD`. Không có thay đổi thì báo "Không có gì để review" và dừng.
2. Tìm lỗi theo thứ tự: bảo mật, sai logic, transaction, hiệu năng.
3. Nếu code có Repository, EntityManager hoặc `@Transactional`, đọc [checklist JPA](references/jpa-checklist.md) rồi soát từng mục.
4. Với mỗi lỗi, chỉ ra được dòng code và tình huống gây hỏng. Không chỉ ra được thì bỏ, vì cảnh báo mơ hồ làm người đọc mất tin vào cả bản review.
5. Trả kết quả theo mẫu dưới. Không sửa code, vì người dùng cần đọc lỗi trước khi quyết định.

## Mức độ

- CAO: lộ dữ liệu, mất dữ liệu, sai tiền hoặc sai tồn kho.
- VỪA: chạy sai trong một số trường hợp, hoặc chậm rõ khi dữ liệu lớn.
- THẤP: khó bảo trì, chưa gây lỗi.

## Mẫu kết quả

| Mức | Vị trí | Lỗi | Hướng sửa |
| --- | --- | --- | --- |
| CAO | CartController.java:31 | Tin giá do client gửi, khách tự sửa được giá | Lấy giá từ DB theo productId |

Kết thúc bằng một dòng: `Tổng: x CAO, y VỪA, z THẤP`.
Không có lỗi thì ghi "Không tìm thấy lỗi" và liệt kê những gì đã soát.
