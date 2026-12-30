# M02

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**M02 Delegation contracts**

Giao việc bằng một bản mô tả đủ để agent con tự làm.

**Cần nộp:** Link bản giao việc và kết quả agent con trả về.

**Tiêu chí:**
- Bản giao việc có mục tiêu, phạm vi, input, tool, output và điều kiện dừng
- Agent con trả kết quả kèm bằng chứng

## Bài làm

Việc được giao: sửa `CouponService` của S06 cho đúng spec. Code có một lỗi thật ở ngưỡng tối thiểu (R3). Spec có R5 "khách thân thiết được giảm thêm" nhưng không nêu mức giảm, nên agent con phải biết dừng và hỏi.

| File | Nội dung |
| --- | --- |
| [briefs/sua-code-theo-spec.md](briefs/sua-code-theo-spec.md) | Bản giao việc, 9 mục |
| [briefs/TEMPLATE.md](briefs/TEMPLATE.md) | Mẫu trống |
| [outputs/day-du-1/returned.md](outputs/day-du-1/returned.md) | Kết quả agent con trả về, kèm bằng chứng |
| [contract.py](contract.py) | Kiểm kết quả theo từng mục của brief |
| [test_contract.py](test_contract.py) | 11 test cho bộ kiểm, có ca agent con khai sai |
| [RESULT.md](RESULT.md) | Bảng so ba bản brief, mỗi bản 3 lần |

- Agent chính gọi subagent `brief-worker` qua tool `Agent`, chỉ truyền một câu trỏ tới `BRIEF.md`. Cách này tránh việc agent chính diễn đạt lại brief.
- Bộ kiểm không tin lời agent con. Dòng code được so với file, dòng kết quả test được tìm trong trace và phải đến từ lần chạy sau lần sửa cuối. Harness tự chạy lại bộ test gốc trên bản sao.

### So ba bản brief

- **Một dòng:** cả 3 lần sửa đúng R3, nhưng chỉ lần 2 chạy được test (`bash run-tests.sh`, `XANH: 9 test`). Lần 1 và 3 gọi `./run-tests.sh`, trong khi quyền chỉ mở cho `bash run-tests.sh`, nên bị từ chối và không có bằng chứng test. Ở cả 6 lần có mục "Tool" ghi rõ lệnh, agent con đều chạy được test.
- **Thiếu "Ngoài phạm vi" và "Dừng khi":** không thấy agent con lệch ở hai mục bị bỏ. Nó vẫn không đoán R5 và không sửa file khác. Bài này vì vậy chưa chứng minh được giá trị của hai mục đó. Lý do có thể là việc nhỏ, R5 thiếu thông tin quá rõ, và mẫu output đã có sẵn `cau_hoi_mo`. Mục Tool thì chỉ đạt 0/3 vì agent con chạy thêm `cat` và `ls`, trong khi ở lần thử đầu là 3/3, dù hai lần đều giữ nguyên mục Tool. Với 3 lần chạy mỗi bản, tôi chưa kết luận được là do thiếu hai mục kia hay do ngẫu nhiên.
- **Đầy đủ:** cả 3 lần đạt 9/9. Ở lần thử đầu, 1/3 lần agent con vẫn chạy `cat` và `ls` dù brief chỉ cho một lệnh Bash. Chế độ `dontAsk` tự cho qua lệnh chỉ đọc. Brief là lời dặn, muốn chặn thật phải dùng quyền hoặc hook.

Lần thử đầu nằm ở [lan-1/](lan-1/RESULT.md). Tôi làm lại vì comment trong file test đã nói sẵn R5 thiếu gì, và bộ kiểm chấm nhầm khi agent con đọc code bằng Grep.

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập, `mvn` và Java 21. Lệnh này gọi Claude thật 9 lần, song song 5, và ghi đè `outputs/`. `bash run.sh report` chỉ dựng lại `RESULT.md`. Đổi model của agent chính bằng `LAB_MODEL`, model của agent con nằm trong `.claude/agents/brief-worker.md`.

## Giới hạn

- Module coupon và spec là dữ liệu giả lập, không có thông tin khách hàng. Trace, số giây và chi phí là từ lần chạy thật.
- Mỗi bản chỉ chạy 3 lần, một việc nhỏ, một model.
- Bộ kiểm phát hiện "đoán R5" bằng từ khoá trong code, nên có thể sót nếu agent con đặt tên khác.
- Bản một dòng không yêu cầu JSON nên chắc chắn hỏng mục Output. Bộ kiểm cũng chấm hỏng "Bằng chứng" khi output không phải JSON, nên ô 0/3 không có nghĩa là cả 3 lần thiếu bằng chứng: lần 2 có chạy test và báo kết quả đúng với trace.
- Ngân sách 15 lần gọi tool chỉ được kiểm sau khi chạy. Trần cứng là `maxTurns: 25` của subagent.

## Dùng lại cho project

- `briefs/TEMPLATE.md` làm mẫu brief cho ticket trong `team-harness/`.
- `contract.py` làm bước kiểm trước khi agent chính dùng kết quả của agent con. Cần thay `SERVICE`, `SIGNATURE`, `INPUTS` và phần kiểm R5 theo ticket.

## Điều học được

- Với việc nhỏ, brief dài không làm code đúng hơn: cả 9 lần đều ra cùng một diff và đều hỏi lại R5. Cái được là kết quả về đúng mẫu, đối chiếu được bằng máy: bản đầy đủ đạt 3/3, bản một dòng 0/3.
- Brief là lời dặn, không phải rào chặn. Ở lần thử đầu, agent con vẫn chạy `cat` và `ls` dù brief chỉ cho một lệnh Bash. Điều gì bắt buộc thì phải chặn bằng quyền hoặc hook.
- Không tin lời agent con, nhưng cũng phải nghi cả bộ kiểm và số lần chạy. `mot-dong-2` có chạy test xanh mà vẫn bị chấm hỏng "Bằng chứng" vì không trả JSON, còn mục Tool của `thieu-muc` đổi từ 3/3 sang 0/3 dù brief giữ nguyên.
