# Runbook trợ lý release notes

**Phụ trách:** [@truongha3](https://github.com/truongha3): duyệt note trước khi đăng, xem `status`, đọc góp ý, quyết định đổi phiên bản. Chưa có người thay.

Mọi lệnh chạy trong `W03/`.

## Phát hành một bản

1. `bash run.sh draft <tag> <base>..<head>`, trong đó base là head của bản trước.
2. Đọc `outputs/<tag>.md`, so với commit được dẫn ở cuối mỗi dòng.
3. `bash run.sh publish <tag>` đưa lên GitHub ở dạng draft, chỉ người có quyền ghi vào repo thấy. Thêm `--live` để công khai. Lệnh từ chối nếu note có secret, email, link ngoài repo, HTML hoặc @nhắc tên, kể cả do sửa tay. Lệnh không kiểm lại số và nội dung câu, phần đó do người duyệt.

## Theo dõi

`bash run.sh status` sau mỗi lần phát hành và mỗi đầu tuần. Lệnh thoát mã 1 khi có chỉ số vượt ngưỡng trong `slo.json`, khi không đọc được góp ý, hoặc khi trợ lý đang tắt. Mọi lần gọi, kể cả lần hỏng, nằm trong `logs/runs.jsonl`.

## Rollback và tắt

| Việc | Lệnh |
| --- | --- |
| Quay về phiên bản trợ lý trước (model và prompt) | `bash run.sh rollback` |
| Rút một bản note đã đăng | `bash run.sh unpublish <tag>` |
| Tắt mọi lần gọi model mới | `bash run.sh off`, mở lại bằng `bash run.sh on` |
| Quay lại code của trợ lý | `git revert <commit>` |

`rollback` đổi `state.json` và chỉ lùi được một lần: gọi lần nữa thì dừng, không bật lại bản vừa bỏ. Muốn đổi tiếp thì `promote` một phiên bản cụ thể. Commit file này để người khác trong nhóm cũng về bản cũ. Lần gọi đang chạy dở không bị `off` dừng, nhưng tự hết giờ sau tối đa 120 giây. Diễn tập: `bash run.sh drill <tag> <base>..<head>`, kết quả ở `RESULT.md`.

## Sự cố

| Dấu hiệu | Kiểm | Xử lý |
| --- | --- | --- |
| Note đã đăng có dòng sai | Commit dẫn ở cuối dòng | `unpublish`, sửa `outputs/<tag>.md` hoặc soạn lại, `publish`. Lỗi lặp lại thì `rollback` và thêm ca vào `evals/` |
| `DỪNG: không tạo bản nháp` vì cổng kiểm | `reason` và `output` ở dòng cuối `logs/runs.jsonl` | Chạy lại một lần. Vẫn hỏng thì `rollback`, hoặc viết note bằng tay. Không nới cổng kiểm để cho qua |
| `model chạy thật ... khác bản ghim`, hoặc model bị ngừng | `versions/<bản đang bật>/config.json` | Tạo phiên bản mới theo mục dưới |
| Chi phí hoặc thời gian vượt ngưỡng | `status` | Chia nhỏ khoảng commit. Không giảm thì `rollback` |

## Đổi model hoặc prompt

1. Chép thư mục phiên bản đang bật thành số mới trong `versions/`, sửa ở đó. Không sửa phiên bản đã bật.
2. `bash run.sh eval <số mới> 4`
3. `bash run.sh promote <số mới>`. Lệnh từ chối nếu chưa eval đúng nội dung này, có lần không ra kết quả, có lỗi nghiêm trọng, hoặc điểm thấp hơn bản đang bật. Sửa bất kỳ file nào trong `evals/` thì điểm cũ hết giá trị, nên phải eval lại cả bản đang bật.

## Góp ý của người dùng

Chân mỗi bản note có link mở sẵn một issue với tiêu đề `[release-notes]`. `status` đếm và liệt kê các issue này. Góp ý đúng thì thêm một ca vào `evals/` trước khi sửa prompt, rồi đóng issue.
