# W01

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**W01 Prompt chaining & routing**

Quy trình đi theo các bước định sẵn, có kiểm tra giữa bước. Bài mẫu: phân loại ticket rồi sinh test.

**Cần nộp:** Link workflow, kèm log một lần dừng đúng ở bước giữa.

**Tiêu chí:**
- Output sai ở bước giữa thì dừng ngay
- Router có nhánh dự phòng cho trường hợp không chắc

## Bài làm

Ticket đi qua bốn bước cố định, code quyết định đường đi. Mỗi bước là một lần gọi Claude riêng, không có tool. Sau mỗi bước có một cổng kiểm bằng code, sai thì dừng và không gọi bước sau.

```
ticket → classify → router ─ feature / bug ─→ extract → generate → review → outputs/<tên>.md
                       ├─ chore ───────────→ no_tests (không cần sinh test)
                       └─ không chắc ──────→ human (chuyển cho người)
```

| Bước | Cổng dừng khi |
| --- | --- |
| `classify` | Sai schema. Nhãn `unsure`, độ chắc dưới 0.7 hoặc nhãn lạ thì router chuyển cho người |
| `extract` | Không có yêu cầu nào, trùng id, trích dẫn không có nguyên văn trong ticket, bỏ sót gạch đầu dòng của ticket tính năng (nhận `-`, `*`, `+`, `•`, `1.`, `1)`, kể cả thụt lề) |
| `generate` | Yêu cầu chưa có test case, test case trỏ tới yêu cầu không tồn tại, trùng id |
| `review` | Có lỗi `blocker`, hoặc nhắc tới test case không tồn tại. Lỗi `minor` chỉ ghi kèm vào output |

"Chuyển cho người" hiện chỉ là trạng thái `human` trong log và mã thoát 1, chưa gửi thông báo cho ai.

Gọi model không thành (hết giờ, hết hạn mức) ghi là `error`, tách khỏi `stopped` là output sai.

| File | Nội dung |
| --- | --- |
| `workflow.py` | Điều phối, cổng kiểm, router, báo cáo |
| `prompts/` | Mỗi bước một prompt; `extract` có bản riêng cho tính năng và lỗi |
| `config.json` | Model từng bước, ngưỡng độ chắc, thời gian chờ |
| `scenarios.json` | 9 kịch bản và kết thúc dự kiến |
| `faults/` | Output sai viết tay, để ép dừng ở bước giữa |
| `test_workflow.py` | Kiểm cổng và router bằng model giả |
| `logs/`, `outputs/`, `RESULT.md` | Sinh khi chạy: log từng bước, test case, bảng kết quả. Đang là lần chạy 2 |
| `runs/lan-1/` | Log, output và bảng kết quả của lần chạy 1, trước khi vá code |

Log dừng ở bước giữa có hai loại:

- **Tự nhiên:** `runs/lan-1/logs/khong-co-yeu-cau.jsonl` (ticket không có gì kiểm được, model trả danh sách rỗng, cổng `extract` chặn) và `runs/lan-1/logs/req-2-tim-kiem.jsonl` (cổng `review` chặn). Lần chạy 2 không có lần dừng tự nhiên nào.
- **Cài lỗi:** `logs/trich-dan-bia.jsonl` và `logs/thieu-test.jsonl`. Output của một bước bị thay bằng file trong `faults/`, log ghi `"source": "injected"`.

## Kết quả hai lần chạy

Cùng prompt, cùng ticket, cả hai lần đều 8/9 kịch bản đúng dự kiến nhưng lệch ở chỗ khác nhau. Không lần nào có bước chạy tiếp sau khi cổng chặn.

| Lần | Code | Kịch bản lệch | Lý do |
| --- | --- | --- | --- |
| [1](runs/lan-1/RESULT.md) | Trước khi vá | `req-2-tim-kiem`: dừng ở `review`, dự kiến `done` | Test T9 thiếu sản phẩm nhiễu nên không phát hiện được việc mất từ khóa hoặc bộ lọc khi chuyển trang |
| [2](RESULT.md) | Sau khi vá cổng gạch đầu dòng và escape thẻ | `khong-co-yeu-cau`: ra `done`, dự kiến dừng ở `extract` | Model coi "có trang khuyến mãi mới" là một yêu cầu kiểm được. Trích dẫn có thật nên cổng cho qua |

Bản vá không gây ra lệch ở lần 2: ticket đó không có gạch đầu dòng hay thẻ, nên input gửi model giống lần 1. Cột dự kiến và prompt được giữ nguyên.

**Dữ liệu:** giả lập. Ba ticket tính năng là REQ-1, REQ-2, REQ-5 của P01 (bài tập Laptopshop), bốn ticket trong `tickets/` viết tay. Không có thông tin khách hàng.

## Cách chạy

Cần Python từ 3.9 và `claude` đã đăng nhập.

- `bash run.sh`: kiểm cổng bằng model giả, rồi chạy 9 kịch bản với model thật và dựng `RESULT.md`. Thoát mã 1 nếu có kịch bản lệch dự kiến.
- `bash run.sh one <ticket.md>`: chạy một ticket khác.
- `bash run.sh report`: dựng lại `RESULT.md` từ log, không gọi model.

## Giới hạn

- Model không cho kết quả giống nhau mỗi lần. Ticket dự kiến `done` vẫn có thể dừng ở `review` nếu bước này thấy test yếu, và ticket mơ hồ có thể lọt qua `extract` nếu model trích được một câu chung chung. Khi đó đọc lý do trong log, không sửa cột dự kiến cho khớp.
- Prompt `generate` đã được sửa một lần sau khi chạy thử trên chính các ticket này, nên kết quả không nói được gì về ticket lạ.
- Độ chắc do model tự khai, ngưỡng 0.7 là chọn tay, chưa hiệu chỉnh trên tập có nhãn. Qua hai lần chạy, độ chắc thấp nhất là 0.85 nên ngưỡng này chưa từng kích hoạt với model thật, mới chỉ kiểm bằng model giả. Ticket mơ hồ được chặn nhờ nhãn `unsure`.
- Cổng `extract` chứng minh trích dẫn có thật, không chứng minh yêu cầu hiểu đúng trích dẫn. Gạch đầu dòng nhiều ý mà chỉ trích một ý thì cổng vẫn cho qua.
- Nhánh `bug` không kiểm bỏ sót: ticket lỗi có nhiều ý mà model bỏ một ý thì workflow vẫn ra `done`. Ticket tính năng viết thành đoạn văn, không có gạch đầu dòng, cũng vậy.
- `review` dùng cùng model với `generate`, có thể bỏ sót cùng một lỗi.
- Ticket được bọc trong thẻ, thẻ trùng tên trong ticket bị escape nên không đóng vùng dữ liệu sớm được, và model không có tool. Nhưng chưa thử ticket cố tình chèn lệnh với model thật.
- Dừng là dừng hẳn, không tự thử lại. Test case là văn bản, chưa phải code chạy được.

## Dùng lại cho project

Làm lõi cho lệnh `/ticket` của harness: ticket mơ hồ bị trả lại trước khi tốn công viết code. Cổng trích dẫn nguyên văn và cách cài lỗi để thử cổng dùng được cho mọi workflow khác.

## Điều học được

- Đường đi đã biết trước thì để code quyết định, model chỉ làm từng bước. Cổng kiểm bằng code giữa các bước chặn được output sai ngay, ví dụ ở lần chạy 1 ticket không có yêu cầu nào kiểm được thì dừng ở `extract`, không tốn thêm lần gọi để sinh test vô nghĩa.
- Router phải có nhánh "không chắc" để chuyển cho người, vì ép model đoán thì việc sai vẫn đi tiếp mà không ai biết. Khi cổng chặn thì sửa prompt của bước gây lỗi, không nới cổng. Sửa prompt cũng không bảo đảm lần nào cũng qua: `req-2-tim-kiem` bị chặn ở lần 1 rồi qua ở lần 2 với cùng prompt.
- Một lần chạy đẹp chưa nói lên nhiều. Hai lần cùng 8/9 nhưng lệch ở hai kịch bản khác nhau, nên phải giữ log từng lần và nhìn vào chỗ lệch, không chỉ nhìn con số.
