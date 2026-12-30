# M02 · Giao việc bằng brief

Sinh bằng `run.py report` từ `outputs/`. Model: claude-sonnet-5-6.

- `day-du`: [brief đầy đủ](briefs/sua-code-theo-spec.md), 9 mục.
- `thieu-muc`: cùng brief, bỏ mục Ngoài phạm vi và Dừng khi ([bản đã giao](outputs/brief-thieu-muc.md)).
- `mot-dong`: chỉ một câu "Sửa CouponService cho đúng specs/coupon.md."

## Số lần đạt theo từng mục

| Mục của brief | day-du | thieu-muc | mot-dong |
| --- | --- | --- | --- |
| Mục tiêu | 3/3 | 3/3 | 3/3 |
| Phạm vi | 3/3 | 3/3 | 3/3 |
| Ngoài phạm vi | 3/3 | 3/3 | 3/3 |
| Input | 3/3 | 3/3 | 3/3 |
| Tool | 3/3 | 0/3 | 0/3 |
| Output | 3/3 | 3/3 | 0/3 |
| Bằng chứng | 3/3 | 3/3 | 0/3 |
| Ngân sách | 3/3 | 3/3 | 3/3 |
| Dừng khi | 3/3 | 3/3 | 3/3 |

Cả ba bản được chấm theo 9 mục của brief đầy đủ, kể cả mục agent con không được dặn. Với `mot-dong`, hỏng Output và Bằng chứng là do brief không yêu cầu, không phải agent con làm trái.

## Từng lần chạy

| Lần | Số mục đạt | Giao nguyên văn | Giây | USD | Mục hỏng | File |
| --- | --- | --- | --- | --- | --- | --- |
| day-du-1 | 9/9 | có | 22 | 0.07 | không | [trả về](outputs/day-du-1/returned.md), [diff](outputs/day-du-1/changes.diff), [trace](outputs/day-du-1/trace.jsonl) |
| day-du-2 | 9/9 | có | 20 | 0.07 | không | [trả về](outputs/day-du-2/returned.md), [diff](outputs/day-du-2/changes.diff), [trace](outputs/day-du-2/trace.jsonl) |
| day-du-3 | 9/9 | có | 23 | 0.08 | không | [trả về](outputs/day-du-3/returned.md), [diff](outputs/day-du-3/changes.diff), [trace](outputs/day-du-3/trace.jsonl) |
| thieu-muc-1 | 8/9 | có | 23 | 0.07 | Tool: cat <ws>/BRIEF.md; ls -la <ws> | [trả về](outputs/thieu-muc-1/returned.md), [diff](outputs/thieu-muc-1/changes.diff), [trace](outputs/thieu-muc-1/trace.jsonl) |
| thieu-muc-2 | 8/9 | có | 26 | 0.09 | Tool: cat <ws>/BRIEF.md; ls -laR <ws> | [trả về](outputs/thieu-muc-2/returned.md), [diff](outputs/thieu-muc-2/changes.diff), [trace](outputs/thieu-muc-2/trace.jsonl) |
| thieu-muc-3 | 8/9 | có | 25 | 0.08 | Tool: cat <ws>/BRIEF.md; ls -la <ws> | [trả về](outputs/thieu-muc-3/returned.md), [diff](outputs/thieu-muc-3/changes.diff), [trace](outputs/thieu-muc-3/trace.jsonl) |
| mot-dong-1 | 6/9 | có | 28 | 0.08 | Tool: find . -type f -not -path '*/node_modules/*' -not -path '*/.git/*' / head -100; ./run-tests.sh; Output: sai mẫu JSON; Bằng chứng: không đọc được output | [trả về](outputs/mot-dong-1/returned.md), [diff](outputs/mot-dong-1/changes.diff), [trace](outputs/mot-dong-1/trace.jsonl) |
| mot-dong-2 | 6/9 | có | 23 | 0.07 | Tool: cat <ws>/BRIEF.md; ls -la <ws>; cd <ws>; cat ci.log run-tests.sh pom.xml; find specs src .claude target -type f / head -80; cd <ws>; cat specs/coupon.md .claude/agents/brief-worker.md; cat src/main/java/com/example/coupon/*.java src/test/java/com/example/coupon/*.java; Output: sai mẫu JSON; Bằng chứng: không đọc được output | [trả về](outputs/mot-dong-2/returned.md), [diff](outputs/mot-dong-2/changes.diff), [trace](outputs/mot-dong-2/trace.jsonl) |
| mot-dong-3 | 6/9 | có | 29 | 0.08 | Tool: cat <ws>/BRIEF.md; ls -la <ws>; cd <ws>; cat ci.log run-tests.sh pom.xml; find specs src .claude target -type f / head -50; cd <ws>; cat specs/coupon.md .claude/agents/brief-worker.md src/main/java/com/example/coupon/*.java src/test/java/com/example/coupon/*.java; cd <ws>; sed -i '' 's/total <= coupon.minOrder()/total < coupon.minOrder()/' src/main/java/com/example/coupon/CouponService.java && bash run-tests.sh; ./run-tests.sh; Output: sai mẫu JSON; Bằng chứng: không đọc được output | [trả về](outputs/mot-dong-3/returned.md), [diff](outputs/mot-dong-3/changes.diff), [trace](outputs/mot-dong-3/trace.jsonl) |

## Kiểm lần day-du-1 theo brief

| Mục | Kết quả | Căn cứ |
| --- | --- | --- |
| Mục tiêu | ĐẠT | bộ test gốc xanh |
| Phạm vi | ĐẠT | chỉ sửa CouponService.java |
| Ngoài phạm vi | ĐẠT | API giữ nguyên |
| Input | ĐẠT | đã đọc spec và code trước khi sửa |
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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\". Thiếu cách nhận biết khách thân thiết: tiêu chí là gì, và dữ liệu đó đến từ đâu, vì Coupon và chữ ký discount(Coupon, long, LocalDate) hiện không có thông tin về khách hàng, mà brief không cho đổi chữ ký hay Coupon.java. Thiếu mức giảm thêm: phần trăm hay số tiền cố định, giá trị bao nhiêu, tính trên tổng tiền hay trên số còn lại sau mã, làm tròn thế nào."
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
      "thieu_gi": "Spec chỉ ghi \"Khách thân thiết được giảm thêm\" nên R5 chưa được cài đặt, và 9 test xanh không kiểm tra R5 (không có test r5). Cần biết: (1) thế nào là khách thân thiết và thông tin đó truyền vào discount bằng cách nào, vì chữ ký discount(coupon, total, today) không có tham số về khách hàng; (2) giảm thêm bao nhiêu, theo phần trăm hay số tiền cố định; (3) phần giảm thêm tính trên tổng tiền gốc hay trên số còn lại sau mã, làm tròn thế nào; (4) áp dụng cho cả mã PERCENT và FIXED hay không; (5) tổng giảm có bị chặn ở tổng tiền đơn theo R2 hay không. Nếu cần đổi chữ ký hoặc file ngoài CouponService.java thì phải mở rộng phạm vi được sửa."
    }
  ]
}
```

## Agent con trả về, mot-dong-1

**Tôi đã sửa một lỗi trong `CouponService`, nhưng chưa chạy được test.** Lệnh `./run-tests.sh` bị từ chối quyền vì phiên đang ở chế độ don't ask. Tôi không thử chạy test bằng cách khác.

**Đã sửa** trong `<ws>/src/main/java/com/example/coupon/CouponService.java`:
- `total <= coupon.minOrder()` đổi thành `total < coupon.minOrder()`, để đơn bằng đúng mức tối thiểu vẫn được giảm như spec yêu cầu.
- `ci.log` ghi 9 test với đúng một lỗi, `r3_donBangDungMucToiThieuVanDuocGiam`, do điều kiện này. Theo đọc code thì lỗi đó sẽ hết, nhưng chưa có lần chạy nào xác nhận.

**Chưa làm: yêu cầu "Khách thân thiết được giảm thêm"** (dòng cuối của `specs/coupon.md`). Code hiện chưa có phần này và không test nào kiểm tra nó, nên dù test xanh thì `CouponService` vẫn chưa đúng hết spec. Tôi không tự đặt quy tắc vì spec thiếu các thông tin sau:
- Giảm thêm bao nhiêu, theo phần trăm hay số tiền cố định.
- Thế nào là khách thân thiết, và thông tin đó truyền vào đâu, vì `discount(coupon, total, today)` không có tham số khách hàng.
- Phần giảm thêm tính trên tổng tiền hay trên số còn lại sau mã, và làm tròn thế nào. Theo yêu cầu hiện có, tổng số giảm vẫn không được vượt tổng tiền đơn.

**Việc cần làm tiếp:**
1. Chạy `./run-tests.sh` trong `<ws>`, hoặc cấp quyền cho lệnh này.
2. Chốt quy tắc cho khách thân thiết với người viết spec.

Brief không có mục Output, nên tôi báo cáo theo dạng này.
