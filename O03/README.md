# O03

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**O03 Evaluator & aggregation**

Tổng hợp kết quả của các worker và chấm lại trước khi trả ra.

**Cần nộp:** Link bước tổng hợp và tiêu chí chấm, kèm một kết quả trước và sau khi sửa.

**Tiêu chí:**
- Bản tổng hợp chỉ dùng ý có trong output của worker
- Vòng chấm và sửa có số lần tối đa

## Bài làm

Làm tiếp trên hệ triage sự cố của O01. Ba worker chỉ đọc (log, db, config) của O01 điều tra từng sự cố, O03 viết báo cáo từ kết quả đó, chấm lại, sửa, rồi mới trả ra.

| File | Nội dung |
| --- | --- |
| `aggregate.py` | Bước tổng hợp. Mỗi câu gắn mã phát hiện của worker như `log:1`; `check_sources()` gắn cờ câu không có nguồn hoặc nguồn không tồn tại |
| `rubric.md` | Tiêu chí chấm, trọng số, ngưỡng. Code đọc trực tiếp file này |
| `evaluate.py` | Người chấm và vòng chấm–sửa, `MAX_ROUNDS = 3` |
| `run.py` | Chạy các ca, dựng `RESULT.md` |
| `test_evaluate.py` | Kiểm trần số vòng, giữ bản tốt nhất, chặn câu thiếu nguồn bằng model giả |

**Chỉ dùng ý có trong output của worker**, qua ba lớp:

1. Phát hiện có trích dẫn không khớp file bị loại trước khi đưa cho bên viết.
2. Code kiểm từng câu có mã nguồn và mã đó tồn tại.
3. Người chấm đọc xem phát hiện được dẫn có thật sự nói ý của câu không.

Còn một câu bị gắn cờ thì không đạt, dù điểm cao. Hết vòng mà chưa đạt thì trả bản điểm cao nhất, bỏ các câu còn bị gắn cờ, kèm trạng thái `chua_dat`.

**Vòng chấm–sửa có trần:** tối đa 3 bản mỗi ca, tính cả bản đầu. Dừng sớm khi đạt hoặc khi điểm không tăng. Người chấm là lần gọi riêng, chỉ thấy output worker và báo cáo, không thấy prompt của bên viết hay điểm vòng trước. Điểm tổng do code tính.

**Ca cài lỗi:** script chèn ba câu bịa vào một báo cáo rồi cho vào vòng chấm, để biết người chấm có bắt được lỗi không. `RESULT.md` tách riêng ca này với các ca tự nhiên.

## Cách chạy

Cần Python từ 3.9, `claude` đã đăng nhập và thư mục `O01/` nằm cạnh (dùng `llm.py`, `workers.py`, `data/` của O01, không cần chạy O01 trước). Model mặc định sonnet, đổi bằng `LAB_MODEL`.

- `bash run.sh`: chạy test, chạy 6 sự cố và ca cài lỗi, dựng `RESULT.md`. Ca đã có trong `outputs/` thì bỏ qua, nên bị ngắt giữa chừng thì chạy lại lệnh này.
- `bash run.sh --force`: xoá `outputs/`, chạy lại từ đầu.
- `bash run.sh report`: chỉ dựng lại `RESULT.md`.
- `python3 test_evaluate.py`: chỉ chạy test, không gọi model.

Các ca chạy song song, tối đa 4 lần gọi `claude` cùng lúc (`MAX_CALLS`).

## So evaluator với model khác

`calibrate.py` cho evaluator (sonnet) và một model tham chiếu (opus) chấm cùng 36 báo cáo: 6 sự cố, mỗi sự cố một bản gốc và năm bản cài lỗi. Kết quả ở `CALIBRATION.md`, dữ liệu ở `calibration/`.

Chạy `python3 calibrate.py` lần lượt với `build`, `judge`, `reference`, `compare`. Mục tiêu đặt trước khi có điểm tham chiếu: khớp đạt/chưa đạt từ 80%, lệch điểm trung bình không quá 0.1.

Điểm tham chiếu do Opus chấm. Hai model dùng chung prompt và rubric nên có thể sai giống nhau.

## Giới hạn

- Log, trạng thái database và cấu hình trong `O01/data/` là dữ liệu giả lập, không có thông tin khách hàng.
- Code chỉ biết mã nguồn có tồn tại. Câu dẫn mã thật nhưng nói sai ý thì chỉ có người chấm bắt được, và người chấm là model nên có thể sót.
- Người chấm độc lập về prompt và context nhưng cùng model với bên viết, nên có thể sai giống nhau.
- Trích dẫn của worker được kiểm khớp file, còn nhận định worker rút ra từ trích dẫn thì không được kiểm riêng.
- Báo cáo đạt ngưỡng chưa chắc đúng nguyên nhân. `RESULT.md` đối chiếu với đáp án, còn khi dùng thật thì không có đáp án.
- Ba câu bịa trong ca cài lỗi khá lộ. Bắt được chúng chưa chứng minh bắt được lỗi tinh vi hơn, ví dụ sai lệch nhỏ về số.
- Phần "còn thiếu" của worker (mã `:thieu`) không có trích dẫn mà vẫn được dùng làm nguồn. Trích dẫn thì chỉ cần khớp một đoạn trong file, nên trích quá ngắn vẫn qua.
- Nội dung log đi vào prompt của cả bên viết lẫn người chấm, nên log có câu lệnh cài sẵn có thể lái báo cáo hoặc điểm. Hai bên này không có tool nào.
- Đổi rubric, prompt hoặc model thì phải chạy `bash run.sh --force`, vì `run.py` không tự biết kết quả cũ đã lỗi thời.
- Mỗi ca chạy một lần. Chưa có retry và ngân sách, phần đó thuộc O02.

## Dùng lại cho project

Vòng viết–chấm có trần dùng được cho phần review PR: thay phát hiện của worker bằng `file:dòng` trong diff, `check_sources()` loại nhận xét không trỏ được vào dòng có thật, đổi `rubric.md` thành tiêu chí review. `refine()` giữ nguyên luật dừng và luật giữ bản tốt nhất.

## Điều học được

- Có mã nguồn chưa chắc là đúng nguồn: code bắt được câu thiếu nguồn hoặc dẫn mã không tồn tại, còn câu dẫn mã thật mà nói sai ý thì phải có người chấm đọc nội dung mới bắt được.
- Điểm cao không có nghĩa là đúng nguyên nhân: cả 6 ca tự nhiên đều đạt ngưỡng, nhưng chỉ 3 ca có nguyên nhân khớp đáp án (INC-03, INC-04, INC-07 không khớp). Rubric đo báo cáo có bám bằng chứng không, còn đúng sai phải đối chiếu với đáp án.
- Vòng sửa có thể làm điểm tăng mà kết quả tệ đi: INC-03 từ 0.745 lên 1.0, nhưng nguyên nhân đổi từ đúng (pool quá nhỏ) sang "chưa đủ bằng chứng" sau khi người chấm đòi nêu thêm các khả năng chưa loại trừ. Bản 2 còn bỏ mất phát hiện database mới dùng 34/500 kết nối mà điểm đầy đủ vẫn tăng từ 0.5 lên 1. Lần sau thử sửa rubric để không phạt kết luận có bằng chứng mạnh nhất, rồi đo lại trên bộ sự cố khác.
