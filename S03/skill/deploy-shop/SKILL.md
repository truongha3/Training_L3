---
name: deploy-shop
description: Deploy ứng dụng shop lên môi trường dev hoặc staging, có kiểm tra tên môi trường trước khi chạy. Dùng khi người dùng muốn deploy, release, triển khai, phát hành hoặc đưa bản mới lên một môi trường, kể cả khi thiếu hoặc gõ sai tên môi trường. Không dùng để viết CI/CD, Dockerfile, tài liệu, đọc log hay giải thích khái niệm deploy.
---

# Deploy shop

## Quy trình

1. Lấy đúng tên môi trường người dùng đã viết, không tự sửa lỗi gõ và không tự chọn thay, vì đoán sai là deploy nhầm chỗ.
2. Người dùng chưa nêu môi trường: hỏi lại "dev hay staging?" và dừng.
3. Chạy đúng một lệnh, thay `<env>` bằng tên ở bước 1, đặt trong dấu nháy đơn:
   `bash ${CLAUDE_SKILL_DIR}/scripts/deploy.sh '<env>'`
4. Script từ chối: báo nguyên văn lý do rồi dừng. Không thử giá trị khác và không gọi thẳng `tools/deploy.sh`, vì như vậy là bỏ qua bước kiểm.
5. Script thành công: báo môi trường đã deploy.
