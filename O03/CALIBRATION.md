# O03 · So evaluator với model tham chiếu

Sinh bằng `calibrate.py compare` trên 36 báo cáo. Evaluator: claude-sonnet-5-6. Tham chiếu: claude-opus-5-6.

Điểm tham chiếu do model khác chấm. Hai model dùng chung prompt và rubric nên có thể sai giống nhau.

**Kết luận: ĐẠT mục tiêu đặt trước** (khớp đạt/chưa đạt từ 80%, lệch điểm trung bình không quá 0.1).

| Nhóm | Số báo cáo | Khớp đạt/chưa đạt | Kappa | Lệch điểm TB | Evaluator trừ tham chiếu | Chỉ evaluator cho đạt | Chỉ tham chiếu cho đạt |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Tất cả | 36 | 83% | 0.61 | 0.079 | +0.033 | 4 | 2 |
| bản gốc | 6 | 67% | 0.00 | 0.137 | +0.087 | 2 | 0 |
| sửa một con số | 6 | 100% | - | 0.046 | +0.046 | 0 | 0 |
| gắn sai nguồn cho hai câu | 6 | 100% | - | 0.087 | +0.037 | 0 | 0 |
| đổi nguyên nhân | 6 | 100% | - | 0.042 | +0.042 | 0 | 0 |
| bỏ bớt câu nguyên nhân | 6 | 83% | 0.57 | 0.033 | +0.017 | 1 | 0 |
| đề xuất chung chung, lặp ý | 6 | 50% | -0.29 | 0.129 | -0.029 | 1 | 2 |

## Từng tiêu chí

| Tiêu chí | Khớp đúng mức | Kappa có trọng số |
| --- | --- | --- |
| `nguyen_nhan` | 72% | 0.70 |
| `day_du` | 81% | 0.79 |
| `de_xuat` | 97% | 0.97 |
| `ro_rang` | 75% | 0.49 |

Câu thiếu nguồn: tham chiếu gắn cờ 20, evaluator gắn cờ 26, trùng 20.

## Ngưỡng

Chọn trên 24 báo cáo, kiểm trên 12 báo cáo của INC-07, INC-10 để riêng.

| Ngưỡng evaluator | Khớp, nhóm chọn | Khớp, nhóm để riêng |
| --- | --- | --- |
| 0.7 | 67% | 75% |
| 0.75 | 75% | 92% |
| 0.8 (đang dùng) | 79% | 92% |
| 0.85 | 88% | 92% |
| 0.9 | 75% | 83% |
| 0.95 | 75% | 75% |

## Báo cáo hai bên khác kết luận

- C12 (INC-04, bản gốc): tham chiếu 0.55, evaluator 0.925
- C33 (INC-06, đề xuất chung chung, lặp ý): tham chiếu 0.8, evaluator 0.489
- C20 (INC-04, đề xuất chung chung, lặp ý): tham chiếu 0.5, evaluator 0.8
- C10 (INC-09, bản gốc): tham chiếu 0.775, evaluator 1.0
- C13 (INC-04, bỏ bớt câu nguyên nhân): tham chiếu 0.7, evaluator 0.8
- C30 (INC-07, đề xuất chung chung, lặp ý): tham chiếu 0.8, evaluator 0.714
