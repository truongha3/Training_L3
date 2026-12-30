# O01 · Routing và orchestrator

Sinh bằng `run.py report` từ `outputs/` và `logs/`. Model: claude-sonnet-5-6. Dữ liệu sự cố là giả lập, mỗi ca chạy một lần.

## So hai bản

| | router | orchestrator |
| --- | --- | --- |
| Đúng | 6/10 | 10/10 |
| Đúng, nhóm "Một nguồn là đủ" | 5/5 | 5/5 |
| Đúng, nhóm "Cần ghép nhiều nguồn" | 0/4 | 4/4 |
| Đúng, nhóm "Không đủ bằng chứng" | 1/1 | 1/1 |
| Kết luận sai | 0 | 0 |
| Chưa kết luận, trong khi có đáp án | 4 | 0 |
| Lỗi | 0 | 0 |
| Số lần gọi `claude -p` | 20 | 46 |
| Token vào, gồm cache | 158777 | 491419 |
| Token ra | 17263 | 71432 |
| USD | 0.26 | 1.18 |
| Giây trung bình mỗi ca | 15.9 | 30.2 |

**Kết luận theo ngưỡng đặt trước** (orchestrator phải đúng thêm ít nhất 2 ca): ĐÁNG trên bộ này. Chênh lệch số ca đúng: +4. Chi phí so với router: 4.6 lần.

## Từng sự cố

| Sự cố | Nhóm | Đáp án | Router chọn | Router trả lời | Orchestrator giao | Orchestrator trả lời |
| --- | --- | --- | --- | --- | --- | --- |
| INC-01 | Một nguồn là đủ | `loi_code_null` | log | đúng: `loi_code_null` | log, db | đúng: `loi_code_null` |
| INC-02 | Một nguồn là đủ | `thieu_index` | db | đúng: `thieu_index` | db, log | đúng: `thieu_index` |
| INC-03 | Cần ghép nhiều nguồn | `pool_qua_nho` | config | chưa kết luận: `khong_du_bang_chung` | log, db, config | đúng: `pool_qua_nho` |
| INC-04 | Cần ghép nhiều nguồn | `ro_ri_ket_noi` | db | chưa kết luận: `khong_du_bang_chung` | log, config, db | đúng: `ro_ri_ket_noi` |
| INC-05 | Một nguồn là đủ | `sai_dia_chi_dich_vu` | config | đúng: `sai_dia_chi_dich_vu` | config, log | đúng: `sai_dia_chi_dich_vu` |
| INC-06 | Cần ghép nhiều nguồn | `timeout_qua_ngan` | log | chưa kết luận: `khong_du_bang_chung` | log, config, db | đúng: `timeout_qua_ngan` |
| INC-07 | Cần ghép nhiều nguồn | `replica_tre` | db | chưa kết luận: `khong_du_bang_chung` | config, db, log | đúng: `replica_tre` |
| INC-08 | Một nguồn là đủ | `doi_tac_gioi_han` | log | đúng: `doi_tac_gioi_han` | log, config | đúng: `doi_tac_gioi_han` |
| INC-09 | Một nguồn là đủ | `cache_giu_ban_cu` | config | đúng: `cache_giu_ban_cu` | config, log, db | đúng: `cache_giu_ban_cu` |
| INC-10 | Không đủ bằng chứng | `khong_du_bang_chung` | db | đúng: `khong_du_bang_chung` | db, config, log | đúng: `khong_du_bang_chung` |

## Giới hạn worker

- Trần cứng: 3 worker mỗi sự cố, 60 giây mỗi worker.
- Số worker thực tế: nhiều nhất 3, trung bình 2.6. Số việc bị cắt vì vượt trần: 0.
- Tool worker có: Glob, Grep, Read, StructuredOutput. Không có tool giao việc cho agent khác.
- Trích dẫn của worker khớp nguyên văn với file: 199/199.

## Một lần chia việc cho nhiều worker

Sự cố INC-03: [Báo ngày 17/12/2026] Giờ cao điểm tối qua đặt hàng lỗi 500 hàng loạt, qua giờ thì tự hết. Log có nhắc tới kết nối database.

Log đầy đủ: [logs/orchestrator-INC-03.jsonl](logs/orchestrator-INC-03.jsonl)

| Giây | Sự kiện | Nội dung |
| --- | --- | --- |
| 8.0 | plan | giao 3 việc, bỏ 0 việc vượt trần 3 |
| 8.0 | worker_start | w1 (log): Hệ thống bán hàng Laptopshop: tối 16/12/2026 (báo cáo ngày 17/12/2026), giờ cao điểm đặt hàng lỗi HTTP 500 hàng loạt rồi tự hết. Hãy xem log ứng dụng của các service trong khoảng tối 16/12 (nếu ngày lệch, kiểm tra cả tối 17/12). Cần: (1) thời điểm bắt đầu/kết thúc và số lượng lỗi 500 ở luồng đặt hàng; (2) thông báo lỗi và stack trace gốc đầu tiên, nhất là lỗi liên quan kết nối database (vd. connection pool timeout, too many connections, lock wait timeout, deadlock), kèm số liệu pool active/idle/waiting nếu có; (3) các cảnh báo xuất hiện ngay trước đó (request chậm, transaction dài, gọi dịch vụ ngoài timeout, job nền); (4) service/instance nào bị ảnh hưởng. Trích nguyên văn dòng log có timestamp. |
| 8.0 | worker_start | w2 (db): Hệ thống bán hàng Laptopshop: tối 16/12/2026, giờ cao điểm đặt hàng lỗi 500 hàng loạt rồi tự hết, log nhắc tới kết nối database. Hãy xem ảnh chụp trạng thái database quanh thời điểm đó và cho biết thời điểm của từng ảnh chụp. Cần: (1) số phiên/kết nối so với giới hạn tối đa, phiên idle in transaction hoặc chạy lâu, thuộc ứng dụng/client nào; (2) lock chờ, deadlock, phiên đang chặn và câu SQL của nó; (3) slow query liên quan luồng đặt hàng (đơn hàng, tồn kho, giỏ hàng), thiếu index theo schema; (4) job/báo cáo nặng chạy cùng lúc; (5) replica lag nếu có. Phân biệt rõ số liệu đo được với suy đoán. |
| 8.0 | worker_start | w3 (config): Hệ thống bán hàng Laptopshop: tối 16/12/2026, giờ cao điểm đặt hàng lỗi 500 hàng loạt rồi tự hết, log nhắc tới kết nối database. Hãy xem cấu hình đang chạy, lịch sử thay đổi cấu hình và thông tin tải. Cần: (1) cấu hình connection pool của từng service (kích thước tối đa, connection timeout, leak detection), số instance và giới hạn max_connections của database, tổng pool có vượt giới hạn không; (2) timeout của transaction, lock và các lời gọi ngoài trong luồng đặt hàng; (3) mọi thay đổi cấu hình hoặc triển khai trong những ngày trước 16/12/2026, kèm ngày giờ, giá trị cũ và mới; (4) tải giờ cao điểm tối 16/12 so với ngày thường, và lịch job định kỳ trùng khung giờ đó. |
| 23.2 | worker_end | w1 (log) ok: `khong_du_bang_chung`, 6 phát hiện |
| 25.7 | worker_end | w3 (config) ok: `khong_du_bang_chung`, 9 phát hiện |
| 27.3 | worker_end | w2 (db) ok: `khong_du_bang_chung`, 8 phát hiện |
| 35.0 | final | `pool_qua_nho`: Log order-service báo HikariPool-1 hết hạn chờ kết nối sau 5000ms, pool tối đa chỉ 10 trên 1 instance với 200 luồng, trong khi tải cao điểm khoảng 350 rps so với 40 rps ngày thường. Ảnh chụp database lúc 20:05 có đúng 10 phiên order_svc đều đang chạy lệnh, p95 18ms, không lock chờ, giao dịch dài nhất 0,1 giây, mới 34/500 kết nối, nên pool quá nhỏ khớp hơn rò rỉ kết nối, giữ lock hay truy vấn chậm. Độ tin cậy vừa phải: ảnh chụp và số liệu tải không ghi ngày, log chỉ có 2 lỗi 500, nên cần xác nhận bằng metric HikariCP (active, pending, thời gian giữ kết nối) và kiểm tra trong code xem có gọi payment/inventory khi đang giữ kết nối không. |
| 35.0 | end | ket_luan `pool_qua_nho` |

## Thử lỗi: ép một worker quá giờ

Ca này cố ý chỉ cho worker db 1 giây, không tính vào bảng so sánh. Worker quá giờ: w2. Đáp án `ro_ri_ket_noi`, hệ trả `khong_du_bang_chung` (chưa kết luận).

Sự cố INC-04: [Báo ngày 17/12/2026] Từ sau bản phát hành hôm thứ Ba, cứ chạy vài giờ là đặt hàng lỗi 500, khởi động lại order-service thì hết rồi lại bị. Log có nhắc tới kết nối database.

Log đầy đủ: [logs/ep-timeout-INC-04.jsonl](logs/ep-timeout-INC-04.jsonl)

| Giây | Sự kiện | Nội dung |
| --- | --- | --- |
| 8.9 | plan | giao 3 việc, bỏ 0 việc vượt trần 3 |
| 8.9 | worker_start | w1 (log): Hệ thống bán hàng Laptopshop: sau bản phát hành hôm thứ Ba (sự cố được báo ngày 17/12/2026, tức thứ Ba là khoảng 15/12/2026), cứ chạy vài giờ thì đặt hàng lỗi HTTP 500, khởi động lại order-service thì hết rồi lại bị. Hãy xem log order-service (và service liên quan) từ trước bản phát hành đến nay: (1) exception và stack trace đầu tiên của mỗi đợt lỗi, đặc biệt lỗi kết nối database (vd. hết connection pool, timeout khi lấy kết nối, too many connections, cảnh báo connection leak); (2) thời điểm bắt đầu từng đợt, thời điểm restart và khoảng cách giữa hai lần; (3) các cảnh báo xuất hiện trước khi lỗi (số kết nối active/idle/waiting tăng dần, request chậm, lời gọi service ngoài bị treo hoặc lỗi trong luồng đặt hàng); (4) endpoint/method nào liên quan đến việc giữ kết nối; (5) phiên bản/thời điểm deploy. Trích nguyên văn các dòng log chính kèm timestamp. |
| 8.9 | worker_start | w2 (db): Hệ thống bán hàng Laptopshop: sau bản phát hành hôm thứ Ba (khoảng 15/12/2026; sự cố báo ngày 17/12/2026), cứ vài giờ order-service trả lỗi 500 khi đặt hàng và log nhắc tới kết nối database; restart order-service thì hết tạm thời. Hãy kiểm tra ảnh chụp database: (1) số phiên theo service/user và trạng thái, đặc biệt phiên 'idle in transaction' hoặc Sleep lâu, câu lệnh cuối cùng của chúng và thời gian giữ; (2) lock đang chờ/đang giữ, chuỗi blocking, deadlock; (3) slow query liên quan đến đặt hàng (orders, order items, tồn kho) và thiếu index; (4) thay đổi schema gần đây (migration, index, constraint, trigger) quanh ngày phát hành; (5) giới hạn max_connections so với số đang dùng; độ trễ replica. Ghi rõ thời điểm chụp ảnh và nêu cả những gì bình thường để loại trừ. |
| 8.9 | worker_start | w3 (config): Hệ thống bán hàng Laptopshop: sau bản phát hành hôm thứ Ba (khoảng 15/12/2026; sự cố báo ngày 17/12/2026), cứ chạy vài giờ thì đặt hàng lỗi 500 liên quan đến kết nối database, restart order-service thì hết rồi lại bị. Hãy xem cấu hình đang chạy, lịch sử thay đổi cấu hình và thông tin tải: (1) mọi thay đổi quanh ngày phát hành, giá trị trước và sau; (2) cấu hình connection pool của order-service (kích thước tối đa, min idle, connection timeout, idle timeout, max lifetime, leak detection), transaction timeout, open-in-view, timeout khi gọi service ngoài, số thread, số instance; (3) max_connections phía database so với tổng pool các service; (4) tải và lưu lượng đặt hàng trước và sau phát hành, có tăng đột biến hay không. |
| 10.0 | worker_end | w2 (db) timeout: quá 1 giây |
| 26.8 | worker_end | w1 (log) ok: `khong_du_bang_chung`, 7 phát hiện |
| 30.1 | worker_end | w3 (config) ok: `khong_du_bang_chung`, 11 phát hiện |
| 35.8 | final | `khong_du_bang_chung`: Log cho thấy order-service hết thời gian chờ lấy kết nối từ HikariPool (pool tối đa 50) khoảng 3 giờ 42 phút sau khi khởi động bản 2.15.0, nhưng không cho biết cái gì đang giữ kết nối; leak detection đang tắt và worker database (w2) bị timeout nên không có dữ liệu về phiên hay lock. Rò rỉ kết nối trong chức năng xuất hoá đơn mới là giả thuyết nên kiểm tra đầu tiên, song chưa loại trừ được giao dịch giữ kết nối hoặc lock lâu (kể cả khi chờ payment/inventory). Cần xem metric pool active/pending, thread dump lúc đang lỗi (lấy trước khi restart), phiên và lock trên MySQL, cùng diff code 2.14.2 → 2.15.0, và nên bật leak-detection-threshold. |
| 35.8 | end | chuyen_nguoi `khong_du_bang_chung` |
