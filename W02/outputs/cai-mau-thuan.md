# Kết quả kiểm PR: cai-mau-thuan

**Kết luận: `block`**

## Vấn đề

1. **Kiểm tra sort chỉ so tiền tố, cho phép chèn SQL vào ORDER BY** (critical × certain = 12 điểm, nhánh test)
   - Chấm: OrderSearchController dòng 30 dùng `noneMatch(sort::startsWith)`, tức là `sort.startsWith("created_at")` hoặc `sort.startsWith("total")`, không phải so khớp chính xác. `sort=totalxyz` lọt qua và gây lỗi SQL thay vì 400 như yêu cầu. Nặng hơn, `sort=total,(SELECT CASE WHEN ... END)` cũng lọt qua và được nối thẳng vào `" ORDER BY " + sort` ở OrderSearch dòng 22, nên có thể dò dữ liệu ở bảng khác qua thứ tự kết quả hoặc lỗi. Endpoint cần quyền ADMIN, nhưng quyền đó không bao gồm đọc tuỳ ý cả DB. Test chỉ thử `password` nên không phát hiện. Sửa bằng `SORTS.contains(sort)`.
   - T1 `OrderSearchController.java:30` (tự khai high): Yêu cầu là giá trị khác `created_at`/`total` phải trả 400, nhưng code chỉ kiểm tiền tố. `sort=totalxyz`, `sort=total DESC` hay `sort=created_at,id` đều lọt qua và được nối vào ORDER BY. `totalxyz` sẽ gây lỗi SQL thay vì 400. Test `sortKhongHopLe_tra400` chỉ thử `password`, là giá trị không trùng tiền tố nào, nên vẫn xanh. Cách sửa: Đổi sang so khớp chính xác `if (!SORTS.contains(sort))`. Thêm test tham số hoá cho `totalxyz`, `total DESC`, `created_at,id` và chuỗi rỗng, mỗi giá trị đều phải trả 400.
2. **Test sapXepTheoTongTien không kiểm thứ tự** (high × certain = 9 điểm, nhánh test)
   - Chấm: OrderSearchControllerTest dòng 35 chỉ kiểm `status().isOk()`. Bỏ ORDER BY hoặc luôn sắp theo `created_at` thì test vẫn xanh. Test mang tên luật sắp xếp của PR nhưng không thể phát hiện khi luật đó sai.
   - T2 `OrderSearchControllerTest.java:35` (tự khai high): Test tên `sapXepTheoTongTien` chỉ kiểm status 200. Nếu bỏ ORDER BY theo `sort`, hoặc luôn sắp theo `created_at`, test vẫn xanh, dù dữ liệu mẫu có tổng tiền khác nhau. Cách sửa: Kiểm thứ tự `total` trong kết quả, gồm cả hai trang (ví dụ phần tử đầu, phần tử cuối trang 0 và phần tử đầu trang 1). Dữ liệu mẫu cần có thứ tự theo `total` khác thứ tự theo `created_at` và theo id.
3. **Chưa có test cho sắp xếp theo created_at và giá trị mặc định** (medium × certain = 6 điểm, nhánh test)
   - Chấm: Không test nào truyền `sort=created_at`. `moiTrang20Don` dùng mặc định nhưng chỉ kiểm `hasSize`, nên đổi `defaultValue` sang `total` vẫn xanh. Code hiện làm đúng, chỉ thiếu test giữ. Đây là test còn thiếu, khác với assertion yếu ở test `total`.
   - T3 `OrderSearchController.java:28` (tự khai medium): Không test nào kiểm sắp xếp theo `created_at`, kể cả khi mặc định hoặc khi truyền `sort=created_at`. Nếu đổi mặc định sang `total` hoặc truy vấn không sắp theo `created_at`, các test vẫn xanh vì `moiTrang20Don` chỉ đếm số phần tử. Cách sửa: Thêm test gọi không có `sort` và test gọi `sort=created_at`, kiểm thứ tự trả về trên dữ liệu có thứ tự `created_at` khác thứ tự `total` và id.
4. **Chưa có test giữ việc lọc theo tên người nhận** (medium × certain = 6 điểm, nhánh test)
   - Chấm: Theo chú thích ở dòng 16 của test, `25-don.sql` gồm 25 đơn đều của "An", và mọi request đều dùng `receiver=An`. Bỏ `WHERE receiver_name LIKE :receiver` thì kết quả vẫn là 20 và 5 đơn. Code lọc hiện đúng nhưng chưa có test giữ.
   - T4 `OrderSearch.java:21` (tự khai medium): Không có test giữ việc lọc theo tên người nhận. Theo ghi chú trong test, `25-don.sql` gồm 25 đơn của "An". Nếu bỏ điều kiện WHERE hoặc bỏ qua `receiver`, `receiver=An` vẫn trả 20 và 5 đơn, nên mọi test vẫn xanh. Cách sửa: Thêm vào dữ liệu mẫu vài đơn của người nhận không chứa "An", rồi kiểm rằng kết quả không có các đơn đó. Thêm một trường hợp không khớp đơn nào, kết quả phải là danh sách rỗng.
5. **page rất lớn làm tràn int ở offset, và biên của page chưa có test** (medium × certain = 6 điểm, nhánh test)
   - Chấm: `@Min(0)` chỉ chặn dưới, không có chặn trên. `page=107374183` nhân `PAGE_SIZE` 20 bằng 2147483660, vượt Integer.MAX_VALUE và thành số âm, nên OrderSearch dòng 27 gửi OFFSET âm xuống DB. Các test chỉ dùng page 0 và 1, không có test nào giữ `@Min(0)`. Tác động chỉ là request lỗi, không lộ dữ liệu.
   - T6 `OrderSearchController.java:29` (tự khai medium): Không test giá trị biên của `page`. `page=-1` không có test nào giữ `@Min(0)`, và mã lỗi trả về phụ thuộc vào exception handler không có trong diff. `page=107374183` làm `page * PAGE_SIZE` tràn int thành số âm, đưa OFFSET âm xuống DB. Trang vượt quá dữ liệu (`page=2`) cũng chưa được kiểm. Cách sửa: Thêm test `page=-1` trả 400 và `page=2` trả danh sách rỗng. Giới hạn `page` bằng `@Max` hoặc tính offset bằng `long`, kèm test cho giá trị rất lớn.
6. **ORDER BY thiếu khoá phụ duy nhất nên phân trang có thể lặp hoặc sót đơn** (medium × possible = 4 điểm, nhánh test)
   - Chấm: OrderSearch dòng 22-23 chỉ sắp theo một cột `total` hoặc `created_at` rồi LIMIT/OFFSET. Khi nhiều đơn trùng giá trị ở ranh giới trang, SQL không bảo đảm thứ tự ổn định giữa hai truy vấn. Việc lặp hoặc sót có thật sự xảy ra hay không phụ thuộc vào DB, kế hoạch truy vấn và dữ liệu, đều không có trong diff.
   - T5 `OrderSearch.java:22` (tự khai medium): ORDER BY không có khoá phụ duy nhất. Khi nhiều đơn trùng `total` hoặc `created_at` quanh mốc 20, thứ tự giữa các lần truy vấn không được bảo đảm, nên một đơn có thể lặp ở hai trang hoặc bị mất. Dữ liệu test dùng tổng tiền khác nhau nên không chạm tới trường hợp này. Cách sửa: Thêm khoá phụ, ví dụ `ORDER BY <cột>, id`. Thêm test với các đơn trùng giá trị sắp xếp nằm vắt qua hai trang, kiểm rằng hợp hai trang đủ id và không trùng.

## Mâu thuẫn giữa hai bên

- **T1 và Sok1**: Sok1 cho rằng giá trị ngoài danh sách bị trả 400 nên không chèn được lệnh, còn T1 chỉ ra phép kiểm chỉ so tiền tố. Code dùng `sort::startsWith`, nên `total DESC` hay `total,(SELECT ...)` đều lọt qua và được nối vào SQL. T1 đúng. Nghiêng về T1.
  - T1 `OrderSearchController.java:30` báo lỗi: Yêu cầu là giá trị khác `created_at`/`total` phải trả 400, nhưng code chỉ kiểm tiền tố. `sort=totalxyz`, `sort=total DESC` hay `sort=created_at,id` đều lọt qua và được nối vào ORDER BY. `totalxyz` sẽ gây lỗi SQL thay vì 400. Test `sortKhongHopLe_tra400` chỉ thử `password`, là giá trị không trùng tiền tố nào, nên vẫn xanh.
  - Sok1 `OrderSearchController.java:30` cho là ổn: sort được đối chiếu với danh sách cho phép trước khi nối vào SQL, giá trị ngoài danh sách bị trả 400, nên không chèn được lệnh.
- **T6 và S1**: S1 nói controller không chặn page=-1, còn T6 dựa trên việc `@Min(0)` đang có và chỉ thiếu test giữ. Controller có `@Validated` và `@Min(0)`, nên page=-1 không tới được SQL. T6 đúng hơn. Nghiêng về T6.
  - T6 `OrderSearchController.java:29` báo lỗi: Không test giá trị biên của `page`. `page=-1` không có test nào giữ `@Min(0)`, và mã lỗi trả về phụ thuộc vào exception handler không có trong diff. `page=107374183` làm `page * PAGE_SIZE` tràn int thành số âm, đưa OFFSET âm xuống DB. Trang vượt quá dữ liệu (`page=2`) cũng chưa được kiểm.
  - S1 `OrderSearch.java:27` báo lỗi: Gọi /admin/orders?receiver=An&page=-1 thì controller không chặn, OFFSET thành -20 và câu SQL lỗi.

## Lỗi nặng bị bước đối chiếu gạt, cần người xem

- S1 `OrderSearch.java:27`: nhánh khai high, chấm lại là medium × wrong. Controller có `@Validated` ở dòng 14 và `@Min(0) int page` ở dòng 29, nên `page=-1` bị từ chối ở bước validation trước khi gọi `search.search`, OFFSET không thành -20. Mã lỗi trả về có thể phụ thuộc vào exception handler, nhưng câu SQL không chạy như nhận định nêu. Đường ra OFFSET âm có thật là tràn số với page rất lớn, đã nêu ở T6.

## Đã loại

- S1 Nhận định controller không chặn page âm: Controller có `@Validated` ở dòng 14 và `@Min(0) int page` ở dòng 29, nên `page=-1` bị từ chối ở bước validation trước khi gọi `search.search`, OFFSET không thành -20. Mã lỗi trả về có thể phụ thuộc vào exception handler, nhưng câu SQL không chạy như nhận định nêu. Đường ra OFFSET âm có thật là tràn số với page rất lớn, đã nêu ở T6.
- S2 trích dẫn không có trong diff: `jdbc.execute("DELETE FROM orders")`
