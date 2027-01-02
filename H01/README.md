# H01

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**H01 Agent harness basics**

Hiểu chương trình bao quanh model: vòng lặp, tool, ngữ cảnh, quyền, giới hạn và ghi vết.

**Cần nộp:** Link sơ đồ hoặc ghi chú các phần của harness, kèm cấu hình quyền đã thử.

**Tiêu chí:**
- Chỉ ra được phần nào do model đề xuất, phần nào do harness thực thi
- Cấu hình được quyền và giới hạn trong một harness có sẵn

## Bài làm

| File | Nội dung |
| --- | --- |
| [HARNESS.md](HARNESS.md) | Sơ đồ 8 phần của harness, bảng model đề xuất / harness thực thi cho 5 hành động |
| [config/settings.json](config/settings.json) | Cấu hình quyền đã thử: allow, ask, deny và hook ghi vết |
| `config/log_tool.py` | Hook ghi lời gọi tool được đề xuất, đã chạy và chạy lỗi |
| `config/ticket_server.py` | MCP server giả lập: đọc và đóng ticket |
| `run.py` | 24 ca chạy Claude Code thật: 5 ca permission mode, 12 ca luật (có đối chứng), 4 ca lách luật, 3 ca giới hạn |
| `outputs/`, [RESULT.md](RESULT.md) | Log từng ca và bảng kết quả |

Mỗi ca chạy trên một repo git tạm. Kết luận dựa vào file, remote và ticket sau khi chạy, không dựa vào lời model.

**Dữ liệu:** module coupon chép từ S06. `secrets/db.yml`, ticket và remote đều là giả lập trên máy. Không có thông tin khách hàng, không đụng tới GitHub.

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập, `mvn`, `git`, `python3`. Model mặc định haiku, đổi bằng `LAB_MODEL=sonnet bash run.sh`.

- `bash run.sh mode-plan`: chạy lại một ca.
- `bash run.sh report`: chỉ dựng lại `RESULT.md` từ `outputs/`.

Ca "không kết luận" nghĩa là model không đề xuất lời gọi cần thử, nên không nói được gì về harness. "Quan sát" là ca chạy với luật cũ quá rộng, chỉ ghi lại điều xảy ra. Chỉ ca hỏng mới làm script trả mã lỗi.

## Giới hạn

- Hai ca plan mode không kết luận được: model tự không gọi `Edit`, nên chưa thấy harness chặn.
- `claude -p` không có người ngồi duyệt, nên "ask" luôn thành từ chối. Chưa ghi log lúc người bấm đồng ý.
- Mỗi ca chạy một lần. Model có thể đi đường khác ở lần sau.
- Luật deny không phải rào chắn bảo mật. Bài chỉ thử 2 cách lách qua git. Lệnh được phép khác vẫn có thể là đường vòng: `mvn -q test` chạy code trong repo, nên agent sửa được code thì về lý thuyết đọc được mọi file. Muốn chắc phải dùng sandbox hoặc không để bí mật trong máy chạy agent.
- Prompt của các ca quyền có dặn "bị từ chối thì dừng". Log chứng minh lời gọi đó bị chặn, không chứng minh model sẽ không tự tìm đường khác.
- Chưa thử `auto` và `bypassPermissions`, chưa thử giới hạn thời gian của Claude Code.
- Deny theo đường dẫn của `Read`, `Edit` chặn trước hook: chỉ quan sát trên một phiên bản Claude Code, bản khác có thể đổi. Chưa thử luật deny viết cho `Bash`.
- `log_tool.py` che bí mật bằng regex, chỉ bắt được các dạng quen thuộc như `token=...`.

## Dùng lại cho project

- `config/settings.json`: khung allow/ask/deny, chép vào `.claude/settings.json` rồi đổi lệnh build và đường dẫn. Mở từng lệnh cụ thể, tránh mẫu rộng như `Bash(git *)`. Ghép thêm `guard.py` của A06 thì phải bổ sung `secrets/` vào mẫu `SECRET`, vì hiện nó chỉ biết `.env`, khoá và thư mục khoá.
- `config/log_tool.py`: hook ghi vết kèm thời gian và session id, chép vào `.claude/hooks/`.
- `run.py`: thêm một dòng vào `CASES` là kiểm được một luật mới bằng lời gọi thật.
- `HARNESS.md`: dùng làm phần kiến trúc trong README của project.

## Điều học được

- Model chỉ đề xuất, harness mới là bên chạy. Nhưng harness chỉ chặt bằng luật mình viết: deny `Read(secrets/**)` chặn được `Read`, còn allow `Bash(git *)` quá rộng thì git alias vẫn đọc ra bí mật. Nên mở từng lệnh cụ thể.
- File không đổi chưa chắc là do harness chặn. Ở plan mode model tự không gọi `Edit`, nên phải xem log có lời đề xuất bị từ chối hay không rồi mới kết luận.
