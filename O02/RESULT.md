# O02 · Retry và ngân sách

Sinh bằng `inject.py report` từ `outputs/` và `logs/`. Dữ liệu sự cố và dịch vụ là giả lập, lỗi do gateway trên máy bơm vào.

## 1. Từng loại lỗi ở mức tool

Bản ngây thơ thử lại ngay mọi lỗi, tối đa 3 lần, không key. Chính sách là `retry.py`: thử lại tối đa 3 lần, backoff có jitter (trần 8 giây khi không có Retry-After). Số request và số ticket đếm ở phía server.

| Lỗi bơm vào | Bản | Request | Ticket tạo ra | Giây | Kết quả | |
| --- | --- | --- | --- | --- | --- | --- |
| 429 hai lần, Retry-After 1 giây | ngây thơ, không key | 3 | - | 0.1 | thành công | [log](logs/tool-429-hai-lan-ngay-tho.jsonl) |
| 429 hai lần, Retry-After 1 giây | chính sách | 3 | - | 2.3 | thành công | [log](logs/tool-429-hai-lan-chinh-sach.jsonl) |
| 503 không bao giờ hết | ngây thơ, không key | 4 | - | 0.1 | lỗi: HTTP Error 503: Service Unavailable | [log](logs/tool-503-mai-ngay-tho.jsonl) |
| 503 không bao giờ hết | chính sách | 4 | - | 2.8 | dừng (transient) | [log](logs/tool-503-mai-chinh-sach.jsonl) |
| 429, Retry-After 120 giây | ngây thơ, không key | 4 | - | 0.2 | lỗi: HTTP Error 429: Too Many Requests | [log](logs/tool-retry-after-dai-ngay-tho.jsonl) |
| 429, Retry-After 120 giây | chính sách | 1 | - | 0.0 | dừng (transient) | [log](logs/tool-retry-after-dai-chinh-sach.jsonl) |
| 403 không có quyền | ngây thơ, không key | 4 | - | 0.1 | lỗi: HTTP Error 403: Forbidden | [log](logs/tool-403-ngay-tho.jsonl) |
| 403 không có quyền | chính sách | 1 | - | 0.0 | dừng (permanent) | [log](logs/tool-403-chinh-sach.jsonl) |
| 404 không có nguồn này | ngây thơ, không key | 4 | - | 0.2 | lỗi: HTTP Error 404: Not Found | [log](logs/tool-404-ngay-tho.jsonl) |
| 404 không có nguồn này | chính sách | 1 | - | 0.0 | dừng (tool_business) | [log](logs/tool-404-chinh-sach.jsonl) |
| ghi xong mới treo | ngây thơ, không key | 2 | 2 | 2.0 | thành công | [log](logs/tool-ghi-timeout-ngay-tho.jsonl) |
| ghi xong mới treo | chính sách | 2 | 1 | 2.4 | thành công | [log](logs/tool-ghi-timeout-chinh-sach.jsonl) |
| ghi xong mới treo, chính sách cũng không có key | ngây thơ, không key | 2 | 2 | 2.1 | thành công | [log](logs/tool-ghi-timeout-khong-key-ngay-tho.jsonl) |
| ghi xong mới treo, chính sách cũng không có key | chính sách | 1 | 1 | 2.1 | chưa rõ đã ghi chưa, báo người | [log](logs/tool-ghi-timeout-khong-key-chinh-sach.jsonl) |

## 2. Cả hệ điều phối khi tool lỗi

Hệ của O01 chạy trên sự cố INC-04, model claude-sonnet-5-6, mỗi kịch bản một lần. Đáp án: `ro_ri_ket_noi`.

| Kịch bản | Trạng thái | Nguyên nhân trả ra | Dựa vào | Cần người | Ticket trên server | Token | USD | Bước | Xử lý đúng | |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| đọc db gặp 429 hai lần | `ket_luan` | `ro_ri_ket_noi` | bước tổng hợp | không | 1 | 68588 trên 400000 | không đo | 11 trên 30 | đạt | [log](logs/triage-429-hai-lan.jsonl) |
| đọc db luôn bị 403 | `chuyen_nguoi` | `khong_du_bang_chung` | bước tổng hợp | có | 1 | 48169 trên 400000 | không đo | 8 trên 30 | đạt | [log](logs/triage-403.jsonl) |
| tạo ticket ghi xong mới treo | `ket_luan` | `ro_ri_ket_noi` | bước tổng hợp | không | 1 | 67447 trên 400000 | không đo | 10 trên 30 | đạt | [log](logs/triage-ghi-timeout.jsonl) |
| không lỗi, trần token thấp | `budget_exhausted` | `ro_ri_ket_noi` | bước tổng hợp | có | 0 | 47005 trên 60000 | không đo | 7 trên 30 | đạt | [log](logs/triage-ngan-sach-thap.jsonl) |
| không lỗi, trần token rất thấp, không đủ để tổng hợp | `budget_exhausted` | `khong_du_bang_chung` | chưa worker nào kết luận được | có | 0 | 20350 trên 30000 | 0.064 trên 1.00 | 5 trên 30 | đạt | [log](logs/triage-ngan-sach-rat-thap.jsonl) |
| không lỗi, trần tiền thấp | `budget_exhausted` | `ro_ri_ket_noi` | bước tổng hợp | có | 0 | 48045 trên 400000 | 0.131 trên 0.16 | 7 trên 30 | đạt | [log](logs/triage-chi-phi-thap.jsonl) |

Số lần output của worker có trích dẫn sai trong mọi kịch bản: 0 (chi tiết: sự kiện `model_output_error` trong log).

### Log tool: đọc db gặp 429 hai lần

| Giây | Tool | Lần | Kết quả | Loại | Quyết định | Chờ (giây) |
| --- | --- | --- | --- | --- | --- | --- |
| 8.57 | read_log | 1 | thành công | | | |
| 8.57 | read_db | 1 | HTTP 429: {"error": "lỗi được bơm vào"} | transient | thử lại | 1.1 |
| 8.57 | read_config | 1 | thành công | | | |
| 9.67 | read_db | 2 | HTTP 429: {"error": "lỗi được bơm vào"} | transient | thử lại | 1.14 |
| 10.82 | read_db | 3 | thành công | | | |
| 41.56 | create_ticket | 1 | thành công | | | |

### Log tool: đọc db luôn bị 403

| Giây | Tool | Lần | Kết quả | Loại | Quyết định | Chờ (giây) |
| --- | --- | --- | --- | --- | --- | --- |
| 9.97 | read_log | 1 | thành công | | | |
| 9.97 | read_db | 1 | HTTP 403: {"error": "lỗi được bơm vào"} | permanent | dừng: lỗi vĩnh viễn, báo người |  |
| 9.97 | read_config | 1 | thành công | | | |
| 33.0 | create_ticket | 1 | thành công | | | |

### Log tool: tạo ticket ghi xong mới treo

| Giây | Tool | Lần | Kết quả | Loại | Quyết định | Chờ (giây) |
| --- | --- | --- | --- | --- | --- | --- |
| 8.37 | read_log | 1 | thành công | | | |
| 8.38 | read_db | 1 | thành công | | | |
| 8.38 | read_config | 1 | thành công | | | |
| 41.3 | create_ticket | 1 | lỗi mạng hoặc quá giờ: timed out | transient | thử lại | 0.42 |
| 41.72 | create_ticket | 2 | thành công | | | |

### Kết quả khi hết ngân sách: không lỗi, trần token thấp

- Lý do dừng: hết token trước worker_config: đã dùng 2674, đang giữ 50000, cần khoảng 25000, trần 60000.
- Trả về: `budget_exhausted`, nguyên nhân `ro_ri_ket_noi`, bước tổng hợp.
- Worker đã xong: log, db. Chưa có kết quả: config.
- Giữ lại 7 phát hiện từ log, ví dụ: Lỗi 500 đầu tiên có trong log là POST /orders lúc 11:42:07 ngày 17/12, sau 5002ms. Log không có lỗi nào sớm hơn.
- Giữ lại 6 phát hiện từ db, ví dụ: Ảnh chụp lúc 11:42 (file không ghi ngày) có 50 phiên của order_svc trong danh sách đã lọc theo user này. File chỉ liệt kê 5 phiên và tóm tắt 45 phiên còn lại.
- Toàn bộ phát hiện nằm trong [outputs/triage-ngan-sach-thap.json](outputs/triage-ngan-sach-thap.json), mục `partial`.
- Không tạo ticket khi hết ngân sách: 0 ticket trên server.

### Kết quả khi hết ngân sách: không lỗi, trần token rất thấp, không đủ để tổng hợp

- Lý do dừng: hết token trước worker_log: đã dùng 2569, đang giữ 25000, cần khoảng 25000, trần 30000.
- Trả về: `budget_exhausted`, nguyên nhân `khong_du_bang_chung`, chưa worker nào kết luận được.
- Worker đã xong: db. Chưa có kết quả: config, log.
- Giữ lại 6 phát hiện từ db, ví dụ: order_svc có 50 phiên lúc 11:42. Các dòng hiển thị và phần tóm tắt đều ở trạng thái Sleep. Đây là giả thuyết nghi rò rỉ kết nối hàng đầu, nhưng riêng ảnh chụp chưa chứng minh được, vì kết nối rảnh trong pool cũng hiện là Sleep.
- Toàn bộ phát hiện nằm trong [outputs/triage-ngan-sach-rat-thap.json](outputs/triage-ngan-sach-rat-thap.json), mục `partial`.
- Không tạo ticket khi hết ngân sách: 0 ticket trên server.

### Kết quả khi hết ngân sách: không lỗi, trần tiền thấp

- Lý do dừng: hết tiền trước worker_config: đã dùng 0.019 USD, đang giữ 0.120, cần khoảng 0.060, trần 0.160.
- Trả về: `budget_exhausted`, nguyên nhân `ro_ri_ket_noi`, bước tổng hợp.
- Worker đã xong: log, db. Chưa có kết quả: config.
- Giữ lại 7 phát hiện từ log, ví dụ: (1) Lỗi 500 lúc 11:42:07 ngày 17/12 ở POST /orders, mất 5002ms, khớp với mức timeout 5000ms của dòng exception ngay sau.
- Giữ lại 6 phát hiện từ db, ví dụ: Thời điểm chụp là 11:42, file không ghi ngày nên chưa xác nhận được ảnh chụp vào ngày nào, hay lúc đang lỗi hay sau khi khởi động lại. Danh sách đã lọc theo user order_svc và có 50 phiên. Thư mục chỉ có một file này.
- Toàn bộ phát hiện nằm trong [outputs/triage-chi-phi-thap.json](outputs/triage-chi-phi-thap.json), mục `partial`.
- Không tạo ticket khi hết ngân sách: 0 ticket trên server.
