# A08

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A08 Observability & failure modes**

Ghi vết từng lượt gọi và phân loại lỗi của agent.

**Cần nộp:** Link trace của vài lần chạy, kèm bảng phân loại lỗi đã gặp.

**Tiêu chí:**
- Mỗi lần chạy có trace ID, ghi tool, token, độ trễ và lý do dừng
- Mỗi loại lỗi gặp phải trở thành một ca đánh giá

## Bài làm

Agent của A01 ghi trace JSONL cho mọi lần chạy. Bài này đọc lại toàn bộ trace thật của A01, A03, A05, phân loại lỗi bằng luật, rồi biến mỗi loại thành một ca đánh giá.

| File | Nội dung |
| --- | --- |
| `run.py` | Kiểm trace đủ trường, phân loại, chạy ca đánh giá |
| `evals/cases.jsonl` | Mỗi loại lỗi một ca |
| `outputs/runs.csv` | Mỗi dòng một lần chạy: trace ID, tool, token, độ trễ, lý do dừng |
| [RESULT.md](RESULT.md) | Bảng phân loại lỗi và trace mẫu |

Hai kiểu ca đánh giá:
- **Lỗi do model phán đoán sai:** chấm bằng các lần chạy model thật trong A03.
- **Lỗi harness phải chịu được:** phát lại đúng kiểu câu trả lời gây lỗi, không gọi model, nên chạy lại miễn phí.

Lỗi mới chưa có ca thì `run.py` báo thiếu và thoát mã 1.

## Cách chạy

`bash run.sh`, không gọi Claude. Xem từng bước của một lần chạy: `python3 run.py <trace_id>`. Chạy lại A01, A03 hoặc A05 thì trace ID đổi, cần chạy lại bài này.

## Giới hạn

- Trace chỉ có ở agent tự viết. Phiên Claude Code của A02, A04, A06, A07 ghi log riêng, chưa gộp vào đây.
- Phân loại bằng luật trên trace, nên lỗi mà test ẩn của A03 không bắt được thì ở đây cũng không thấy. Các lần chạy của A05 được chấm bằng cùng test ẩn đó.
- Ba lần chạm giới hạn trong bảng là do kịch bản A01 cố ý ép, không phải lỗi tự nhiên.
- Bốn ca phát lại (e3 đến e6) chỉ chứng minh harness chịu được lỗi, không chứng minh model bớt mắc lỗi.
- Che secret bằng regex cho dạng `token=`, `password:`, `Bearer`. Dạng khác có thể lọt.

## Dùng lại cho project

Định dạng trace và vòng "đọc trace → đặt tên lỗi → thêm ca" dùng được cho mọi agent. Đưa `run.py` vào CI để bắt lỗi mới chưa có ca.

## Điều học được

- Chỉ nhìn kết quả cuối thì không biết vì sao agent sai. Phải có trace đủ tool, token, độ trễ và lý do dừng thì mới lần ra được bước hỏng.
- Phân loại rồi đếm giúp biết nên sửa gì trước. Lỗi nhiều nhất là dừng xin người khi vẫn làm được (26 lần), trong đó 24 lần do một luật quá rộng trong prompt của A03 v2.
- Mỗi loại lỗi nên thành một ca đánh giá để không tái phát. Lỗi harness thì phát lại được mà không gọi model, còn lỗi phán đoán phải chấm bằng lần chạy thật.
- Lý do dừng `completed` không có nghĩa là đúng: có 9 lần agent báo xong, test xanh, nhưng code trái spec. Lúc đầu tôi chỉ đếm được 4, vì các lần chạy của A05 chưa được chấm bằng test ẩn.
