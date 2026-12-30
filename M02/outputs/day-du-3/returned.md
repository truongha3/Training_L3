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
      "thieu_gi": "Cách nhận biết khách thân thiết: tiêu chí là gì và lấy từ dữ liệu nào, vì discount(coupon, total, today) và Coupon hiện không có thông tin về khách hàng (spec cũng không cho đổi chữ ký hay sửa Coupon.java trong phạm vi brief này)."
    },
    {
      "yeu_cau": "R5",
      "thieu_gi": "Mức giảm thêm: bao nhiêu, theo phần trăm hay số tiền cố định, tính trên tổng tiền hay trên số tiền đã giảm, làm tròn thế nào."
    }
  ]
}
```
