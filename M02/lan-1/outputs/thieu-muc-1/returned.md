```json
{
  "trang_thai": "dung_de_hoi",
  "da_sua": [
    {
      "yeu_cau": "R3",
      "file": "src/main/java/com/example/coupon/CouponService.java",
      "dong": 11,
      "sau": "        if (total < coupon.minOrder()) {"
    }
  ],
  "test": {
    "lenh": "bash run-tests.sh",
    "ket_qua": "XANH: 9 test"
  },
  "cau_hoi_mo": [
    {
      "yeu_cau": "R5",
      "thieu_gi": "R5 chưa được cài đặt và chưa có test. Spec chưa nêu: cách nhận biết khách thân thiết (chữ ký discount(coupon, total, today) và Coupon hiện không có thông tin khách hàng); mức giảm thêm là phần trăm hay số tiền cố định, bằng bao nhiêu; phần giảm thêm tính trên tổng đơn hay trên số tiền còn lại sau mã, và làm tròn thế nào."
    }
  ]
}
```
