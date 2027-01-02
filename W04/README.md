# W04

## DoD

Nguồn: https://aim-training-tan.vercel.app/dod?m=m7

### Mục của bài
- **4** [W04] Operates it on the approved stack with secrets, tracing and cost reporting (W04).

### Mục chung của module
Không có

## Bằng chứng DoD

| Mục | Ý | File | Chỗ cần xem | Trạng thái |
| --- | --- | --- | --- | --- |
| 4 | operates it | [logs/traces.jsonl](logs/traces.jsonl), [RESULT.md](RESULT.md) | "Các lần chạy": trợ lý W03 chạy thật, có lần xong và lần bị chặn | đã có |
| 4 | approved stack | [stack.json](stack.json), [RESULT.md](RESULT.md) | "Stack": kiểm trước mỗi lần chạy, sai thì không gọi model. Mục GitHub chỉ kiểm trong `doctor` | đã có, mentor đã xác nhận stack |
| 4 | secrets | [RESULT.md](RESULT.md), [ops.py](ops.py) | "Secret": diễn tập với secret giả; hàm `sanitize_env`, `in_keychain`, `leaks` | đã có |
| 4 | tracing | [logs/traces.jsonl](logs/traces.jsonl), [RESULT.md](RESULT.md) | "Trace mẫu": trace ID, span từng bước, model, phiên bản prompt, token, độ trễ, lý do dừng | đã có |
| 4 | cost reporting | [RESULT.md](RESULT.md) | "Chi phí": theo ngày, model, mục đích, mỗi bản nháp, so với trần và với W03 | đã có |

## Bài làm

W04 chỉ có trong DoD checklist, không có đề trên Lộ trình. Roadmap gốc cũng ghi là thiếu đề này. Bài này hiểu "it" là giải pháp đã làm ở [W03](../W03/README.md): trợ lý viết release notes.

`ops.py` bọc quanh trợ lý W03 và không sửa file nào của W03. Hai bài dùng chung `W03/state.json`, nên `off` và `rollback` của W03 có hiệu lực ở đây.

```
preflight → budget → collect → model → gate → render → outputs/<tag>.md
(stack,     (trần    (git,     (quét     (W03)  (quét lại)
 Keychain)   ngày)    che)      secret)
      mỗi bước một span trong logs/traces.jsonl → trace, cost, RESULT.md
```

**Stack.** Tài liệu khoá học không nói "approved stack" là gì. Người phụ trách chọn máy cá nhân: macOS, Claude Code, git, Keychain, model ghim của W03. Mentor đã xác nhận lựa chọn này ngày 2027-01-02, theo lời người phụ trách. Lựa chọn nằm trong `stack.json`.

**Secret.** Khoá Claude và GitHub do hai công cụ đó tự cất trong Keychain. Code chỉ hỏi mục có tồn tại không, không đọc giá trị. Có ba lớp chặn:

- Tiến trình con chỉ nhận các biến môi trường trong `env_allow`.
- Commit gốc có khoá dạng đã biết thì dừng, chưa gọi model. Dạng `password=...` và email được W03 che. Nội dung sắp gửi được quét lại lần nữa.
- Trace chỉ ghi kích thước và mã băm của nội dung, kể cả khi cổng kiểm từ chối output. `scan` tìm khoá dạng đã biết và email trong mọi file của bài.

**Chi phí.** Trước khi gọi, code cộng số đã dùng trong ngày với mức tối đa của lần này, vượt trần thì từ chối. Lần gọi hết giờ hoặc tiến trình chết giữa chừng không có giá, nên được tính theo mức tối đa của một lần gọi và hiện ở cột "không rõ giá".

**Dữ liệu:** note soạn từ lịch sử git thật của repo này. Commit và secret trong phần diễn tập là giả lập, sinh lúc chạy. Không có thông tin khách hàng.

## Cách chạy

Cần macOS, Python 3.9, `git` 2.50 (ghim trong `stack.json`), `claude` và `gh` đã đăng nhập.

- `bash run.sh`: test, kiểm stack, ba bản nháp thật, một lần chạm trần chi phí, diễn tập secret, dựng `RESULT.md`. Có gọi model, không đăng gì.
- `bash run.sh run <tag> <base>..<head>`: soạn một bản.
- `bash run.sh trace [trace_id]`: xem từng bước của một lần chạy.
- `bash run.sh cost`: báo cáo chi phí, thoát mã 1 khi tới ngưỡng cảnh báo.
- `bash run.sh doctor`, `scan`, `drill-secret`: kiểm stack, quét file, diễn tập lại.

Đăng note và rollback vẫn theo [runbook của W03](../W03/RUNBOOK.md).

## Giới hạn

- Stack này chỉ hợp một người dùng: không có kho secret chung, không có dashboard chung.
- Mọi lần chạy đều trong một ngày và do người làm bài khởi động. Chưa có lịch tự động.
- Phần quét nhận dạng khoá theo mẫu. Khoá không có tiền tố quen thuộc và không đứng cạnh chữ như `token`, `password`, `Bearer` có thể lọt.
- Chưa có trace thật nào của ca bị cổng kiểm trả lại rồi gọi lần hai. Ca này mới được thử bằng model giả.
- Trần ngày tính từ `logs/traces.jsonl`. Xoá file đó là mất số đã dùng.
- Claude Code tự đọc khoá của nó trong Keychain. Code của bài không kiểm soát được bước đó.
- USD là số Claude Code báo theo giá API, không phải hoá đơn.
- Giá một bản nháp phụ thuộc prompt cache. Cùng một khoảng commit tốn 0,0436 USD ở lần đầu và 0,0168 USD ở lần sau, khi phần lớn token vào đọc từ cache. Trace của lần đầu chưa tách token cache, vì cột này được thêm sau khi thấy chênh lệch đó.
- Lần chạy qua `W03/run.sh` không vào trace và không tính vào trần ngày của W04.

## Dùng lại cho project

`Tracer`, phần trần chi phí và `drill-secret` dùng được cho agent khác trong `team-harness/`. Phần cần thay là hàm gọi model.

## Điều học được

- Trace phải tách token đọc từ cache. Lúc đầu tôi gộp mọi token vào làm một nên không giải thích được vì sao cùng một khoảng commit mà giá chênh hơn hai lần.
- Giữ secret an toàn không chỉ là cất khoá đúng chỗ. Commit cũng có thể chứa khoá, nên phải quét nội dung trước khi gửi cho model và cài secret giả để thử xem có lọt không.

