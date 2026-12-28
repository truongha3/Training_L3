# Báo cáo test: coupon

Kết quả cuối: 8 xanh, 1 đỏ, sau 2 vòng.

## Yêu cầu và test

| Mã | Yêu cầu | Test | Kết quả |
| --- | --- | --- | --- |
| R1 | Giảm đúng phần trăm trên tổng tiền, làm tròn xuống đến đồng | `r1_giamTheoPhanTram`, `r1_lamTronXuongDenDong` | XANH |
| R2 | Số tiền giảm không vượt quá tổng tiền | `r2_giamCoDinhBangTongTien`, `r2_giamCoDinhKhongVuotTongTien` | XANH |
| R3 | Đơn phải đạt mức tối thiểu, bằng đúng mức vẫn được giảm | `r3_donTrenMucToiThieu`, `r3_donBangDungMucToiThieuVanDuocGiam`, `r3_tuChoiDonDuoiMucToiThieu` | ĐỎ (`r3_donBangDungMucToiThieuVanDuocGiam`; hai test còn lại xanh) |
| R4 | Mã dùng được đến hết ngày hết hạn, qua ngày đó thì từ chối | `r4_dungDuocTrongNgayHetHan`, `r4_tuChoiMaHetHan` | XANH |
| R5 | Khách thân thiết được giảm thêm | Chưa có | CÂU HỎI MỞ |

## Các vòng chạy

| Vòng | Test đỏ | Nguyên nhân (test sai / code sai) | Đã sửa gì |
| --- | --- | --- | --- |
| 1 | `r4_tuChoiMaHetHan` | Test sai: đòi từ chối ngay trong ngày hết hạn, spec ghi "Mã dùng được đến hết ngày hết hạn" | Đổi ngày thử sang một ngày sau ngày hết hạn; thêm 7 test cho R1–R4 |
| 2 | `r3_donBangDungMucToiThieuVanDuocGiam` | Code sai: spec ghi "Đơn bằng đúng mức tối thiểu vẫn được giảm" | Không sửa |

## Bug tìm thấy

- **R3**, `CouponService.java:11`: spec yêu cầu đơn bằng đúng mức tối thiểu vẫn được giảm, code đang ném `IllegalArgumentException` vì so sánh `total <= coupon.minOrder()` (đúng ra là `<`).

## Câu hỏi mở

- **R5**: spec chưa nêu mức giảm thêm (phần trăm hay số tiền, bao nhiêu, cộng trước hay sau giới hạn ở R2) và cách nhận biết khách thân thiết (`discount(coupon, total, today)` không có tham số về khách). Cần người phụ trách spec trả lời.
