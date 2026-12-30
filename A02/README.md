# A02

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A02 Planning & state**

Giữ mục tiêu và trạng thái qua nhiều bước. Bài mẫu: refactor nhiều file.

**Cần nộp:** Link file kế hoạch và trạng thái, kèm log chạy tiếp sau khi dừng giữa chừng.

**Tiêu chí:**
- Kế hoạch và tiến độ được lưu ra file
- Dừng giữa chừng vẫn tiếp tục được từ checkpoint

## Bài làm

Refactor module coupon của S06 qua 4 việc, trong repo git tạm. Phiên 1 bị giết bằng SIGKILL khi F3 mới xong một nửa: đã tạo `DiscountCalculator`, chưa nối vào `CouponService`, `done_when` chưa đạt. Phiên 2 mở mới, chỉ nhận câu "Làm tiếp."

| File | Nội dung |
| --- | --- |
| `plan/feature_list.json` | 4 việc, mỗi việc có lệnh `done_when` |
| `plan/claude-progress.md` | Mục tiêu, đang làm, đã xong, quyết định, bước tiếp |
| `plan/check.sh` | Lệnh `done_when`: kiểm cấu trúc code rồi chạy test |
| `plan/settings.json` | Hook `SessionStart` nạp tiến độ, quyền của phiên |
| `outputs/after-session-1/`, `outputs/after-session-2/` | Kế hoạch, tiến độ, git log, kết quả chấm tại hai thời điểm. `committed.diff` là toàn bộ code đã commit, `uncommitted.diff` là phần đang dở |
| `outputs/session-2.jsonl` | Log chạy tiếp sau khi dừng |

Checkpoint gồm hai phần: git commit sau mỗi việc, và file tiến độ được commit kèm.

Harness chấm trên bản sao, chép đè `check.sh` và `pom.xml` gốc trước khi chạy. Nó cũng chạy riêng bộ test gốc của S06 với code sau refactor, để kiểm hành vi cũ không đổi mà không dựa vào test do agent sửa.

## Kế hoạch có kiểu và lập lại khi bước hỏng

Phần trên dùng kế hoạch soạn sẵn. `replan.py` để model tự lập kế hoạch và tự lập lại, kết quả ở [REPLAN.md](REPLAN.md).

- **Có kiểu:** `Plan`, `Step`, `Check` là dataclass. `done_when` chỉ nhận 4 kiểu kiểm máy chạy được: `file_exists`, `file_contains`, `file_not_contains`, `tests_green`. Thiếu, mơ hồ hay kiểu lạ thì bị từ chối và gửi lại cho planner.
- **Harness kiểm, không tin lời executor:** `status` chỉ do harness đổi, sau khi tự chạy `done_when`. Xong hết thì kiểm lại mọi bước một lần nữa.
- **Bước hỏng thì lập lại:** planner nhận bước hỏng, lý do và điều kiện chưa đạt, rồi viết lại phần còn lại. Bước đã xong được giữ nguyên. Lập lại quá 3 lần thì dừng chờ người.

| Ca | Lập lại kế hoạch | Qua test ẩn |
| --- | --- | --- |
| `co-vuong`: ưu tiên SnakeYAML nhưng `pom.xml` bị khoá, planner không được báo trước | 3/3 lần | 3/3 |
| `doi-chung`: cùng việc, tự đọc file | 0/3 lần | 3/3 |

`test_replan.py` kiểm phần kiểu và vòng lặp bằng planner, executor giả, không gọi model.

## Checkpoint và khoá idempotency

`durable.py` chạy một luồng 5 bước có tác động ra ngoài: phân tích lỗi, tạo ticket, sửa code, commit, bình luận. Kết quả ở [DURABLE.md](DURABLE.md).

- **Checkpoint sau mỗi bước:** `state.json` giữ run id, phiên bản model và prompt, chi phí, đầu ra từng bước. File được ghi nguyên tử. Mở lại thì bước model đã xong dùng đầu ra cũ, không gọi lại model.
- **Khoá `run_id:bước` cho mỗi lệnh ghi ra ngoài:** gửi kèm request tới dịch vụ ticket. Git không có sẵn khoá nên khoá được ghi vào nội dung commit và tìm lại trước khi commit.
- **Kiểm bằng cách giết thật:** worker bị SIGKILL tại 3 điểm của cả 5 bước, và một ca bị giết 5 lần liên tiếp. 17/17 ca đúng một ticket, một commit, một bình luận.
- **Đối chứng:** vẫn có checkpoint nhưng bỏ khoá thì ticket và bình luận bị tạo hai lần. Chỉ checkpoint là chưa đủ.

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập, `mvn`, `git`. Model mặc định sonnet. `bash run.sh report` chỉ dựng lại `RESULT.md`.

Phần lập lại kế hoạch: `python3 replan.py`, planner sonnet, executor haiku. `python3 replan.py report` chỉ dựng lại `REPLAN.md`.

Phần checkpoint và khoá: `python3 durable.py`, model haiku. `python3 durable.py report` chỉ dựng lại `DURABLE.md`.

## Giới hạn

- Bản hiện tại mới chạy trọn một lần. Lần khác phiên 1 có thể đi đường khác và không qua điểm ngắt, khi đó script báo để chạy lại.
- Lúc bị giết, code vẫn biên dịch được và test cũ vẫn xanh, chỉ là F3 chưa xong. Chưa thử ca code không biên dịch được.
- Agent vẫn sửa được file test và `done_when` trong workspace. Harness không dùng hai thứ này làm căn cứ duy nhất, nhưng `CouponValidatorTest` do agent viết thì chỉ được kiểm là có `@Test` và chạy xanh.
- Quyền của phiên được truyền qua `--allowedTools` và `--disallowedTools`, vì Claude Code bỏ qua `allow` trong thư mục chưa trust.
- Trong `run.py`, kế hoạch do Claude soạn trước, không phải do agent tự lập trong lần chạy. `replan.py` thì để planner tự lập.
- Vướng mắc `pom.xml` trong `replan.py` là tôi cài sẵn. Ở lượt chạy đầu, cả ca đối chứng cũng phải lập lại vì planner tự thêm bước sửa `specs/`, nơi executor không có quyền ghi. Tôi ghi rõ giới hạn đó vào đề bài của cả hai ca rồi chạy lại cả 6 lần; log lượt đầu không giữ.
- `file_contains` chỉ so chữ, nên code đúng mà viết khác chữ vẫn bị tính là hỏng và phải lập lại.
- Dịch vụ ticket trong `durable.py` là HTTP server giả lập trên máy, tự nhớ khoá. Dịch vụ thật phải hỗ trợ khoá idempotency, không thì phải tìm lại tác động cũ trước khi ghi, như cách làm với git.
- Bị giết sau khi model trả lời nhưng trước khi lưu thì phải gọi lại model, tốn thêm một lượt. Câu trả lời có thể khác, nhưng chưa có tác động nào dựa vào nó.
- Mỗi điểm giết chạy một lần. Chưa chặn hai worker chạy cùng lúc trên một thư mục trạng thái, và chưa thử giết giữa lúc đang ghi `state.json`.

## Dùng lại cho project

Bộ `feature_list.json`, `claude-progress.md`, `check.sh` và hook `SessionStart` chép thẳng vào repo dự án. Chỉ cần viết lại các lệnh trong `check.sh`.

## Điều học được

- Phiên mới không nhớ gì về phiên cũ. Nó làm tiếp được vì `claude-progress.md` ghi việc đang làm, và hook `SessionStart` tự nạp file đó khi mở phiên. Hook này không chặn gì, việc chặn là của `permissions.deny`.
- Checkpoint nên đặt sau mỗi việc, khi test đã xanh. Lúc phiên 1 bị giết giữa F3, F1 và F2 vẫn an toàn trong git.
- Ban đầu tôi nghĩ gặp phần làm dở thì nên làm lại. Thực tế nên đọc trước rồi mới quyết: phiên 2 thấy `DiscountCalculator` đúng công thức cũ nên dùng tiếp, và ghi quyết định vào file tiến độ.
- `status: done` chỉ là chữ agent tự ghi. Phải có lệnh `done_when` chạy thật, và chấm bằng file gốc, vì chỉ cần thêm `skipTests` vào `pom.xml` là code lỗi vẫn báo đạt.
