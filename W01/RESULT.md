# Kết quả W01

Sinh bằng `python3 workflow.py report` từ `logs/`. Không sửa tay.

- Kịch bản có kết quả đúng như dự kiến: 8/9
- Số bước vẫn chạy sau khi một cổng đã chặn: 0
- Tổng chi phí theo CLI báo: 0.2212 USD

| Kịch bản | Các bước đã chạy | Kết thúc | Dự kiến | So | Lý do |
| --- | --- | --- | --- | --- | --- |
| [req-1-huy-don](logs/req-1-huy-don.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [req-2-tim-kiem](logs/req-2-tim-kiem.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [req-5-ma-giam-gia](logs/req-5-ma-giam-gia.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [bug-don-toi-thieu](logs/bug-don-toi-thieu.jsonl) | classify → extract → generate → review | done | done | khớp |  |
| [chore-nang-thu-vien](logs/chore-nang-thu-vien.jsonl) | classify | no_tests | no_tests | khớp | nhãn chore |
| [mo-ho](logs/mo-ho.jsonl) | classify | human | human | khớp | nhãn unsure: Ticket chỉ nói phần mã giảm giá "kỳ kỳ" ở trang thanh toán, không mô tả hành vi sai hay hành vi mong đợi, và tham chiếu một buổi họp không có trong ticket, nên không đủ thông tin để xác định là bug, feature hay chore. |
| [khong-co-yeu-cau](logs/khong-co-yeu-cau.jsonl) | classify → extract → generate → review | done | stopped:extract | LỆCH |  |
| [trich-dan-bia](logs/trich-dan-bia.jsonl) | classify → extract (cài lỗi) | stopped:extract | stopped:extract | khớp | R2: trích dẫn không có trong ticket: 'Hoàn tiền cho khách trong vòng 24 giờ' |
| [thieu-test](logs/thieu-test.jsonl) | classify → extract → generate (cài lỗi) | stopped:generate | stopped:generate | khớp | yêu cầu chưa có test case: ['R10', 'R11', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9'] |

`done`: đủ bốn bước, có file trong `outputs/`. `human`: router chuyển cho người. `no_tests`: việc kỹ thuật, không sinh test. `stopped:<bước>`: cổng sau bước đó chặn. `error:<bước>`: gọi model không thành.

## Theo bước

| Bước | Model | Số lần gọi | Giây trung bình | Token vào | Token ra | USD |
| --- | --- | --- | --- | --- | --- | --- |
| classify | claude-haiku-5-5 | 9 | 3.0 | 15251 | 2307 | 0.0020 |
| extract | claude-sonnet-5-6 | 6 | 5.2 | 10365 | 3849 | 0.0483 |
| generate | claude-sonnet-5-6 | 5 | 8.1 | 11636 | 6102 | 0.0875 |
| review | claude-sonnet-5-6 | 5 | 5.4 | 18449 | 2563 | 0.0835 |
