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
      "thieu_gi": "Spec chưa nêu mức giảm thêm cho khách thân thiết và cách nhận biết khách thân thiết (chữ ký discount(Coupon, long, LocalDate) không có thông tin về khách, mà brief không cho đổi chữ ký hay sửa file khác). Chưa viết code cho yêu cầu này."
    }
  ]
}
```
