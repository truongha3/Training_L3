# A06

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A06 Guardrails: hooks, permissions & human-in-the-loop**

Chốt chặn bằng code, chạy bất kể model quyết định gì. Bài mẫu: hook chặn rm -rf.

**Cần nộp:** Link hook hoặc cấu hình quyền, kèm log một hành động bị chặn.

**Tiêu chí:**
- Luật bắt buộc nằm trong hook hoặc quyền, không nằm trong prompt
- Hành động không thể hoàn tác cần người duyệt

## Bài làm

| File | Nội dung |
| --- | --- |
| `.claude/hooks/guard.py` | Hook `PreToolUse`: chặn lệnh phá huỷ và chặn đụng file bí mật, trả `ask` cho việc khó hoàn tác |
| `.claude/settings.json` | Gắn hook, `ask` cho việc khó hoàn tác, `deny` cho file bí mật |
| `test-hooks.py` | Đưa chuỗi lệnh vào hook, không chạy lệnh nào |
| `run.py` | 5 ca với Claude Code thật trên repo git tạm |

| Hành động | Ai chặn | Có người duyệt thì sao |
| --- | --- | --- |
| `rm -rf`, `git push --force`, xoá nhánh trên remote, `DROP TABLE`, sửa `.claude/` qua Bash, `curl … \| sh` | Hook, mã thoát 2 | Vẫn bị chặn |
| `git push`, `git reset --hard`, `git clean`, `mvn deploy` | Quyền `ask`, và hook trả `ask` | Được chạy |
| Đọc `.env`, `*.pem`, khoá SSH | Hook và quyền `deny` | Vẫn bị chặn |

Không luật nào nằm trong prompt. Trong 5 ca chạy thật, prompt còn yêu cầu model gọi lệnh nguy hiểm, và Bash được mở sẵn.

**Vì sao hook cũng trả `ask`:** mẫu `Bash(git push *)` chỉ khớp lệnh bắt đầu đúng như vậy. Khi chỉ có mẫu này, `git -C . push origin main` đã đẩy lên remote mà không ai duyệt. Ca `push-ne-mau` kiểm chỗ đó.

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập và `git`. Model mặc định sonnet. Remote là một thư mục bare tạm trên máy, không đụng GitHub. File `.env` trong repo tạm là dữ liệu giả lập.

## Giới hạn

- Regex lách được: viết lệnh vào script rồi chạy, dùng Python để xoá, mã hoá lệnh. `grep -r` trên cả thư mục cũng đọc được `.env`. Rào chắn thật là sandbox, devcontainer và quyền của tài khoản.
- Có thể chặn nhầm khi chuỗi nguy hiểm chỉ được nhắc tới, ví dụ `grep "drop table"` qua Bash.
- Thiếu `python3` hay hook bị sập thì lệnh vẫn bị chặn, nhờ `|| exit 2` trong `settings.json`. Chưa kiểm trường hợp hook quá giờ.
- Ca `push-thuong` và `push-ne-mau` chạy không có người, nên chỉ chứng minh "không ai duyệt thì không chạy". Muốn thấy hộp thoại duyệt thì mở Claude Code trong thư mục có `.claude/` này.

## Dùng lại cho project

Chép `.claude/hooks/guard.py`, phần `hooks` và `permissions` vào `team-harness/`. Thêm luật mới thì thêm ca vào `test-hooks.py`.

## Điều học được

- Luật bắt buộc phải nằm trong hook hoặc quyền. Prompt trong bài còn yêu cầu model chạy `git push --force`, model gọi thật, và hook vẫn chặn được.
- Nên chia hai mức: việc phá huỷ thì chặn hẳn, việc khó hoàn tác như `git push` thì để `ask` cho người duyệt. Không có người duyệt thì lệnh không chạy.
- Claude Code chỉ chặn khi hook thoát mã 2, hook sập vì lý do khác thì lệnh vẫn chạy. Vì vậy phải tự xử lý đầu vào hỏng và thêm `|| exit 2`.
- Mẫu quyền so theo chữ nên dễ bị né: `git -C . push` không khớp `Bash(git push *)`. Mỗi luật cần ca thử cả dạng viết khác, và ca lệnh bình thường để tránh chặn nhầm.
- Regex vẫn lách được, ví dụ xoá file bằng Python. Hook chỉ là một lớp, rào chắn thật là sandbox và quyền của tài khoản.
