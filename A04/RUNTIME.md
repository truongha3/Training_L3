# Chọn runtime cho agent gỡ lỗi CI

So trên cùng việc: sửa module coupon đang đỏ CI. Cột "Tự viết" lấy từ `A01/agent.py`, cột "Claude Code" từ `run.sh` của bài này.

| Tiêu chí | Tự viết vòng lặp (A01) | Claude Code chạy headless (A04) |
| --- | --- | --- |
| Kiểm soát | Tự quyết mọi thứ: ngân sách token, chặn gọi lặp, cổng test | Có `--max-turns`, `--max-budget-usd`. Không có sẵn chặn gọi lặp |
| Công sức | Phải tự viết vòng lặp, parse, xử lý lỗi và test cho chúng | Hai file cấu hình quyền và một script |
| Tool | Tự viết từng tool, tự chặn đường dẫn | Có sẵn Read, Glob, Grep, Edit |
| Quyền | Nằm trong code của từng tool | Khai báo allow/deny, có sẵn chế độ plan |
| Ghi vết | Tự định dạng, đủ trace ID và độ trễ | Có stream-json, phải lọc lại |

**Chọn Claude Code** cho việc sửa code có người duyệt: chế độ plan và luật quyền theo đường dẫn là thứ cần nhất ở đây và đã có sẵn.

**Giữ vòng lặp tự viết** khi cần chạy hàng loạt để đánh giá (A03), hoặc cần thứ Claude Code không cho chỉnh như lọc lại hội thoại trước mỗi lượt (A05).

Claude Agent SDK cũng dùng cùng bộ máy với Claude Code. Bài này không dùng vì SDK cần Python 3.10 còn máy chạy bài có 3.9, và phần cần chứng minh là quyền chứ không phải thư viện.

## Hai chế độ

| | Lập kế hoạch | Thực thi |
| --- | --- | --- |
| Cấu hình | `config/plan.json` | `config/execute.json` |
| Chế độ quyền | `plan` | `dontAsk`: việc không có trong allow thì bị từ chối |
| Tool được nạp | Read, Glob, Grep | thêm Edit |
| Điều kiện chạy | không | Người đã duyệt, và `plan.md` không đổi từ lúc duyệt |

Chuyển chế độ do `run.sh` quyết định, model không tự chuyển được. Bước duyệt chỉ nhận bàn phím thật (`[ -t 0 ]`), nên pipe không duyệt hộ được.

## Mức tự chủ

Thang L0–L4 theo tài liệu AG 01 của khoá học.

| Mức | Nghĩa | Bài này |
| --- | --- | --- |
| L0 Assist | Người làm | |
| L1 Workflow | Code quyết định đường đi, người thiết kế sẵn | `baseline.py` |
| **L2 Tool agent** | **Model chạy vòng lặp ngắn, người duyệt việc rủi ro** | **A04: model tự chọn đọc gì, sửa gì; người duyệt kế hoạch trước khi được sửa** |
| L3 Task agent | Vòng lặp dài trong sandbox, người review PR | Chưa: không có sandbox, chưa mở PR |
| L4 Background | Tự chạy theo sự kiện, người kiểm sau | Chưa |

## Có cần agent không

Đo workflow cố định (đọc sẵn mọi file, một lượt gọi model, chạy test, đỏ thì thử lại) với agent của A03 v3, trên cùng 10 case, 3 lần mỗi case, model haiku. Bảng đầy đủ: [BASELINE.md](BASELINE.md).

| | Đúng | Lượt gọi model | Token | Giây | USD |
| --- | --- | --- | --- | --- | --- |
| Workflow cố định | 30/30 | 1.0 | 4627 | 9.7 | 0.0012 |
| Agent, A03 v3 | 30/30 | 7.5 | 18913 | 34.3 | 0.0034 |

**Với module này thì không cần agent.** Workflow đúng ngang agent, dùng khoảng 1/4 token và 1/3 chi phí. Cả module chỉ có vài file nên nạp sẵn hết được, và lần nào cũng sửa đúng ngay lượt đầu.

Các lần chạy của hai bên cách nhau về thời điểm nên cột giây chỉ để tham khảo.

### Thử trên repo lớn

Tôi đoán agent sẽ hơn khi repo quá lớn để nạp sẵn và phải lần qua nhiều file, nên đo tiếp trên repo giả lập 911 file, 8 case gieo lỗi, 3 lần mỗi case, tối đa 200.000 token mỗi lần. Luật thắng thua chốt trước khi chạy, ghi ở đầu `baseline_large.py`. Bảng đầy đủ: [BASELINE-LARGE.md](BASELINE-LARGE.md).

| | Đúng | Lượt gọi model | Token | USD |
| --- | --- | --- | --- | --- |
| Workflow: chọn file hai vòng, sửa, test, sửa lại | 15/24 | 3.8 | 140448 | 0.0341 |
| Agent: vòng lặp A01 thêm `grep` | 9/24 | 19.9 | 183491 | 0.0381 |

**Đoán sai: agent không hơn, còn kém workflow.**
- Cả 15 lần agent hỏng đều do hết ngân sách token, không phải do báo xong sai. Vòng lặp A01 gửi lại toàn bộ hội thoại mỗi lượt, nên khoảng 20 lượt là hết 200.000 token.
- Agent chỉ rẻ hơn hẳn ở `l6-ham-chung`, khi log đủ gợi ý để tìm ngay ra hàm dùng chung: 38.000 đến 55.000 token, so với hơn 100.000 của workflow.
- Hai case có hai lỗi thì cả hai cách đều 0/3.

**Kết luận:** với việc gỡ lỗi CI này, theo số đo hiện có thì nên dùng workflow cố định (L1). Bản L2 ở A04 vẫn có ích để tách bước duyệt khỏi bước sửa, nhưng tôi chưa chứng minh được agent hơn workflow.

Giới hạn của phép đo: repo giả lập, mỗi case 3 lần, chỉ một model (haiku), và ngân sách tính cả token đọc từ cache. Chưa thử agent có dọn ngữ cảnh hay ngân sách lớn hơn.
