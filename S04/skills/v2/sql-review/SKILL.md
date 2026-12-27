---
name: sql-review
description: Review câu SQL hoặc file SQL sẵn có để tìm lỗi và nguyên nhân chạy chậm. Dùng khi người dùng yêu cầu review, tìm lỗi, kể cả khi không nói "review" mà chỉ hỏi vì sao câu SELECT, JOIN, UPDATE, DELETE này chậm hoặc trả sai kết quả. Không dùng để viết câu SQL mới, không dùng để giải thích khái niệm SQL, và không dùng để thay đổi cấu trúc bảng (việc đó dùng flyway-migration)
---

# Review SQL

1. Lấy câu SQL người dùng dán hoặc file được nhắc tới. Không có cả hai thì xem `git diff HEAD`. Vẫn không có thì hỏi lại và dừng.
2. Tìm lỗi theo thứ tự: sai kết quả, mất dữ liệu (UPDATE, DELETE thiếu WHERE), chậm (thiếu index, `LIKE '%...'`, hàm bọc quanh cột).
3. Mỗi lỗi nêu dòng, lý do và cách sửa. Không tự sửa file.
