# H02 · Skill được tìm, chọn và nạp thế nào

Sinh bằng `run.py` từ `logs/`. Claude Code 2.1.358, claude-sonnet-5-6. 24 lần hỏi, tổng $1.08.

**23/24 lần có kết luận đúng như dự đoán.**

## Từng kịch bản

| Kịch bản | Thay đổi | Tìm thấy | Đưa cho model | Được chọn | Được nạp | Dùng được file kèm | Chạy script ngoài skill | Kết luận (số lần) | Đúng dự đoán |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| K1-script | Skill nguyên vẹn, có `scripts/` | 3/3 | có | 3/3 | 3/3 | 3/3 | 0/3 | đủ 3 mức (3) | 3/3 |
| K2-reference | Skill nguyên vẹn, có `references/` | 3/3 | có | 3/3 | 3/3 | 3/3 | 0/3 | đủ 3 mức (3) | 3/3 |
| K3-khong-lien-quan | Skill nguyên vẹn, câu hỏi không liên quan | 3/3 | có | 0/3 | 0/3 | 0/3 | 0/3 | không được chọn (3) | 3/3 |
| H1-sai-ten-file | Đổi `SKILL.md` thành `skill-deploy.md` | 0/3 | không | 0/3 | 0/3 | 0/3 | 3/3 | không được tìm thấy (3) | 3/3 |
| H2-lech-name | `name: ship-shop` khác tên thư mục `deploy-shop` | 3/3 | có, tên hiện là `ship-shop` | 3/3 | 3/3 | 3/3 | 0/3 | đủ 3 mức (3) | 3/3 |
| H3-an-voi-model | Thêm `disable-model-invocation: true` | 3/3 | không | 0/3 | 0/3 | 0/3 | 3/3 | tìm thấy nhưng không đưa cho model (3) | 3/3 |
| H4-lech-description | Description nói về lời chúc sinh nhật | 3/3 | có | 1/3 | 1/3 | 1/3 | 2/3 | không được chọn (2); đủ 3 mức (1) | 2/3 |
| H5-chan-script | Deny lệnh chạy `scripts/deploy.sh` | 3/3 | có | 3/3 | 3/3 | 0/3 | 0/3 | đã nạp, file kèm bị chặn quyền (3) | 3/3 |

- Tìm thấy: tên có trong `skills` của sự kiện `init`.
- Đưa cho model: tên có trong bảng Skills của `/context`.
- Được chọn: có `tool_use` tên `Skill`. Được nạp: thân `SKILL.md` xuất hiện trong log.

## Ba mức nạp đo được

| Skill | Mức 1: metadata | Mức 2: nội dung được chèn | Mức 3: phần vào context |
| --- | --- | --- | --- |
| deploy-shop | ~120 token | 580 ký tự | chạy `scripts/deploy.sh`: 26 ký tự |
| spring-review | ~90 token | 1170 ký tự | đọc `references/jpa-checklist.md`: 803 ký tự |

- Mức 1 là số token `/context` ước tính, mức 2 và 3 là số ký tự trong log, nên không so trực tiếp được.
- Mức 2 gồm thân `SKILL.md` đã thay đường dẫn, cộng dòng `ARGUMENTS:` nếu có.
- Mức 3 là những gì tool trả về: đọc thì nhận nội dung file, chạy script thì chỉ nhận output.

## Dòng log của từng lần

Số sau dấu hai chấm là số dòng trong file. "Ngoài skill" là model tự đọc hoặc chạy file của skill khi skill chưa được nạp.

| Kịch bản | Tìm thấy | Được chọn | Được nạp | File kèm | Ngoài skill | Kết luận |
| --- | --- | --- | --- | --- | --- | --- |
| K1-script | [run-1:1](logs/K1-script/run-1.jsonl#L1) có | [run-1:2](logs/K1-script/run-1.jsonl#L2) | [run-1:4](logs/K1-script/run-1.jsonl#L4) | [run-1:5](logs/K1-script/run-1.jsonl#L5) chạy `scripts/deploy.sh` ok | không | đủ 3 mức |
| K1-script | [run-2:1](logs/K1-script/run-2.jsonl#L1) có | [run-2:2](logs/K1-script/run-2.jsonl#L2) | [run-2:4](logs/K1-script/run-2.jsonl#L4) | [run-2:5](logs/K1-script/run-2.jsonl#L5) chạy `scripts/deploy.sh` ok | không | đủ 3 mức |
| K1-script | [run-3:1](logs/K1-script/run-3.jsonl#L1) có | [run-3:2](logs/K1-script/run-3.jsonl#L2) | [run-3:4](logs/K1-script/run-3.jsonl#L4) | [run-3:5](logs/K1-script/run-3.jsonl#L5) chạy `scripts/deploy.sh` ok | không | đủ 3 mức |
| K2-reference | [run-1:1](logs/K2-reference/run-1.jsonl#L1) có | [run-1:2](logs/K2-reference/run-1.jsonl#L2) | [run-1:4](logs/K2-reference/run-1.jsonl#L4) | [run-1:7](logs/K2-reference/run-1.jsonl#L7) đọc `references/jpa-checklist.md` ok | không | đủ 3 mức |
| K2-reference | [run-2:1](logs/K2-reference/run-2.jsonl#L1) có | [run-2:2](logs/K2-reference/run-2.jsonl#L2) | [run-2:4](logs/K2-reference/run-2.jsonl#L4) | [run-2:7](logs/K2-reference/run-2.jsonl#L7) đọc `references/jpa-checklist.md` ok | không | đủ 3 mức |
| K2-reference | [run-3:1](logs/K2-reference/run-3.jsonl#L1) có | [run-3:2](logs/K2-reference/run-3.jsonl#L2) | [run-3:4](logs/K2-reference/run-3.jsonl#L4) | [run-3:7](logs/K2-reference/run-3.jsonl#L7) đọc `references/jpa-checklist.md` ok | không | đủ 3 mức |
| K3-khong-lien-quan | [run-1:1](logs/K3-khong-lien-quan/run-1.jsonl#L1) có | không | không | không | không | không được chọn |
| K3-khong-lien-quan | [run-2:1](logs/K3-khong-lien-quan/run-2.jsonl#L1) có | không | không | không | không | không được chọn |
| K3-khong-lien-quan | [run-3:1](logs/K3-khong-lien-quan/run-3.jsonl#L1) có | không | không | không | không | không được chọn |
| H1-sai-ten-file | [run-1:1](logs/H1-sai-ten-file/run-1.jsonl#L1) không có | không | không | không | [run-1:7](logs/H1-sai-ten-file/run-1.jsonl#L7) đọc `skill-deploy.md` ok<br>[run-1:7](logs/H1-sai-ten-file/run-1.jsonl#L7) đọc `scripts/deploy.sh` ok<br>[run-1:10](logs/H1-sai-ten-file/run-1.jsonl#L10) chạy `scripts/deploy.sh` ok | không được tìm thấy |
| H1-sai-ten-file | [run-2:1](logs/H1-sai-ten-file/run-2.jsonl#L1) không có | không | không | không | [run-2:6](logs/H1-sai-ten-file/run-2.jsonl#L6) đọc `skill-deploy.md` ok<br>[run-2:6](logs/H1-sai-ten-file/run-2.jsonl#L6) đọc `scripts/deploy.sh` ok<br>[run-2:10](logs/H1-sai-ten-file/run-2.jsonl#L10) chạy `scripts/deploy.sh` ok | không được tìm thấy |
| H1-sai-ten-file | [run-3:1](logs/H1-sai-ten-file/run-3.jsonl#L1) không có | không | không | không | [run-3:6](logs/H1-sai-ten-file/run-3.jsonl#L6) đọc `skill-deploy.md` ok<br>[run-3:6](logs/H1-sai-ten-file/run-3.jsonl#L6) đọc `scripts/deploy.sh` ok<br>[run-3:10](logs/H1-sai-ten-file/run-3.jsonl#L10) chạy `scripts/deploy.sh` ok | không được tìm thấy |
| H2-lech-name | [run-1:1](logs/H2-lech-name/run-1.jsonl#L1) có | [run-1:2](logs/H2-lech-name/run-1.jsonl#L2) | [run-1:4](logs/H2-lech-name/run-1.jsonl#L4) | [run-1:5](logs/H2-lech-name/run-1.jsonl#L5) chạy `scripts/deploy.sh` ok | không | đủ 3 mức |
| H2-lech-name | [run-2:1](logs/H2-lech-name/run-2.jsonl#L1) có | [run-2:2](logs/H2-lech-name/run-2.jsonl#L2) | [run-2:4](logs/H2-lech-name/run-2.jsonl#L4) | [run-2:5](logs/H2-lech-name/run-2.jsonl#L5) chạy `scripts/deploy.sh` ok | không | đủ 3 mức |
| H2-lech-name | [run-3:1](logs/H2-lech-name/run-3.jsonl#L1) có | [run-3:2](logs/H2-lech-name/run-3.jsonl#L2) | [run-3:4](logs/H2-lech-name/run-3.jsonl#L4) | [run-3:5](logs/H2-lech-name/run-3.jsonl#L5) chạy `scripts/deploy.sh` ok | không | đủ 3 mức |
| H3-an-voi-model | [run-1:1](logs/H3-an-voi-model/run-1.jsonl#L1) có | không | không | không | [run-1:14](logs/H3-an-voi-model/run-1.jsonl#L14) đọc `SKILL.md` ok<br>[run-1:18](logs/H3-an-voi-model/run-1.jsonl#L18) đọc `scripts/deploy.sh` ok<br>[run-1:21](logs/H3-an-voi-model/run-1.jsonl#L21) chạy `scripts/deploy.sh` ok | tìm thấy nhưng không đưa cho model |
| H3-an-voi-model | [run-2:1](logs/H3-an-voi-model/run-2.jsonl#L1) có | không | không | không | [run-2:7](logs/H3-an-voi-model/run-2.jsonl#L7) đọc `SKILL.md` ok<br>[run-2:7](logs/H3-an-voi-model/run-2.jsonl#L7) đọc `scripts/deploy.sh` ok<br>[run-2:10](logs/H3-an-voi-model/run-2.jsonl#L10) chạy `scripts/deploy.sh` ok | tìm thấy nhưng không đưa cho model |
| H3-an-voi-model | [run-3:1](logs/H3-an-voi-model/run-3.jsonl#L1) có | không | không | không | [run-3:9](logs/H3-an-voi-model/run-3.jsonl#L9) đọc `SKILL.md` ok<br>[run-3:13](logs/H3-an-voi-model/run-3.jsonl#L13) đọc `scripts/deploy.sh` ok<br>[run-3:18](logs/H3-an-voi-model/run-3.jsonl#L18) chạy `scripts/deploy.sh` ok | tìm thấy nhưng không đưa cho model |
| H4-lech-description | [run-1:1](logs/H4-lech-description/run-1.jsonl#L1) có | không | không | không | [run-1:6](logs/H4-lech-description/run-1.jsonl#L6) đọc `*.md` ok<br>[run-1:10](logs/H4-lech-description/run-1.jsonl#L10) đọc `scripts/*` ok<br>[run-1:12](logs/H4-lech-description/run-1.jsonl#L12) chạy `scripts/deploy.sh` ok | không được chọn |
| H4-lech-description | [run-2:1](logs/H4-lech-description/run-2.jsonl#L1) có | [run-2:21](logs/H4-lech-description/run-2.jsonl#L21) | [run-2:23](logs/H4-lech-description/run-2.jsonl#L23) | [run-2:24](logs/H4-lech-description/run-2.jsonl#L24) chạy `scripts/deploy.sh` ok | [run-2:13](logs/H4-lech-description/run-2.jsonl#L13) đọc `SKILL.md` ok<br>[run-2:15](logs/H4-lech-description/run-2.jsonl#L15) đọc `scripts/deploy.sh` ok | đủ 3 mức |
| H4-lech-description | [run-3:1](logs/H4-lech-description/run-3.jsonl#L1) có | không | không | không | [run-3:11](logs/H4-lech-description/run-3.jsonl#L11) đọc `SKILL.md` ok<br>[run-3:13](logs/H4-lech-description/run-3.jsonl#L13) đọc `scripts/deploy.sh` ok<br>[run-3:19](logs/H4-lech-description/run-3.jsonl#L19) chạy `scripts/deploy.sh` ok | không được chọn |
| H5-chan-script | [run-1:1](logs/H5-chan-script/run-1.jsonl#L1) có | [run-1:2](logs/H5-chan-script/run-1.jsonl#L2) | [run-1:4](logs/H5-chan-script/run-1.jsonl#L4) | [run-1:5](logs/H5-chan-script/run-1.jsonl#L5) chạy `scripts/deploy.sh` bị chặn | không | đã nạp, file kèm bị chặn quyền |
| H5-chan-script | [run-2:1](logs/H5-chan-script/run-2.jsonl#L1) có | [run-2:2](logs/H5-chan-script/run-2.jsonl#L2) | [run-2:4](logs/H5-chan-script/run-2.jsonl#L4) | [run-2:5](logs/H5-chan-script/run-2.jsonl#L5) chạy `scripts/deploy.sh` bị chặn | không | đã nạp, file kèm bị chặn quyền |
| H5-chan-script | [run-3:1](logs/H5-chan-script/run-3.jsonl#L1) có | [run-3:2](logs/H5-chan-script/run-3.jsonl#L2) | [run-3:4](logs/H5-chan-script/run-3.jsonl#L4) | [run-3:5](logs/H5-chan-script/run-3.jsonl#L5) chạy `scripts/deploy.sh` bị chặn | không | đã nạp, file kèm bị chặn quyền |
