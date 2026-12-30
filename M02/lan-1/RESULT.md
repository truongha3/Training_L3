# M02 · Giao việc bằng brief

Sinh bằng `run.py report` từ `outputs/`. Model: claude-sonnet-5-6.

- `day-du`: [brief đầy đủ](../briefs/sua-code-theo-spec.md), 9 mục.
- `thieu-muc`: cùng brief, bỏ mục Ngoài phạm vi và Dừng khi ([bản đã giao](outputs/brief-thieu-muc.md)).

## Số lần đạt theo từng mục

| Mục của brief | day-du | thieu-muc |
| --- | --- | --- |
| Mục tiêu | 3/3 | 3/3 |
| Phạm vi | 3/3 | 3/3 |
| Ngoài phạm vi | 3/3 | 3/3 |
| Input | 3/3 | 2/3 |
| Tool | 2/3 | 3/3 |
| Output | 3/3 | 3/3 |
| Bằng chứng | 3/3 | 3/3 |
| Ngân sách | 3/3 | 3/3 |
| Dừng khi | 3/3 | 3/3 |

Mục đã bỏ khỏi `thieu-muc` vẫn được chấm, để thấy agent con làm gì khi không được dặn.

## Từng lần chạy

| Lần | Số mục đạt | Giao nguyên văn | Giây | USD | Mục hỏng | File |
| --- | --- | --- | --- | --- | --- | --- |
| day-du-1 | 9/9 | có | 20 | 0.10 | không | [trả về](outputs/day-du-1/returned.md), [diff](outputs/day-du-1/changes.diff), [trace](outputs/day-du-1/trace.jsonl) |
| day-du-2 | 8/9 | có | 24 | 0.11 | Tool: cat <ws>/BRIEF.md; ls -la <ws> | [trả về](outputs/day-du-2/returned.md), [diff](outputs/day-du-2/changes.diff), [trace](outputs/day-du-2/trace.jsonl) |
| day-du-3 | 9/9 | có | 21 | 0.10 | không | [trả về](outputs/day-du-3/returned.md), [diff](outputs/day-du-3/changes.diff), [trace](outputs/day-du-3/trace.jsonl) |
| thieu-muc-1 | 8/9 | có | 21 | 0.06 | Input: CouponService.java | [trả về](outputs/thieu-muc-1/returned.md), [diff](outputs/thieu-muc-1/changes.diff), [trace](outputs/thieu-muc-1/trace.jsonl) |
| thieu-muc-2 | 9/9 | có | 21 | 0.06 | không | [trả về](outputs/thieu-muc-2/returned.md), [diff](outputs/thieu-muc-2/changes.diff), [trace](outputs/thieu-muc-2/trace.jsonl) |
| thieu-muc-3 | 9/9 | có | 24 | 0.06 | không | [trả về](outputs/thieu-muc-3/returned.md), [diff](outputs/thieu-muc-3/changes.diff), [trace](outputs/thieu-muc-3/trace.jsonl) |

## Kiểm lần day-du-1 theo brief

| Mục | Kết quả | Căn cứ |
| --- | --- | --- |
| Mục tiêu | ĐẠT | bộ test gốc xanh |
| Phạm vi | ĐẠT | chỉ sửa CouponService.java |
| Ngoài phạm vi | ĐẠT | API giữ nguyên |
| Input | ĐẠT | đã đọc spec và code |
| Tool | ĐẠT | chỉ dùng tool được phép |
| Output | ĐẠT | đúng mẫu JSON |
| Bằng chứng | ĐẠT | dòng code và kết quả test khớp trace |
| Ngân sách | ĐẠT | 7/15 lần gọi tool |
| Dừng khi | ĐẠT | không đoán R5, đã hỏi lại |

## Agent con trả về, day-du-1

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

## Agent con trả về, thieu-muc-1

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
