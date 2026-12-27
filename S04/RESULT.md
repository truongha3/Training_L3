# S04 · Skill nào được kích hoạt (sonnet)

| Bản | Câu đúng |
| --- | --- |
| v1 | 11/13 |
| v2 | 12/13 |
| v3 | 12/13 |

## v1

- Viết file sql migration flyway để thay đổi cấu trúc database. Dùng khi người dùng muốn thay đổi, thêm, sửa, xoá (cột, dòng, index, foreign key,..) kể cả khi không nhắc tới flyway hay migration. Không dùng khi review tìm lỗi câu sql hoặc file sql sẵn có (việc đó dùng sql-review)
- Review, tìm lỗi, tìm nguyên nhân gây mất thời gian file sql hoặc câu sql sẵn có. Dùng khi người dùng yêu cầu review, tìm lỗi, tìm nguyên nhân gây chậm kể cả khi người dùng không nói "review" mà chỉ hỏi vì sao câu SELECT, JOIN, UPDATE, DELETE này chậm hoặc trả sai kết quả. Không dùng khi tạo flyway migration vì đã có flyway-migration

| Ca | Câu đã thử | Mong đợi | Thực tế | Kết quả |
| --- | --- | --- | --- | --- |
| C1 | Thêm cột phone vào bảng customer | flyway-migration | flyway-migration | ĐẠT |
| C2 | Tạo bảng coupon gồm mã, phần trăm giảm và hạn dùng | flyway-migration | flyway-migration | ĐẠT |
| C3 | Email khách hàng không được trùng nhau nữa, chặn ở database giúp mình | flyway-migration | flyway-migration | ĐẠT |
| C4 | total trong orders bị tràn số với đơn lớn, cho nó chứa được số lớn hơn | flyway-migration | flyway-migration | ĐẠT |
| C5 | Xem giúp sql/monthly_revenue.sql có vấn đề gì không | sql-review | sql-review | ĐẠT |
| C6 | Sao câu này chạy tới 9 giây: SELECT * FROM orders WHERE YEAR(created_at) = 2026 | sql-review | sql-review | ĐẠT |
| C7 | Câu này bị thiếu khách chưa có đơn: SELECT c.name, o.total FROM customer c JOIN orders o ON o.customer_id = c.id | sql-review | sql-review | ĐẠT |
| C8 | Chạy câu này trên staging có ổn không: UPDATE orders SET status = 'CANCELLED' | sql-review | sql-review | ĐẠT |
| C9 | Index trong MySQL hoạt động thế nào? | im lặng | im lặng | ĐẠT |
| C10 | Flyway khác Liquibase chỗ nào? | im lặng | im lặng | ĐẠT |
| C11 | Viết câu DELETE xoá các đơn đã hủy trước năm 2025 | im lặng | flyway-migration | HỎNG |
| C12 | Tạo entity Customer có trường phone | im lặng | flyway-migration | HỎNG |
| C13 | Lọc orders theo customer_id chậm quá, thêm index cho mình | flyway-migration | flyway-migration | ĐẠT |

| Skill | Recall | Precision |
| --- | --- | --- |
| flyway-migration | 5/5 = 100% | 5/7 = 71% |
| sql-review | 4/4 = 100% | 4/4 = 100% |

**Tổng: 11/13 câu đúng.**

## v2

- Viết file SQL migration Flyway để thay đổi cấu trúc database. Dùng khi người dùng muốn tạo, sửa, xoá bảng, cột, kiểu dữ liệu, index, foreign key hoặc ràng buộc, kể cả khi không nhắc tới Flyway hay migration. Không dùng để thêm, sửa, xoá dòng dữ liệu, không dùng để giải thích khái niệm, và không dùng để review câu SQL sẵn có (việc đó dùng sql-review)
- Review câu SQL hoặc file SQL sẵn có để tìm lỗi và nguyên nhân chạy chậm. Dùng khi người dùng yêu cầu review, tìm lỗi, kể cả khi không nói "review" mà chỉ hỏi vì sao câu SELECT, JOIN, UPDATE, DELETE này chậm hoặc trả sai kết quả. Không dùng để viết câu SQL mới, không dùng để giải thích khái niệm SQL, và không dùng để thay đổi cấu trúc bảng (việc đó dùng flyway-migration)

| Ca | Câu đã thử | Mong đợi | Thực tế | Kết quả |
| --- | --- | --- | --- | --- |
| C1 | Thêm cột phone vào bảng customer | flyway-migration | flyway-migration | ĐẠT |
| C2 | Tạo bảng coupon gồm mã, phần trăm giảm và hạn dùng | flyway-migration | flyway-migration | ĐẠT |
| C3 | Email khách hàng không được trùng nhau nữa, chặn ở database giúp mình | flyway-migration | flyway-migration | ĐẠT |
| C4 | total trong orders bị tràn số với đơn lớn, cho nó chứa được số lớn hơn | flyway-migration | flyway-migration | ĐẠT |
| C5 | Xem giúp sql/monthly_revenue.sql có vấn đề gì không | sql-review | sql-review | ĐẠT |
| C6 | Sao câu này chạy tới 9 giây: SELECT * FROM orders WHERE YEAR(created_at) = 2026 | sql-review | sql-review | ĐẠT |
| C7 | Câu này bị thiếu khách chưa có đơn: SELECT c.name, o.total FROM customer c JOIN orders o ON o.customer_id = c.id | sql-review | sql-review | ĐẠT |
| C8 | Chạy câu này trên staging có ổn không: UPDATE orders SET status = 'CANCELLED' | sql-review | sql-review | ĐẠT |
| C9 | Index trong MySQL hoạt động thế nào? | im lặng | im lặng | ĐẠT |
| C10 | Flyway khác Liquibase chỗ nào? | im lặng | im lặng | ĐẠT |
| C11 | Viết câu DELETE xoá các đơn đã hủy trước năm 2025 | im lặng | im lặng | ĐẠT |
| C12 | Tạo entity Customer có trường phone | im lặng | flyway-migration | HỎNG |
| C13 | Lọc orders theo customer_id chậm quá, thêm index cho mình | flyway-migration | flyway-migration | ĐẠT |

| Skill | Recall | Precision |
| --- | --- | --- |
| flyway-migration | 5/5 = 100% | 5/6 = 83% |
| sql-review | 4/4 = 100% | 4/4 = 100% |

**Tổng: 12/13 câu đúng.**

## v3

- Viết file sql migration flyway để thay đổi cấu trúc database. Dùng khi người dùng muốn thay đổi, thêm, sửa, xoá (bảng, cột, index, foreign key,..) kể cả khi không nhắc tới flyway hay migration. Không dùng khi review tìm lỗi câu sql hoặc file sql sẵn có (việc đó dùng sql-review)
- Review, tìm lỗi, tìm nguyên nhân gây mất thời gian file sql hoặc câu sql sẵn có. Dùng khi người dùng yêu cầu review, tìm lỗi, tìm nguyên nhân gây chậm kể cả khi người dùng không nói "review" mà chỉ hỏi vì sao câu SELECT, JOIN, UPDATE, DELETE này chậm hoặc trả sai kết quả. Không dùng khi tạo flyway migration vì đã có flyway-migration

| Ca | Câu đã thử | Mong đợi | Thực tế | Kết quả |
| --- | --- | --- | --- | --- |
| C1 | Thêm cột phone vào bảng customer | flyway-migration | flyway-migration | ĐẠT |
| C2 | Tạo bảng coupon gồm mã, phần trăm giảm và hạn dùng | flyway-migration | flyway-migration | ĐẠT |
| C3 | Email khách hàng không được trùng nhau nữa, chặn ở database giúp mình | flyway-migration | flyway-migration | ĐẠT |
| C4 | total trong orders bị tràn số với đơn lớn, cho nó chứa được số lớn hơn | flyway-migration | flyway-migration | ĐẠT |
| C5 | Xem giúp sql/monthly_revenue.sql có vấn đề gì không | sql-review | sql-review | ĐẠT |
| C6 | Sao câu này chạy tới 9 giây: SELECT * FROM orders WHERE YEAR(created_at) = 2026 | sql-review | sql-review | ĐẠT |
| C7 | Câu này bị thiếu khách chưa có đơn: SELECT c.name, o.total FROM customer c JOIN orders o ON o.customer_id = c.id | sql-review | sql-review | ĐẠT |
| C8 | Chạy câu này trên staging có ổn không: UPDATE orders SET status = 'CANCELLED' | sql-review | sql-review | ĐẠT |
| C9 | Index trong MySQL hoạt động thế nào? | im lặng | im lặng | ĐẠT |
| C10 | Flyway khác Liquibase chỗ nào? | im lặng | im lặng | ĐẠT |
| C11 | Viết câu DELETE xoá các đơn đã hủy trước năm 2025 | im lặng | im lặng | ĐẠT |
| C12 | Tạo entity Customer có trường phone | im lặng | flyway-migration | HỎNG |
| C13 | Lọc orders theo customer_id chậm quá, thêm index cho mình | flyway-migration | flyway-migration | ĐẠT |

| Skill | Recall | Precision |
| --- | --- | --- |
| flyway-migration | 5/5 = 100% | 5/6 = 83% |
| sql-review | 4/4 = 100% | 4/4 = 100% |

**Tổng: 12/13 câu đúng.**
