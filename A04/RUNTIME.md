# Chọn runtime cho agent gỡ lỗi CI

So trên cùng việc: sửa module coupon đang đỏ CI. Cột "Tự viết" lấy từ `A01/agent.py`, cột "Claude Code" từ `run.sh` của bài này.

| Tiêu chí | Tự viết vòng lặp (A01) | Claude Code chạy headless (A04) |
| --- | --- | --- |
| Kiểm soát | Tự quyết mọi thứ: ngân sách token, chặn gọi lặp, cổng test | Có `--max-turns`, `--max-budget-usd`. Không có sẵn chặn gọi lặp |
| Công sức | Phải tự viết vòng lặp, parse, xử lý lỗi và test cho chúng | Hai file cấu hình quyền và một script |
| Tool | Tự viết từng tool, tự chặn đường dẫn | Có sẵn Read, Glob, Grep, Edit |
| Quyền | Nằm trong code của từng tool | Khai báo allow/deny, có sẵn chế độ plan |
| Ghi vết | Tự định dạng, đủ trace ID và độ trễ | Có stream-json, phải lọc lại |

**Chọn Claude Code** cho việc sửa code có người duyệt: chế độ plan và luật quyền theo đường dẫn là thứ cần nhất ở đây và đã có sẵn.

**Giữ vòng lặp tự viết** khi cần chạy hàng loạt để đánh giá (A03), hoặc cần thứ Claude Code không cho chỉnh như lọc lại hội thoại trước mỗi lượt (A05).

Claude Agent SDK cũng dùng cùng bộ máy với Claude Code. Bài này không dùng vì SDK cần Python 3.10 còn máy chạy bài có 3.9, và phần cần chứng minh là quyền chứ không phải thư viện.

## Hai chế độ

| | Lập kế hoạch | Thực thi |
| --- | --- | --- |
| Cấu hình | `config/plan.json` | `config/execute.json` |
| Chế độ quyền | `plan` | `dontAsk`: việc không có trong allow thì bị từ chối |
| Tool được nạp | Read, Glob, Grep | thêm Edit |
| Điều kiện chạy | không | Người đã duyệt, và `plan.md` không đổi từ lúc duyệt |

Chuyển chế độ do `run.sh` quyết định, model không tự chuyển được. Bước duyệt chỉ nhận bàn phím thật (`[ -t 0 ]`), nên pipe không duyệt hộ được.
