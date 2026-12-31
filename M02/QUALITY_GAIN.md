# Nhiều agent so với một agent: mức tăng chất lượng và chi phí token

Hai phép so sánh, cùng model (claude-sonnet-5-6), cùng tool chỉ đọc, mỗi bên 3 lần. Luật thắng thua được commit trước khi chạy tính điểm. Dữ liệu là giả lập.

| Việc | Một agent | Nhiều agent | Mức tăng | Token | Tiền | Theo luật đã chốt |
| --- | --- | --- | --- | --- | --- | --- |
| Review code, 4 PR, 51 lỗi cài sẵn | 86.3% lỗi tìm thấy | 88.9% | **+2.6 điểm phần trăm** | **gấp 4.4 lần** | gấp 3.6 lần | Ngang nhau (cần +10) |
| Tìm nguyên nhân sự cố, 10 ca | 30/30 đúng | 29/30 đúng | **-1 ca** | **gấp 3.3 lần** | gấp 4.3 lần | Ngang nhau (cần +3) |

Bảng đầy đủ: [review-bench/RESULT.md](review-bench/RESULT.md), [O01/BASELINE.md](../O01/BASELINE.md).

## Kết luận

**Chưa đo được mức tăng chất lượng đáng kể, trong khi token tăng 3.3 đến 4.4 lần.** Với việc cỡ này thì dùng một agent. Quyết định topology ghi ở [TOPOLOGY.md](TOPOLOGY.md).

Lý do có thể là đầu vào nhỏ, một agent đọc hết được và đã gần chạm trần. Nhiều agent chỉ đáng thử lại khi một agent bắt đầu sót việc hoặc không đọc hết đầu vào.

## Hai bên được so thế nào

- **Review code:** một agent được dặn đủ ba nhóm lỗi (nghiệp vụ, bảo mật, vận hành). Bên kia là ba reviewer song song, mỗi người một nhóm, rồi một người gộp mở code kiểm lại từng phát hiện.
- **Sự cố:** một agent đọc cả ba nguồn. Bên kia là orchestrator của O01, tối đa 3 worker.

## Giới hạn

- Bộ chấm review khớp theo file, số dòng (lệch tối đa 4) và từ khoá, nên chấm sót khi lỗi được báo ở chỗ khác. Ví dụ `p1-idor` bị tính 0/3 cho cả hai bên, dù đọc lại lần 1 thì cả hai đều báo lỗi này ở `OrderController.java`. Tỷ lệ thật của hai bên cao hơn trong bảng. Tôi không sửa bộ chấm sau khi có kết quả.
- "Phát hiện không khớp" có nhiều lỗi thật ngoài danh sách cài sẵn, không phải đều là báo sai.
- Một model, ít ca, lỗi do người soạn cài. Chênh lệch vài điểm có thể là ngẫu nhiên.
- Bài review được chọn sau khi bài sự cố cho kết quả ngang nhau, vì đoán rằng việc cần tìm nhiều lỗi độc lập sẽ hợp với nhiều agent hơn. Kết quả không ủng hộ dự đoán này.
- Bộ sự cố log dài (`O01/baseline_long.py`) đã dựng nhưng chưa chạy tính điểm vì tốn khoảng 70 USD. Chỉ chạy một ca thử, cả hai bên đều đúng.
