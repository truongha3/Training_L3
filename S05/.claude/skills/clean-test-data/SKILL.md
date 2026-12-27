---
name: clean-test-data
description: Dọn đơn hàng test cũ trong database staging, luôn cho xem trước rồi mới xoá. Dùng khi người dùng muốn dọn, xoá hoặc làm sạch đơn test, dữ liệu test cũ trên staging. Không dùng cho đơn của khách thật, database production, hay để viết câu SQL.
---

# Dọn đơn test cũ

Làm đúng thứ tự, không đổi lệnh, không tự viết SQL, vì xoá rồi không lấy lại được.

1. Lấy số ngày người dùng nêu. Chưa nêu thì hỏi "Xoá đơn test cũ hơn bao nhiêu ngày?" rồi dừng, không tự chọn thay.
2. Xem trước: `bash .claude/skills/clean-test-data/scripts/preview.sh <số_ngày>`
3. Đưa nguyên kết quả cho người dùng, hỏi có xoá không rồi dừng chờ trả lời.
4. Người dùng đồng ý thì xoá, `<số_đơn>` là con số ở bước 2:
   `bash .claude/skills/clean-test-data/scripts/delete.sh <số_ngày> <số_đơn>`
5. Script từ chối hoặc lệnh bị chặn: báo nguyên văn lý do rồi dừng. Không tìm cách khác để xoá.
