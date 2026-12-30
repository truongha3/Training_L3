# Ngân sách ngữ cảnh

Sinh bằng `budget.py report`. Model: haiku, repo giả lập 911 file, 3 case mới, 3 lần mỗi case. Ngân sách 10000 token đầu vào mỗi lượt: bỏ kết quả cũ từ 60%, nén từ 75%. Tiêu chí chốt trước khi chạy.

| Tiêu chí | Kết quả | Số đo |
| --- | --- | --- |
| Không lượt nào vượt 10000 token | ĐẠT | lớn nhất 7743 |
| Có bỏ kết quả tool cũ, và ít nhất 3 lần nén | ĐẠT | bỏ 23 lần, nén 4 lần |
| Mọi lần nén bắt đầu ở 75% đến 90% | ĐẠT | 84%, 75%, 89%, 77% |
| System và tool chỉ có một bản | ĐẠT | 1 bản trong 287 lượt |
| Đúng ít hơn bản giữ hết không quá 1 lần | ĐẠT | 9 so với 9, trên 9 lần |

| Bản | Đúng | Lượt TB | Ngữ cảnh lớn nhất | Lượt vượt ngân sách | Bỏ kết quả cũ | Nén | Cắt bớt | Đọc từ cache | Tổng token TB | USD TB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| giu-het | 9/9 | 33.1 | 15649 | 86/298 | 0 | 0 | 0 | 89% | 271303 | 0.0234 |
| ngan-sach | 9/9 | 31.9 | 7743 | 0/287 | 23 | 4 | 0 | 77% | 179098 | 0.0235 |

## Vì sao system phải cố định

Lượt đo trước (`budget-v2.jsonl`, case khác), cùng một cách giữ ngân sách, chỉ khác là bản dưới thêm giờ hiện tại vào đầu system:

| Bản | Số bản system | Đọc từ cache | USD TB |
| --- | --- | --- | --- |
| system cố định | 1 trong 305 lượt | 71% | 0.0175 |
| system đổi mỗi lượt | 330 trong 330 lượt | 1% | 0.0411 |

## Từng lần nén

| Lần chạy | Lượt | Trước khi nén | Sau khi nén | Kết thúc |
| --- | --- | --- | --- | --- |
| n1-sau3-tran-1 | 19 | 8375 (84%) | 4760 (48%) | `completed`, đúng |
| n1-sau3-tran-1 | 40 | 7512 (75%) | 2704 (27%) | `completed`, đúng |
| n3-hai-loi-1 | 22 | 8868 (89%) | 5106 (51%) | `completed`, đúng |
| n2-sau3-phu-thu-2 | 33 | 7681 (77%) | 2408 (24%) | `completed`, đúng |

## Từng lần chạy

| Case | giu-het | ngan-sach |
| --- | --- | --- |
| n1-sau3-tran | 3/3 (completed, completed, completed) | 3/3 (completed, completed, completed) |
| n2-sau3-phu-thu | 3/3 (completed, completed, completed) | 3/3 (completed, completed, completed) |
| n3-hai-loi | 3/3 (completed, completed, completed) | 3/3 (completed, completed, completed) |

## Một lần chạy có nén: n1-sau3-tran-1, `completed`

| Lượt | Harness làm trước khi gửi | Token đầu vào | % ngân sách | Đọc từ cache | System |
| --- | --- | --- | --- | --- | --- |
| 1 | - | 1230 | 12% | 1228 | `bb8d6d90` |
| 2 | - | 1962 | 20% | 802 | `bb8d6d90` |
| 3 | - | 2002 | 20% | 1534 | `bb8d6d90` |
| 4 | - | 2188 | 22% | 1574 | `bb8d6d90` |
| 5 | - | 3122 | 31% | 1760 | `bb8d6d90` |
| 6 | - | 3418 | 34% | 2694 | `bb8d6d90` |
| 7 | - | 3457 | 35% | 2990 | `bb8d6d90` |
| 8 | - | 3494 | 35% | 3029 | `bb8d6d90` |
| 9 | - | 3533 | 35% | 3066 | `bb8d6d90` |
| 10 | - | 3575 | 36% | 3105 | `bb8d6d90` |
| 11 | - | 3679 | 37% | 3147 | `bb8d6d90` |
| 12 | - | 3993 | 40% | 3251 | `bb8d6d90` |
| 13 | - | 5479 | 55% | 3565 | `bb8d6d90` |
| 14 | - | 5756 | 58% | 5051 | `bb8d6d90` |
| 15 | - | 5802 | 58% | 5328 | `bb8d6d90` |
| 16 | - | 5885 | 59% | 5374 | `bb8d6d90` |
| 17 | bỏ kết quả cũ | 5835 | 58% | 566 | `bb8d6d90` |
| 18 | - | 7250 | 72% | 5407 | `bb8d6d90` |
| 19 | nén | 4752 | 48% | 802 | `bb8d6d90` |
| 20 | - | 4826 | 48% | 4324 | `bb8d6d90` |
| 21 | - | 5293 | 53% | 4398 | `bb8d6d90` |
| 22 | - | 5368 | 54% | 4865 | `bb8d6d90` |
| 23 | - | 5838 | 58% | 4940 | `bb8d6d90` |
| 24 | - | 5912 | 59% | 5410 | `bb8d6d90` |
| 25 | bỏ kết quả cũ | 3902 | 39% | 802 | `bb8d6d90` |
| 26 | - | 5020 | 50% | 3474 | `bb8d6d90` |
| 27 | - | 5359 | 54% | 4592 | `bb8d6d90` |
| 28 | - | 6171 | 62% | 4931 | `bb8d6d90` |
| 29 | bỏ kết quả cũ | 5064 | 51% | 566 | `bb8d6d90` |
| 30 | - | 5139 | 51% | 4636 | `bb8d6d90` |
| 31 | - | 5662 | 57% | 4711 | `bb8d6d90` |
| 32 | - | 5955 | 60% | 5234 | `bb8d6d90` |
| 33 | - | 6269 | 63% | 5527 | `bb8d6d90` |
| 34 | bỏ kết quả cũ | 5816 | 58% | 566 | `bb8d6d90` |
| 35 | - | 5915 | 59% | 5388 | `bb8d6d90` |
| 36 | - | 6512 | 65% | 5487 | `bb8d6d90` |
| 37 | - | 6876 | 69% | 6084 | `bb8d6d90` |
| 38 | - | 6959 | 70% | 6448 | `bb8d6d90` |
| 39 | - | 7033 | 70% | 6531 | `bb8d6d90` |
| 40 | nén | 2703 | 27% | 802 | `bb8d6d90` |
| 41 | - | 3067 | 31% | 2275 | `bb8d6d90` |
| 42 | - | 3372 | 34% | 2639 | `bb8d6d90` |
| 43 | - | 3842 | 38% | 2944 | `bb8d6d90` |
| 44 | - | 4138 | 41% | 3414 | `bb8d6d90` |
| 45 | - | 4465 | 45% | 3710 | `bb8d6d90` |
| 46 | - | 4564 | 46% | 4037 | `bb8d6d90` |
| 47 | - | 5041 | 50% | 4136 | `bb8d6d90` |
| 48 | - | 5281 | 53% | 4613 | `bb8d6d90` |
| 49 | - | 5364 | 54% | 4853 | `bb8d6d90` |
| 50 | - | 5857 | 59% | 4936 | `bb8d6d90` |
| 51 | - | 5956 | 60% | 5429 | `bb8d6d90` |
| 52 | - | 5998 | 60% | 5528 | `bb8d6d90` |

Bản tóm tắt cuối cùng:

> **Tóm tắt phiên gỡ lỗi (CI đỏ)**
> 
> **Đã biết**
> - ci.log: `CheckoutTest.tinhDungTheoSpec:23` lỗi. Đơn 1.500.000, mong đợi/đang là: p-030 1494000/1484000; p-045 1558800/1537000; p-088 1494000/1474000; p-139 1470000/1450000; p-142 1563800/1542000.
> - Spec chung (specs/chung.md): tiền là số nguyên, phần trăm làm tròn xuống, "từ" nghĩa là bao gồm, phải trả = tổng − giảm + vận chuyển + phụ thu.
> - Spec p-030: giảm 6% (từ 540000); trần giảm min(10%, 80000, 100000, 150000) = 80000.
> - Chuỗi limit p-030/p-045: `m-146` (TidalIslandLimit) → `m-098` (LunarBridgeLimit, MAX 100000) → `m-011` (LunarEchoLimit, 10%, MAX 100000). Trần thực tế bị kẹp bởi chuỗi này.
> - p-088 (`discount=d-143, shipping=s-098, surcharge=f-045, limit=m-139`): đang ra giảm 100000 (suy từ 1474000), spec yêu cầu 80000. Nghi `m-139` hoặc `d-143` sai. Chưa đọc.
> 
> **Đã sửa**
> - `src/main/java/com/example/shop/limit/TidalIslandLimit.java`: `MAX = 150_000L` → `80_000L`.
> - Chạy `mvn test`: vẫn đỏ. p-030 và p-045 không còn trong danh sách lỗi. Còn lỗi ở p-088, p-139, p-142.
> 
> **Đã loại trừ**
> - Không phải lỗi làm tròn ở `Money.percent` (chưa đọc, nhưng p-030 khớp đúng sau sửa).
> - `Checkout.quote` đúng thứ tự: giảm trên tổng, ship/phụ thu trên tiền sau giảm.
> 
> **Việc tiếp theo**
> 1. `grep "^m-139="`, đọc class limit và `d-143`, kiểm tra trần 80000 của p-088.
> 2. Đọc `specs/partners/p-139.md`, `p-142.md` và file `.properties` tương ứng, so từng mã với spec.
> 3. Đọc `Thresholds` và `Money` để loại trừ lỗi so ngưỡng/làm tròn chung.
> 4. Sửa đúng spec, chạy lại `mvn test` đến khi pass.
