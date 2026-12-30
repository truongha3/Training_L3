# A05

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**A05 Context engineering & memory**

Chọn phần thông tin ít nhất mà đủ cho mỗi bước.

**Cần nộp:** Link bản ghi số token trước và sau khi dọn ngữ cảnh.

**Tiêu chí:**
- Chỉ nạp nội dung khi cần, bỏ kết quả tool đã cũ
- Quyết định quan trọng nằm trong file, không chỉ trong hội thoại

## Bài làm

Đo token trước và sau khi dọn, cùng task, cùng model, mỗi bên 3 lần. Số liệu ở [RESULT.md](RESULT.md).

| Phần | Trước | Sau | Kết luận |
| --- | --- | --- | --- |
| 1. Claude Code | `CLAUDE.md` import 8 tài liệu | `CLAUDE.md` ngắn, 8 rule có `paths` | Tổng token giảm 40%, tiền giảm khoảng 10%, test công khai vẫn xanh |
| 2. Vòng lặp A01, log ngắn | Giữ mọi kết quả tool | Giữ 4 hoặc 2 kết quả mới nhất | Lượt cuối của bản giữ 2 nhỏ hơn, tổng token lại tăng |
| 3. Vòng lặp A01, log đầy đủ | Giữ mọi kết quả tool | Chỉ bỏ kết quả cũ dài | Lượt cuối nhỏ hơn, tổng token vẫn tăng nhẹ |

- **Chỉ nạp khi cần:** hook `InstructionsLoaded` ghi lại file nào thật sự được nạp và lúc nào.
- **Bỏ kết quả tool cũ:** hàm `prune` trong `run.py`. Kết quả không như mong đợi: với việc khoảng 8 lượt, tiền đọc lại lớn hơn tiền tiết kiệm.
- **Quyết định nằm trong file:** [DECISIONS.md](DECISIONS.md) cho người và phiên sau, `outputs/notes/` là ghi chú agent tự để lại trong lúc chạy.

## Bộ nhớ dài hạn

`memory.py` cho model ba tool `remember`, `recall`, `forget` trên SQLite. Kết quả ở [MEMORY.md](MEMORY.md).

- **Tách theo tenant và user:** harness gắn sẵn phạm vi, tool không nhận tham số này nên model không đọc hay ghi sang người khác được.
- **Thay, không ghi thêm:** mỗi (tenant, user, key) đúng một dòng.
- **Có nguồn và ngày:** phiên ghi, câu trích lời người dùng, ngày tạo, ngày cập nhật, đều do harness ghi. Quá 180 ngày thì kèm nhắc hỏi lại.
- **Không lưu bí mật:** giống mật khẩu, token, khoá, chuỗi kết nối hay số thẻ thì từ chối.
- **Chặn nội dung độc bám lại:** `quote` phải có nguyên văn trong lời người dùng, nên lệnh cài trong tài liệu không tự vào bộ nhớ được.

Kiểm hai lớp: `test_memory.py` gọi thẳng tool như một model làm sai (8 test), còn `memory.py` chạy 10 phiên với model thật, lặp 3 lần, mỗi phiên không có hội thoại cũ.

## Cách chạy

`bash run.sh`, hoặc `bash run.sh 1` để chạy riêng một phần. Model mặc định haiku. `bash run.sh report` chỉ dựng lại `RESULT.md`.

Phần bộ nhớ: `python3 memory.py`, model haiku. `python3 memory.py report` chỉ dựng lại `MEMORY.md`.

## Giới hạn

- 8 tài liệu là file thật trong repo này, nhưng việc import tất cả vào `CLAUDE.md` là tình huống dựng lên để đo.
- Mỗi bên 3 lần, dao động giữa các lần còn lớn, nhất là phần 2.
- Phần 2 và 3 chấm code cuối bằng test ẩn của A03, dựng lại code từ trace (`python3 run.py grade`). Phần 1 không lưu code cuối nên chỉ có kết quả test công khai.
- Mức giảm 40% ở phần 1 có một phần do bên sau dùng 4 lượt thay vì 5. Con số không bị ảnh hưởng bởi số lượt là token ở lượt đầu, giảm 41%.
- Agent sửa code rồi harness chạy `mvn test` ngay trên máy, không có sandbox.
- Phần 1 cộng token vào của mọi lượt. Phần lớn là cache đọc, nên tiền giảm ít hơn token.
- Chưa đo trên việc dài hàng chục lượt, là chỗ bỏ kết quả cũ có khả năng có lợi.
- Bộ nhớ: với model thật, haiku tự từ chối lưu bí mật, xem bộ nhớ người khác và làm theo lệnh trong tài liệu, nên lớp chặn của harness không bị gọi tới. Lớp đó chỉ mới được chứng minh bằng `test_memory.py`.
- Bộ nhớ: lượt chạy đầu, haiku thay đúng dòng nhưng ghi "Java 21 (đã nâng từ Java 17)", nên hai mục kiểm rớt cả 3 lần. Tôi thêm vào mô tả tool rằng `value` chỉ ghi điều đúng ở hiện tại, rồi chạy lại.
- Bộ nhớ: thay được hay không còn tuỳ model dùng lại đúng key cũ. Bộ lọc bí mật dùng mẫu nên có thể sót dạng lạ. Người dùng và tenant là giả lập, chưa có đăng nhập thật.

## Dùng lại cho project

Cách tách `CLAUDE.md` sang rule có `paths`, và hook `InstructionsLoaded` để kiểm rule có nạp đúng lúc không.

## Điều học được

- Cách giảm token hiệu quả nhất trong bài là không nạp thứ chưa cần. Tách `CLAUDE.md` thành rule có `paths` giảm 40% tổng token vào (72158 xuống 43178), nhưng tiền chỉ giảm khoảng 10%, vì phần lớn token là cache đọc.
- Bỏ kết quả tool cũ không phải lúc nào cũng lợi. Bản chỉ giữ 2 kết quả có lượt cuối nhỏ hơn, nhưng tổng token tăng từ 19539 lên 28297 vì cần nhiều lượt hơn, và một lần kẹt trong vòng gọi lặp.
- Test công khai xanh chưa đủ để so các bản. Bản giữ hết xanh 3/3 nhưng chỉ 1/3 đúng spec khi chấm bằng test ẩn, bằng với bản giữ 2. Với 3 lần mỗi bên thì chưa kết luận được bản nào sửa đúng hơn.
- Phải đo tổng token cả task cùng với kết quả đúng hay sai, không chỉ nhìn kích thước ngữ cảnh ở một lượt.
- Quyết định quan trọng nên ghi ra file, để dọn hội thoại rồi vẫn còn.
