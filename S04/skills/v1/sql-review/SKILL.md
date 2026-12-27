---
name: sql-review
description: Review, tìm lỗi, tìm nguyên nhân gây mất thời gian file sql hoặc câu sql sẵn có. Dùng khi người dùng yêu cầu review, tìm lỗi, tìm nguyên nhân gây chậm kể cả khi người dùng không nói "review" mà chỉ hỏi vì sao câu SELECT, JOIN, UPDATE, DELETE này chậm hoặc trả sai kết quả. Không dùng khi tạo flyway migration vì đã có flyway-migration
---

# Review SQL

1. Lấy câu SQL người dùng dán hoặc file được nhắc tới. Không có cả hai thì xem `git diff HEAD`. Vẫn không có thì hỏi lại và dừng.
2. Tìm lỗi theo thứ tự: sai kết quả, mất dữ liệu (UPDATE, DELETE thiếu WHERE), chậm (thiếu index, `LIKE '%...'`, hàm bọc quanh cột).
3. Mỗi lỗi nêu dòng, lý do và cách sửa. Không tự sửa file.
