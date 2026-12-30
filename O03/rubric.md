# Tiêu chí chấm báo cáo sự cố

`evaluate.py` đọc trọng số và ngưỡng từ file này. Mỗi tiêu chí được 0, 0.5 hoặc 1 điểm, trừ `nguon` tính theo tỉ lệ câu.

Ngưỡng đạt: 0.8

| Mã | Trọng số | 1 điểm khi | 0.5 điểm khi | 0 điểm khi |
| --- | --- | --- | --- | --- |
| `nguon` | 0.30 | Mọi câu đều có nguồn thật và nguồn đó nói đúng ý của câu | Tính bằng code: số câu sạch / tổng số câu | |
| `nguyen_nhan` | 0.30 | Nguyên nhân đã chọn suy ra được từ phát hiện, hoặc báo chưa đủ bằng chứng khi đúng là chưa đủ | Hợp lý nhưng còn khả năng khác chưa được loại trừ | Phát hiện không dẫn tới, hoặc trái với nguyên nhân đã chọn |
| `day_du` | 0.15 | Dùng hết phát hiện quyết định, gồm cả phát hiện trái chiều | Sót một phát hiện quyết định | Sót từ hai phát hiện quyết định |
| `de_xuat` | 0.15 | Có việc cụ thể, nhắm đúng nguyên nhân (hoặc đúng bằng chứng còn thiếu) | Đúng hướng nhưng chung chung | Không có, hoặc không liên quan |
| `ro_rang` | 0.10 | Người trực đọc một lần là hiểu, không lặp ý | Có câu khó hiểu hoặc lặp | Phải tự ghép ý mới hiểu |

Đạt khi điểm tổng từ ngưỡng trở lên **và** không còn câu nào bị gắn cờ nguồn. Điểm cao mà còn một câu thiếu nguồn vẫn là chưa đạt.
