# Test case: req-5-ma-giam-gia

| Yêu cầu | Nội dung | Trích từ ticket |
| --- | --- | --- |
| R1 | Admin tạo được mã giảm giá. | Admin tạo, sửa, tắt được mã |
| R2 | Admin sửa được mã giảm giá. | Admin tạo, sửa, tắt được mã |
| R3 | Admin tắt được mã giảm giá. | Admin tạo, sửa, tắt được mã |
| R4 | Mã hỗ trợ giảm theo phần trăm. | giảm theo % hoặc số tiền |
| R5 | Mã hỗ trợ giảm theo số tiền. | giảm theo % hoặc số tiền |
| R6 | Mã có thiết lập đơn tối thiểu. | đơn tối thiểu, hạn dùng, số lượt |
| R7 | Mã có thiết lập hạn dùng. | hạn dùng, số lượt |
| R8 | Mã có thiết lập số lượt dùng. | hạn dùng, số lượt |
| R9 | Khách hàng nhập được mã giảm giá khi thanh toán để được giảm tiền. | tôi muốn** nhập mã giảm giá khi thanh toán **để** được giảm tiền |
| R10 | Nhập mã sai thì hệ thống báo rõ lý do. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R11 | Nhập mã hết hạn thì hệ thống báo rõ lý do. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R12 | Nhập mã hết lượt thì hệ thống báo rõ lý do. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R13 | Đơn chưa đủ giá trị tối thiểu thì hệ thống báo rõ lý do. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R14 | Server tính lại mức giảm khi đặt hàng. | Server tính lại mức giảm khi đặt hàng |
| R15 | Tổng tiền đơn hàng không âm sau khi giảm. | tổng tiền không âm |
| R16 | Đơn hàng lưu mã giảm giá đã dùng. | đơn lưu mã và số tiền đã giảm |
| R17 | Đơn hàng lưu số tiền đã giảm. | đơn lưu mã và số tiền đã giảm |
| R18 | Khi nhiều người đặt hàng cùng lúc, số lần dùng mã không vượt số lượt quy định. | Không vượt số lượt khi nhiều người đặt cùng lúc |
| R19 | Hủy đơn đã dùng mã thì lượt dùng được trả lại. | hủy đơn thì trả lại lượt |

| Test | Yêu cầu | Given | When | Then |
| --- | --- | --- | --- | --- |
| T1 | R1 | Admin đã đăng nhập; chưa có mã SALE10 | Admin tạo mã SALE10 giảm 10% | Mã SALE10 tồn tại và khách áp được khi thanh toán |
| T2 | R2 | Mã SALE10 đang giảm 10% | Admin sửa mức giảm thành 20% rồi khách áp SALE10 cho đơn 500.000đ | Đơn được giảm 100.000đ |
| T3 | R3 | Mã SALE10 đang hoạt động | Admin tắt SALE10 rồi khách nhập SALE10 khi thanh toán | Mã không được áp dụng, tổng tiền không giảm |
| T4 | R4 | Mã P10 giảm 10%; đơn 300.000đ | Khách áp P10 | Giảm 30.000đ, còn phải trả 270.000đ |
| T5 | R5 | Mã F50 giảm 50.000đ; đơn 300.000đ | Khách áp F50 | Giảm 50.000đ, còn phải trả 250.000đ |
| T6 | R6 | Admin tạo mã MIN200 giảm 20.000đ, đơn tối thiểu 200.000đ | Khách áp MIN200 cho đơn đúng 200.000đ | Mã được áp dụng, còn phải trả 180.000đ |
| T7 | R6 | Mã MIN200 có đơn tối thiểu 200.000đ | Khách áp MIN200 cho đơn 199.000đ | Mã không được áp dụng, tổng vẫn 199.000đ |
| T8 | R7 | Admin tạo mã HSD giảm 20.000đ, hạn dùng đến hết 31/01/2027 | Khách áp HSD ngày 30/01/2027 | Mã được áp dụng, tổng giảm 20.000đ |
| T9 | R7 | Mã HSD hạn dùng đến hết 31/01/2027 | Khách áp HSD ngày 01/02/2027 | Mã không được áp dụng, tổng tiền không giảm |
| T10 | R8 | Admin tạo mã L2 có 2 lượt; đã dùng 1 lượt | Khách đặt đơn dùng L2 | Đơn đặt thành công và được giảm theo L2 |
| T11 | R8 | Mã L2 có 2 lượt; đã dùng đủ 2 lượt | Khách áp L2 cho đơn mới | Mã không được áp dụng, tổng tiền không giảm |
| T12 | R9 | Mã F50 giảm 50.000đ còn hiệu lực; khách đang thanh toán đơn 300.000đ | Khách nhập F50 và đặt hàng | Đơn được tạo với số tiền phải trả 250.000đ |
| T13 | R10 | Không tồn tại mã ABCXYZ | Khách nhập ABCXYZ khi thanh toán | Hệ thống báo rõ lý do là mã sai; tổng tiền không giảm |
| T14 | R11 | Mã HET01 hết hạn ngày 31/12/2026; hôm nay 02/01/2027 | Khách nhập HET01 | Hệ thống báo rõ lý do là mã hết hạn; tổng tiền không giảm |
| T15 | R12 | Mã L1 có 1 lượt và đã được dùng | Khách khác nhập L1 | Hệ thống báo rõ lý do là mã hết lượt; tổng tiền không giảm |
| T16 | R13 | Mã MIN200 đơn tối thiểu 200.000đ; giỏ hàng 150.000đ | Khách nhập MIN200 | Hệ thống báo rõ lý do là chưa đủ đơn tối thiểu; tổng tiền không giảm |
| T17 | R14 | Mã P10 giảm 10%; đơn 300.000đ | Gửi yêu cầu đặt hàng bị sửa, khai mức giảm 200.000đ | Đơn không nhận mức giảm 200.000đ; nếu đơn được tạo thì mức giảm là 30.000đ |
| T18 | R14 | Khách đã áp F50 giảm 50.000đ; sau đó admin sửa F50 còn 20.000đ | Khách bấm đặt hàng đơn 300.000đ | Đơn không được giảm 50.000đ; nếu đơn được tạo thì mức giảm là 20.000đ |
| T19 | R15 | Mã F50 giảm 50.000đ; đơn 30.000đ; mã không có đơn tối thiểu | Khách áp F50 và đặt hàng | Nếu đơn được tạo, tổng tiền đã lưu không nhỏ hơn 0đ |
| T20 | R16 | Khách áp mã F50 cho đơn 300.000đ | Đặt hàng thành công rồi mở lại dữ liệu đơn | Đơn lưu mã F50 |
| T21 | R17 | Mã P10 giảm 10%; đơn 300.000đ | Đặt hàng dùng P10, sau đó admin sửa P10 thành 20% và mở lại đơn | Đơn vẫn lưu số tiền đã giảm là 30.000đ |
| T22 | R18 | Mã L1 còn đúng 1 lượt; 10 khách đã áp mã | 10 khách đặt hàng đồng thời | Nhiều nhất 1 đơn được ghi nhận giảm bằng L1; số lượt đã dùng không vượt 1 |
| T23 | R19 | Mã L1 có 1 lượt, đã dùng cho đơn A | Hủy đơn A rồi khách khác đặt đơn B dùng L1 | Đơn B đặt thành công và được giảm theo L1 |
