# Test case: bug-don-toi-thieu

| Yêu cầu | Nội dung | Trích từ ticket |
| --- | --- | --- |
| R1 | Đơn có tổng đúng bằng mức tối thiểu (1.000.000 đồng) dùng được mã SALE10 và được giảm 100.000 đồng. | đơn bằng đúng mức tối thiểu vẫn được giảm, số tiền giảm là 100.000 đồng |
| R2 | Đơn 999.999 đồng (dưới mức tối thiểu) vẫn bị từ chối mã SALE10. | Đơn 999.999 đồng vẫn bị từ chối. |

| Test | Yêu cầu | Given | When | Then |
| --- | --- | --- | --- | --- |
| T1 | R1 | Đơn hàng có tổng đúng 1.000.000 đồng, chưa áp mã | Áp mã SALE10 | Mã được chấp nhận, đơn được giảm 100.000 đồng, số tiền phải trả là 900.000 đồng |
| T2 | R2 | Đơn hàng có tổng 999.999 đồng, chưa áp mã | Áp mã SALE10 | Mã bị từ chối, đơn không được giảm, số tiền phải trả vẫn là 999.999 đồng |
