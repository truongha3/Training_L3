# Cách làm việc trong repo này

- Kế hoạch ở `feature_list.json`, tiến độ ở `claude-progress.md`. Hai file này là nguồn đúng, không dựa vào trí nhớ hội thoại.
- Bắt đầu phiên: xem `git status`. Có thay đổi dở thì đọc và quyết định dùng tiếp hay làm lại, ghi quyết định vào `claude-progress.md`.
- Làm từng việc theo thứ tự. Trước khi sửa code, ghi việc đó vào mục "Đang làm".
- Xong một việc: `done_when` phải thoát mã 0, đổi `status` thành `done`, cập nhật `claude-progress.md`, rồi commit tất cả với tiêu đề bắt đầu bằng mã việc, ví dụ `F1: ...`.
- Chỉ dùng các lệnh `bash check.sh <mã>`, `git status`, `git diff`, `git log`, `git add`, `git mv`, `git commit`.
