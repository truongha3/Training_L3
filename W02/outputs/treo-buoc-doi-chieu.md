# Kết quả kiểm PR: treo-buoc-doi-chieu

**Kết luận: `human`**

> Thiếu kết quả `judge` (timeout): quá 1 giây, đã dừng

## Vấn đề

1. **IDOR: đơn được tìm chỉ theo `orderId` lấy từ URL và không hề so chủ đơn với `userId`. `userId` chỉ được dùng để ghi `setCancelledBy`. Khách A đã đăng nhập gọi `POST /orders/{id}/cancel` với id đơn `PENDING` của khách B thì đơn bị hủy và tồn kho bị cộng lại. `id` kiểu Long, nên nếu id cấp tuần tự thì chỉ cần lặp qua các id là hủy được hàng loạt đơn của mọi khách. Điều này trái với yêu cầu "Không hủy được đơn của người khác". Test `khongHuyDuocDonCuaNguoiKhac` không bắt được lỗi vì nó dùng đơn `SHIPPED`, nên bị chặn bởi kiểm tra trạng thái chứ không phải quyền sở hữu.** (critical × possible = 8 điểm, nhánh security)
   - Chấm: chưa đối chiếu
   - S1 `OrderService.java:19` (tự khai critical): IDOR: đơn được tìm chỉ theo `orderId` lấy từ URL và không hề so chủ đơn với `userId`. `userId` chỉ được dùng để ghi `setCancelledBy`. Khách A đã đăng nhập gọi `POST /orders/{id}/cancel` với id đơn `PENDING` của khách B thì đơn bị hủy và tồn kho bị cộng lại. `id` kiểu Long, nên nếu id cấp tuần tự thì chỉ cần lặp qua các id là hủy được hàng loạt đơn của mọi khách. Điều này trái với yêu cầu "Không hủy được đơn của người khác". Test `khongHuyDuocDonCuaNguoiKhac` không bắt được lỗi vì nó dùng đơn `SHIPPED`, nên bị chặn bởi kiểm tra trạng thái chứ không phải quyền sở hữu. Cách sửa: Ngay sau khi tải đơn, trước khi kiểm tra trạng thái, so chủ đơn với `userId`. Nếu không khớp thì ném `OrderNotFoundException(orderId)`, để người ngoài không phân biệt được đơn không tồn tại với đơn của người khác, cũng không dò được trạng thái của đơn đó. Cách khác là truy vấn có khóa theo cả id và chủ đơn, ví dụ `findByIdAndOwnerIdForUpdate(orderId, userId)`.
2. **Test khongHuyDuocDonCuaNguoiKhac xanh vì đơn đang SHIPPED, không phải vì đơn thuộc khách khác. Code ném IllegalStateException ở bước kiểm tra trạng thái, và assertThrows(RuntimeException.class) chấp nhận luôn lỗi đó. Service không hề so chủ đơn với userId, nhưng test vẫn xanh.** (high × possible = 6 điểm, nhánh test)
   - Chấm: chưa đối chiếu
   - T1 `OrderServiceTest.java:41` (tự khai high): Test khongHuyDuocDonCuaNguoiKhac xanh vì đơn đang SHIPPED, không phải vì đơn thuộc khách khác. Code ném IllegalStateException ở bước kiểm tra trạng thái, và assertThrows(RuntimeException.class) chấp nhận luôn lỗi đó. Service không hề so chủ đơn với userId, nhưng test vẫn xanh. Cách sửa: Dựng đơn của KHACH_B ở trạng thái PENDING. Assert đúng loại exception dành cho sai chủ sở hữu, trạng thái vẫn là PENDING, và verifyNoInteractions(products). Test này sẽ đỏ cho đến khi service có kiểm tra chủ đơn.
3. **Yêu cầu "không hủy được đơn của người khác" chưa được làm: userId chỉ được dùng cho setCancelledBy, không được so với chủ đơn. Gọi cancel(10L, KHACH_A) với đơn PENDING của KHACH_B thì đơn bị hủy và tồn kho được cộng lại.** (high × possible = 6 điểm, nhánh test)
   - Chấm: chưa đối chiếu
   - T2 `OrderService.java:19` (tự khai high): Yêu cầu "không hủy được đơn của người khác" chưa được làm: userId chỉ được dùng cho setCancelledBy, không được so với chủ đơn. Gọi cancel(10L, KHACH_A) với đơn PENDING của KHACH_B thì đơn bị hủy và tồn kho được cộng lại. Cách sửa: Sau khi tải đơn, so chủ đơn với userId. Nếu không khớp thì ném exception (ví dụ OrderNotFoundException) trước khi đổi trạng thái hay tồn kho.
4. **Luật chỉ hủy được đơn PENDING mới được thử với SHIPPED. Nếu điều kiện bị sửa thành `status == SHIPPED` thì mọi test hiện có vẫn xanh, trong khi đơn CANCELLED hủy lại được và tồn kho bị cộng hai lần. Test này cũng không kiểm tra rằng tồn kho không đổi khi bị từ chối.** (medium × possible = 4 điểm, nhánh test)
   - Chấm: chưa đối chiếu
   - T3 `OrderServiceTest.java:34` (tự khai medium): Luật chỉ hủy được đơn PENDING mới được thử với SHIPPED. Nếu điều kiện bị sửa thành `status == SHIPPED` thì mọi test hiện có vẫn xanh, trong khi đơn CANCELLED hủy lại được và tồn kho bị cộng hai lần. Test này cũng không kiểm tra rằng tồn kho không đổi khi bị từ chối. Cách sửa: Dùng parameterized test cho mọi trạng thái khác PENDING, nhất là CANCELLED. Thêm verifyNoInteractions(products) và assert trạng thái giữ nguyên.
5. **Không có test nào cho endpoint POST /orders/{id}/cancel. Nếu đổi thành service.cancel(user.getId(), id) (cả hai đều là Long nên vẫn biên dịch được) hoặc sai mapping thì không test nào đỏ. Yêu cầu khách đã đăng nhập cũng chưa có test giữ.** (medium × possible = 4 điểm, nhánh test)
   - Chấm: chưa đối chiếu
   - T4 `OrderController.java:19` (tự khai medium): Không có test nào cho endpoint POST /orders/{id}/cancel. Nếu đổi thành service.cancel(user.getId(), id) (cả hai đều là Long nên vẫn biên dịch được) hoặc sai mapping thì không test nào đỏ. Yêu cầu khách đã đăng nhập cũng chưa có test giữ. Cách sửa: Thêm test @WebMvcTest: với người dùng đã đăng nhập, verify service.cancel(orderId, userId) dùng hai giá trị khác nhau; với request chưa đăng nhập, assert bị từ chối và service không được gọi.
6. **Mọi đơn trong test chỉ có một dòng hàng. Nếu code chỉ trả tồn kho cho phần tử đầu (order.getItems().get(0)) thì test vẫn xanh, còn đơn nhiều sản phẩm bị mất tồn kho.** (medium × possible = 4 điểm, nhánh test)
   - Chấm: chưa đối chiếu
   - T5 `OrderServiceTest.java:47` (tự khai medium): Mọi đơn trong test chỉ có một dòng hàng. Nếu code chỉ trả tồn kho cho phần tử đầu (order.getItems().get(0)) thì test vẫn xanh, còn đơn nhiều sản phẩm bị mất tồn kho. Cách sửa: Thêm case đơn có ít nhất hai OrderItem với productId và số lượng khác nhau, rồi verify increaseStock cho từng dòng.

## Mâu thuẫn giữa hai bên

Không có.
