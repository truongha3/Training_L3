# S02 · Trace nạp 3 tầng của skill spring-review

Sinh bằng `run.sh` từ `logs/`. n là vị trí sự kiện trong stream gốc của `claude -p`.

## 1. Tầng nào được nạp

| Ca | Câu lệnh | Tầng 1: metadata | Tầng 2: thân SKILL.md | Tầng 3: references | Mong đợi | Kết quả |
| --- | --- | --- | --- | --- | --- | --- |
| tang-1 | Không gọi công cụ nào. Chép nguyên văn description của skill spring-review mà bạn đang thấy. | có, n=0 | không nạp | không nạp | chỉ tới tầng 1 | ĐẠT |
| tang-2 | Review giúp file PriceCalculator.java | có, n=0 | có, n=4 | không nạp | chỉ tới tầng 2 | ĐẠT |
| tang-3 | Review giúp file OrderService.java | có, n=0 | có, n=4 | có, n=9 | chỉ tới tầng 3 | ĐẠT |

Ca tang-1 chỉ ĐẠT khi không gọi công cụ nào mà câu trả lời vẫn chứa nguyên văn description.

## 2. Trace đầy đủ

### tang-1

| n | Sự kiện | Chi tiết |
| --- | --- | --- |
| 0 | init | model claude-sonnet-5-6, skill có trong danh sách: true |
| 3 | result | success, 1 lượt |

### tang-2

| n | Sự kiện | Chi tiết |
| --- | --- | --- |
| 0 | init | model claude-sonnet-5-6, skill có trong danh sách: true |
| 1 | tool_use | Skill `{"skill":"spring-review","args":"PriceCalculator.java"}` |
| 3 | context | tool_result, 30 ký tự |
| 4 | context | text, 1302 ký tự, **thân SKILL.md** |
| 5 | tool_use | Glob `{"pattern":"**/PriceCalculator.java"}` |
| 6 | context | tool_result, 20 ký tự |
| 7 | tool_use | Read `{"file_path":"<ws>/PriceCalculator.java"}` |
| 8 | context | tool_result, 305 ký tự |
| 14 | result | success, 5 lượt |

### tang-3

| n | Sự kiện | Chi tiết |
| --- | --- | --- |
| 0 | init | model claude-sonnet-5-6, skill có trong danh sách: true |
| 1 | tool_use | Skill `{"skill":"spring-review","args":"OrderService.java"}` |
| 3 | context | tool_result, 30 ký tự |
| 4 | context | text, 1299 ký tự, **thân SKILL.md** |
| 5 | tool_use | Glob `{"pattern":"**/*.java"}` |
| 6 | context | tool_result, 38 ký tự |
| 7 | tool_use | Read `{"file_path":"<ws>/.claude/skills/spring-review/references/jpa-checklist.md"}` |
| 9 | context | tool_result, 803 ký tự, **references/jpa-checklist.md** |
| 10 | tool_use | Read `{"file_path":"<ws>/OrderService.java"}` |
| 11 | context | tool_result, 2038 ký tự |
| 12 | tool_use | Read `{"file_path":"<ws>/PriceCalculator.java"}` |
| 13 | context | tool_result, 305 ký tự |
| 20 | result | success, 7 lượt |

## 3. Kích thước SKILL.md

| File | Số dòng | Mức khuyến nghị | Kết quả |
| --- | --- | --- | --- |
| S01/.claude/skills/spring-review/SKILL.md | 31 (1772 byte) | dưới 500 dòng | ĐẠT |
| references/jpa-checklist.md | 9 | chỉ nạp khi cần | không tính vào SKILL.md |
