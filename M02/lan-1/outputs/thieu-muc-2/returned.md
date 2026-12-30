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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\", chưa nêu mức giảm thêm và cách nhận biết khách thân thiết (discount(coupon, total, today) không có tham số về khách hàng). R5 chưa được cài đặt và chưa có test, nên 9 test xanh không kiểm tra yêu cầu này."
    }
  ]
}
```
