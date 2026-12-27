# P02 · So sánh phiên bản prompt trên holdout

| Phiên bản | JSON đúng schema | Category đúng | Severity đúng |
| --- | --- | --- | --- |
| v1 | 20/20 | 20/20 | 14/20 |
| v2 | 20/20 | 20/20 | 13/20 |

## Các câu sai

| Phiên bản | Bug | Đáp án | Model trả | Nội dung |
| --- | --- | --- | --- | --- |
| v1 | H05 | PERFORMANCE/S2 | PERFORMANCE/S3 | Tìm kiếm theo hãng mất 9 giây khi có hơn 50.000 sản phẩm. |
| v1 | H10 | UI/S2 | UI/S3 | Nút Đăng xuất không có tác dụng trên Safari. |
| v1 | H11 | PERFORMANCE/S2 | PERFORMANCE/S3 | Job đồng bộ tồn kho chạy đêm chiếm 100% CPU DB trong 40 phút. |
| v1 | H13 | DATA/S1 | DATA/S3 | Migration thêm cột discount làm mất giá trị mặc định của cột price. |
| v1 | H19 | DATA/S2 | DATA/S1 | Xoá danh mục làm sản phẩm con mất category_id nhưng không báo lỗi. |
| v1 | H20 | SECURITY/S2 | SECURITY/S1 | Endpoint /actuator/env mở công khai trên môi trường staging. |
| v2 | H05 | PERFORMANCE/S2 | PERFORMANCE/S3 | Tìm kiếm theo hãng mất 9 giây khi có hơn 50.000 sản phẩm. |
| v2 | H10 | UI/S2 | UI/S3 | Nút Đăng xuất không có tác dụng trên Safari. |
| v2 | H11 | PERFORMANCE/S2 | PERFORMANCE/S3 | Job đồng bộ tồn kho chạy đêm chiếm 100% CPU DB trong 40 phút. |
| v2 | H13 | DATA/S1 | DATA/S2 | Migration thêm cột discount làm mất giá trị mặc định của cột price. |
| v2 | H15 | UI/S4 | UI/S3 | Thông báo lỗi đăng ký hiển thị tiếng Anh dù đã chọn tiếng Việt. |
| v2 | H19 | DATA/S2 | DATA/S1 | Xoá danh mục làm sản phẩm con mất category_id nhưng không báo lỗi. |
| v2 | H20 | SECURITY/S2 | SECURITY/S1 | Endpoint /actuator/env mở công khai trên môi trường staging. |
