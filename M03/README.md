# M03

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**M03 Result reconciliation**

Gộp kết quả song song khi chúng mâu thuẫn. Bài mẫu: hai đề xuất API không khớp nhau.

**Cần nộp:** Link hai kết quả mâu thuẫn, quyết định cuối và bằng chứng.

**Tiêu chí:**
- Có một người chịu trách nhiệm tích hợp
- Mâu thuẫn được xử lý bằng test hoặc bằng chứng, có ghi lý do


## Bài làm

Hai phiên Claude nhận cùng một [brief](inputs/brief.md): đề xuất API mã giảm giá và hủy đơn theo REQ-1, REQ-5 (P01) và spec coupon (S06). Mỗi phiên chạy trong một thư mục tạm riêng nên không thấy bài của phiên kia. Mỗi phiên nộp `API.md`, `server.py` chạy thử được, và `client.py` để hai API khác đường dẫn, khác tên trường vẫn chạy chung một bộ test.

| File | Nội dung |
| --- | --- |
| `outputs/a/`, `outputs/b/` | Hai đề xuất và log của từng phiên |
| `run.py` | Chạy hai phiên, chạy bộ test đối chiếu, dựng báo cáo |
| `decisions.json` | Người tích hợp ghi lựa chọn và lý do |
| `final/` | Bản gộp theo quyết định, dựng từ A: `API.md`, `server.py`, `client.py` |
| `RESULT.md`, `DECISION.md` | Kết quả test và quyết định từng điểm vênh, sinh bằng script |
| `selftest/`, `test_run.py` | Server mẫu viết tay và 8 lỗi cài sẵn, để kiểm chính bộ test |

**Người tích hợp:** BrianHo, chịu trách nhiệm cho `decisions.json` và `final/`.

Cách xử lý mâu thuẫn:

- **Đề hoặc spec có nói (14 điểm):** test quyết. Người tích hợp không chọn ngược lại được. Cả hai cùng sai thì vẫn ghi ra và sửa theo nguồn.
- **Đề không nói (22 điểm):** test chỉ ghi lại hành vi. Hai bên khác nhau thì người tích hợp phải chọn và ghi lý do, thiếu lý do thì tính là chưa quyết.
- `run.py` chỉ báo XONG khi mọi điểm vênh đã quyết, bản gộp đạt đủ 14 điểm có nguồn và khớp từng quyết định.

## Cách chạy

Cần Python từ 3.9 và `claude` đã đăng nhập. Model mặc định sonnet, đổi bằng `LAB_MODEL`.

1. `bash run.sh`: chạy hai phiên rồi đối chiếu. Đã có `outputs/a`, `outputs/b` thì chỉ chạy lại test, không gọi model.
2. Đọc `RESULT.md`, điền `decisions.json` cho các điểm được liệt kê. `choose` là `a`, `b` hoặc `khac`; `khac` cần thêm `value`:
   `"huy-lan-hai": {"choose": "a", "reason": "..."}`
3. Viết `final/server.py` và `final/client.py` theo `DECISION.md`, rồi chạy lại `bash run.sh`.

`bash run.sh report` chỉ dựng lại báo cáo. `python3 test_run.py` kiểm bộ đối chiếu, không gọi model. `python3 run.py propose --force` thay đề xuất, khi đó phải quyết lại từ đầu.

## Giới hạn

- `inputs/seed.json` là dữ liệu giả lập. Yêu cầu lấy từ P01 và S06, còn server là bản chạy thử trong bộ nhớ, chưa phải code Spring của Laptopshop.
- Hai phiên dùng cùng model và cùng brief, nên có thể sai giống nhau. Điểm không có nguồn mà hai bên cùng chọn thì chỉ hiện "giống" trong `RESULT.md`, không ai buộc phải xem lại.
- `client.py` do chính phiên đề xuất viết. Test hỏng có thể do client đổi sai chứ không phải server sai, cần đọc `body` gốc trước khi kết luận.
- Bộ test chỉ thấy điểm vênh nằm trong 36 điểm đã liệt kê. 10 điểm cuối được thêm sau khi đọc code và `API.md` của hai bên, vì bộ 26 điểm ban đầu đi qua `client.py` nên không thấy. Vẫn có thể còn điểm khác.
- Mã `FULLMIN` chỉ được trộn vào seed lúc chạy test (`TEST_COUPONS` trong `run.py`); hai phiên không nhận mã này.
- Ca đồng thời gửi 20 request một lần, có thể sót lỗi tranh chấp hiếm gặp.
- Phiên đề xuất không có Bash, nhưng harness chạy `server.py` và `client.py` do model viết ngay trên máy, không có sandbox.

## Dùng lại cho project

Bước gộp sau khi chạy nhiều worktree: bảng `POINTS` ghi điểm cần đối chiếu kèm nguồn, `decisions.json` ghi ai quyết và vì sao. Test gọi qua HTTP nên dùng lại được với server Spring, chỉ cần viết `client.py` tương ứng và đổi cách khởi động server trong lớp `Api`.

## Điều học được

- Test đạt hết không có nghĩa là hai bên giống nhau: A và B đều 14/14, lần đầu chỉ thấy 1 điểm vênh, đọc code và `API.md` rồi thêm ca thử mới ra 11.
- Lớp chuyển `client.py` giúp chạy chung một bộ test nhưng che mất khác biệt về tên trường và mã lỗi, nên phải so cả request và response gốc.
- Test chỉ phân xử được chỗ đề có nói. Cả 11 điểm vênh đều nằm ngoài đề, nên cần một người chọn và ghi lý do, rồi dùng test để kiểm bản gộp làm đúng lựa chọn đó.
