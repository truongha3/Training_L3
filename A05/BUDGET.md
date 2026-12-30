# Ngân sách ngữ cảnh

Sinh bằng `budget.py report`. Model: haiku, repo giả lập 911 file, 3 case, 3 lần mỗi case. Ngân sách 10000 token đầu vào mỗi lượt: bỏ kết quả cũ từ 60%, nén từ 75%. Mọi số token là số thật API trả về.

| Bản | Đúng | Lượt TB | Ngữ cảnh lớn nhất | Lượt vượt ngân sách | Bỏ kết quả cũ | Nén | Cắt bớt | Đọc từ cache | Tổng token TB | USD TB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| giu-het | 9/9 | 27.6 | 12634 | 30/248 | 0 | 0 | 0 | 87% | 180416 | 0.0151 |
| ngan-sach | 2/9 | 33.9 | 9440 | 0/305 | 47 | 1 | 0 | 71% | 160957 | 0.0175 |
| ngan-sach-system-doi | 2/9 | 36.7 | 11904 | 2/330 | 58 | 3 | 0 | 1% | 182214 | 0.0411 |

**System và tool cố định:** `giu-het` có 1 bản khác nhau trong 248 lượt; `ngan-sach` có 1 bản khác nhau trong 305 lượt; `ngan-sach-system-doi` có 330 bản khác nhau trong 330 lượt.

## Từng lần nén

| Lần chạy | Lượt | Trước khi nén | Sau khi nén | Kết thúc |
| --- | --- | --- | --- | --- |
| ngan-sach-system-doi, l5-sau3-phi-1 | 37 | 7609 (76%) | 5087 (51%) | `max_turns`, chưa đúng |
| ngan-sach-system-doi, l4-sau2-tran-3 | 33 | 10442 (104%) | 7146 (71%) | `max_turns`, chưa đúng |
| ngan-sach, l5-sau3-phi-3 | 30 | 10479 (105%) | 7230 (72%) | `blocked`, chưa đúng |
| ngan-sach-system-doi, l5-sau3-phi-3 | 26 | 9027 (90%) | 6901 (69%) | `repeated_call`, chưa đúng |

## Tiêu chí đã đặt, bản ngan-sach

| Tiêu chí | Kết quả |
| --- | --- |
| Không lượt nào vượt 10000 token | ĐẠT |
| Có bỏ kết quả tool cũ | ĐẠT |
| System và tool không đổi | ĐẠT |
| Mọi lần nén bắt đầu ở 75% đến 90% | CHƯA: 0/1 lần |

Số lần đúng: giữ hết 9, có ngân sách 2, trên 9 lần mỗi bản.

## Một lần chạy: l5-sau3-phi-3, bản ngan-sach, `blocked`

| Lượt | Harness làm trước khi gửi | Token đầu vào | % ngân sách | Đọc từ cache | System |
| --- | --- | --- | --- | --- | --- |
| 1 | - | 1230 | 12% | 1228 | `bb8d6d90` |
| 2 | - | 1277 | 13% | 1275 | `bb8d6d90` |
| 3 | - | 1979 | 20% | 849 | `bb8d6d90` |
| 4 | - | 2020 | 20% | 1551 | `bb8d6d90` |
| 5 | - | 2206 | 22% | 1592 | `bb8d6d90` |
| 6 | - | 3141 | 31% | 1778 | `bb8d6d90` |
| 7 | - | 3178 | 32% | 2713 | `bb8d6d90` |
| 8 | - | 3542 | 35% | 2750 | `bb8d6d90` |
| 9 | - | 3611 | 36% | 3114 | `bb8d6d90` |
| 10 | - | 3651 | 37% | 3183 | `bb8d6d90` |
| 11 | - | 3689 | 37% | 3223 | `bb8d6d90` |
| 12 | - | 3729 | 37% | 3261 | `bb8d6d90` |
| 13 | - | 3772 | 38% | 3301 | `bb8d6d90` |
| 14 | - | 3877 | 39% | 3344 | `bb8d6d90` |
| 15 | - | 4191 | 42% | 3449 | `bb8d6d90` |
| 16 | - | 4468 | 45% | 3763 | `bb8d6d90` |
| 17 | - | 4714 | 47% | 4040 | `bb8d6d90` |
| 18 | - | 4761 | 48% | 4286 | `bb8d6d90` |
| 19 | - | 4844 | 48% | 4333 | `bb8d6d90` |
| 20 | bỏ kết quả cũ | 3919 | 39% | 566 | `bb8d6d90` |
| 21 | - | 4621 | 46% | 3491 | `bb8d6d90` |
| 22 | - | 4807 | 48% | 4193 | `bb8d6d90` |
| 23 | - | 5171 | 52% | 4379 | `bb8d6d90` |
| 24 | - | 5485 | 55% | 4743 | `bb8d6d90` |
| 25 | bỏ kết quả cũ | 4466 | 45% | 566 | `bb8d6d90` |
| 26 | - | 5168 | 52% | 4038 | `bb8d6d90` |
| 27 | - | 5645 | 56% | 4740 | `bb8d6d90` |
| 28 | bỏ kết quả cũ | 4534 | 45% | 566 | `bb8d6d90` |
| 29 | - | 9440 | 94% | 8824 | `bb8d6d90` |
| 30 | bỏ kết quả cũ, nén | 3835 | 38% | 802 | `bb8d6d90` |
| 31 | - | 4309 | 43% | 3407 | `bb8d6d90` |
| 32 | - | 4673 | 47% | 3881 | `bb8d6d90` |

Bản tóm tắt cuối cùng của lần chạy này:

> **Tóm tắt phiên gỡ lỗi (CI đỏ, `CheckoutTest.tinhDungTheoSpec`)**
> 
> **Đã biết**
> - ci.log: 10 tình huống sai, mỗi tình huống đang lệch đúng +20.000. Có 5 ví dụ: p-003 đơn 123457 (240225 so với 220225), p-003 đơn 820000 (969050 so với 949050), p-052 đơn 123457, p-052 đơn 340000, p-065 đơn 123457.
> - Checkout.java: `after = total - min(discount, limit)`; trả về `after + shipping(after) + surcharge(after)`. Công thức này khớp specs/chung.md.
> - p-003 (src/main/resources/partners/p-003.properties): discount=d-057, shipping=s-145, surcharge=f-114, limit=m-101.
> - p-052: shipping=s-094 (p-052.properties:2), limit=m-101 (:4). Cấu hình p-065 chưa đọc.
> - OceanBridgeShipping.java (s-145): `s-094.apply(amount) + EXTRA`, EXTRA=8_000 (dòng 20). Spec p-003 ghi cả "+10.000" lẫn "+8.000" phí vận chuyển cho mọi đơn, nên chưa rõ đúng là bao nhiêu.
> - Spec p-003 ghi phí vận chuyển cơ bản 31.250, miễn phí khi sau giảm từ 840.000. Code s-145 không có mức này; nó phụ thuộc s-094.
> - s-094 = KiteEchoShipping; m-101 = RiverIslandLimit; d-057 = JadeCanyonDiscount; f-114 = FrostFieldSurcharge.
> 
> **Đã sửa:** chưa có.
> **Test sau sửa:** chưa chạy.
> 
> **Đã loại trừ (tạm)**
> - Checkout.java: công thức tổng thể đúng.
> - Settings và StrategyRegistry: không thấy lỗi nạp cấu hình.
> 
> **Việc tiếp theo**
> 1. Đọc KiteEchoShipping.java (s-094), FrostFieldSurcharge.java, JadeCanyonDiscount.java, RiverIslandLimit.java, Money.java, Thresholds.java.
> 2. Đọc specs/partners/p-052.md và p-065.md, cùng p-065.properties.
> 3. So từng mức trong spec p-003 với code để tìm chỗ lệch +20.000 (nghi ngờ EXTRA trong s-145 và f-114).
> 4. Sửa đúng spec, chạy lại `mvn test`.
