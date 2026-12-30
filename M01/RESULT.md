# M01 · Chạy nhiều phiên agent song song

Sinh bằng `run.py report` từ `outputs/`. Model: sonnet. Mọi branch tách từ commit `68e07aa`.

## Kết luận

| Điều kiện | Kết quả |
| --- | --- |
| Mỗi phiên có worktree, branch và session riêng | ĐẠT |
| Các phiên chạy chồng thời gian | ĐẠT |
| Phiên nào cũng kết thúc bình thường và có commit | ĐẠT |
| Không phiên nào sửa ngoài phạm vi | ĐẠT |
| Không có file nào bị hai phiên cùng sửa | ĐẠT |
| Gộp đủ các branch, không xung đột | ĐẠT |
| Test chung trên bản gộp | ĐẠT |

## Từng phiên

| Phiên | Branch | Commit | File đã sửa | Bắt đầu, giây | Xong, giây | Lượt | Token vào | Token ra | USD | Tool bị từ chối | Log |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test | `m01/test` | `016a30a` | `src/main/java/com/example/coupon/CouponService.java`<br>`src/test/java/com/example/coupon/CouponServiceTest.java` | 0.7 | 24.7 | 10 | 48728 | 2258 | 0.0653 | 0 | [test.jsonl](outputs/test.jsonl) |
| docs | `m01/docs` | `9c6e496` | `docs/API.md` | 0.7 | 20.7 | 6 | 38354 | 2702 | 0.0616 | 0 | [docs.jsonl](outputs/docs.jsonl) |
| review | `m01/review` | `e355e84` | `docs/REVIEW-API.md` | 0.7 | 25.7 | 9 | 41838 | 3376 | 0.0767 | 0 | [review.jsonl](outputs/review.jsonl) |

Cả 3 phiên cùng chạy trong 20.0 giây. Xong hết sau 25.0 giây, cộng dồn từng phiên là 69.0 giây. Tổng chi phí 0.2036 USD.

Token vào tính cả phần đọc từ cache.

## File chung giữa các branch

| Cặp branch | File chung |
| --- | --- |
| `m01/test` và `m01/docs` | rỗng |
| `m01/test` và `m01/review` | rỗng |
| `m01/docs` và `m01/review` | rỗng |

## Kiểm trước và sau khi gộp vào `m01/gop` (`64eb943`)

| Bản | mvn test | Bộ test gốc | Ví dụ trong API.md chạy trên code | Phát hiện review đúng mẫu |
| --- | --- | --- | --- | --- |
| gốc | 8/9 HỎNG | 8/9 HỎNG | không có | không có |
| test | 10/10 ĐẠT | 9/9 ĐẠT | không có | không có |
| docs | 8/9 HỎNG | 8/9 HỎNG | 7/8 HỎNG | không có |
| review | 8/9 HỎNG | 8/9 HỎNG | không có | 7/7 ĐẠT |
| gộp | 10/10 ĐẠT | 9/9 ĐẠT | 8/8 ĐẠT | 7/7 ĐẠT |

- Bản docs: ví dụ `PERCENT, 10, 500000, 500000, 2026-12-31, 2026-12-30` tài liệu ghi 50000, code trả IllegalArgumentException.

Phát hiện của phiên review theo mức: Cao 2, Vừa 1, Thấp 4.

Lịch sử gộp: [merge-log.txt](outputs/merge-log.txt). Thay đổi sau khi gộp: [merged.diff](outputs/merged.diff). Worktree lúc chạy: [worktrees.txt](outputs/worktrees.txt).
