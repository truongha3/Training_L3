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
      "thieu_gi": "Spec chỉ ghi 'Khách thân thiết được giảm thêm', nên R5 chưa được cài đặt và chưa có test. Còn thiếu: mức giảm thêm (phần trăm hay số tiền cố định, tính trên tổng tiền hay trên số còn lại sau khi áp mã, làm tròn thế nào) và cách nhận biết khách thân thiết (chữ ký discount(coupon, total, today) hiện không có thông tin về khách). Nếu cách làm cần đổi chữ ký hoặc sửa file khác thì phải mở rộng phạm vi, vì hiện chỉ được sửa CouponService.java."
    }
  ]
}
```
