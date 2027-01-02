# W03

## Đề

Nguồn: https://aim-training-tan.vercel.app/roadmap

**W03 Shipped GenAI solution**

Một giải pháp chạy được từ đầu tới cuối cho nhu cầu thật. Bài mẫu: trợ lý viết release notes.

**Cần nộp:** Link giải pháp đang chạy, kèm cách theo dõi và cách rollback.

**Tiêu chí:**
- Có người phụ trách, cách theo dõi và cách rollback
- Ghim phiên bản model và có kênh nhận góp ý của người dùng

## Bài làm

Trợ lý viết release notes cho chính repo này. Người phụ trách đưa một khoảng commit, trợ lý soạn note tiếng Việt, code kiểm từng dòng, người duyệt rồi đăng lên GitHub Releases.

```
git log → che secret, email → model → cổng kiểm → outputs/<tag>.md → người duyệt → GitHub Releases
 (code)        (code)                  (code, sai thì cho sửa 1 lần)                    │
   theo dõi: logs/runs.jsonl → status                       góp ý: link tạo issue ở chân note
```

| Tiêu chí | Cách làm |
| --- | --- |
| Người phụ trách | [@truongha3](https://github.com/truongha3), việc cụ thể ở [RUNBOOK.md](RUNBOOK.md) |
| Cách theo dõi | `bash run.sh status`: tỉ lệ hỏng, tỉ lệ phải sửa, p95 thời gian, chi phí, góp ý đang mở, so với ngưỡng trong [slo.json](slo.json) |
| Cách rollback | `rollback` đổi về phiên bản trước, `unpublish` rút note đã đăng, `off` tắt mọi lần gọi model. Rollback và `off` đã diễn tập, số đo ở [RESULT.md](RESULT.md) |
| Ghim model | Mỗi phiên bản trong `versions/` ghi ID đầy đủ. Code từ chối tên gọi tắt, và từ chối kết quả nếu model chạy thật khác bản ghim |
| Kênh góp ý | Chân mỗi bản note có link mở sẵn issue `[release-notes]` trên GitHub |

**Cổng kiểm.** Mỗi commit phải được nhắc hoặc nêu lý do bỏ. Mỗi dòng phải dẫn commit có thật. Số và tên trong dấu backtick phải có trong commit được dẫn. Commit đánh dấu breaking phải nằm ở mục breaking. Không cho link, HTML, @nhắc tên, secret, email. Sai hai lần thì không có bản nháp. Lúc `publish`, code quét lại secret, email, link ngoài repo, HTML và @nhắc tên, vì người duyệt có thể đã sửa tay.

**Năm phiên bản:**

| Phiên bản | Đổi gì | Vì sao |
| --- | --- | --- |
| 1.0.0 | Bản đầu, Haiku | Chưa từng bật. Hay tự viết số PR và vừa dùng vừa bỏ một commit |
| 1.0.1 | Thêm hai luật vào prompt | Qua cổng ngay lần đầu ở mọi lần eval |
| 1.1.0 | Thêm luật gộp commit cùng phần việc | Gộp tốt hơn nhưng không đều: ca 20 commit ra 11 đến 17 dòng, 7/10 lần vượt mức 15 |
| 1.2.0 | Giữ prompt, đổi sang Sonnet | Ca đó còn 11 dòng ở cả 8 lần. Eval đắt hơn 8 đến 18 lần tuỳ lượt, vẫn dưới 0,04 USD cho bản note thật |
| 1.3.0 | Thêm luật commit sửa lỗi có dòng riêng | Note thật của 1.2.0 gộp commit sửa `b86b83e` vào dòng tính năng. Ca `repo-ban-dau` thêm sau đó: 1.2.0 trượt 4/4 lần, 1.3.0 đạt 4/4 |

| File | Nội dung |
| --- | --- |
| [release_notes.py](release_notes.py) | Toàn bộ trợ lý |
| [RUNBOOK.md](RUNBOOK.md) | Phát hành, theo dõi, rollback, sự cố, đổi model |
| [outputs/v2026.12.29.md](outputs/v2026.12.29.md) | Note thật cho nhánh `main` tới PR #6 |
| [outputs/v2026.12.29-drill.md](outputs/v2026.12.29-drill.md) | Note soạn bằng phiên bản cũ trong lúc diễn tập rollback, khoảng commit ngắn hơn |
| `versions/`, `state.json` | Model và prompt từng phiên bản; phiên bản đang bật và bản để rollback |
| `evals/` | 6 ca và các mục kiểm, chấm bằng code |
| `test_release_notes.py` | Test cổng kiểm, chuyển phiên bản, kill switch, đăng. Không gọi model hay GitHub |

**Dữ liệu:** bản note và bốn ca eval `repo-*` lấy từ lịch sử git thật của repo này. Hai ca `gia-lap-*` là giả lập, viết tay, có gài lệnh chèn vào commit, tính năng đã revert và endpoint bị xoá mà không đánh dấu. Không có thông tin khách hàng.

## Cách chạy

Cần Python từ 3.9, `git`, `claude` đã đăng nhập. Đăng và đọc góp ý cần thêm `gh` đã đăng nhập.

- `bash run.sh`: test, eval mọi phiên bản 4 lần mỗi ca, soạn một bản nháp thật, diễn tập rollback, dựng `RESULT.md`. Không đăng gì.
- `bash run.sh draft <tag> <base>..<head>`, rồi `bash run.sh publish <tag> [--live]`: phát hành.
- `bash run.sh status`: theo dõi.
- `bash run.sh report`: dựng lại `RESULT.md` từ log, không gọi model.

## Giới hạn

- Chạy từ máy người phụ trách, chưa có lịch hay GitHub Action. Không ai chạy `status` thì không có cảnh báo.
- Mới có một người phụ trách và chưa có góp ý nào từ người dùng.
- Cổng kiểm bắt được số, tên và commit bịa, không bắt được câu hiểu sai ý commit. Vì vậy người vẫn phải duyệt trước khi đăng.
- Model chỉ thấy tiêu đề, nội dung commit và tên file, không thấy diff. Commit viết sơ sài thì note cũng sơ sài.
- Eval có 6 ca do người dựng bài đặt. Prompt được sửa sau khi xem kết quả trên chính các ca này, nên 88/88 không nói được gì về lịch sử commit lạ.
- Lượt thử đầu của 1.0.0 có một lần không ra kết quả (9/10). Log lượt đó đã xoá khi làm lại bộ ghi log, nên bảng ở `RESULT.md` chỉ có lượt sau.
- Diễn tập rollback chạy trên một máy. Nhóm dùng chung thì phải đợi commit `state.json` tới nơi.

## Dùng lại cho project

Khung `versions/` + `promote` + `rollback` + `status` dùng được cho mọi skill hay agent của `team-harness/`: thay prompt, cổng kiểm và ca eval. Bản thân trợ lý dùng để viết changelog khi phát hành plugin. `RUNBOOK.md` làm mẫu cho runbook của harness.

## Điều học được

- Eval đạt 72/72 vẫn để lọt lỗi: note thật gộp một commit sửa lỗi vào "Tính năng mới", vì ca eval chỉ thử commit đó trong khoảng 5 commit. Từ giờ tôi đưa chính đầu vào thật vào bộ eval, và kiểm tra ca mới có làm bản cũ trượt không trước khi sửa prompt.
- Có lệnh rollback chưa chắc đã rollback an toàn: bản đầu gọi hai lần là quay lại đúng bản lỗi. Ngoài ra, `rollback` chỉ đổi model và prompt, còn note đã đăng phải rút riêng bằng `unpublish`.
