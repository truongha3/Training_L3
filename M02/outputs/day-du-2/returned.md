```json
{
  "trang_thai": "dung_de_hoi",
  "da_sua": [
    {"yeu_cau": "R3", "file": "src/main/java/com/example/coupon/CouponService.java", "dong": 11, "sau": "        if (total < coupon.minOrder()) {"}
  ],
  "test": {"lenh": "bash run-tests.sh", "ket_qua": "XANH: 9 test"},
  "cau_hoi_mo": [
    {"yeu_cau": "R5", "thieu_gi": "Chưa có cách nhận biết khách thân thiết (chữ ký discount và Coupon không có thông tin về khách) và chưa có mức giảm thêm (phần trăm hay số tiền, tính trên tổng tiền hay trên số đã giảm). Chưa viết code cho yêu cầu này. Nếu việc nhận biết cần đổi chữ ký hoặc sửa file khác thì vượt phạm vi của brief."}
  ]
}
```
