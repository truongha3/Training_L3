# Rubric chấm nhận định review

Bước đối chiếu chấm lại từng vấn đề theo hai bảng dưới, dựa trên code trong diff, không lấy nguyên mức do nhánh tự khai. `pr_check.py` đọc điểm từ chính file này rồi tính **điểm = mức nghiêm trọng × độ chắc chắn**.

## Mức nghiêm trọng

| Mức | Điểm | Khi nào |
| --- | --- | --- |
| critical | 4 | Kẻ tấn công đọc hoặc sửa được dữ liệu hàng loạt, chạy được lệnh, hoặc mất tiền |
| high | 3 | Yêu cầu của PR bị làm sai, người dùng chạm vào dữ liệu không thuộc về mình, hoặc test mang tên một luật quan trọng nhưng không thể phát hiện khi luật đó bị làm sai |
| medium | 2 | Yêu cầu của PR làm đúng nhưng chưa có test giữ, hoặc thiếu một lớp phòng thủ mà hiện chưa khai thác được |
| low | 1 | Nên sửa nhưng không đổi hành vi: tên, trùng lặp, test thừa |

## Độ chắc chắn

| Độ chắc | Điểm | Khi nào |
| --- | --- | --- |
| certain | 3 | Chỉ ra được input hoặc đường chạy cụ thể ngay trong diff |
| possible | 2 | Phụ thuộc vào code không có trong diff |
| wrong | 0 | Code trong diff cho thấy nhận định sai |

## Kết luận cho PR

| Kết luận | Điều kiện, xét từ trên xuống |
| --- | --- |
| `block` | Có vấn đề từ 9 điểm |
| `human` | Có vấn đề từ 6 điểm, hoặc có mâu thuẫn, hoặc có lỗi nặng bị gạt, hoặc có nhánh không trả kết quả, hoặc bước đối chiếu hỏng, hoặc có trích dẫn không khớp code |
| `pass` | Còn lại |

Lỗi nặng bị gạt là nhận định mà nhánh tự khai `high` hoặc `critical` nhưng bước đối chiếu chấm `wrong` hoặc hạ từ hai bậc trở lên. Bước đối chiếu cũng có thể sai, nên trường hợp này không bao giờ được `pass`.

Mâu thuẫn là khi hai bên không thể cùng đúng: một bên báo lỗi ở chỗ bên kia đã xem và cho là ổn, hoặc hai bên đòi sửa ngược nhau, hoặc cùng một vấn đề mà mức nghiêm trọng lệch từ hai bậc. Mâu thuẫn luôn được ghi cả hai ý, kể cả khi bước đối chiếu đã nghiêng về một bên.
