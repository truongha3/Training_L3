# Kết quả W01

Sinh bằng `python3 workflow.py report` từ `logs/`. Không sửa tay.

- Kịch bản có kết quả đúng như dự kiến: 8/9
- Số bước vẫn chạy sau khi một cổng đã chặn: 0
- Tổng chi phí theo CLI báo: 0.2241 USD

| Kịch bản | Các bước đã chạy | Kết thúc | Dự kiến | So | Lý do |
| --- | --- | --- | --- | --- | --- |
| [req-1-huy-don](logs/req-1-huy-don.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [req-2-tim-kiem](logs/req-2-tim-kiem.jsonl) | classify → extract → generate → review | stopped:review | done | LỆCH | review thấy lỗi nặng: T9: Given chỉ có 30 áo thun đỏ, không có sản phẩm nào lệch từ khóa hoặc khác màu, nên nếu chuyển trang làm mất từ khóa hay bộ lọc trong truy vấn (giao diện vẫn hiển thị) thì trang 2 vẫn y hệt và không phát hiện được lỗi; cần thêm sản phẩm nhiễu có giá xen trong dải trang 2. |
| [req-5-ma-giam-gia](logs/req-5-ma-giam-gia.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [bug-don-toi-thieu](logs/bug-don-toi-thieu.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [chore-nang-thu-vien](logs/chore-nang-thu-vien.jsonl) | classify | no_tests | no_tests | khớp | nhãn chore |
| [mo-ho](logs/mo-ho.jsonl) | classify | human | human | khớp | nhãn unsure: Ticket chỉ nói phần mã giảm giá "kỳ kỳ" mà không mô tả hành vi sai hay hành vi mong muốn, và tham chiếu đến buổi họp không có trong nội dung, nên không đủ thông tin để phân loại. |
| [khong-co-yeu-cau](logs/khong-co-yeu-cau.jsonl) | classify → extract | stopped:extract | stopped:extract | khớp | không có yêu cầu nào kiểm được |
| [trich-dan-bia](logs/trich-dan-bia.jsonl) | classify → extract (cài lỗi) | stopped:extract | stopped:extract | khớp | R2: trích dẫn không có trong ticket: 'Hoàn tiền cho khách trong vòng 24 giờ' |
| [thieu-test](logs/thieu-test.jsonl) | classify → extract → generate (cài lỗi) | stopped:generate | stopped:generate | khớp | yêu cầu chưa có test case: ['R10', 'R11', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9'] |

`done`: đủ bốn bước, có file trong `outputs/`. `human`: router chuyển cho người. `no_tests`: việc kỹ thuật, không sinh test. `stopped:<bước>`: cổng sau bước đó chặn. `error:<bước>`: gọi model không thành.

## Theo bước

| Bước | Model | Số lần gọi | Giây trung bình | Token vào | Token ra | USD |
| --- | --- | --- | --- | --- | --- | --- |
| classify | claude-haiku-5-5 | 9 | 3.2 | 15252 | 2358 | 0.0020 |
| extract | claude-sonnet-5-6 | 6 | 4.9 | 10361 | 3716 | 0.0469 |
| generate | claude-sonnet-5-6 | 4 | 10.6 | 9976 | 6646 | 0.0903 |
| review | claude-sonnet-5-6 | 4 | 7.3 | 16632 | 3109 | 0.0849 |
