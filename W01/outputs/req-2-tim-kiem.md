# Test case: req-2-tim-kiem

| Yêu cầu | Nội dung | Trích từ ticket |
| --- | --- | --- |
| R1 | Header có ô tìm kiếm sản phẩm. | Header có ô tìm kiếm |
| R2 | Tìm theo một phần tên sản phẩm trả về các sản phẩm có tên chứa phần đó. | tìm theo một phần tên |
| R3 | Tìm kiếm theo tên không phân biệt hoa thường. | không phân biệt hoa thường |
| R4 | Sắp xếp được kết quả theo giá tăng dần. | Sắp xếp được theo giá tăng |
| R5 | Sắp xếp được kết quả theo giá giảm dần. | giá giảm |
| R6 | Sắp xếp được kết quả theo bán chạy. | bán chạy |
| R7 | Sắp xếp được kết quả theo mới nhất. | mới nhất |
| R8 | Từ khóa, bộ lọc và cách sắp xếp áp dụng kết hợp được cùng lúc. | Từ khóa, bộ lọc và cách sắp xếp dùng kết hợp được |
| R9 | Từ khóa, bộ lọc và cách sắp xếp được giữ nguyên khi chuyển trang. | được giữ khi chuyển trang |
| R10 | Khi không có kết quả, hiển thị thông báo. | Không có kết quả thì hiện thông báo. |

| Test | Yêu cầu | Given | When | Then |
| --- | --- | --- | --- | --- |
| T1 | R1 | Người dùng đang ở trang chủ | Nhìn vào header, nhập "áo" vào ô tìm kiếm và gửi | Header có ô tìm kiếm sản phẩm nhận được từ khóa và trả về kết quả tìm sản phẩm theo "áo" |
| T2 | R2 | Có các sản phẩm "Áo thun nam", "Áo khoác", "Quần jean" | Tìm từ khóa "thun" | Kết quả có "Áo thun nam", không có "Áo khoác" và "Quần jean" |
| T3 | R2 | Có các sản phẩm "Áo thun nam", "Váy thun", "Quần jean" | Tìm từ khóa "thu" (một phần của một từ) | Kết quả gồm cả "Áo thun nam" và "Váy thun", không có "Quần jean" |
| T4 | R3 | Có sản phẩm "iPhone Case" | Lần lượt tìm "iphone", "IPHONE", "iPhOnE" | Cả ba lần kết quả đều có "iPhone Case" |
| T5 | R4 | Kết quả tìm "áo" gồm sản phẩm giá 300.000, 100.000, 200.000 | Chọn sắp xếp giá tăng dần | Thứ tự hiển thị là 100.000, 200.000, 300.000 |
| T6 | R5 | Kết quả tìm "áo" gồm sản phẩm giá 100.000, 300.000, 200.000 | Chọn sắp xếp giá giảm dần | Thứ tự hiển thị là 300.000, 200.000, 100.000 |
| T7 | R6 | Kết quả gồm A đã bán 5, B đã bán 50, C đã bán 20 | Chọn sắp xếp bán chạy | Thứ tự hiển thị là B, C, A |
| T8 | R7 | Kết quả gồm A đăng ngày 01/12/2026, B ngày 20/12/2026, C ngày 10/12/2026 | Chọn sắp xếp mới nhất | Thứ tự hiển thị là B, C, A |
| T9 | R8 | Có "Áo A" (màu đỏ, 300.000), "Áo B" (màu đỏ, 100.000), "Áo C" (màu xanh, 50.000), "Quần D" (màu đỏ, 80.000) | Tìm "áo", lọc màu đỏ, sắp xếp giá tăng dần | Kết quả chỉ gồm "Áo B" rồi đến "Áo A" |
| T10 | R9 | Đã tìm "áo", lọc màu đỏ, sắp xếp giá tăng dần và kết quả có 2 trang | Chuyển sang trang 2 | Từ khóa, bộ lọc và cách sắp xếp vẫn được chọn; trang 2 chỉ có áo màu đỏ khớp từ khóa, giá không thấp hơn sản phẩm cuối trang 1 |
| T11 | R9 | Đang ở trang 2 của kết quả tìm "áo", lọc màu đỏ, sắp xếp giá tăng dần | Quay lại trang 1 | Từ khóa, bộ lọc và cách sắp xếp vẫn được giữ; trang 1 hiển thị đúng danh sách như trước khi chuyển trang |
| T12 | R10 | Không có sản phẩm nào có tên chứa "xyz123" | Tìm từ khóa "xyz123" | Không có sản phẩm nào được liệt kê và có thông báo hiển thị cho biết không có kết quả |
