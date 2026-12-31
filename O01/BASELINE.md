# Supervisor so với một agent

Sinh bằng `baseline.py report` từ `baseline/`. Model: claude-sonnet-5-6. 10 sự cố giả lập của O01, mỗi bên 3 lần. Luật thắng thua chốt trước khi chạy, ghi ở đầu script.

| | Một agent | Supervisor |
| --- | --- | --- |
| Đúng | 30/30 | 29/30 |
| Đúng, nhóm "Một nguồn là đủ" | 15/15 | 15/15 |
| Đúng, nhóm "Cần ghép nhiều nguồn" | 12/12 | 11/12 |
| Đúng, nhóm "Không đủ bằng chứng" | 3/3 | 3/3 |
| Kết luận sai | 0 | 0 |
| Chưa kết luận, trong khi có đáp án | 0 | 1 |
| Lỗi | 0 | 0 |
| Token trung bình mỗi ca, gồm cache | 17220 | 56621 |
| USD tổng | 0.82 | 3.56 |
| Giây trung bình mỗi ca | 13.7 | 31.2 |
| Lần gọi không có số token (timeout, lỗi) | 0 | 0 |

**Theo luật đã chốt: supervisor NGANG NHAU** so với một agent (lệch -1 trên 30 lần, ngưỡng 3). Supervisor tốn gấp 3.3 lần token và 4.3 lần tiền.

| Sự cố | Nhóm | Đáp án | Một agent | Supervisor |
| --- | --- | --- | --- | --- |
| INC-01 | Một nguồn là đủ | `loi_code_null` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-02 | Một nguồn là đủ | `thieu_index` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-03 | Cần ghép nhiều nguồn | `pool_qua_nho` | đúng, đúng, đúng | đúng, đúng, chưa kết luận |
| INC-04 | Cần ghép nhiều nguồn | `ro_ri_ket_noi` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-05 | Một nguồn là đủ | `sai_dia_chi_dich_vu` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-06 | Cần ghép nhiều nguồn | `timeout_qua_ngan` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-07 | Cần ghép nhiều nguồn | `replica_tre` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-08 | Một nguồn là đủ | `doi_tac_gioi_han` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-09 | Một nguồn là đủ | `cache_giu_ban_cu` | đúng, đúng, đúng | đúng, đúng, đúng |
| INC-10 | Không đủ bằng chứng | `khong_du_bang_chung` | đúng, đúng, đúng | đúng, đúng, đúng |
