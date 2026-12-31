# O02

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**O02 Retries & budgets**

Việc phải dừng hoặc phục hồi an toàn khi tool lỗi hoặc tốn quá nhiều.

**Cần nộp:** Link phần xử lý retry và ngân sách, kèm log lúc tool lỗi.

**Tiêu chí:**
- Phân biệt lỗi tạm thời và lỗi vĩnh viễn
- Retry có giới hạn, có backoff và không lặp tác dụng phụ
- Hết ngân sách thì trả kết quả tốt nhất kèm trạng thái

## Bài làm

Bọc thêm retry và ngân sách quanh hệ điều phối của O01 (import từ `../O01`, không sửa code O01).

| Tiêu chí | Ở đâu |
| --- | --- |
| Phân biệt lỗi tạm thời và vĩnh viễn | `classify` trong `retry.py`, bảng trong `RETRY_POLICY.md` |
| Retry có giới hạn, có backoff, không lặp tác dụng phụ | `call_with_retry` trong `retry.py`; key `run_id:step` khi tạo ticket trong `triage.py` |
| Hết ngân sách thì trả kết quả tốt nhất kèm trạng thái | `budget.py`; `best_of` và phần `partial` trong `triage.py` |
| Trần thời gian, số bước, token, chi phí, song song | bảng "Ngân sách" trong `RETRY_POLICY.md`; log chạm trần tiền: `logs/triage-chi-phi-thap.jsonl` |
| Log lúc tool lỗi | `logs/`, tóm tắt trong `RESULT.md` |

- `gateway.py`: dịch vụ giả chạy HTTP trên máy, có hai tool là đọc nguồn sự cố và tạo ticket, bơm lỗi theo đường dẫn.
- `inject.py`: phần `tool` so chính sách với bản retry ngây thơ, phần `triage` chạy cả hệ với Claude khi tool lỗi.

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập và Python từ 3.9, không cần cài thêm gói. Model mặc định sonnet, đổi bằng `LAB_MODEL=haiku`.

- Kịch bản gọi Claude đã có kết quả thì được bỏ qua; `bash run.sh --force` chạy lại hết.
- `python3 inject.py tool` chỉ chạy phần không gọi model.
- `bash run.sh report` chỉ dựng lại `RESULT.md`.

## Giới hạn

- Dữ liệu sự cố là giả lập (lấy từ O01), không có thông tin khách hàng. Gateway và lỗi cũng là giả lập, nhưng request, mã lỗi và quá giờ đi qua HTTP thật.
- Phần cả hệ chỉ chạy trên một sự cố, mỗi kịch bản một lần. Nó chứng minh cách xử lý lỗi, không đo độ đúng của hệ.
- Số token và số tiền chỉ biết sau khi model trả lời, nên ngân sách dựa vào mức giữ chỗ ước lượng (`ESTIMATE`, `ESTIMATE_USD` trong `triage.py`, đo với sonnet; đổi model thì phải đo lại). Một lần gọi tốn hơn mức này vẫn có thể vượt trần.
- Khi chưa kịp tổng hợp, "kết quả tốt nhất" là worker có nhiều trích dẫn khớp nhất. Đây là quy tắc đơn giản, có thể chọn sai, nên luôn kèm `needs_human`. Worker chỉ thấy một nguồn nên thường không tự kết luận; lúc đó phần có ích là các phát hiện trong `partial`. Nhánh chọn được nguyên nhân từ một worker mới kiểm bằng model giả.
- Lỗi 429, 529 của chính API model do Claude Code tự retry, bài này không bơm lỗi vào đó.
- `run_id` ở đây là tên kịch bản và gateway giữ key trong bộ nhớ. Dùng thật thì phải lưu `run_id` ra file để chạy lại sau khi sập vẫn dùng đúng key.
- Nội dung lỗi từ server (200 ký tự đầu) đi vào log và prompt tổng hợp. Với server thật thì phải lọc trước, vì có thể lộ dữ liệu hoặc chèn chỉ dẫn.
- `Retry-After` chỉ đọc dạng số giây. Dạng ngày giờ thì dùng backoff thường.

## Dùng lại cho project

- `retry.py` và `budget.py` không phụ thuộc O01, chép thẳng vào `sdk-agent/` được.
- `RETRY_POLICY.md` dùng cho tiêu chí "retry theo Gateway" của Mock Project.
- `gateway.py` để thử lỗi các tool HTTP khác.

## Điều học được

- Timeout không có nghĩa là việc chưa làm: ticket đã ghi xong rồi mới quá giờ, bản retry ngây thơ tạo ra 2 ticket, còn dùng lại cùng idempotency key thì chỉ có 1. Không có key thì nên dừng và báo người.
- Phải phân loại lỗi trước khi retry: 429 chờ đúng `Retry-After` rồi thử lại thì qua, gọi lại ngay thì vẫn bị từ chối, còn 403 thử bao nhiêu lần cũng vậy, chỉ tốn thêm request.
- Worker chạy song song thì phải giữ chỗ token trước khi gọi, vì số token thật chỉ biết sau khi model trả lời. Giữ chỗ quá cao cũng dở: lần chạy thử đầu (không lưu log) đặt 40 nghìn trong khi worker chỉ tốn khoảng 18 nghìn, nên worker sau bị chặn oan.
