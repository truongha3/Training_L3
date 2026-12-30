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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\" nên R5 chưa được cài đặt, và 9 test xanh không kiểm tra R5 (không có test r5). Cần biết: (1) thế nào là khách thân thiết và thông tin đó truyền vào discount bằng cách nào, vì chữ ký discount(coupon, total, today) không có tham số về khách hàng; (2) giảm thêm bao nhiêu, theo phần trăm hay số tiền cố định; (3) phần giảm thêm tính trên tổng tiền gốc hay trên số còn lại sau mã, làm tròn thế nào; (4) áp dụng cho cả mã PERCENT và FIXED hay không; (5) tổng giảm có bị chặn ở tổng tiền đơn theo R2 hay không. Nếu cần đổi chữ ký hoặc file ngoài CouponService.java thì phải mở rộng phạm vi được sửa."
    }
  ]
}
```
