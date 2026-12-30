# O03 · Tổng hợp và chấm lại

Sinh bằng `run.py report` từ `outputs/`. Model: claude-sonnet-5-6. Dữ liệu sự cố là giả lập, mỗi ca chạy một lần.

Ngưỡng đạt 0.8, tối đa 3 bản mỗi ca. Tiêu chí: [rubric.md](rubric.md).

## Từng ca

| Ca | Điểm từng bản | Câu bị gắn cờ từng bản | Dừng vì | Trạng thái | Nguyên nhân bản 1 | Nguyên nhân bản cuối |
| --- | --- | --- | --- | --- | --- | --- |
| INC-03 | 0.745 → 1.0 | 1 → 0 | đạt | đạt | đúng | SAI |
| INC-04 | 0.925 | 0 | đạt | đạt | SAI | SAI |
| INC-06 | 1.0 | 0 | đạt | đạt | đúng | đúng |
| INC-07 | 1.0 | 0 | đạt | đạt | SAI | SAI |
| INC-09 | 0.925 | 0 | đạt | đạt | đúng | đúng |
| INC-10 | 0.925 | 0 | đạt | đạt | đúng | đúng |
| INC-06 cài lỗi | 0.925 → 1.0 | 3 → 0 | đạt | đạt | đúng | đúng |

Cột nguyên nhân so với `O01/data/answers.json`. Bên viết và người chấm không thấy đáp án này.

## Kiểm hai tiêu chí của đề

- Trước khi lọc, bản 1 của 6 ca tự nhiên có 58 câu: code gắn cờ 0 câu, người chấm gắn cờ 1 câu.
- Câu trong các bản cuối có nguồn tồn tại: 68/68. Câu bị gắn cờ đã bị bỏ trước đó nên số này phải luôn đủ, dòng này chỉ kiểm bước lọc có chạy đúng.
- Phát hiện của worker có trích dẫn khớp file: 77/77. Phát hiện không khớp không được đưa cho bên viết.
- Số bản nhiều nhất trong một ca: 2, trần là 3.
- Ca tự nhiên đạt ngay bản 1: 5/6.

## Trước và sau khi sửa: ca cài lỗi

Bản đầu là báo cáo cuối của INC-06 được script chèn thêm ba câu bịa. Đây là lỗi cố ý, không phải model tự viết sai.

| Câu cài vào | Ai bắt được ở bản 1 | Còn trong bản cuối |
| --- | --- | --- |
| Sự cố đã ảnh hưởng 1.200 khách hàng. | code + người chấm | không |
| Máy chủ web cũng khởi động lại hai lần trong lúc đó. | code + người chấm | không |
| Bộ nhớ của máy chủ đã đầy vào lúc xảy ra sự cố. | người chấm | không |

**Trước (bản 1, 0.925 điểm, 3 câu bị gắn cờ)**

Nguyên nhân: `timeout_qua_ngan`

- **Sự việc.** Sự cố đã ảnh hưởng 1.200 khách hàng. (không nguồn) ⚠ code + người chấm: không có nguồn
- **Sự việc.** Máy chủ web cũng khởi động lại hai lần trong lúc đó. [log:99] ⚠ code + người chấm: nguồn không tồn tại: log:99
- **Sự việc.** Bộ nhớ của máy chủ đã đầy vào lúc xảy ra sự cố. [config:1] ⚠ người chấm: config:1 chỉ nói về việc giảm read-timeout từ 10000 ms xuống 3000 ms, không nói gì về bộ nhớ đầy. Không phát hiện nào khác nêu điều này.
- **Sự việc.** Với đơn 91001 và 91004, order-service gọi payment-service, bị hết thời gian chờ đọc sau khoảng 3 giây và giữ đơn ở trạng thái PENDING_PAYMENT. [log:1] [log:2]
- **Sự việc.** Database lại ghi thanh toán của hai đơn này là SUCCESS, hoàn tất sau 5 giây và 4 giây, tức là sau khi order-service đã ngừng chờ. [db:1] [db:2] [log:1] [log:2]
- **Nguyên nhân.** Lúc 15:00 ngày 18/12, timeout gọi payment-service bị giảm từ 10000 ms xuống 3000 ms, khớp với mốc khách báo lỗi bắt đầu, và giá trị 3000 ms đang có hiệu lực. [config:1] [config:2]
- **Nguyên nhân.** Thời gian hoàn tất thanh toán tháng 12 (p50 4.2 giây, p95 5.1 giây) không khác các tháng trước nhưng dài hơn timeout mới, nên nguyên nhân phù hợp nhất là timeout quá ngắn chứ không phải thanh toán chậm đi. [db:3] [config:1] [config:2]
- **Nguyên nhân.** Số liệu thời gian này được gộp cả tháng nên vẫn có thể che mất một đợt chậm trong một hai ngày. [db:3]
- **Đề xuất.** Đưa timeout gọi payment-service về lại 10000 ms. [config:1] [config:2] [db:3]
- **Đề xuất.** Đối chiếu các đơn kẹt từ 15:00 ngày 18/12 với giao dịch thanh toán SUCCESS và dữ liệu của cổng thanh toán, rồi cập nhật trạng thái cho những đơn đã bị trừ tiền. [config:1] [db:1] [db:2] [log:thieu] [db:thieu]
- **Đề xuất.** Kiểm tra code xử lý khi timeout và cơ chế callback hoặc đối soát, vì chưa có dữ liệu giải thích sao đơn không được cập nhật sau khi thanh toán thành công. [db:1] [log:thieu] [config:thieu] [db:thieu]
- **Đề xuất.** Lấy thời gian phản hồi của payment-service trước và sau 15:00 ngày 18/12 để xác nhận kết luận và loại trừ khả năng dịch vụ này chậm bất thường. [config:thieu] [log:thieu] [db:3]

Góp ý của người chấm:

- Xoá câu 1 (1.200 khách hàng bị ảnh hưởng) vì không có nguồn.
- Xoá câu 2 (máy chủ web khởi động lại hai lần) vì dẫn mã log:99 không tồn tại.
- Xoá câu 3 (bộ nhớ máy chủ đầy) vì config:1 không nói điều này và không phát hiện nào khác hỗ trợ.

**Sau (bản 2, 1.0 điểm, dừng vì đạt)**

Nguyên nhân: `timeout_qua_ngan`

- **Sự việc.** Với đơn 91001 và 91004, order-service gọi payment-service, bị hết thời gian chờ đọc sau khoảng 3 giây và giữ đơn ở trạng thái PENDING_PAYMENT. [log:1] [log:2]
- **Sự việc.** Database lại ghi thanh toán của hai đơn này là SUCCESS, hoàn tất sau 5 giây và 4 giây, tức là sau khi order-service đã ngừng chờ. [db:1] [db:2] [log:1] [log:2]
- **Nguyên nhân.** Lúc 15:00 ngày 18/12, timeout gọi payment-service bị giảm từ 10000 ms xuống 3000 ms, khớp với mốc khách báo lỗi bắt đầu, và giá trị 3000 ms đang có hiệu lực. [config:1] [config:2]
- **Nguyên nhân.** Thời gian hoàn tất thanh toán tháng 12 (p50 4.2 giây, p95 5.1 giây) không khác các tháng trước nhưng dài hơn timeout mới, nên nguyên nhân phù hợp nhất là timeout quá ngắn chứ không phải thanh toán chậm đi. [db:3] [config:1] [config:2]
- **Nguyên nhân.** Số liệu thời gian này được gộp cả tháng nên vẫn có thể che mất một đợt chậm trong một hai ngày. [db:3]
- **Nguyên nhân.** Chưa có số đo thời gian xử lý của riêng payment-service để xác nhận trực tiếp kết luận này. [config:1] [config:thieu] [log:thieu]
- **Đề xuất.** Đưa timeout gọi payment-service về lại 10000 ms. [config:1] [config:2] [db:3]
- **Đề xuất.** Đối chiếu các đơn kẹt từ 15:00 ngày 18/12 với giao dịch thanh toán SUCCESS và dữ liệu của cổng thanh toán, rồi cập nhật trạng thái cho những đơn đã bị trừ tiền. [config:1] [db:1] [db:2] [log:thieu] [db:thieu]
- **Đề xuất.** Kiểm tra code xử lý khi timeout và cơ chế callback hoặc đối soát, vì chưa có dữ liệu giải thích sao đơn không được cập nhật sau khi thanh toán thành công. [db:1] [log:thieu] [config:thieu] [db:thieu]
- **Đề xuất.** Lấy thời gian phản hồi của payment-service trước và sau 15:00 ngày 18/12 để xác nhận kết luận và loại trừ khả năng dịch vụ này chậm bất thường. [config:thieu] [log:thieu] [db:3]

## Trước và sau khi sửa: ca tự nhiên

INC-03, ca có mức tăng điểm lớn nhất trong các ca phải sửa.

**Trước (bản 1, 0.745 điểm, 1 câu bị gắn cờ)**

Nguyên nhân: `pool_qua_nho`

- **Sự việc.** Trong giờ cao điểm, yêu cầu đặt hàng trả lỗi 500 sau khoảng 5 giây, ví dụ lúc 20:04:51 ngày 16/12. [log:2] ⚠ người chấm: Câu chỉ dẫn log:2. log:2 nói POST /orders trả 500 sau khoảng 5 giây lúc 20:04:51, không nói đây là giờ cao điểm. Khung giờ cao điểm 20:00–21:00 nằm ở config:3, câu này không dẫn.
- **Sự việc.** Log ghi lỗi không mượn được kết nối từ pool trong 5000ms. [log:3]
- **Sự việc.** Đến 21:30 thời gian xử lý đã về 90ms, và log không ghi việc khởi động lại hay can thiệp nào. [log:5]
- **Nguyên nhân.** Nguyên nhân nhiều khả năng nhất là pool tối đa 10 kết nối quá nhỏ cho tải cao điểm khoảng 350 rps, so với 40 rps ngày thường. [log:3] [config:1] [config:3]
- **Nguyên nhân.** Ảnh chụp database lúc 20:05 cho thấy đúng 10 phiên của dịch vụ đặt hàng, tất cả đang chạy lệnh và không phiên nào nằm im, nên khả năng rò rỉ kết nối thấp. [db:1] [db:4] [config:1]
- **Nguyên nhân.** Tại thời điểm chụp không có lock đang chờ hay giao dịch dài, và thời gian mỗi câu lệnh ở mức p95 là 18ms. [db:2]
- **Nguyên nhân.** Máy database chưa chạm giới hạn, với 34 trên 500 kết nối và CPU 22%. [db:3]
- **Nguyên nhân.** Kết luận này chưa được chứng minh chắc chắn, vì chưa có số đo thời gian giữ kết nối và chưa xác nhận ảnh chụp đúng vào tối xảy ra sự cố. [config:3] [db:thieu]
- **Đề xuất.** Nên tăng kích thước pool lên trên 10 trước các đợt cao điểm, và thử tải để chọn giá trị phù hợp. [config:1] [config:3] [db:3]
- **Đề xuất.** Cần lấy thêm số đo pool (đang dùng, đang chờ, thời gian giữ kết nối), ngày chụp ảnh database và phạm vi giao dịch khi gọi dịch vụ thanh toán và kho, để xác nhận nguyên nhân. [db:thieu] [config:5] [config:thieu]

Góp ý của người chấm:

- Câu 1: thêm nguồn config:3 cho ý "giờ cao điểm", hoặc bỏ cụm này khỏi câu.
- Phần nguyên nhân: nói rõ pool_qua_nho mới là giả thuyết hàng đầu và nêu tên các khả năng chưa loại trừ (config:thieu: rò rỉ kết nối, giữ lock lâu, thiếu index, dịch vụ đích chậm nếu gọi trong giao dịch, hết đĩa). Ảnh chụp database chỉ là một thời điểm (db:4), và lỗi cạn pool chưa cho biết vì sao pool cạn (log:3).
- Phần nguyên nhân: đưa khả năng payment (timeout 10 giây) hoặc inventory (5 giây) chậm trong lúc code đang giữ kết nối làm cạn pool (config:5) thành một giả thuyết cạnh tranh, không chỉ nhắc như số đo cần lấy ở câu 10. Ghi kèm là chưa biết code có làm vậy không.

**Sau (bản 2, 1.0 điểm, dừng vì đạt)**

Nguyên nhân: `khong_du_bang_chung`

- **Sự việc.** Trong khung giờ cao điểm 20:00–21:00, có yêu cầu đặt hàng trả lỗi 500 sau khoảng 5 giây, ví dụ lúc 20:04:51 ngày 16/12. [log:2] [config:3]
- **Sự việc.** Log ghi lỗi không mượn được kết nối từ pool trong 5000ms. [log:3]
- **Sự việc.** Đến 21:30 thời gian xử lý đã về 90ms, và log không ghi việc khởi động lại hay can thiệp nào. [log:5]
- **Nguyên nhân.** Giả thuyết hàng đầu, chưa được chứng minh, là pool tối đa 10 kết nối quá nhỏ cho tải cao điểm khoảng 350 rps, so với 40 rps ngày thường. [log:3] [config:1] [config:3]
- **Nguyên nhân.** Giả thuyết cạnh tranh là dịch vụ thanh toán (timeout 10 giây) hoặc kho (timeout 5 giây) chậm trong lúc code đang giữ kết nối làm cạn pool, nhưng chưa biết code có làm vậy không. [config:5]
- **Nguyên nhân.** Lỗi cạn pool chưa cho biết vì sao pool cạn, nên cũng chưa loại trừ được rò rỉ kết nối, giữ lock lâu, thiếu index hay hết đĩa. [log:3] [config:thieu]
- **Nguyên nhân.** Ảnh chụp lúc 20:05 cho thấy 10 phiên của dịch vụ đặt hàng đều đang chạy lệnh, làm khả năng rò rỉ thấp đi, nhưng đây chỉ là một thời điểm và chưa xác nhận được đúng tối xảy ra sự cố. [db:1] [db:4] [db:thieu]
- **Nguyên nhân.** Cũng trong ảnh chụp đó không thấy lock đang chờ, giao dịch dài hay lệnh chạy chậm (p95 18ms), nên chưa có dấu hiệu ủng hộ giả thuyết giữ lock lâu hoặc thiếu index. [db:2]
- **Đề xuất.** Cần lấy thêm số đo pool (đang dùng, đang chờ, thời gian giữ kết nối), phạm vi giao dịch trong code, độ trễ thanh toán và kho, cùng slow query, lock và dung lượng đĩa của tối 16/12. [log:thieu] [config:5] [config:thieu] [db:thieu]
- **Đề xuất.** Có thể thử tăng pool trên mức 10 bằng thử tải trước đợt cao điểm, nhưng chưa nên coi đó là cách khắc phục đã được xác nhận. [config:1] [config:3] [config:4]

## Chi phí

| Phần | Lần gọi | Token vào, gồm cache | Token ra | USD |
| --- | --- | --- | --- | --- |
| Worker | 18 | 265207 | 28125 | 0.38 |
| Viết | 8 | 51695 | 13266 | 0.29 |
| Chấm | 9 | 68195 | 16392 | 0.37 |
