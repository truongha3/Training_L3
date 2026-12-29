# S02

## DoD

Nguồn: https://aim-training-tan.vercel.app/dod?m=m2

### Mục của bài
- **2** [S02] Shows a three-tier loading trace and keeps SKILL.md under the recommended size (S02).

### Mục chung của module
Không có

## Bằng chứng DoD

| Mục | File | Chỗ cần xem | Trạng thái |
| --- | --- | --- | --- |
| 2 | `RESULT.md` | Mục 1 và 2: trace 3 tầng. Mục 3: số dòng SKILL.md | đã có |

## Cách chạy

`bash run.sh` gọi Claude 3 lần (mặc định sonnet), ghi `logs/` rồi sinh `RESULT.md`. Cần `claude` đã đăng nhập và `jq`.

Dùng skill `spring-review` của S01. Code trong `workspace/` là dữ liệu giả lập.

| Ca | Câu lệnh | Tầng phải nạp |
| --- | --- | --- |
| tang-1 | Hỏi description, không gọi công cụ | 1: chỉ metadata |
| tang-2 | Review file không có JPA | 1 và 2: thêm thân SKILL.md |
| tang-3 | Review file có Repository, EntityManager | 1, 2 và 3: thêm `references/jpa-checklist.md` |

## Giới hạn

- Mỗi ca chạy 1 lần, model có thể chọn khác ở lần sau.
- `logs/` là bản rút gọn từ stream gốc: bỏ session id và đường dẫn máy.
- Mức khuyến nghị "dưới 500 dòng" lấy theo hướng dẫn viết skill của Anthropic. Đề không ghi con số.
- Ở ca tang-3, model đọc checklist trước khi mở `OrderService.java`. Trace chứng minh tầng 3 nạp sau tầng 2, chưa chứng minh model đọc checklist vì đã thấy code JPA.
