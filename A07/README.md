# A07

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A07 Subagents**

Giao việc phụ cho agent con có ngữ cảnh riêng. Bài mẫu: agent đọc log rồi trả về tóm tắt nguyên nhân.

**Cần nộp:** Link mô tả các subagent, kèm log một lần giao việc và kết quả trả về.

**Tiêu chí:**
- Mỗi subagent có mô tả hẹp, ít tool và định dạng output rõ
- Chỉ chạy song song các việc độc lập

## Bài làm

| Subagent | Việc | Tool | Model | Vì sao |
| --- | --- | --- | --- | --- |
| `ci-log-reader` | Tìm nguyên nhân từ log CI | Read, Grep | haiku | Đọc nhiều, suy luận ít, nên dùng model rẻ |
| `code-reviewer` | Review một file diff | Read, Grep | sonnet | Cần suy luận về đúng sai |

- Mô tả nêu cả khi nào dùng và khi nào không dùng. Không subagent nào có Write, Edit hay Bash.
- Output có mẫu cố định, `run.py` kiểm bằng regex.
- Hai việc chạy song song được vì cùng chỉ đọc và không việc nào cần kết quả của việc kia.
- Agent chính chỉ nhận phần kết luận, xem cột "Ký tự đã đọc" và "Ký tự trả về" trong [RESULT.md](RESULT.md).

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập và `mvn`. Agent chính mặc định sonnet. `bash run.sh report` chỉ dựng lại `RESULT.md`.

## Giới hạn

- Log CI là log thật của module S06. `inputs/review.diff` là dữ liệu giả lập, có gài lỗi.
- Mỗi ca chạy một lần. Bản cộng dồn thời gian lấy từ chính lần chạy song song, chưa đo một lần chạy tuần tự riêng.
- Module nhỏ nên phần ngữ cảnh tiết kiệm được cũng nhỏ. Lợi ích rõ hơn khi log dài.
- Agent chính tự soạn câu giao việc, có thể yêu cầu thêm ngoài mẫu output.

## Dùng lại cho project

Hai file trong `.claude/agents/` chép thẳng vào `team-harness/`, sửa `specs/` thành nơi để spec của dự án.

## Điều học được

- Lợi ích chính của subagent là giữ ngữ cảnh của agent chính gọn: `ci-log-reader` đọc 5592 ký tự nhưng chỉ trả về 841.
- Mô tả phải nêu cả khi nào dùng và khi nào không dùng, vì agent chính dựa vào đó để giao việc. Output có mẫu cố định thì mới kiểm được bằng code.
- Chỉ chạy song song khi các việc không cần kết quả của nhau và không cùng sửa một chỗ. Đọc log và review diff thoả điều này: cả hai xong sau 20.4 giây, cộng dồn từng việc là 30.1 giây.
- Cho ít tool và chọn model theo việc: đọc log dùng haiku, review cần suy luận nên dùng sonnet.
