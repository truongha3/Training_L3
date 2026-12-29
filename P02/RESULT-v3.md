# P02 · Kết quả prompt v3

Sinh bằng `python3 lab.py report` từ `outputs/lab/`.

## Chọn effort trên dev.jsonl (prompt v3)

| Effort | Qua kiểm | Category đúng | Severity đúng | Đúng cả hai | Từ chối (đúng/đáp án) | Đúng khi có trả lời | Token ra TB | Giây TB | USD |
|---|---|---|---|---|---|---|---|---|---|
| low | 16/16 | 16/16 | 15/16 | 15/16 | 2/16 (2/2 câu UNKNOWN) | 13/14 | 178 | 2.2 | 0.075 |
| medium | 16/16 | 16/16 | 15/16 | 15/16 | 2/16 (2/2 câu UNKNOWN) | 13/14 | 191 | 2.3 | 0.058 |
| high | 16/16 | 16/16 | 16/16 | 16/16 | 2/16 (2/2 câu UNKNOWN) | 14/14 | 242 | 2.6 | 0.066 |

Luật chọn: mức thấp nhất kém mức tốt nhất không quá 1 câu. Chọn **low**.

## So phiên bản trên holdout.jsonl

| Phiên bản | Qua kiểm | Category đúng | Severity đúng | Đúng cả hai | Từ chối (đúng/đáp án) | Đúng khi có trả lời | Token ra TB | Giây TB | USD |
|---|---|---|---|---|---|---|---|---|---|
| v1 | 60/60 | 60/60 | 35/60 | 35/60 | 6/60 (6/6 câu UNKNOWN) | 29/54 | 142 | 2.0 | 0.226 |
| v2 | 60/60 | 60/60 | 46/60 | 46/60 | 6/60 (6/6 câu UNKNOWN) | 40/54 | 134 | 2.0 | 0.222 |
| v3 | 60/60 | 60/60 | 45/60 | 45/60 | 6/60 (6/6 câu UNKNOWN) | 39/54 | 183 | 2.2 | 0.238 |

Đúng cả hai, theo từng lần chạy:

- v1: 12, 12, 11
- v2: 15, 15, 16
- v3: 14, 17, 14

## Prompt đã dùng

| Phiên bản | id | version | sha256 | Model | Effort |
|---|---|---|---|---|---|
| v1 | bug-triage | 1.0.0 | 1f704e87d19c | claude-sonnet-5-6 | low |
| v2 | bug-triage | 2.0.0 | b440593586d0 | claude-sonnet-5-6 | low |
| v3 | bug-triage | 3.0.0 | 59d1d3a2d9dd | claude-sonnet-5-6 | low |

## Câu sai trên holdout

| Phiên bản | Bug | Lần | Đáp án | Model trả | Lỗi kiểm |
|---|---|---|---|---|---|
| v1 | H03 | 1 | API/S2 | API/S3 |  |
| v1 | H04 | 1 | DATA/S2 | DATA/S3 |  |
| v1 | H05 | 1 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v1 | H11 | 1 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v1 | H13 | 1 | DATA/S1 | DATA/S2 |  |
| v1 | H15 | 1 | UI/S4 | UI/S3 |  |
| v1 | H19 | 1 | DATA/S2 | DATA/S1 |  |
| v1 | H20 | 1 | SECURITY/S2 | SECURITY/S1 |  |
| v1 | H04 | 2 | DATA/S2 | DATA/S3 |  |
| v1 | H05 | 2 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v1 | H10 | 2 | UI/S2 | UI/S3 |  |
| v1 | H11 | 2 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v1 | H13 | 2 | DATA/S1 | DATA/S2 |  |
| v1 | H15 | 2 | UI/S4 | UI/S3 |  |
| v1 | H19 | 2 | DATA/S2 | DATA/S1 |  |
| v1 | H20 | 2 | SECURITY/S2 | SECURITY/S1 |  |
| v1 | H03 | 3 | API/S2 | API/S3 |  |
| v1 | H04 | 3 | DATA/S2 | DATA/S3 |  |
| v1 | H05 | 3 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v1 | H10 | 3 | UI/S2 | UI/S3 |  |
| v1 | H11 | 3 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v1 | H13 | 3 | DATA/S1 | DATA/S2 |  |
| v1 | H15 | 3 | UI/S4 | UI/S3 |  |
| v1 | H19 | 3 | DATA/S2 | DATA/S1 |  |
| v1 | H20 | 3 | SECURITY/S2 | SECURITY/S1 |  |
| v2 | H11 | 1 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v2 | H13 | 1 | DATA/S1 | DATA/S2 |  |
| v2 | H15 | 1 | UI/S4 | UI/S3 |  |
| v2 | H19 | 1 | DATA/S2 | DATA/S1 |  |
| v2 | H20 | 1 | SECURITY/S2 | SECURITY/S1 |  |
| v2 | H03 | 2 | API/S2 | API/S3 |  |
| v2 | H11 | 2 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v2 | H13 | 2 | DATA/S1 | DATA/S2 |  |
| v2 | H19 | 2 | DATA/S2 | DATA/S1 |  |
| v2 | H20 | 2 | SECURITY/S2 | SECURITY/S1 |  |
| v2 | H11 | 3 | PERFORMANCE/S2 | PERFORMANCE/S3 |  |
| v2 | H13 | 3 | DATA/S1 | DATA/S2 |  |
| v2 | H19 | 3 | DATA/S2 | DATA/S1 |  |
| v2 | H20 | 3 | SECURITY/S2 | SECURITY/S1 |  |
| v3 | H01 | 1 | SECURITY/S1 | SECURITY/S2 |  |
| v3 | H03 | 1 | API/S2 | API/S3 |  |
| v3 | H07 | 1 | DATA/S3 | DATA/S2 |  |
| v3 | H13 | 1 | DATA/S1 | DATA/S2 |  |
| v3 | H18 | 1 | PERFORMANCE/S3 | PERFORMANCE/S2 |  |
| v3 | H20 | 1 | SECURITY/S2 | SECURITY/S3 |  |
| v3 | H01 | 2 | SECURITY/S1 | SECURITY/S2 |  |
| v3 | H03 | 2 | API/S2 | API/S3 |  |
| v3 | H13 | 2 | DATA/S1 | DATA/S2 |  |
| v3 | H01 | 3 | SECURITY/S1 | SECURITY/S2 |  |
| v3 | H03 | 3 | API/S2 | API/S3 |  |
| v3 | H07 | 3 | DATA/S3 | DATA/S2 |  |
| v3 | H13 | 3 | DATA/S1 | DATA/S2 |  |
| v3 | H18 | 3 | PERFORMANCE/S3 | PERFORMANCE/S2 |  |
| v3 | H20 | 3 | SECURITY/S2 | SECURITY/S3 |  |
