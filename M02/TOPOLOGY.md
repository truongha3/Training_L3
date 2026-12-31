# Chọn topology cho bài điều tra sự cố

Bài toán lấy từ [O01](../O01/README.md): tìm nguyên nhân sự cố, bằng chứng nằm ở ba nguồn log, database, cấu hình. Sự cố là dữ liệu giả lập, số token là từ lần chạy thật.

## Quyết định

**Chọn single agent:** một agent chỉ đọc, tự xem cả ba nguồn rồi kết luận. Bội số token dự kiến: **1.0**, khoảng 17 nghìn token mỗi sự cố.

Nếu sau này phải chuyển sang supervisor thì dự kiến tốn khoảng **3.3 lần** token.

**Đã đổi quyết định.** Bản đầu của tài liệu này chọn supervisor có router đứng trước, và ghi rõ single agent là đối chứng còn thiếu, nếu đúng ngang supervisor thì phải chọn single agent. Đo xong thì đúng là như vậy: single agent đúng 30/30, supervisor đúng 29/30. Bảng đầy đủ: [BASELINE.md](../O01/BASELINE.md).

## So bốn topology

Mốc 1.0 là single agent: 17220 token mỗi sự cố, gồm vào, ra và cache.

| Topology | Cách chạy ở bài này | Đúng | Bội số token | Căn cứ | Chọn? |
| --- | --- | --- | --- | --- | --- |
| **Single agent** | Một agent tự đọc cả ba nguồn | 30/30 | **1.0** | Đo, 10 sự cố, 3 lần | **Có** |
| Supervisor | Lập kế hoạch, tối đa 3 worker song song, tổng hợp | 29/30 | 3.3 | Đo, 10 sự cố, 3 lần | Không |
| Hierarchical | Supervisor giao cho 3 trưởng nhóm, mỗi nhóm lại chia việc | chưa đo | khoảng 5 | Ước lượng: mỗi trưởng nhóm thêm một lần lập kế hoạch và một lần tổng hợp, khoảng 10.5 nghìn token | Không |
| Handoffs | Agent log chuyển hẳn cho agent database, rồi cho agent cấu hình | chưa đo | từ 3 | Ước lượng: ba lượt agent, cộng phần lịch sử phải mang theo | Không |

## Vì sao

- **Single agent:** đúng ngang supervisor, rẻ hơn 4.3 lần về tiền và nhanh hơn, 13.7 so với 31.2 giây. Mỗi sự cố chỉ có vài file ngắn nên một agent đọc hết được, và nhìn thẳng cả ba nguồn thay vì qua bản tóm tắt của worker.
- **Không supervisor:** chia việc chỉ có lợi khi một agent không đọc hết được. Ở O01, supervisor thắng router 10/10 so với 6/10 vì router chỉ được xem một nguồn, không phải vì có nhiều agent.
- **Không hierarchical:** một tầng supervisor còn chưa đáng thì thêm tầng càng không.
- **Không handoffs:** hợp khi cần chuyển hẳn quyền điều khiển, ví dụ từ tổng đài sang bộ phận hoàn tiền. Ở đây cần nhìn cả ba nguồn cùng lúc.

## Khi nào đổi quyết định

| Dấu hiệu | Đổi sang |
| --- | --- |
| Log và dữ liệu dài tới mức một agent không đọc hết, hoặc bắt đầu kết luận sai | Đo lại supervisor trên bộ ca đó |
| Nhiều hệ thống, mỗi hệ thống nhiều nguồn, một supervisor không giữ hết kết quả | Hierarchical |
| Cần chuyển hẳn cuộc trao đổi cho một bên có quyền khác | Handoffs |

## Giới hạn

- Dữ liệu mỗi sự cố rất nhỏ, có lợi cho single agent. Kết luận này không áp cho log thật dài hàng nghìn dòng.
- Single agent đúng hết nên bộ ca này không đo được mức tăng chất lượng nào. Muốn thấy khác biệt phải có ca khó hơn.
- Một model (claude-sonnet-5-6), 10 sự cố tự soạn. Lệch một ca có thể là ngẫu nhiên.
- Tham khảo: [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) ghi agent tốn khoảng 4 lần và multi-agent khoảng 15 lần so với chat, tức multi-agent gần 4 lần một agent. Số đo 3.3 ở đây cùng cỡ.
