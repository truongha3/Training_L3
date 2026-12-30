# M01

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**M01 Agent multiplexing**

Chạy 2 đến 4 phiên agent song song với ngữ cảnh tách biệt. Bài mẫu: test, tài liệu và review API cùng lúc.

**Cần nộp:** Link các branch của từng phiên, kèm kết quả sau khi gộp.

**Tiêu chí:**
- Mỗi phiên có worktree hoặc branch riêng
- Không có hai phiên cùng sửa một file

## Bài làm

Ba phiên Claude Code chạy cùng lúc trên một module Java nhỏ, mỗi phiên có tiến trình, worktree và branch riêng.

| Phiên | Branch | Việc | Brief |
| --- | --- | --- | --- |
| test | `m01/test` | Tìm nguyên nhân test đỏ, sửa code theo spec, thêm test biên | [test.md](briefs/test.md) |
| docs | `m01/docs` | Viết tài liệu API kèm bảng ví dụ | [docs.md](briefs/docs.md) |
| review | `m01/review` | Review API public, ghi phát hiện | [review.md](briefs/review.md) |

Bản gộp nằm ở branch `m01/gop`.

- [PLAN.md](PLAN.md) chia file trước khi chạy. `run.py` đọc bảng này và dừng nếu một file được giao cho hai phiên.
- Tool sửa file của mỗi phiên chỉ được cấp cho đúng file của phiên đó (`--allowedTools "Edit(<file>)"`, chế độ `dontAsk`). Chạy xong, `run.py` so lại bằng `git status`: có file ngoài phạm vi thì không commit gì.
- `run.py` commit và gộp, agent không được cấp lệnh git. Riêng phiên test chạy được `mvn -q test`, xem Giới hạn.
- Test chung chạy trên bản gốc, từng branch và bản gộp để so được trước và sau: `mvn test`, bộ test gốc chạy trên code mới, và từng ví dụ trong tài liệu chạy trên code thật.

## Đối chiếu sau khi gộp

Các file trên `m01/gop` giữ nguyên như agent viết. Đọc lại `docs/REVIEW-API.md` thấy ba chỗ cần lưu ý:

- **Sai số:** phát hiện về số âm ghi `total = -100`, `minOrder = -1000`, giảm 10% trả về `-10`. Code thật trả về `-100`, vì `Math.min(-10, -100)`. Ý "không chặn số âm" vẫn đúng.
- **Đã sửa:** phát hiện về đơn bằng đúng mức tối thiểu không còn đúng trên bản gộp, vì phiên test đã sửa.
- **Hai phiên hiểu khác nhau:** phiên review đề xuất chặn mã phần trăm trên 100, còn phiên test thêm một test dùng mã 150%. Spec chưa quy định chỗ này, nên chưa chốt. Làm theo đề xuất review thì test đó sẽ hỏng.

## Dữ liệu

Module coupon là dữ liệu giả lập, chép từ bài S06 sang `app/` để không ảnh hưởng các bài khác đang dùng S06. Code gốc còn lỗi biên: đơn bằng đúng mức tối thiểu bị từ chối, trái với spec, nên bộ test gốc đỏ. Không có thông tin khách hàng.

## Cách chạy

1. Cần `claude` đã đăng nhập, `git`, `mvn`, Java từ 17, Python từ 3.9.
2. Commit `M01/` trước, vì các branch tách ra từ commit hiện tại.
3. `bash run.sh`. Mặc định dùng sonnet, đổi bằng `LAB_MODEL`. Mỗi phiên tối đa 40 lượt, 2 USD và 15 phút.

Script tạo branch `m01/*` trên máy, không push. Worktree nằm ở thư mục tạm và được gỡ khi chạy xong. Chạy lại thì phải tự xoá các branch cũ, script in sẵn lệnh. `bash run.sh report` chỉ dựng lại `RESULT.md` từ `outputs/`.

## Giới hạn

- Mỗi phiên chạy một lần. Thời gian tuần tự chỉ là cộng dồn từ lần chạy song song, chưa đo riêng.
- Script kiểm bảng review có đúng mẫu và trỏ tới dòng có thật, không kiểm phát hiện đúng hay sai. Người gộp phải đọc.
- Quyền theo file chỉ chặn tool sửa file. Phiên test sửa được code test rồi chạy bằng `mvn`, nên code đó có thể gọi git hoặc ghi ra ngoài phạm vi. Muốn chặn hẳn phải chạy trong sandbox hoặc container.
- Bước so phạm vi dùng `git status`, nên không thấy file bị ignore, file ngoài worktree, hoặc thay đổi mà agent tự commit.
- Test mà phiên test thêm vào cũng qua trên code gốc. Bản gộp hết đỏ là nhờ sửa lỗi biên mà bộ test gốc đã bắt được.
- Phiên review đọc bản gốc, nên phát hiện nào phiên test đã sửa thì hết đúng sau khi gộp.
- Không trùng file chỉ tránh được xung đột text. Hai phiên vẫn có thể hiểu spec khác nhau, và ví dụ chạy trên code chỉ bắt được phần nằm trong bảng.
- Module rất nhỏ nên thời gian tiết kiệm được có thể không đáng chi phí token và công review.

## Dùng lại cho project

`PLAN.md`, `briefs/` và `run.py` dùng cho phần demo "2 ticket trên 2 worktree": đổi bảng phiên và file, thay brief theo ticket, thay các hàm kiểm trong `run.py` bằng test của dự án.

## Điều học được


- Chia file trước khi chạy thì gộp không xung đột, nhưng không trùng file chưa có nghĩa là khớp nhau: phiên review muốn chặn mã trên 100%, còn phiên test lại viết test với mã 150%. Chỗ này cần người chốt.
- Phải kiểm trên bản gộp, không chỉ từng branch. Ví dụ trong tài liệu chỉ đúng 7/8 trên branch docs vì code ở đó chưa sửa lỗi biên, gộp xong mới đúng 8/8.
- Cổng kiểm tự động chỉ chứng minh đúng điều nó kiểm. Bảng review đạt 7/7 về mẫu mà vẫn có một phát hiện ghi sai số, phải chạy code mới thấy.
- Worktree tách thư mục làm việc, không phải sandbox. Phiên nào chạy được code thì vẫn có thể ghi ra ngoài phạm vi.
- Ba phiên xong sau 25 giây, cộng dồn là 69 giây, nhưng chưa tính công đọc và gộp. Với module nhỏ thế này, chạy song song chưa chắc đáng. Nó hợp hơn khi các việc độc lập và mỗi việc đủ dài.
