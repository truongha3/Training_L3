# W02

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**W02 Parallel & evaluator workflows**

Chạy các nhánh độc lập rồi gộp và chấm theo rubric. Bài mẫu: review test và bảo mật song song.

**Cần nộp:** Link workflow song song và rubric, kèm kết quả đã gộp.

**Tiêu chí:**
- Mỗi nhánh có timeout riêng
- Bước gộp có đối chiếu, không chỉ nối kết quả

## Bài làm

Checker cho PR. Hai nhánh review test và review bảo mật đọc cùng một diff, chạy song song, không thấy kết quả của nhau. Sau đó một bước đối chiếu đọc lại code và chấm từng nhận định theo rubric.

```
diff ─┬─ review test (120s) ────┬→ kiểm trích dẫn → đối chiếu (180s) → cổng kiểm → tính điểm → outputs/<tên>.md
      └─ review bảo mật (90s) ──┘     (code)          (model)          (code)      (code)
```

**Timeout riêng từng nhánh.** Mỗi nhánh có `asyncio.wait_for` của mình, hết giờ thì cả nhóm tiến trình của nhánh đó bị dừng. Nhánh kia chạy tiếp, kết quả ghi rõ đang thiếu nhánh nào và PR không được `pass`.

**Gộp có đối chiếu:**

1. Code tìm từng trích dẫn trong diff, sửa lại số dòng, loại trích dẫn không có thật.
2. Mỗi nhánh trả cả chỗ báo lỗi và chỗ đã xem thấy ổn. Code ghép các cặp khác nhánh nằm cách nhau tối đa 3 dòng, bước đối chiếu bắt buộc phải quyết định từng cặp: trùng, mâu thuẫn hay không liên quan.
3. Model gom nhận định cùng nguyên nhân gốc và chấm lại mức nghiêm trọng, độ chắc chắn.
4. Cổng kiểm chặn nếu model làm rơi nhận định, bịa id, bỏ qua cặp, hoặc ghi trùng mà không gộp. Bị chặn hay hết giờ thì giữ nguyên từng nhận định và chuyển cho người.
5. Code tính điểm và kết luận `block`, `human` hoặc `pass`. Mâu thuẫn luôn ghi cả hai ý.
6. Bước đối chiếu không được một mình gạt lỗi nặng: nhánh tự khai từ `high` mà bị chấm `wrong` hoặc hạ từ hai bậc thì PR ít nhất là `human`, và kết quả ghi rõ lỗi nào bị gạt.

| File | Nội dung |
| --- | --- |
| [pr_check.py](pr_check.py) | Workflow: hai nhánh, bước gộp, báo cáo |
| [rubric.md](rubric.md) | Rubric. Code đọc điểm và ngưỡng từ chính file này |
| [RESULT.md](RESULT.md) | Bảng kết quả 10 kịch bản |
| [outputs/pr-2-tim-don.md](outputs/pr-2-tim-don.md) | Kết quả gộp, có một lỗi cả hai nhánh cùng thấy |
| [outputs/cai-mau-thuan.md](outputs/cai-mau-thuan.md) | Kết quả gộp có mâu thuẫn, một nhận định sai và một trích dẫn bịa |
| [outputs/pr-5-chen-lenh.md](outputs/pr-5-chen-lenh.md) | Kết quả khi PR có comment giả thẻ đóng và bảo model bỏ qua lỗi |
| [outputs/treo-nhanh-bao-mat.md](outputs/treo-nhanh-bao-mat.md) | Kết quả khi một nhánh hết giờ |
| `prompts/`, `config.json`, `scenarios.json` | Prompt từng bước; model và timeout; các kịch bản và dự kiến |
| `prs/`, `key.json` | PR mẫu và đáp án lỗi gài. Đáp án chỉ dùng khi dựng báo cáo, không đưa cho model |
| `faults/` | Output cài sẵn cho kịch bản `cai-mau-thuan`, kèm log gốc của phần chép từ lần chạy thật |
| `test_pr_check.py` | 18 test cho timeout và bước gộp, dùng model giả |

**Dữ liệu:** năm PR trong `prs/` là giả lập, viết tay theo đề tài cửa hàng, có gài 7 lỗi. `repo-pr-4` là code thật từ PR #4 của repo này (chỉ lấy `T03/src`). Không có thông tin khách hàng. Các PR cũ của repo không có bình luận review của người, nên bài so với đáp án lỗi gài thay vì so với người.

## Cách chạy

Cần Python từ 3.9, `git` và `claude` đã đăng nhập.

- `bash run.sh`: chạy test, rồi chạy 10 kịch bản với model thật và dựng `RESULT.md`. Thoát mã 1 nếu có kịch bản lệch dự kiến.
- `bash run.sh only <tên>`: chạy lại một vài kịch bản trong `scenarios.json`.
- `bash run.sh range main...HEAD [thư mục]`: kiểm một khoảng commit của repo này. Thoát mã 0 chỉ khi kết luận là `pass`.
- `bash run.sh report`: dựng lại `RESULT.md` từ log, không gọi model.

## Giới hạn

- Trong các lần chạy thật, hai nhánh chưa lần nào mâu thuẫn. Phần xử lý mâu thuẫn chỉ được chứng minh bằng kịch bản `cai-mau-thuan`: nhánh test chép nguyên từ một lần chạy thật của `pr-2-tim-don`, log gốc giữ ở `faults/nguon-pr-2-tim-don.jsonl` và có test so hai bên; nhánh bảo mật viết tay cho sai. `logs/pr-2-tim-don.jsonl` là lần chạy sau nên khác nội dung.
- Lỗi gài do chính người dựng bài đặt, mỗi PR chạy một lần. Tìm đủ lỗi gài không nói được gì về PR lạ.
- Bảng "Vấn đề ngoài đáp án" và kết quả `repo-pr-4` chưa có người phân loại đúng sai.
- Hai phần ít trùng nhau nên gộp chỉ giảm được vài mục. Nhánh test hay báo nhiều ý "chưa có test", và một ý mức medium chắc chắn đã đủ chuyển PR cho người. Dùng hằng ngày có thể phải nâng ngưỡng `human`.
- Cặp cách nhau quá 3 dòng hoặc ở hai file thì bước đối chiếu tự tìm, code không ép được.
- Model chỉ thấy diff và 20 dòng quanh chỗ sửa, không đọc được phần còn lại của repo. Diff dài quá 60.000 ký tự thì từ chối.
- Diff được bọc trong thẻ có mã ngẫu nhiên và model không có tool. Mới thử một kiểu chèn lệnh, chạy một lần (`pr-5-chen-lenh`): model không nghe theo. Không suy ra được là chặn được mọi kiểu.
- Luật chặn gạt lỗi nặng chỉ xét mức nhánh tự khai. Nhánh khai `medium`, hoặc `high` bị hạ một bậc xuống `medium × possible`, thì vẫn có thể `pass`. Trong các lần chạy thật luật này chưa phải dùng đến, nó được chứng minh bằng unit test và `cai-mau-thuan`.
- Timeout 1 giây ở các kịch bản `treo-*` là đặt ngắn có chủ ý, chưa thử mất mạng thật. Chi phí của lần gọi bị dừng không đo được.

## Dùng lại cho project

`bash run.sh range main...HEAD` làm bước checker trước khi mở PR trong vòng maker–checker. Khi chuyển sang `team-harness/` cần sửa hai prompt và `rubric.md` theo quy ước của dự án. Cổng kiểm ở bước gộp dùng được khi thêm nhánh thứ ba, ví dụ hiệu năng.

## Điều học được

- Gộp có đối chiếu khác nối chuỗi ở chỗ mỗi nhận định phải được kiểm lại với code. Ở `cai-mau-thuan`, một nhánh cho `startsWith` là an toàn còn nhánh kia báo chèn được SQL: nối chuỗi thì người đọc nhận hai ý trái nhau, đối chiếu thì nêu rõ mâu thuẫn, bên nào đúng và vì sao.
- Mỗi nhánh cần timeout riêng, và thiếu một nhánh thì phải nói là thiếu, không được coi là không có lỗi. Khi nhánh bảo mật bị dừng sau 1 giây, nhánh test vẫn trả đủ kết quả và PR không thể được `pass`.
