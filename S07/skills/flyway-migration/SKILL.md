---
name: flyway-migration
description: Viết file sql migration flyway để thay đổi cấu trúc database. Dùng khi người dùng muốn thay đổi, thêm, sửa, xoá (bảng, cột, index, foreign key,..) kể cả khi không nhắc tới flyway hay migration. Không dùng khi review tìm lỗi câu sql hoặc file sql sẵn có (việc đó dùng sql-review)
metadata:
  owner: truongha3
  version: "1.1.0"
---

# Viết migration Flyway

1. Xem `src/main/resources/db/migration/`, lấy số version lớn nhất rồi cộng 1.
2. Tạo file mới tên `V<số>__<mô_tả_snake_case>.sql`. Không sửa file migration cũ, vì Flyway kiểm checksum và sẽ báo lỗi khi file đã chạy bị đổi.
3. Thay đổi làm mất dữ liệu (xoá cột, xoá bảng, thu hẹp kiểu): nêu rõ rủi ro và hỏi lại trước khi viết.
4. Chỉ viết file, không chạy lệnh vào database.
