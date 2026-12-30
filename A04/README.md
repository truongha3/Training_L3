# A04

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A04 Agent runtime & tool belt**

Chọn giữa tự viết vòng lặp và dùng harness có sẵn.

**Cần nộp:** Link cấu hình runtime và danh sách tool, kèm lý do chọn.

**Tiêu chí:**
- Bộ tool nhỏ nhất đủ giải quyết việc, mặc định chỉ đọc
- Tách chế độ lập kế hoạch và chế độ thực thi cho việc rủi ro

## Bài làm

Cùng việc gỡ lỗi CI như A01, nhưng chạy trên Claude Code và tách hai chế độ.

| File | Nội dung |
| --- | --- |
| [RUNTIME.md](RUNTIME.md) | So tự viết vòng lặp với harness có sẵn, lý do chọn |
| [TOOLS.md](TOOLS.md) | Từng tool, vì sao cần, quyền ở mỗi chế độ |
| `config/plan.json`, `config/execute.json` | Quyền của hai chế độ |
| `run.sh` | Điều phối plan → người duyệt → execute |
| `baseline.py`, [BASELINE.md](BASELINE.md) | So workflow cố định với agent trên 10 case của A03 |
| `baseline_large.py`, [BASELINE-LARGE.md](BASELINE-LARGE.md) | So lại trên repo giả lập 911 file |

## Cách chạy

1. `bash run.sh plan`
2. Đọc `outputs/plan.md`
3. `bash run.sh approve`, gõ `duyet`
4. `bash run.sh execute`

Cần `claude` đã đăng nhập, `mvn`, `jq`. Model mặc định sonnet.

## Giới hạn

- Module lỗi lấy từ S06, chỉ có một lỗi một dòng, nên kế hoạch ngắn.
- Harness so dấu vân tay để biết ngoài `src/main` có file nào đổi không, chưa tự kiểm thay đổi có khớp từng dòng với kế hoạch. Người duyệt xem `outputs/execute.diff`.
- Ở chế độ plan, model vẫn thử gọi Write để ghi file kế hoạch dù tool này không được nạp. Dấu vân tay của thư mục trước và sau xác nhận không có gì đổi.
- `[ -t 0 ]` chặn pipe, không chặn được chương trình cố tình giả terminal. `approval.json` chỉ chứa hash, không có chữ ký, nên tiến trình nào ghi được `outputs/` cũng tạo được nó. Agent trong bài không có Bash hay Write nên không làm được việc này.
- Quyền `Read` không giới hạn đường dẫn, nên agent có thể đọc file ngoài module.

## Dùng lại cho project

Hai file cấu hình quyền và cổng duyệt theo hash của kế hoạch dùng được cho mọi việc rủi ro, ví dụ migration hay deploy.

## Điều học được

- Nên dùng harness có sẵn trước. Chỉ tự viết vòng lặp khi cần thứ harness không cho chỉnh, như chạy đánh giá hàng loạt (A03) hay lọc lại hội thoại (A05).
- Bộ tool nên bắt đầu từ chỉ đọc. Bước plan chỉ nạp Read, Glob, Grep, model vẫn thử gọi Write nhưng không file nào trong module bị đổi. Giới hạn phải nằm ở cấu hình, không ở lời dặn.
- Việc rủi ro nên tách lập kế hoạch và thực thi, có người duyệt ở giữa. Duyệt theo hash để kế hoạch bị sửa sau khi duyệt thì không còn hiệu lực.
