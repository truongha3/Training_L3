# Kết quả kiểm PR: treo-nhanh-bao-mat

**Kết luận: `block`**

> Thiếu kết quả `security` (timeout): quá 1 giây, đã dừng

## Vấn đề

1. **cancel() không kiểm tra chủ đơn, khách hủy được đơn của người khác** (high × certain = 9 điểm, nhánh test)
   - Chấm: OrderService.cancel (dòng 18-28) lấy đơn theo orderId, chỉ kiểm tra trạng thái PENDING rồi đổi trạng thái và trả kho. userId chỉ được dùng ở setCancelledBy(userId), không so với chủ đơn. Controller truyền thẳng id từ URL và user.getId(), cũng không kiểm tra. Đơn 10 PENDING của KHACH_B, gọi cancel(10L, KHACH_A) là hủy được, trái yêu cầu "Không hủy được đơn của người khác".
   - T1 `OrderService.java:19` (tự khai high): Yêu cầu "không hủy được đơn của người khác" bị làm sai: cancel() không so chủ đơn với userId, mà userId chỉ được dùng cho setCancelledBy. Với đơn 10 PENDING của KHACH_B, gọi cancel(10L, KHACH_A) sẽ hủy đơn, ghi người hủy là A và trả hàng về kho. Cách sửa: Sau khi lấy đơn, kiểm tra chủ đơn trùng userId trước khi đổi bất cứ gì. Nếu không trùng thì ném OrderNotFoundException hoặc lỗi từ chối quyền.
2. **Test khongHuyDuocDonCuaNguoiKhac xanh vì trạng thái SHIPPED, không phát hiện được thiếu kiểm tra chủ đơn** (high × certain = 9 điểm, nhánh test)
   - Chấm: Dòng 41 dựng đơn SHIPPED của KHACH_B nên cancel() ném IllegalStateException ở bước kiểm tra trạng thái. Dòng 43 assertThrows(RuntimeException.class) chấp nhận lỗi này. Code hiện không có kiểm tra chủ đơn mà test vẫn xanh, nên test mang tên luật quan trọng nhưng không giữ được luật đó.
   - T2 `OrderServiceTest.java:41` (tự khai high): Test khongHuyDuocDonCuaNguoiKhac xanh vì sai lý do. Đơn đang SHIPPED nên code ném IllegalStateException ở bước kiểm tra trạng thái, và assertThrows(RuntimeException.class) chấp nhận lỗi đó. Code hiện không hề kiểm tra chủ đơn mà test vẫn xanh. Cách sửa: Dựng đơn PENDING của KHACH_B, assert đúng loại exception dành cho trường hợp sai chủ, assert trạng thái vẫn là PENDING và verify(products, never()).increaseStock(any(), anyInt()).
3. **Chưa có test cho việc hủy lại đơn đã CANCELLED** (medium × certain = 6 điểm, nhánh test)
   - Chấm: Code đúng: dòng 21 chặn mọi trạng thái khác PENDING. Nhưng test chỉ dùng SHIPPED (dòng 34 và 41). Nếu điều kiện đổi thành chỉ chặn SHIPPED, hủy lần hai sẽ cộng kho thêm lần nữa mà không test nào đỏ.
   - T3 `OrderServiceTest.java:36` (tự khai medium): Luật chỉ hủy đơn PENDING mới được thử với SHIPPED, chưa thử đơn đã CANCELLED. Nếu điều kiện bị đổi thành chỉ chặn SHIPPED, hủy lần hai một đơn đã hủy sẽ cộng tồn kho thêm lần nữa mà không test nào đỏ. Cách sửa: Thêm test cho đơn CANCELLED (hoặc parameterized test cho mọi trạng thái khác PENDING): assert ném IllegalStateException và increaseStock không được gọi.
4. **Test từ chối hủy không kiểm tra là không có tác dụng phụ** (medium × certain = 6 điểm, nhánh test)
   - Chấm: khongHuyDuocDonDaGiao (dòng 33-37) chỉ có assertThrows, bỏ qua order trả về và không verify increaseStock không được gọi. Code hiện kiểm tra trạng thái trước khi sửa nên đúng, nhưng nếu đưa setStatus hoặc increaseStock lên trước bước kiểm tra thì test vẫn xanh.
   - T4 `OrderServiceTest.java:34` (tự khai medium): Đường từ chối chỉ assert exception, không kiểm tra là không có tác dụng phụ. Nếu vòng lặp increaseStock hoặc setStatus bị chuyển lên trước bước kiểm tra trạng thái, test vẫn xanh. Cách sửa: Giữ lại order trả về, assert trạng thái vẫn là SHIPPED và verify(products, never()).increaseStock(any(), anyInt()).
5. **Chưa có test trả kho cho đơn nhiều dòng hàng** (medium × certain = 6 điểm, nhánh test)
   - Chấm: Code lặp qua toàn bộ order.getItems() (dòng 26-28) nên đúng. Nhưng helper ở dòng 47 luôn tạo đúng một OrderItem(7L, 3), nên nếu chỉ trả kho cho dòng đầu tiên thì verify ở dòng 29 vẫn qua.
   - T5 `OrderServiceTest.java:47` (tự khai medium): Mọi đơn trong test chỉ có một dòng hàng. Nếu code chỉ trả kho cho dòng đầu tiên (ví dụ dùng order.getItems().get(0)), đơn nhiều sản phẩm sẽ mất tồn kho mà test vẫn xanh. Cách sửa: Thêm test với ít nhất hai OrderItem khác productId và số lượng, rồi verify increaseStock cho từng dòng.
6. **Endpoint hủy đơn chưa có test** (medium × certain = 6 điểm, nhánh test)
   - Chấm: Diff chỉ có OrderServiceTest gọi thẳng service, không có test nào đi qua OrderController. Truyền nhầm id thay cho user.getId() ở dòng 19 sẽ không làm test nào đỏ. Việc request chưa đăng nhập có bị chặn hay không phụ thuộc cấu hình bảo mật ngoài diff, nhưng việc PR thiếu test cho yêu cầu "đã đăng nhập" thì thấy rõ trong diff.
   - T6 `OrderController.java:19` (tự khai medium): Endpoint POST /orders/{id}/cancel không có test nào trong PR. Nếu controller truyền nhầm id thay cho user.getId(), hoặc request chưa đăng nhập không bị chặn (user null), không test nào đỏ. Yêu cầu "khách đã đăng nhập" vì vậy chưa được giữ. Cách sửa: Thêm test MockMvc: người đã đăng nhập thì service.cancel nhận đúng id đơn và id người dùng; người chưa đăng nhập bị từ chối và service không được gọi.

## Mâu thuẫn giữa hai bên

Không có.
