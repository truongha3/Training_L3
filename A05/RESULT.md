# A05 · Token trước và sau khi dọn ngữ cảnh

Sinh bằng `run.py report` từ `outputs/`. Model: haiku. Số ở cột Trước, Sau là trung vị của 3 lần. Token vào = input + cache ghi + cache đọc.

## 1. Claude Code: chỉ nạp tài liệu khi cần

Task: CI đang đỏ, log ở ci.log. Tìm nguyên nhân và sửa code cho đúng specs/. Không chạy được test, harness sẽ chạy.

| Chỉ số | Trước | Sau | Chênh | Từng lần, trước | Từng lần, sau |
| --- | --- | --- | --- | --- | --- |
| Token vào ở lượt đầu | 12516 | 7414 | -41% | 12516, 12516, 12505 | 7417, 7414, 7414 |
| Token vào ở lượt cuối | 15883 | 14015 | -12% | 15883, 17003, 15434 | 14015, 14053, 13870 |
| Tổng token vào cả task | 72158 | 43178 | -40% | 72158, 74204, 69916 | 43178, 43267, 43052 |
| Chi phí, USD | 0.00405935 | 0.00365195 | -10% | 0.00405935, 0.00437511, 0.00380112 | 0.00365195, 0.00366206, 0.00353514 |
| Số lượt | 5 | 4 | -20% | 5, 5, 5 | 4, 4, 4 |

| Test xanh sau khi sửa | Trước | Sau |
| --- | --- | --- |
| số lần | 3/3 | 3/3 |

File chỉ dẫn được nạp, ghi bằng hook `InstructionsLoaded`:

| Bên | Lần | Khi mở phiên | Trong lúc làm |
| --- | --- | --- | --- |
| truoc | 1 | CLAUDE.md, docs/deploy.md, docs/flyway.md, docs/java-review.md, docs/jpa.md, docs/spec-to-test.md, docs/sql-review.md, docs/staging-data.md, docs/test-report.md | không |
| truoc | 2 | CLAUDE.md, docs/deploy.md, docs/flyway.md, docs/java-review.md, docs/jpa.md, docs/spec-to-test.md, docs/sql-review.md, docs/staging-data.md, docs/test-report.md | không |
| truoc | 3 | CLAUDE.md, docs/deploy.md, docs/flyway.md, docs/java-review.md, docs/jpa.md, docs/spec-to-test.md, docs/sql-review.md, docs/staging-data.md, docs/test-report.md | không |
| sau | 1 | CLAUDE.md | .claude/rules/java-review.md, .claude/rules/spec-to-test.md |
| sau | 2 | CLAUDE.md | .claude/rules/java-review.md, .claude/rules/spec-to-test.md |
| sau | 3 | CLAUDE.md | .claude/rules/java-review.md, .claude/rules/spec-to-test.md |

## 2. Vòng lặp A01 với log ngắn: bỏ mọi kết quả tool cũ

Task: hai lỗi trong cùng một module. Bản giữ 4 và giữ 2 thay kết quả tool cũ hơn bằng một dòng, và luôn gửi kèm `NOTES.md`. Mỗi ô là trung vị, trong ngoặc là từng lần. Cột "Code đúng spec" chấm code cuối bằng test ẩn của A03, từng lần ở [spec-check.jsonl](outputs/spec-check.jsonl).

| Bản | Token ở lượt cuối | Tổng token cả task | Số lượt | Trạng thái dừng | Test công khai xanh | Code đúng spec |
| --- | --- | --- | --- | --- | --- | --- |
| giu-het | 3338 (2995, 3338, 3833) | 19539 (18932, 19539, 26811) | 8 (8, 8, 10) | completed, completed, completed | 3/3 | 1/3 |
| giu-4 | 3430 (3714, 2561, 3430) | 27508 (39154, 22011, 27508) | 11 (14, 9, 11) | completed, completed, blocked | 3/3 | 2/3 |
| giu-2 | 2824 (2814, 2824, 3840) | 28297 (28297, 14230, 33307) | 12 (12, 7, 13) | completed, repeated_call, completed | 2/3 | 1/3 |

## 3. Vòng lặp A01 với log CI đầy đủ: chỉ bỏ kết quả cũ nào dài

Cùng task ở phần 2, nhưng `ci.log` là output đầy đủ của `mvn test` (4250 byte). Bản dọn chỉ bỏ kết quả cũ dài hơn 3000 ký tự.

| Bản | Token ở lượt cuối | Tổng token cả task | Số lượt | Trạng thái dừng | Test công khai xanh | Code đúng spec |
| --- | --- | --- | --- | --- | --- | --- |
| log-dai-giu-het | 4704 (4704, 4737, 4678) | 28737 (28890, 28624, 28737) | 8 (8, 8, 8) | completed, completed, completed | 3/3 | 2/3 |
| log-dai-bo-ket-qua-dai | 3413 (3293, 3413, 3547) | 31471 (31471, 32414, 27924) | 10 (10, 10, 9) | completed, completed, blocked | 3/3 | 3/3 |

Ghi chú agent để lại: [giu-2-1.md](outputs/notes/giu-2-1.md), [giu-2-3.md](outputs/notes/giu-2-3.md), [giu-4-1.md](outputs/notes/giu-4-1.md), [giu-4-2.md](outputs/notes/giu-4-2.md), [giu-4-3.md](outputs/notes/giu-4-3.md), [log-dai-bo-ket-qua-dai-1.md](outputs/notes/log-dai-bo-ket-qua-dai-1.md), [log-dai-bo-ket-qua-dai-2.md](outputs/notes/log-dai-bo-ket-qua-dai-2.md).

## Tài liệu đem ra đo

| Tài liệu | Nguồn thật trong repo | Ký tự | paths của rule |
| --- | --- | --- | --- |
| java-review | S01/.claude/skills/spring-review/SKILL.md | 1135 | `src/main/**/*.java` |
| jpa | S01/.claude/skills/spring-review/references/jpa-checklist.md | 781 | `src/main/**/*Repository.java` |
| spec-to-test | S06/.claude/skills/spec-to-test/SKILL.md | 1235 | `src/test/**` |
| test-report | S06/docs/test-report/coupon.md | 1699 | `docs/test-report/**` |
| flyway | S04/skills/v3/flyway-migration/SKILL.md | 400 | `src/main/resources/db/migration/**` |
| sql-review | S04/skills/v3/sql-review/SKILL.md | 335 | `**/*.sql` |
| deploy | S03/skill/deploy-shop/SKILL.md | 547 | `tools/**` |
| staging-data | S05/PERMISSIONS.md | 1521 | `scripts/staging/**` |
