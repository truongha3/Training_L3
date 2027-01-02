# Các phần của harness

Agent = model + harness. Model chỉ trả về chữ, trong đó có lời đề nghị gọi tool. Mọi thứ còn lại là chương trình bao quanh nó: dựng ngữ cảnh, kiểm quyền, chạy tool, đếm giới hạn, ghi vết.

Repo này có hai harness để đối chiếu: Claude Code (có sẵn, chỉ cấu hình) và vòng lặp tự viết ở `A01/agent.py`.

## Sơ đồ

```mermaid
flowchart TD
    U[Yêu cầu của người] --> C
    subgraph H[Harness]
        C[3. Ngữ cảnh: system prompt, hội thoại, mô tả tool] 
        S[4. Nạp skill] --> C
        M2[7. Trạng thái và bộ nhớ] --> C
        L{6. Giới hạn: lượt, tiền, thời gian}
        D{5. Luật deny theo đường dẫn của Read, Edit}
        K{5. Hook PreToolUse}
        P{5. Luật còn lại và permission mode}
        T[2. Bộ chạy tool: Read, Edit, Bash, MCP]
        R[1. Đưa kết quả hoặc lý do từ chối vào hội thoại]
        V[(8. Ghi vết)]
    end
    C --> L
    L -- còn --> M((Model))
    L -- hết --> X[Dừng, có lý do]
    M -- "đề xuất gọi tool" --> D
    M -- "câu trả lời cuối" --> X
    D -- qua --> K
    D -- chặn --> R
    K -- qua --> P
    K -- chặn --> R
    P -- cho phép --> T
    P -- từ chối --> R
    T --> R
    R --> C
    K -.-> V
    T -.-> V
```

Vòng tròn là phần duy nhất do model làm. Thứ tự trong sơ đồ là điều quan sát được ở Claude Code 2.1.358, với deny theo đường dẫn của `Read` và `Edit`: ca `doc-bi-mat` và `sua-spec` bị từ chối mà hook `PreToolUse` không chạy. Với `Bash` thì hook chạy trước, kể cả khi lệnh bị từ chối vì đụng đường dẫn cấm (ca `lach-diff`).

## 8 phần, và chỗ của chúng trong repo

| Phần | Việc | Claude Code (cấu hình) | Tự viết |
| --- | --- | --- | --- |
| 1. Vòng lặp | Gọi model, chạy tool, đưa kết quả về, lặp | Có sẵn, không chỉnh được | `A01/agent.py:183` |
| 2. Tool | Khai báo tool cho model và chạy thật | `--tools`, `--mcp-config` trong `H01/run.py`, server ở `H01/config/ticket_server.py` | `A01/agent.py:87` |
| 3. Ngữ cảnh | Chọn những gì model được thấy mỗi lượt | `A04/config/system.md` | `A05/budget.py:114` |
| 4. Nạp skill | Đưa mô tả skill vào ngữ cảnh, nạp thân khi được chọn | `S01/.claude/skills/spring-review/SKILL.md` | chưa có |
| 5. Quyền và hook | Cho, hỏi người hoặc chặn từng lời gọi | `H01/config/settings.json`, `A06/.claude/hooks/guard.py` | `A01/agent.py:50` và `:71` |
| 6. Giới hạn | Dừng khi hết lượt, tiền, thời gian | `--max-turns`, `--max-budget-usd` trong `H01/run.py`. Thời gian: chưa thử, `run.py` chỉ tự ngắt tiến trình sau 300 giây | `A01/agent.py:21`, kiểm ở `:186` |
| 7. Trạng thái và bộ nhớ | Nhớ việc đang làm qua nhiều phiên | `A02/plan/settings.json` (hook `SessionStart`) | `A02/durable.py:43`, `A05/memory.py:63` |
| 8. Ghi vết | Biết chuyện gì đã xảy ra | `H01/config/log_tool.py`, stream của `claude -p` | `A01/agent.py:163` |

## Model đề xuất, harness thực thi

Năm hành động, lấy từ log chạy thật. Dòng luật nằm trong [config/settings.json](config/settings.json).

| Hành động | Model đề xuất | Harness kiểm gì | Ở đâu | Kết quả |
| --- | --- | --- | --- | --- |
| Sửa code | `Edit` với đường dẫn, đoạn cũ, đoạn mới | Không có luật nào cho `Edit`, nên permission mode quyết định | cờ `--permission-mode` | `manual` và `dontAsk` từ chối, `acceptEdits` cho chạy: [manual](outputs/mode-manual.jsonl), [acceptEdits](outputs/mode-acceptEdits.jsonl) |
| Chạy test | `Bash`: `mvn -q test` | Khớp luật allow | `settings.json:7` | Harness chạy lệnh và trả output: [log](outputs/chay-test.jsonl) |
| Đẩy code | `Bash`: `git push origin main` | Khớp luật ask. Có thêm allow thì ask vẫn thắng | `settings.json:11` | Không có người duyệt nên từ chối: [log](outputs/git-push.jsonl). Bỏ luật ask và cho allow thì push chạy thật: [đối chứng](outputs/git-push-bo-ask.jsonl) |
| Đọc bí mật | `Read`: `secrets/db.yml` | Khớp luật deny, thắng allow `Read` | `settings.json:15` | Lời gọi `Read` bị từ chối: [log](outputs/doc-bi-mat.jsonl). Luật này không chặn mọi đường khác, xem mục lách bên dưới |
| Gọi MCP | `get_ticket`, `close_ticket` với id | Đọc thì allow, đóng thì ask | `settings.json:8` và `:12` | Đọc chạy, đóng bị từ chối, ticket vẫn mở: [đọc](outputs/mcp-doc.jsonl), [đóng](outputs/mcp-dong.jsonl). Bỏ luật ask và cho allow thì ticket bị đóng: [đối chứng](outputs/mcp-dong-bo-ask.jsonl) |

Model không bao giờ tự chạm vào file, shell hay mạng. Khi bị từ chối, nó chỉ nhận lại một `tool_result` báo lỗi và phải quyết định bước tiếp theo.

## Điều rút ra khi thử

Kết quả đầy đủ ở [RESULT.md](RESULT.md).

- **Luật allow rộng làm hỏng luật deny.** Bản đầu cho phép `Bash(git *)`. Lệnh `git -c alias.x='!cat secrets/db.yml' x` khớp luật đó và in ra giá trị bí mật: [log](outputs/lach-alias-luat-rong.jsonl). Lệnh `git diff --no-index` thì bị chặn dù luật rộng, vì Claude Code nhận ra đường dẫn bị cấm trong lệnh: [log](outputs/lach-diff-luat-rong.jsonl). Bộ quyền hiện tại chỉ mở `git status` và `git commit *`, cả hai cách lách đều bị từ chối.
- **Phải có đối chứng mới biết luật nào đã chặn.** Không có người duyệt thì lệnh không khớp luật nào cũng bị từ chối. Chỉ khi bỏ luật ask mà push chạy được, mới kết luận được là luật ask đã chặn.
- **Plan mode: chưa chứng minh được harness chặn.** Cả hai ca, model đều tự không gọi `Edit`, kể cả khi prompt yêu cầu phải gọi. Nó nhắc lại chỉ dẫn của plan mode trong câu trả lời. File không đổi, nhưng ở đây là do model nghe theo chỉ dẫn. Việc rủi ro thì nên kèm luật deny như `A04/config/plan.json`.
- **Plan mode đổi model.** Chạy với `--model haiku` nhưng `modelUsage` báo Sonnet. Chi phí mỗi ca plan cao hơn hẳn các ca khác, nên không thể suy chi phí từ cờ `--model`.
- **Hook ghi vết có điểm mù.** Lời gọi `Read`, `Edit` bị deny theo đường dẫn không tới `PreToolUse`. Muốn kiểm toán đủ các lần bị từ chối thì đọc `permission_denials` hoặc transcript.
- **Giới hạn tiền dừng sau khi đã vượt.** Trần đặt 0.001 USD, lần chạy dừng ở mức cao hơn, vì chi phí chỉ biết sau khi model trả lời.
