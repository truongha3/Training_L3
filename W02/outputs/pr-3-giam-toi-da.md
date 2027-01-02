# Kết quả kiểm PR: pr-3-giam-toi-da

**Kết luận: `block`**

## Vấn đề

1. **Test khongVuotMucGiamToiDa không chạm trần maxDiscount** (high × certain = 9 điểm, nhánh test)
   - Chấm: CouponServiceTest.java dòng 22: 10% của 400_000 là 40_000, nhỏ hơn maxDiscount 50_000, nên Math.min với coupon.maxDiscount() không ảnh hưởng kết quả. Nếu bỏ phần chặn trần ở CouponService.java dòng 15, test vẫn xanh. Test còn lại tính số tiền giảm (dòng 17) cho 20_000, cũng dưới trần. Test mang tên luật chính của PR nhưng không thể phát hiện khi luật đó bị làm sai. Code ở dòng 15 hiện vẫn đúng.
   - T1 `CouponServiceTest.java:22` (tự khai high): Test khongVuotMucGiamToiDa không bao giờ chạm trần: 10% của 400_000 là 40_000, nhỏ hơn maxDiscount 50_000. Nếu bỏ Math.min với coupon.maxDiscount() trong discount(), test vẫn xanh. Không test nào khác trong file chạm trần, nên yêu cầu chính của PR không được giữ. Cách sửa: Dùng đơn có số giảm theo phần trăm vượt trần, ví dụ total = 600_000 (10% = 60_000) và kỳ vọng 50_000.
2. **Thiếu test cho đơn bằng đúng mức tối thiểu** (medium × certain = 6 điểm, nhánh test)
   - Chấm: PR sửa `<=` thành `<` ở CouponService.java dòng 11, nhưng các test chỉ dùng total 50_000, 200_000 và 400_000 với minOrder 100_000. Không test nào có total == 100_000, nên đổi lại thành `<=` thì mọi test vẫn xanh. Code hiện đúng yêu cầu nhưng chưa có test giữ. Test donDuoiMucToiThieu_biTuChoi vẫn kiểm đúng tên của nó, chỉ là không kiểm biên.
   - T2 `CouponServiceTest.java:28` (tự khai medium): Không có test cho total == minOrder, đúng lỗi mà PR sửa. Các test dùng total 50_000, 200_000 và 400_000 với minOrder 100_000, nên nếu đổi `<` trở lại `<=` thì không test nào đỏ. Cách sửa: Thêm test discount(coupon, 100_000, HET_HAN) kỳ vọng 10_000. Có thể thêm total = 99_999 kỳ vọng bị từ chối để giữ cả hai phía của biên.

## Mâu thuẫn giữa hai bên

Không có.
