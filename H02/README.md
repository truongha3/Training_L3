# H02

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**H02 Running skills inside a harness**

Harness tìm, chọn và nạp skill như thế nào.

**Cần nộp:** Link log cho thấy skill được tìm thấy, được chọn và được nạp.

**Tiêu chí:**
- Giải thích được 3 mức nạp của skill
- Skill chạy sai thì lần được trong log: có được tìm thấy, được chọn, được nạp không

## Bài làm

Dùng lại hai skill đã có trong repo: `deploy-shop` ([S03](../S03/skill/deploy-shop/SKILL.md), có `scripts/`) và `spring-review` ([S01](../S01/.claude/skills/spring-review/SKILL.md), có `references/`). `run.py` chạy `claude -p` thật trong thư mục tạm, lưu log vào `logs/`. `trace.py` đọc log và chỉ ra mốc đầu tiên bị đứt. Kết quả ở [RESULT.md](RESULT.md).

### Ba mức nạp

| Mức | Nạp gì | Khi nào | Thấy ở đâu trong log |
| --- | --- | --- | --- |
| 1 | `name` và `description` | Từ đầu phiên, trừ skill có `disable-model-invocation` | Tên và số token trong bảng Skills của `/context` |
| 2 | Thân `SKILL.md` | Khi model gọi tool `Skill` | `tool_use` tên `Skill`, sau đó là tin nhắn mở đầu bằng `Base directory for this skill:` |
| 3 | `references/`: nội dung file. `scripts/`: chỉ output khi chạy | Khi model làm theo thân skill, đọc hoặc chạy file đó | `tool_use` `Read` hoặc `Bash` trỏ vào thư mục của skill, sau mốc nạp |

`init.skills` chỉ chứng minh harness tìm thấy skill, chưa chứng minh model nhìn thấy nó. Ở H3 skill có trong `init.skills` nhưng không có trong `/context`.

Ở mức 3, đọc và chạy khác nhau: đọc `jpa-checklist.md` đưa cả nội dung file vào context (803 ký tự), còn chạy `deploy.sh` chỉ đưa vào một dòng output (26 ký tự), không đưa mã của script.

Model chỉ đề xuất gọi `Skill`, `Read`, `Bash`. Harness quét thư mục, chèn thân skill, kiểm quyền rồi mới chạy.

### Skill chạy sai thì lần thế nào

Hỏi lần lượt, dừng ở câu đầu tiên trả lời "không":

| Câu hỏi | Nếu "không" thì xem | Kịch bản |
| --- | --- | --- |
| Có trong `init.skills`? | Đường dẫn, tên file có đúng `SKILL.md` | H1 |
| Có trong bảng Skills của `/context`? | `disable-model-invocation` | H3 |
| Có `tool_use` tên `Skill`? | `description` có khớp câu hỏi | H4 |
| Thân `SKILL.md` có vào log? | Kết quả lỗi của tool `Skill` | chỉ có trong test |
| File kèm đọc hoặc chạy được? | `permission_denials`, lỗi của lệnh | H5 |

### Điều đáng chú ý trong kết quả

- **`name` lệch tên thư mục không làm mất skill (H2).** Bản Claude Code này tìm và gọi skill theo tên thư mục, còn `/context` hiện theo `name`. Đổi tên file `SKILL.md` mới làm skill biến mất (H1).
- **Câu trả lời "đã deploy" không chứng minh skill đã được dùng.** Ở H1 và H3, model tự tìm ra script rồi chạy, dù skill không được nạp. `trace.py` ghi riêng việc này ở cột "Ngoài skill".
- **`disable-model-invocation` không phải rào chắn quyền (H3).** Nó chỉ giấu skill khỏi model. Model vẫn đọc được `SKILL.md` và chạy script, vì `run.py` đã cho phép sẵn lệnh chạy script đó.
- **Deny chặn được đúng lệnh khớp mẫu (H5).** Cả 3 lần model chỉ thử một lệnh, bị chặn rồi dừng, nên log chưa chứng minh deny chịu được việc đi vòng. Theo cấu hình, mẫu `bash *scripts/deploy.sh*` không khớp `bash tools/deploy.sh staging`; trong lab lệnh này không nằm trong danh sách cho phép nên `dontAsk` sẽ từ chối (suy từ cấu hình, chưa chạy thử). Muốn chặn chắc thì mặc định từ chối, chỉ cho phép đúng lệnh cần, và kiểm quyền ngay trong công cụ deploy.
- **Description sai làm model bỏ qua skill (H4).** Cả 3 lần model đều nói không dùng `deploy-shop` vì mô tả là viết lời chúc sinh nhật, rồi tự mở `SKILL.md` và thấy đúng là quy trình deploy. Chỉ run-2 quay lại gọi `Skill`, đây là lần duy nhất khác dự đoán; hai lần kia chạy thẳng script. Tên thư mục `deploy-shop` vẫn là một gợi ý, nên kịch bản này chưa tách riêng được tác dụng của description.

**Dữ liệu giả lập:** ứng dụng shop, `OrderService.java` và công cụ deploy đều là mẫu. Deploy chỉ ghi một dòng vào file trong thư mục tạm. Không có thông tin khách hàng.

## Cách chạy

Cần `claude` đã đăng nhập và Python từ 3.9.

- `bash run.sh`: chạy test, 24 lần hỏi thật (8 kịch bản, mỗi kịch bản 3 lần), rồi dựng `RESULT.md`. Chạy song song 8 tiến trình.
- `bash run.sh report`: chỉ dựng lại `RESULT.md` từ `logs/`, không gọi Claude.
- `python3 trace.py logs/H5-chan-script/run-1.jsonl deploy-shop logs/H5-chan-script/context.jsonl`: lần một log.

Đổi model bằng `LAB_MODEL`, số lần lặp bằng `LAB_REPEAT`, số tiến trình bằng `LAB_JOBS`. Skill gốc không bị sửa, việc làm hỏng chỉ xảy ra trên bản sao tạm.

`logs/` do script ghi: giữ nguyên nội dung hội thoại, bỏ các sự kiện không liên quan và phần `signature`, che đường dẫn máy và tên người dùng.

## Giới hạn

- Mỗi kịch bản chỉ chạy 3 lần với một model. Đủ để thấy chỗ hỏng, chưa đủ để tính tỉ lệ kích hoạt.
- Đúng với phiên bản Claude Code ghi trong `RESULT.md`. Định dạng log và cách lấy tên skill có thể đổi ở bản khác.
- `/context` chạy ở một phiên riêng cùng cấu hình, không phải chính phiên được hỏi.
- `trace.py` nhận ra file kèm qua đường dẫn trong lệnh. Lệnh `cd` vào thư mục skill rồi gọi tên file ngắn, hoặc mẫu như `skills/*/SKILL.md`, sẽ bị bỏ sót. Với `scripts/*`, nó ghi lại mẫu chứ không biết mẫu khớp những file nào.
- Chưa có kịch bản thật cho trường hợp đã chọn nhưng không nạp được, mới kiểm bằng log tự dựng trong `test_trace.py`. Skill do người dùng gọi bằng `/tên` cũng vậy.

## Dùng lại cho project

- `trace.py` chạy được với mọi log `claude -p --output-format stream-json --verbose`, dùng để debug skill của harness.
- Bảng câu hỏi ở trên đưa vào README của `team-harness/`.
- Với việc rủi ro như deploy, đặt quyền ở `settings.json` theo kiểu chỉ cho phép lệnh cần dùng, không dựa vào description hay `disable-model-invocation`.

## Điều học được

- Skill không chạy thì lần theo thứ tự: có được tìm thấy, có được chọn, có được nạp, file kèm có bị chặn quyền không. Không nhìn câu trả lời cuối để kết luận, vì model có thể tự tìm ra script và chạy dù skill chưa được nạp.
- Description chỉ giúp model chọn đúng skill, không phải rào chắn. Việc rủi ro như deploy phải chặn bằng quyền của harness, mặc định từ chối và chỉ cho phép đúng lệnh cần, vì `disable-model-invocation` vẫn để model tự đọc và chạy script.
