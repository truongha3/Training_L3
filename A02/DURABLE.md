# Checkpoint và khoá idempotency

Sinh bằng `durable.py report`. Model: haiku, worker bị SIGKILL thật rồi mở lại.

| Bước | Việc | Chống lặp bằng |
| --- | --- | --- |
| S1 | model phân tích lỗi | đầu ra lưu trong checkpoint, mở lại thì dùng lại |
| S2 | tạo ticket | khoá `run_id:S2` gửi kèm request |
| S3 | sửa code, chạy test | chỉ sửa khi file còn đúng bản đã commit |
| S4 | git commit | khoá `run_id:S4` ghi trong nội dung commit, tìm trước khi commit |
| S5 | bình luận | khoá `run_id:S5` gửi kèm request |

**Có khoá: 17/17 ca đúng một ticket, một commit, một bình luận.** `sau-tac-dong` là tác động đã xảy ra nhưng chưa ghi checkpoint.

| Giết tại | Số bước đã lưu sau mỗi lần chạy | Ticket | Commit | Bình luận | Request tới dịch vụ | Lượt gọi model | Kết quả |
| --- | --- | --- | --- | --- | --- | --- | --- |
| không giết | 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S1:truoc | 0 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S1:sau-tac-dong | 0 → 5 | 1 | 1 | 1 | 2 | 2 | ĐẠT |
| S1:sau-luu | 1 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S2:truoc | 1 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S2:sau-tac-dong | 1 → 5 | 1 | 1 | 1 | 3 | 1 | ĐẠT |
| S2:sau-luu | 2 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S3:truoc | 2 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S3:sau-tac-dong | 2 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S3:sau-luu | 3 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S4:truoc | 3 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S4:sau-tac-dong | 3 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S4:sau-luu | 4 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S5:truoc | 4 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S5:sau-tac-dong | 4 → 5 | 1 | 1 | 1 | 3 | 1 | ĐẠT |
| S5:sau-luu | 5 → 5 | 1 | 1 | 1 | 2 | 1 | ĐẠT |
| S1:sau-tac-dong, S2:sau-tac-dong, S3:sau-tac-dong, S4:sau-tac-dong, S5:sau-tac-dong | 0 → 1 → 2 → 3 → 4 → 5 | 1 | 1 | 1 | 4 | 2 | ĐẠT |

## Đối chứng: vẫn có checkpoint, bỏ khoá

| Giết tại | Số bước đã lưu sau mỗi lần chạy | Ticket | Commit | Bình luận | Request tới dịch vụ | Lượt gọi model | Kết quả |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S2:sau-tac-dong | 1 → 5 | 2 | 1 | 1 | 3 | 1 | LẶP TÁC ĐỘNG |
| S5:sau-tac-dong | 4 → 5 | 1 | 1 | 2 | 3 | 1 | LẶP TÁC ĐỘNG |

Từng ca: [durable.jsonl](outputs/durable.jsonl).
