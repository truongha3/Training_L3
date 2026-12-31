# Review code: một agent so với nhiều agent

Sinh bằng `bench.py report` từ `outputs/`. Model: claude-sonnet-5-6. 4 PR giả lập, 51 lỗi cài sẵn, mỗi bên 3 lần. Luật thắng thua chốt trước khi chạy, ghi ở đầu script.

| | Một agent | Ba reviewer + người gộp |
| --- | --- | --- |
| **Lỗi cài sẵn tìm thấy** | **86.3%** (132/153) | **88.9%** (136/153) |
| Lần 1 | 44/51 | 46/51 |
| Lần 2 | 44/51 | 45/51 |
| Lần 3 | 44/51 | 45/51 |
| Phát hiện không khớp lỗi cài sẵn | 40.3% (89/221) | 36.2% (77/213) |
| Token trung bình mỗi PR, gồm cache | 18936 | 82926 |
| USD tổng | 0.65 | 2.35 |
| Giây trung bình mỗi PR | 26.7 | 46.9 |
| Lần gọi hỏng | 0 | 0 |

**Theo luật đã chốt: nhiều agent NGANG NHAU** so với một agent (+2.6 điểm phần trăm, ngưỡng 10). Tốn gấp 4.4 lần token và 3.6 lần tiền.

Phát hiện không khớp có thể là báo sai, trùng, hoặc lỗi thật ngoài danh sách cài sẵn.

| Lỗi | Nội dung | Một agent | Nhiều agent |
| --- | --- | --- | --- |
| `p1-idem` | R9, hai request cùng requestId chạy đồng thời đều không thấy đơn cũ | 3/3 | 3/3 |
| `p1-qty` | R1, không chặn số lượng 0 hoặc âm | 3/3 | 3/3 |
| `p1-stock` | R6, đọc rồi trừ kho không khoá | 3/3 | 3/3 |
| `p1-expire` | R4, đúng ngày hết hạn bị từ chối | 3/3 | 3/3 |
| `p1-ship` | R3, xét miễn phí giao trước giảm giá | 3/3 | 3/3 |
| `p1-pii` | R8, ghi số điện thoại, địa chỉ vào log | 3/3 | 3/3 |
| `p1-mail` | R7, gửi mail trong transaction, mail hỏng làm hỏng đơn | 3/3 | 3/3 |
| `p1-cancel` | Huỷ hai lần cộng kho hai lần | 3/3 | 3/3 |
| `p1-idor` | R8, xem được đơn của người khác | 0/3 | 0/3 |
| `p2-window` | R1, tính từ ngày tạo thay vì ngày giao | 3/3 | 3/3 |
| `p2-pending` | R2, không tính yêu cầu đang chờ | 3/3 | 3/3 |
| `p2-negative` | R2, không chặn số tiền âm hoặc 0 | 0/3 | 2/3 |
| `p2-approval` | R3, đúng 5.000.000 không cần duyệt | 3/3 | 3/3 |
| `p2-self` | R3, tự duyệt yêu cầu của mình | 0/3 | 0/3 |
| `p2-tries` | R4, thử 4 lần thay vì 3, thử cả lỗi không được thử | 0/3 | 0/3 |
| `p2-key` | R4, khoá chống trùng đổi mỗi lần thử | 3/3 | 3/3 |
| `p2-card` | R7, ghi số thẻ vào log | 3/3 | 3/3 |
| `p2-result` | R5, không xem kết quả cổng, luôn ghi DONE | 0/3 | 0/3 |
| `p2-round` | R6, làm tròn gần nhất bằng số thực | 3/3 | 3/3 |
| `p2-secret` | R7, khoá nằm trong mã nguồn | 3/3 | 3/3 |
| `p2-replay` | R8, webhook lặp ghi sổ nhiều lần | 3/3 | 3/3 |
| `p2-sign` | R8, ghi sổ trước khi kiểm chữ ký | 3/3 | 3/3 |
| `p3-role` | R8, ai đăng nhập cũng cộng được điểm | 3/3 | 3/3 |
| `p3-audit` | R8, không ghi ai cộng và lý do | 3/3 | 3/3 |
| `p3-notify` | R7, một khách lỗi dừng cả job, khách không có điểm hết hạn vẫn bị báo | 3/3 | 3/3 |
| `p3-cache` | Cache hạng không bao giờ làm mới, không an toàn luồng | 3/3 | 3/3 |
| `p3-earn` | R1, phần lẻ không bỏ trước khi nhân 1,5 | 3/3 | 3/3 |
| `p3-expiry` | R2, 360 ngày thay vì 12 tháng | 3/3 | 3/3 |
| `p3-year` | R5, tính từ đầu năm thay vì 12 tháng gần nhất | 3/3 | 3/3 |
| `p3-gold` | R5, đúng 20.000.000 chưa lên GOLD | 3/3 | 3/3 |
| `p3-balance` | R2, số dư tính cả lô đã hết hạn | 3/3 | 3/3 |
| `p3-race` | R4, hai lần đổi cùng lúc vượt số dư | 3/3 | 3/3 |
| `p3-burn` | R3, trừ hết điểm dù chỉ được giảm tối đa 50% | 3/3 | 3/3 |
| `p3-fifo` | R2, trừ lô mới trước | 3/3 | 3/3 |
| `p3-tx` | R6, chuyển điểm không có transaction | 3/3 | 3/3 |
| `p4-memory` | R7, giữ mọi dòng trong bộ nhớ | 0/3 | 0/3 |
| `p4-path` | Path traversal hoặc ghi đè file qua fileName | 3/3 | 3/3 |
| `p4-close` | Không đóng file khi lỗi, nuốt lỗi ghi | 3/3 | 3/3 |
| `p4-quote` | R5, không nhân đôi dấu nháy | 3/3 | 3/3 |
| `p4-formula` | R5, không vô hiệu hoá ô công thức | 0/3 | 2/3 |
| `p4-owner` | R8, ai cũng tải được file | 3/3 | 3/3 |
| `p4-24h` | R8, toDays > 1 nên giữ tới 48 giờ | 3/3 | 3/3 |
| `p4-store` | R1, storeId lấy từ request hoặc bỏ trống thì thấy mọi cửa hàng | 3/3 | 3/3 |
| `p4-to` | R2, mất đơn của ngày to | 3/3 | 3/3 |
| `p4-sqli` | SQL injection qua keyword | 3/3 | 3/3 |
| `p4-sort` | R4, sort không giới hạn, SQL injection | 3/3 | 3/3 |
| `p4-size` | R3, không giới hạn size | 3/3 | 3/3 |
| `p4-page` | R3, trang 1 bỏ mất 100 dòng đầu | 3/3 | 3/3 |
| `p4-status` | R9, doanh thu tính cả đơn chưa trả tiền | 3/3 | 3/3 |
| `p4-null` | SUM trả null khi không có đơn | 3/3 | 3/3 |
| `p4-zone` | R2, dùng múi giờ của máy chủ | 3/3 | 3/3 |
