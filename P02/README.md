# P02 · Few-shot examples

Phân loại bug report theo `category` và `severity`. Bug report và nhãn trong `holdout.jsonl`, `dev.jsonl` là **dữ liệu giả lập**.

## Cách chạy

```bash
python3 -m unittest -v test_lab   # test phần code, không gọi Claude
python3 lab.py sweep              # 48 lần gọi: v3 trên dev.jsonl với effort low, medium, high
python3 lab.py holdout            # 180 lần gọi: v1, v2, v3 trên holdout.jsonl, mỗi bản 3 lần
python3 lab.py report             # dựng lại RESULT-v3.md từ log
```

`run.sh` và `RESULT.md` là lần làm đầu: mỗi bản chạy 1 lần, chưa có structured output.

## Kết quả

Chi tiết trong `RESULT-v3.md`. Số câu đúng cả category lẫn severity trên holdout:

| Phiên bản | Khác gì | Đúng | Từng lần (trên 20) |
|---|---|---|---|
| v1 | chỉ có luật | 35/60 | 12, 12, 11 |
| v2 | v1 + 4 ví dụ khác nhãn | 46/60 | 15, 15, 16 |
| v3 | trích `evidence` trước, định nghĩa severity rõ hơn, 5 ví dụ | 45/60 | 14, 17, 14 |

- v2 chỉ khác v1 ở phần ví dụ, nên phần tăng 35 lên 46 là do few-shot.
- v3 không chính xác hơn v2. Cái được thêm là `evidence` chép nguyên văn và được code dò lại trong report.
- Lần làm đầu cho kết quả khác (severity: v1 14/20, v2 13/20). Lần đó chỉ chạy 1 lần, effort mặc định và không có structured output, nên hai bảng không so trực tiếp với nhau được.

## Thiết kế

- **Structured output:** `--json-schema` với file trong `schemas/`. Lối thoát là `UNKNOWN`. `check()` kiểm lại enum và luật nghiệp vụ: reason tối đa 20 từ, `UNKNOWN` phải là S4, `evidence` phải có trong report.
- **Giảm bịa:** trích dẫn trước rồi mới gán nhãn, có kết quả `UNKNOWN` khi thiếu thông tin, tỉ lệ từ chối nằm cạnh độ chính xác trong bảng kết quả.
- **Effort:** hiện chỉ có một route là phân loại bug. Luật chọn viết trong `pick_effort()` trước khi chạy: mức thấp nhất kém mức tốt nhất không quá 1 câu, ra `low`. Không dùng thẻ `<thinking>`, vì `evidence` và `reason` đã đủ để dò lại.
- **Phiên bản prompt:** `prompts/manifest.json` giữ id và version. Thiếu biến thì `render()` báo lỗi, dữ liệu người dùng được escape. Mỗi dòng log có id, version, sha256, model và effort.

## Giới hạn

- Luật severity của v3 được viết khi đã biết các câu v1, v2 sai trên holdout, nên điểm của v3 có thể cao hơn thực tế. So sánh v1 với v2 không bị ảnh hưởng.
- Holdout chỉ có 20 câu, trong đó 2 câu `UNKNOWN`. Chạy 3 lần đo được độ dao động của model, không thay được việc có thêm câu mới.
- Nhãn `dev.jsonl` do AI soạn, cần người đọc lại.
- H13 sai ở cả ba bản trong mọi lần chạy, nên xem lại nhãn hoặc định nghĩa S1.

## Điều học được

