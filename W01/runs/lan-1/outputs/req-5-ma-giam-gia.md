# Test case: req-5-ma-giam-gia

| Yêu cầu | Nội dung | Trích từ ticket |
| --- | --- | --- |
| R1 | Admin tạo được mã giảm giá mới. | Admin tạo, sửa, tắt được mã |
| R2 | Admin sửa được mã giảm giá đã có. | Admin tạo, sửa, tắt được mã |
| R3 | Admin tắt được mã giảm giá. | Admin tạo, sửa, tắt được mã |
| R4 | Mã giảm giá hỗ trợ giảm theo phần trăm. | giảm theo % hoặc số tiền |
| R5 | Mã giảm giá hỗ trợ giảm theo số tiền. | giảm theo % hoặc số tiền |
| R6 | Mã giảm giá thiết lập được đơn tối thiểu. | đơn tối thiểu, hạn dùng, số lượt |
| R7 | Mã giảm giá thiết lập được hạn dùng. | hạn dùng, số lượt |
| R8 | Mã giảm giá thiết lập được số lượt sử dụng. | hạn dùng, số lượt |
| R9 | Khi nhập mã sai, hệ thống báo rõ lý do là mã sai. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R10 | Khi nhập mã đã hết hạn, hệ thống báo rõ lý do là hết hạn. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R11 | Khi nhập mã đã hết lượt, hệ thống báo rõ lý do là hết lượt. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R12 | Khi đơn chưa đạt mức tối thiểu của mã, hệ thống báo rõ lý do là chưa đủ đơn tối thiểu. | Mã sai, hết hạn, hết lượt hoặc chưa đủ đơn tối thiểu thì báo rõ lý do. |
| R13 | Server tính lại mức giảm khi đặt hàng. | Server tính lại mức giảm khi đặt hàng |
| R14 | Tổng tiền đơn hàng sau giảm giá không âm. | tổng tiền không âm |
| R15 | Đơn hàng lưu mã giảm giá đã dùng. | đơn lưu mã và số tiền đã giảm |
| R16 | Đơn hàng lưu số tiền đã giảm. | đơn lưu mã và số tiền đã giảm |
| R17 | Khi nhiều người đặt hàng cùng lúc, số lượt dùng mã không vượt quá giới hạn. | Không vượt số lượt khi nhiều người đặt cùng lúc |
| R18 | Khi hủy đơn có dùng mã, lượt dùng được trả lại cho mã. | hủy đơn thì trả lại lượt |

| Test | Yêu cầu | Given | When | Then |
| --- | --- | --- | --- | --- |
| T1 | R1 | Admin đã đăng nhập; chưa có mã SALE10 | Admin tạo mã SALE10 giảm 10%, rồi khách áp mã cho đơn 500.000đ | SALE10 có trong danh sách mã; đơn được giảm 50.000đ |
| T2 | R2 | Mã SALE10 đang giảm 10% | Admin sửa mức giảm thành 20%, rồi khách áp SALE10 cho đơn 500.000đ | Đơn được giảm 100.000đ, không còn là 50.000đ |
| T3 | R3 | Mã SALE10 đang dùng được | Admin tắt SALE10, rồi khách áp mã và đặt đơn 500.000đ | Mã không được chấp nhận; đơn không được giảm giá |
| T4 | R4 | Mã P15 giảm 15% | Khách áp P15 cho đơn 200.000đ và đặt hàng | Đơn được giảm 30.000đ, tổng tiền hàng sau giảm là 170.000đ |
| T5 | R5 | Mã F50K giảm 50.000đ | Khách áp F50K cho đơn 200.000đ và đặt hàng | Đơn được giảm 50.000đ, tổng tiền hàng sau giảm là 150.000đ |
| T6 | R6 | Admin đang tạo mã MIN300 giảm 50.000đ | Admin đặt đơn tối thiểu 300.000đ, lưu, rồi khách áp mã cho đơn đúng 300.000đ | Mã lưu đơn tối thiểu 300.000đ; đơn được giảm 50.000đ |
| T7 | R7 | Admin đang tạo mã HAN giảm 10% | Admin đặt hạn dùng 31/12/2027, lưu, rồi khách áp mã ngày 02/01/2027 | Mã lưu hạn dùng 31/12/2027; mã được áp dụng |
| T8 | R8 | Admin đang tạo mã LUOT2 giảm 10% | Admin đặt số lượt là 2, lưu, rồi lần lượt đặt 3 đơn dùng LUOT2 | 2 đơn đầu được giảm giá; đơn thứ 3 không được giảm bằng LUOT2 |
| T9 | R9 | Không tồn tại mã ABCXYZ | Khách nhập ABCXYZ cho đơn 500.000đ | Hệ thống báo lý do là mã sai; đơn không được giảm giá |
| T10 | R10 | Mã OLD có hạn dùng đến 31/12/2026; hôm nay là 02/01/2027 | Khách nhập OLD | Hệ thống báo lý do là mã hết hạn; đơn không được giảm giá |
| T11 | R11 | Mã ONCE có 1 lượt và đã được dùng cho 1 đơn | Khách khác nhập ONCE | Hệ thống báo lý do là mã hết lượt; đơn không được giảm giá |
| T12 | R12 | Mã MIN300 có đơn tối thiểu 300.000đ | Khách nhập MIN300 cho đơn 299.000đ | Hệ thống báo lý do là chưa đủ đơn tối thiểu; đơn không được giảm giá |
| T13 | R13 | Mã SALE10 giảm 10%; giỏ hàng 500.000đ | Gửi yêu cầu đặt hàng đã bị sửa mức giảm phía client thành 400.000đ | Đơn không được giảm 400.000đ; nếu đơn được tạo thì mức giảm là 50.000đ do server tính |
| T14 | R13 | Khách đã áp SALE10 đang giảm 10% cho giỏ 500.000đ, chưa đặt hàng | Admin sửa SALE10 thành 5%, sau đó khách bấm đặt hàng | Đơn không được giữ mức giảm cũ 50.000đ; nếu đơn được tạo thì mức giảm là 25.000đ |
| T15 | R14 | Mã F50K giảm 50.000đ | Khách đặt đơn 30.000đ dùng F50K | Tổng tiền đơn đã lưu không nhỏ hơn 0đ |
| T16 | R14 | Mã F50K giảm 50.000đ | Khách đặt đơn đúng 50.000đ dùng F50K | Tổng tiền hàng sau giảm là 0đ, không âm |
| T17 | R15 | Mã SALE10 đang dùng được | Khách đặt đơn 500.000đ dùng SALE10, rồi mở lại đơn đã lưu | Đơn lưu mã đã dùng là SALE10 |
| T18 | R16 | Mã SALE10 giảm 10% | Khách đặt đơn 500.000đ dùng SALE10, rồi mở lại đơn đã lưu | Đơn lưu số tiền đã giảm là 50.000đ |
| T19 | R17 | Mã LAST còn đúng 1 lượt | 10 khách gửi yêu cầu đặt hàng dùng LAST cùng một lúc | Không quá 1 đơn được giảm bằng LAST; số lượt đã dùng không vượt giới hạn |
| T20 | R17 | Mã FIVE còn đúng 5 lượt | 20 khách gửi yêu cầu đặt hàng dùng FIVE cùng một lúc | Không quá 5 đơn được giảm bằng FIVE; số lượt đã dùng không vượt giới hạn |
| T21 | R18 | Mã ONCE có 1 lượt, đã dùng cho đơn A | Hủy đơn A, rồi khách khác đặt đơn B dùng ONCE | Lượt được trả lại; đơn B được giảm giá bằng ONCE |

Góp ý nhẹ của bước review, chưa sửa:

- T19: Then chỉ yêu cầu "không quá 1 đơn được giảm" nên vẫn đạt khi mọi yêu cầu đều lỗi và không ai dùng được lượt còn lại; nên khẳng định đúng 1 đơn được giảm bằng LAST và số lượt đã dùng tăng đúng 1.
- T20: Then chỉ yêu cầu "không quá 5 đơn được giảm" nên vẫn đạt khi không đơn nào được giảm; vì có 20 yêu cầu cho 5 lượt còn lại, nên khẳng định đúng 5 đơn được giảm bằng FIVE và số lượt đã dùng tăng đúng 5.
