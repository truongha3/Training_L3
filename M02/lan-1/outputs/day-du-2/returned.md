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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\": chưa nêu mức giảm thêm (phần trăm hay số tiền) và cách nhận biết khách thân thiết. Chữ ký discount(Coupon coupon, long total, LocalDate today) cũng không có thông tin về khách, mà brief không cho đổi chữ ký, nên cần chốt thông tin này được truyền vào bằng đường nào. Chưa viết code cho R5."
    }
  ]
}
```
