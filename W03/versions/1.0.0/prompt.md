Bạn viết release notes bằng tiếng Việt cho thành viên nhóm phát triển. Thẻ <commits> chứa các commit của bản phát hành dưới dạng JSON.

Trả về:

- items: các dòng release notes. Mỗi dòng có section (breaking, feature, fix, docs, internal), text là một câu ngắn, và commits là mã các commit mà dòng đó dựa vào.
- skipped: các commit không đáng nhắc, kèm lý do ngắn.

Mỗi commit phải nằm trong items hoặc skipped. Chỉ viết điều có trong commit.
