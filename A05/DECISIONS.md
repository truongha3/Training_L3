# Quyết định về ngữ cảnh

Lấy từ số đo trong [RESULT.md](RESULT.md). Agent và người mở phiên mới đọc file này, không cần đọc lại hội thoại cũ.

1. **Quy ước theo vùng code đặt ở `.claude/rules/` có `paths`, không `@import` vào `CLAUDE.md`.** Import nạp cả tài liệu không liên quan ngay từ lượt đầu.
2. **Không bỏ kết quả tool cũ với việc ngắn.** Ngữ cảnh mỗi lượt nhỏ đi, nhưng agent đọc lại file và thêm bước ghi chú, nên tổng token tăng.
3. **Nếu phải bỏ thì chỉ bỏ kết quả dài, và luôn kèm `NOTES.md`.** Chỉ giữ 2 kết quả gần nhất đã làm một lần chạy kẹt trong vòng đọc lại.
