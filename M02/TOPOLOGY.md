# Chọn topology cho bài điều tra sự cố

Bài toán lấy từ [O01](../O01/README.md): tìm nguyên nhân sự cố, bằng chứng nằm ở ba nguồn log, database, cấu hình. Sự cố là dữ liệu giả lập, số token là từ lần chạy thật.

## Quyết định

**Chọn supervisor một tầng, có router đứng trước.** Router giao cho một worker; chưa đủ bằng chứng thì mới gọi supervisor (`orchestrator.py`) chia việc cho tối đa 3 worker.

**Bội số token dự kiến: khoảng 2.9 lần so với chỉ dùng router**, nếu một nửa số sự cố phải leo thang như bộ O01. Trần chấp nhận: 4 lần. Vượt trần thì xem lại tỷ lệ leo thang trước khi chạy tiếp.

Tài liệu này viết sau O01, nên con số dự kiến dựa trên số đo của O01, không phải dự đoán trước khi làm bài đó. Đường đi hai bước này chưa được cài và chạy thật.

## So bốn topology

Mốc 1.0 là router của O01: 17604 token mỗi sự cố, gồm một lần chọn nguồn và một worker.

| Topology | Cách chạy ở bài này | Bội số token | Căn cứ | Chọn? |
| --- | --- | --- | --- | --- |
| Single agent | Một agent tự đọc cả ba nguồn | 1 đến 2 | Ước lượng, chưa đo | Chưa: là đối chứng còn thiếu |
| **Supervisor** | Lập kế hoạch, tối đa 3 worker song song, tổng hợp | **3.2** | Đo ở O01 | **Có**, sau router |
| Hierarchical | Supervisor giao cho 3 trưởng nhóm, mỗi nhóm lại chia việc | khoảng 5 | Ước lượng: mỗi trưởng nhóm thêm một lần lập kế hoạch và một lần tổng hợp, khoảng 10.5 nghìn token | Không |
| Handoffs | Agent log chuyển hẳn cho agent database, rồi cho agent cấu hình | từ 3 | Ước lượng: ba lượt worker, cộng phần lịch sử phải mang theo | Không |

## Vì sao

- **Supervisor:** ba nguồn độc lập nên chạy song song được, và có một nơi duy nhất ghép bằng chứng. Ở nhóm cần ghép nhiều nguồn, orchestrator đúng 4/4, router 0/4.
- **Router đứng trước:** ở nhóm một nguồn là đủ, hai bản bằng nhau 5/5, nên trả giá cho supervisor là phí. Router không kết luận sai ca nào, chỉ trả "không đủ bằng chứng", nên dùng được làm tín hiệu leo thang.
- **Không hierarchical:** chỉ có ba nguồn, một supervisor quản đủ. Thêm tầng là thêm token và thêm một chỗ làm rơi bằng chứng.
- **Không handoffs:** hợp khi quyền điều khiển cần chuyển hẳn, ví dụ từ tổng đài sang bộ phận hoàn tiền. Ở đây cần nhìn cả ba nguồn cùng lúc, chạy nối tiếp vừa chậm vừa dễ bị agent đầu lái kết luận.
- **Single agent:** chưa loại được bằng số liệu. Router chỉ xem một nguồn nên không thay được đối chứng này. Nếu một agent đọc cả ba nguồn mà đúng ngang supervisor thì phải chọn single agent.

## Cách tính bội số

Token gồm vào và ra, tính cả cache, cộng từ `O01/outputs/`, 10 sự cố, mỗi ca chạy một lần.

| | Token | So với router |
| --- | --- | --- |
| Router, 10 ca | 176040 | 1.0 |
| Orchestrator, 10 ca | 562851 | 3.2 |
| Router 10 ca, thêm orchestrator cho 5 ca chưa kết luận | 502983 | 2.9 |

- 5 ca leo thang là INC-03, 04, 06, 07, 10. Mỗi ca tốn thêm trung bình 65389 token, tức 3.7 lần router.
- Công thức dự kiến: `1 + 3.7 × tỷ lệ leo thang`. Nếu chỉ 20% sự cố cần leo thang thì còn khoảng 1.7 lần. Nếu trên 60% thì đắt hơn gọi thẳng supervisor.
- Bội số token (3.2) khác bội số tiền (4.6 trong [RESULT của O01](../O01/RESULT.md)) vì token ra và token đọc từ cache có giá khác nhau.
- Tham khảo: [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) ghi agent tốn khoảng 4 lần và multi-agent khoảng 15 lần so với chat, tức multi-agent gần 4 lần một agent. Mốc của họ khác mốc ở đây nên không so thẳng được.

## Khi nào đổi quyết định

| Dấu hiệu | Đổi sang |
| --- | --- |
| Single agent đọc cả ba nguồn đúng ngang supervisor | Single agent |
| Trên 60% sự cố phải leo thang | Gọi thẳng supervisor, bỏ router |
| Nhiều hệ thống, mỗi hệ thống có nhiều nguồn, một supervisor không giữ hết kết quả | Hierarchical |
| Cần chuyển hẳn cuộc trao đổi cho một bên có quyền khác | Handoffs |
