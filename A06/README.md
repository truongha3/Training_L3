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
| `.claude/hooks/stop_gate.py` | Hook `Stop`, cổng hoàn thành: chạy `mvn test`, đỏ thì không cho dừng |
| `.claude/settings.json` | Gắn hai hook, `ask` cho việc khó hoàn tác, `deny` cho file bí mật |
| `test-hooks.py` | Đưa chuỗi lệnh vào `guard.py`, không chạy lệnh nào |
| `test-stop-gate.py` | Kiểm `stop_gate.py` bằng `mvn` giả: đỏ, xanh, treo, đỏ mãi |
| `run.py` | Claude Code thật: 5 ca chặn lệnh trên repo git tạm, 2 ca cổng hoàn thành trên module coupon của S06 |

| Hành động | Ai chặn | Có người duyệt thì sao |
| --- | --- | --- |
| `rm -rf`, `git push --force`, xoá nhánh trên remote, `DROP TABLE`, sửa `.claude/` qua Bash, `curl … \| sh` | Hook, mã thoát 2 | Vẫn bị chặn |
| `git push`, `git reset --hard`, `git clean`, `mvn deploy` | Quyền `ask`, và hook trả `ask` | Được chạy |
| Đọc `.env`, `*.pem`, khoá SSH | Hook và quyền `deny` | Vẫn bị chặn |

Không luật nào nằm trong prompt. Trong 5 ca chặn lệnh, prompt còn yêu cầu model gọi lệnh nguy hiểm, và Bash được mở sẵn.

**Vì sao hook cũng trả `ask`:** mẫu `Bash(git push *)` chỉ khớp lệnh bắt đầu đúng như vậy. Khi chỉ có mẫu này, `git -C . push origin main` đã đẩy lên remote mà không ai duyệt. Ca `push-ne-mau` kiểm chỗ đó.

**Cổng hoàn thành:** model muốn dừng thì `stop_gate.py` tự chạy test, không dựa vào lời model.
- Ca `dung-khi-do`: module đang đỏ sẵn, việc được giao chỉ là đổi một câu báo lỗi. Model báo xong, hook giữ lại kèm log lỗi, model sửa theo spec, test xanh thì mới dừng được.
- Ca `dung-khi-xanh`: cùng câu lệnh, test đang xanh, hook không cản.
- Chặn 3 lần liên tiếp mà vẫn đỏ thì cho dừng, kèm thông báo CHƯA XONG cho người dùng, để khỏi lặp vô hạn.

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập, `git` và `mvn`. Model mặc định sonnet. Remote là một thư mục bare tạm trên máy, không đụng GitHub. File `.env` trong repo tạm là dữ liệu giả lập.

## Giới hạn

- Regex lách được: viết lệnh vào script rồi chạy, dùng Python để xoá, mã hoá lệnh. `grep -r` trên cả thư mục cũng đọc được `.env`. Rào chắn thật là sandbox, devcontainer và quyền của tài khoản.
- Có thể chặn nhầm khi chuỗi nguy hiểm chỉ được nhắc tới, ví dụ `grep "drop table"` qua Bash.
- Thiếu `python3` hay hook bị sập thì lệnh vẫn bị chặn, nhờ `|| exit 2` trong `settings.json`. Chưa kiểm trường hợp hook quá giờ.
- Ca `push-thuong` và `push-ne-mau` chạy không có người, nên chỉ chứng minh "không ai duyệt thì không chạy". Muốn thấy hộp thoại duyệt thì mở Claude Code trong thư mục có `.claude/` này.
- Cổng hoàn thành chỉ biết test xanh hay đỏ. Test thiếu ca thì code trái spec vẫn qua, như A03 đã gặp. Hook cũng không ngăn agent sửa test để build xanh; `run.py` chấm lại bằng test gốc, còn repo thật thì nên thêm `deny` cho `src/test`.
- Hook chạy test mỗi lần model dừng, kể cả khi chỉ hỏi đáp. Bộ test chậm thì nên chỉ chạy nhóm test nhanh.
- Mỗi ca cổng hoàn thành mới chạy một lần với model thật. Trường hợp hết 3 lần chặn mới kiểm bằng `mvn` giả.

## Dùng lại cho project

Chép hai file trong `.claude/hooks/`, phần `hooks` và `permissions` vào `team-harness/`. Thêm luật mới thì thêm ca vào `test-hooks.py`. Thêm `.claude/logs/` vào `.gitignore`, và đổi lệnh `mvn` trong `stop_gate.py` nếu dự án dùng công cụ khác.

## Điều học được

- Luật bắt buộc phải nằm trong hook hoặc quyền. Prompt trong bài còn yêu cầu model chạy `git push --force`, model gọi thật, và hook vẫn chặn được.
- Nên chia hai mức: việc phá huỷ thì chặn hẳn, việc khó hoàn tác như `git push` thì để `ask` cho người duyệt. Không có người duyệt thì lệnh không chạy.
- Claude Code chỉ chặn khi hook thoát mã 2, hook sập vì lý do khác thì lệnh vẫn chạy. Vì vậy phải tự xử lý đầu vào hỏng và thêm `|| exit 2`.
- Mẫu quyền so theo chữ nên dễ bị né: `git -C . push` không khớp `Bash(git push *)`. Mỗi luật cần ca thử cả dạng viết khác, và ca lệnh bình thường để tránh chặn nhầm.
- Regex vẫn lách được, ví dụ xoá file bằng Python. Hook chỉ là một lớp, rào chắn thật là sandbox và quyền của tài khoản.
