# O01

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**O01 Routing & worker orchestration**

Điều phối viên chọn worker, chia việc và tổng hợp. Bài mẫu: phân loại sự cố trên nhiều hệ thống.

**Cần nộp:** Link code điều phối, kèm log một lần chia việc cho nhiều worker.

**Tiêu chí:**
- Đã thử routing đơn giản trước khi dùng orchestrator
- Số worker có giới hạn cứng

## Bài làm

Bài toán: tìm nguyên nhân sự cố của hệ thống bán hàng Laptopshop. Bằng chứng nằm ở ba nguồn: log, database, cấu hình. **Toàn bộ sự cố, log, ảnh chụp database và cấu hình là dữ liệu giả lập**, không có thông tin khách hàng.

| File | Nội dung |
| --- | --- |
| [router.py](router.py) | Bản A: một lần gọi model chọn đúng một nguồn, một worker trả lời. Không đoán được nguồn thì trả cho người |
| [orchestrator.py](orchestrator.py) | Bản B: lập kế hoạch, chạy tối đa 3 worker song song, tổng hợp |
| [workers.py](workers.py) | Ba worker log, db, config, dùng chung cho cả hai bản |
| [llm.py](llm.py) | Gọi `claude -p`, có timeout, trả JSON theo schema |
| [data/](data/) | 10 sự cố, 3 nguồn cho mỗi sự cố, danh sách nguyên nhân. Đáp án nằm riêng ở `answers.json`, chỉ báo cáo đọc |
| [run.py](run.py) | Chạy router trước rồi tới orchestrator trên cùng 10 sự cố, dựng báo cáo |
| [test_orchestrator.py](test_orchestrator.py) | 7 test với model giả: cắt việc vượt trần, chạy song song, worker quá giờ hoặc hỏng |
| `RESULT.md`, `outputs/`, `logs/` | Sinh ra khi chạy `run.sh` |

Tiêu chí của đề nằm ở đâu:

- **Thử routing trước:** hai bản dùng cùng model, cùng worker, cùng sự cố. Ngưỡng đặt trước khi chạy: orchestrator phải đúng thêm ít nhất 2 ca mới coi là đáng (`WORTH_IT` trong `run.py`).
- **Trần cứng:** `MAX_WORKERS = 3` trong `orchestrator.py`. Model lập kế hoạch nhiều hơn thì code cắt bớt và ghi phần bị cắt vào log. Mỗi worker có 60 giây. Worker chỉ có Read, Grep, Glob nên không tự sinh worker mới được.

Worker quá giờ hoặc hỏng được ghi vào kết quả và báo cho bước tổng hợp. Ca `ep-timeout` cố ý cho worker db 1 giây để có log thật của tình huống này; ca đó không tính vào bảng so sánh.

Bộ sự cố có 5 ca một nguồn là đủ, 4 ca cần ghép nhiều nguồn, và 1 ca không đủ bằng chứng (trả lời đúng là chuyển cho người).

## Cách chạy

Cần Python từ 3.9 và `claude` đã đăng nhập. Model mặc định sonnet, đổi bằng `LAB_MODEL`.

- `bash run.sh`: chạy test, chạy các ca chưa có trong `outputs/`, dựng `RESULT.md`.
- `bash run.sh --force`: xoá `outputs/` và `logs/`, chạy lại từ đầu. Dùng khi đã sửa prompt, dữ liệu hoặc đổi model.
- `bash run.sh report`: chỉ dựng lại `RESULT.md`.
- `python3 test_orchestrator.py`: chỉ chạy test, không gọi model.

## Giới hạn

- Sự cố tự soạn, mỗi nguồn chỉ vài file ngắn. Tỷ lệ 5/4/1 giữa các nhóm là do người soạn chọn và ảnh hưởng thẳng tới việc bản nào thắng. Cần xem điểm theo từng nhóm, không chỉ điểm tổng.
- Orchestrator đúng 10/10 nên bộ này chưa cho thấy nó hỏng ở đâu. Cần thêm ca khó hơn, ví dụ các nguồn mâu thuẫn nhau.
- Nhãn nhóm của INC-09 được đổi **sau khi đã có kết quả**: ban đầu xếp "cần ghép nhiều nguồn", nhưng riêng cấu hình (`ttl: 24h`, `evict-on-update: false`) đã đủ kết luận. Theo nhãn cũ, router đúng 4/4 ca một nguồn và 1/5 ca nhiều nguồn; orchestrator đúng 4/4 và 5/5. Đáp án và tổng điểm không đổi.
- `quote_ok` chỉ chứng minh câu trích có trong file, không chứng minh worker suy luận đúng từ câu đó.
- Chưa có test cho việc worker thử đọc ra ngoài thư mục nguồn của mình.
- Prompt chưa dặn worker coi nội dung log và database là dữ liệu, không phải chỉ dẫn. Worker chỉ đọc nên thiệt hại có giới hạn, nhưng một dòng log độc vẫn có thể lái kết luận.
- Mỗi ca chạy một lần, một model. Chênh lệch một ca có thể là ngẫu nhiên.
- Nguyên nhân được chọn từ danh sách 15 mã để chấm bằng máy, dễ hơn thực tế. Phần giải thích không được chấm.
- Trước khi có kết quả chính thức đã chạy thử một ca (INC-04). Sau đó thêm ngày báo sự cố vào cả 10 phiếu, vì model lấy ngày hôm nay làm mốc và nghi log cũ.
- Số giây đo khi có vài sự cố chạy cùng lúc (router 6, orchestrator 3), nên có thể cao hơn khi chạy riêng. Trần 3 worker tính cho mỗi sự cố, không phải cho cả máy.
- Lần gọi bị timeout không có số token và chi phí.
- Chưa có retry và ngân sách chung (O02), chưa có vòng chấm lại bản tổng hợp (O03).

## Dùng lại cho project

- Khung `orchestrator.py`: trần số worker do code giữ, worker hỏng thành dữ liệu thay vì làm sập cả lượt chạy.
- `llm.py`: gọi `claude -p` có schema, timeout, và ghi token, chi phí, tool đã dùng.
- `quote_ok` trong `workers.py`: đối chiếu trích dẫn của agent với file gốc.
- Cách so một bản đơn giản với một bản phức tạp trên cùng bộ ca, có ngưỡng đặt trước.

## Điều học được

- Orchestrator chỉ hơn khi không nguồn nào tự đủ. Nhóm một nguồn hai bản bằng nhau 5/5, nhóm cần ghép nhiều nguồn là 4/4 so với 0/4, đổi lại chi phí gấp 4.6 lần. Ở INC-03, 04, 06, 07 mọi worker đều trả "không đủ bằng chứng", chỉ bước tổng hợp mới ra nguyên nhân.
- Router không kết luận sai ca nào, nó chỉ dừng lại khi thiếu bằng chứng. Vì vậy lần sau nên thử chạy router trước, chưa kết luận được mới gọi orchestrator, để không trả giá cao cho ca dễ. Ước tính từ `outputs/`: 5/10 ca phải leo thang, tốn khoảng 0.97 USD so với 1.18 USD, chỉ rẻ hơn khoảng 18% vì bộ này nhiều ca khó.
- Trần và lỗi phải do code xử lý. Lần chạy thật model không giao quá 3 việc nên trần chưa phải cắt, chỉ test với kế hoạch 5 việc mới chứng minh được. Khi ép worker db quá giờ, hệ nói rõ thiếu dữ liệu và trả "không đủ bằng chứng", không đoán bừa.
