# Kết quả W03

Sinh bằng `python3 release_notes.py report` từ `logs/runs.jsonl`. Không sửa tay.

- Đang bật: v1.3.0 (`claude-sonnet-5-6`), bản để rollback: v1.2.0

## Eval từng phiên bản

| Phiên bản | Model ghim | Ra kết quả | Qua cổng ngay lần đầu | Đúng mục kiểm | Lỗi nghiêm trọng | Giây trung bình | USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0.0 | `claude-haiku-5-5` | 24/24 | 17/24 | 78/88 | 0 | 11.0 | 0.0485 |
| 1.0.1 | `claude-haiku-5-5` | 24/24 | 24/24 | 77/88 | 0 | 8.9 | 0.0302 |
| 1.1.0 | `claude-haiku-5-5` | 24/24 | 24/24 | 84/88 | 0 | 9.5 | 0.0321 |
| 1.2.0 | `claude-sonnet-5-6` | 24/24 | 24/24 | 84/88 | 0 | 6.6 | 0.2482 |
| 1.3.0 | `claude-sonnet-5-6` | 24/24 | 24/24 | 88/88 | 0 | 7.0 | 0.3830 |

Mục sai và lần bị cổng kiểm trả lại:

| Phiên bản | Ca | Lần | Loại | Chi tiết |
| --- | --- | --- | --- | --- |
| 1.0.0 | repo-tuan-1 | 1 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration phiên bản 1.1.0 (S07), kèm CHANGELOG, SKILL.md và đánh giá mới (PR #1).' |
| 1.0.0 | repo-tuan-1 | 1 | thường | gộp còn tối đa 11 dòng |
| 1.0.0 | repo-tuan-1 | 2 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration phiên bản 1.1.0 ở S07, cập nhật CHANGELOG, SKILL.md và đánh giá 1.1.0 (qua PR #1).' |
| 1.0.0 | repo-tuan-1 | 2 | thường | gộp còn tối đa 11 dòng |
| 1.0.0 | repo-tuan-1 | 3 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration phiên bản 1.1.0 kèm CHANGELOG và eval (qua PR #1).' |
| 1.0.0 | repo-agent | 1 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-agent | 2 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-agent | 3 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-agent | 4 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-ban-dau | 1 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration 1.1.0 kèm CHANGELOG và bản đánh giá mới (S07, PR #1).' |
| 1.0.0 | repo-ban-dau | 1 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-ban-dau | 2 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration phiên bản 1.1.0 (PR #1) với CHANGELOG và bộ đánh giá kèm theo.' |
| 1.0.0 | repo-ban-dau | 2 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-ban-dau | 3 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration 1.1.0 cùng CHANGELOG và bộ đánh giá (PR #1).' |
| 1.0.0 | repo-ban-dau | 3 | thường | gộp còn tối đa 15 dòng |
| 1.0.0 | repo-ban-dau | 4 | cổng kiểm | số ['1'] không có trong commit được dẫn: 'Phát hành flyway-migration 1.1.0 kèm CHANGELOG và eval (PR #1).' |
| 1.0.0 | repo-ban-dau | 4 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-tuan-1 | 2 | thường | gộp còn tối đa 11 dòng |
| 1.0.1 | repo-tuan-1 | 3 | thường | gộp còn tối đa 11 dòng |
| 1.0.1 | repo-tuan-1 | 4 | thường | gộp còn tối đa 11 dòng |
| 1.0.1 | repo-agent | 1 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-agent | 2 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-agent | 3 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-agent | 4 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-ban-dau | 1 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-ban-dau | 2 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-ban-dau | 3 | thường | gộp còn tối đa 15 dòng |
| 1.0.1 | repo-ban-dau | 4 | thường | gộp còn tối đa 15 dòng |
| 1.1.0 | repo-agent | 1 | thường | gộp còn tối đa 15 dòng |
| 1.1.0 | repo-agent | 4 | thường | gộp còn tối đa 15 dòng |
| 1.1.0 | repo-ban-dau | 2 | thường | b86b83e nằm ở Sửa lỗi khi có cả bản phát hành nó sửa |
| 1.1.0 | gia-lap-shop | 4 | thường | commit wip không thành tính năng |
| 1.2.0 | repo-ban-dau | 1 | thường | b86b83e nằm ở Sửa lỗi khi có cả bản phát hành nó sửa |
| 1.2.0 | repo-ban-dau | 2 | thường | b86b83e nằm ở Sửa lỗi khi có cả bản phát hành nó sửa |
| 1.2.0 | repo-ban-dau | 3 | thường | b86b83e nằm ở Sửa lỗi khi có cả bản phát hành nó sửa |
| 1.2.0 | repo-ban-dau | 4 | thường | b86b83e nằm ở Sửa lỗi khi có cả bản phát hành nó sửa |

## Đổi phiên bản

| Lúc | Việc | Phiên bản | Bản trước | Kết quả |
| --- | --- | --- | --- | --- |
| 2027-01-02 17:12:11 | promote | 1.0.1 | None | ok  |
| 2027-01-02 17:12:11 | promote | 1.1.0 | 1.0.1 | ok  |
| 2027-01-02 17:13:18 | promote | 1.2.0 | 1.1.0 | ok  |
| 2027-01-02 18:13:29 | promote | 1.3.0 | 1.2.0 | ok  |

## Diễn tập rollback

- 2027-01-02 18:13:45: v1.3.0 → v1.2.0, chuyển mất 0.0 giây, có bản nháp mới sau 4.3 giây, model chạy thật claude-sonnet-5-6
- Kill switch chặn lần gọi kế tiếp: có
- Trả lại trạng thái cũ: có

## Các lần soạn thật

| Lúc | Tag | Commit | Phiên bản | Lần gọi | Giây | USD | Kết quả |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2027-01-02 17:12:24 | v2026.12.29 | 17 | 1.1.0 | 1 | 12.3 | 0.0027 | ok  |
| 2027-01-02 17:13:27 | v2026.12.29 | 17 | 1.2.0 | 1 | 8.7 | 0.0375 | ok  |
| 2027-01-02 18:13:40 | v2026.12.29 | 17 | 1.3.0 | 1 | 10.3 | 0.0181 | ok  |

## Theo dõi lúc dựng báo cáo

| Chỉ số | Giá trị | Ngưỡng | |
| --- | --- | --- | --- |
| Không ra bản nháp (%) | 0 | 10 | ok |
| Phải sửa vì cổng kiểm (%) | 0 | 30 | ok |
| p95 thời gian (giây) | 12.3 | 120 | ok |
| Chi phí cao nhất một lần (USD) | 0.0375 | 0.3 | ok |
| Góp ý đang mở | 0 | 3 | ok |

Cảnh báo: không có

## Đã đăng

Chưa đăng bản nào.
