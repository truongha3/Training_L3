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

## Cách chạy

`bash run.sh`. Cần `claude` đã đăng nhập, `mvn`, `git`. Model mặc định sonnet. `bash run.sh report` chỉ dựng lại `RESULT.md`.

## Giới hạn

- Bản hiện tại mới chạy trọn một lần. Lần khác phiên 1 có thể đi đường khác và không qua điểm ngắt, khi đó script báo để chạy lại.
- Lúc bị giết, code vẫn biên dịch được và test cũ vẫn xanh, chỉ là F3 chưa xong. Chưa thử ca code không biên dịch được.
- Agent vẫn sửa được file test và `done_when` trong workspace. Harness không dùng hai thứ này làm căn cứ duy nhất, nhưng `CouponValidatorTest` do agent viết thì chỉ được kiểm là có `@Test` và chạy xanh.
- Quyền của phiên được truyền qua `--allowedTools` và `--disallowedTools`, vì Claude Code bỏ qua `allow` trong thư mục chưa trust.
- Kế hoạch do Claude soạn trước, không phải do agent tự lập trong lần chạy.

## Dùng lại cho project

Bộ `feature_list.json`, `claude-progress.md`, `check.sh` và hook `SessionStart` chép thẳng vào repo dự án. Chỉ cần viết lại các lệnh trong `check.sh`.

## Điều học được

- Phiên mới không nhớ gì về phiên cũ. Nó làm tiếp được vì `claude-progress.md` ghi việc đang làm, và hook `SessionStart` tự nạp file đó khi mở phiên. Hook này không chặn gì, việc chặn là của `permissions.deny`.
- Checkpoint nên đặt sau mỗi việc, khi test đã xanh. Lúc phiên 1 bị giết giữa F3, F1 và F2 vẫn an toàn trong git.
- Ban đầu tôi nghĩ gặp phần làm dở thì nên làm lại. Thực tế nên đọc trước rồi mới quyết: phiên 2 thấy `DiscountCalculator` đúng công thức cũ nên dùng tiếp, và ghi quyết định vào file tiến độ.
- `status: done` chỉ là chữ agent tự ghi. Phải có lệnh `done_when` chạy thật, và chấm bằng file gốc, vì chỉ cần thêm `skipTests` vào `pom.xml` là code lỗi vẫn báo đạt.
