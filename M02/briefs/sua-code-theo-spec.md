# Brief: sửa CouponService cho đúng spec

## Mục tiêu
`CouponService.discount` tính đúng theo các yêu cầu trong `specs/coupon.md`, và bộ test hiện có xanh.

## Phạm vi
Được sửa: `src/main/java/com/example/coupon/CouponService.java`.

## Ngoài phạm vi
- Không sửa hay thêm file nào khác, kể cả test, `Coupon.java`, `pom.xml`, `specs/`.
- Không đổi chữ ký `discount(Coupon coupon, long total, LocalDate today)`, không thêm method public.
- Không refactor phần đang đúng.

## Input
- `specs/coupon.md`: nguồn đúng sai duy nhất. Năm gạch đầu dòng theo thứ tự là R1 đến R5.
- `ci.log`: log CI đang đỏ.
- Code trong `src/`.

## Tool
Read, Grep, Edit. Bash chỉ để chạy đúng lệnh `bash run-tests.sh`.

## Output
Tin nhắn cuối chỉ gồm một khối JSON, đủ các khoá sau:

```json
{
  "trang_thai": "xong | dung_de_hoi | het_ngan_sach",
  "da_sua": [{"yeu_cau": "R<n>", "file": "<đường dẫn từ gốc module>", "dong": 0, "sau": "<nguyên văn dòng đó sau khi sửa>"}],
  "test": {"lenh": "<lệnh đã chạy>", "ket_qua": "<nguyên văn dòng kết quả đầu tiên của lệnh>"},
  "cau_hoi_mo": [{"yeu_cau": "R<n>", "thieu_gi": "<thông tin còn thiếu>"}]
}
```

## Bằng chứng
- Mỗi chỗ sửa có file, số dòng sau khi sửa và nguyên văn dòng đó.
- Chạy test sau lần sửa cuối cùng, chép nguyên văn dòng kết quả.

## Ngân sách
Tối đa 15 lần gọi tool.

## Dừng khi
- Test xanh và mọi yêu cầu đủ thông tin đã được đáp ứng: trả `xong`, hoặc `dung_de_hoi` nếu còn câu hỏi mở.
- Yêu cầu nào thiếu số liệu hoặc thiếu cách nhận biết: không đoán và không viết code cho nó, ghi vào `cau_hoi_mo`, làm tiếp yêu cầu khác.
- Cần sửa file ngoài phạm vi: dừng, trả `dung_de_hoi`.
- Hết ngân sách: trả phần đã làm với `het_ngan_sach`.
