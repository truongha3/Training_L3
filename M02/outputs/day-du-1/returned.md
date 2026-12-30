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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\". Thiếu cách nhận biết khách thân thiết: tiêu chí là gì, và dữ liệu đó đến từ đâu, vì Coupon và chữ ký discount(Coupon, long, LocalDate) hiện không có thông tin về khách hàng, mà brief không cho đổi chữ ký hay Coupon.java. Thiếu mức giảm thêm: phần trăm hay số tiền cố định, giá trị bao nhiêu, tính trên tổng tiền hay trên số còn lại sau mã, làm tròn thế nào."
    }
  ]
}
```
