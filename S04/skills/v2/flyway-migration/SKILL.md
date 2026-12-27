---
name: flyway-migration
description: Viết file SQL migration Flyway để thay đổi cấu trúc database. Dùng khi người dùng muốn tạo, sửa, xoá bảng, cột, kiểu dữ liệu, index, foreign key hoặc ràng buộc, kể cả khi không nhắc tới Flyway hay migration. Không dùng để thêm, sửa, xoá dòng dữ liệu, không dùng để giải thích khái niệm, và không dùng để review câu SQL sẵn có (việc đó dùng sql-review)
---

# Viết migration Flyway

1. Xem `src/main/resources/db/migration/`, lấy số version lớn nhất rồi cộng 1.
2. Tạo file mới tên `V<số>__<mô_tả_snake_case>.sql`. Không sửa file migration cũ, vì Flyway kiểm checksum và sẽ báo lỗi khi file đã chạy bị đổi.
3. Thay đổi làm mất dữ liệu (xoá cột, xoá bảng, thu hẹp kiểu): nêu rõ rủi ro và hỏi lại trước khi viết.
4. Chỉ viết file, không chạy lệnh vào database.
