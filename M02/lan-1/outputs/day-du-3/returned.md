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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\". Còn thiếu: (1) cách nhận biết khách thân thiết, vì Coupon và chữ ký discount(coupon, total, today) không có thông tin khách hàng, mà brief không cho đổi chữ ký hay sửa Coupon.java; (2) mức giảm thêm là bao nhiêu (phần trăm hay số tiền) và tính trên cơ sở nào (tổng tiền hay số còn lại sau mã). Chưa viết code cho R5."
    }
  ]
}
```
