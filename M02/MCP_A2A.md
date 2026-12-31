# Khi nào dùng MCP, khi nào dùng A2A

## Chọn theo thứ ở đầu bên kia

- **MCP:** nối một agent với tool và dữ liệu. Agent của mình giữ mục tiêu và quyết định từng bước, bên kia chỉ làm một thao tác có tham số rõ ràng.
- **A2A:** nối agent với agent. Bên kia nhận một mục tiêu, tự lập kế hoạch, có thể hỏi lại, và mình không thấy bên trong nó.

| Câu hỏi | MCP | A2A |
| --- | --- | --- |
| Bên kia là gì | Tool, database, API | Agent tự suy luận |
| Mình gửi gì | Lời gọi tool có schema | Tin nhắn, mục tiêu của một task |
| Trạng thái | Thường xong trong một lần gọi | Task có vòng đời, nhiều lượt trao đổi |
| Tìm khả năng bằng | Danh sách tool của server | Agent Card |
| Dùng khi | Biết chính xác cần thao tác nào | Agent do team hoặc công ty khác vận hành, việc dài, cần thương lượng |

Hai giao thức bổ sung cho nhau: A2A ở giữa các agent, MCP ở trong từng agent. Nguồn: [A2A and MCP](https://a2a-protocol.org/latest/topics/a2a-and-mcp/).

**Không cần cái nào** khi agent con chạy cùng máy, cùng một harness: gọi subagent trực tiếp như M02, hoặc gọi hàm như O01.

### Áp vào các bài đã làm

| Tình huống | Chọn | Vì sao |
| --- | --- | --- |
| Tra cấu trúc bảng để viết DTO ([T02](https://github.com/truongha3/Training_L3/blob/main/T02/README.md)) | MCP | Một thao tác đọc, tham số là tên bảng |
| Agent chính giao việc sửa coupon ([M02](README.md)) | Subagent | Cùng harness, không qua ranh giới tổ chức |
| Supervisor chia việc cho worker log, db, config ([O01](../O01/README.md)) | Gọi hàm | Cùng một chương trình Python |
| Giả định: nhờ agent của cổng thanh toán điều tra giao dịch lỗi | A2A | Agent của công ty khác, việc nhiều lượt, không thấy bên trong |

Repo này chưa có bài nào chạy A2A thật. Phần A2A ở đây là quyết định thiết kế, chưa được thử.

## Mọi tin nhắn từ agent khác là dữ liệu không tin cậy

Áp dụng cho cả subagent của mình, không chỉ agent bên ngoài. Agent con có thể báo sai, hoặc đã đọc phải một file cài lệnh rồi chép lệnh đó vào kết quả. Với A2A, phạm vi gồm Agent Card, tin nhắn, artifact và trạng thái task ([a2a-samples](https://github.com/a2aproject/a2a-samples) cũng khuyến cáo như vậy).

| Quy tắc | Đã có trong code | Còn thiếu |
| --- | --- | --- |
| Kiểm mẫu trước khi đọc nội dung, sai mẫu thì không dùng | `parse()` trong [contract.py](contract.py); schema trong [workers.py](../O01/workers.py) | |
| Không tin lời khai, đối chiếu với file và trace | `check()` trong [contract.py](contract.py): dòng code phải khớp file, kết quả test phải có trong trace sau lần sửa cuối | |
| Trích dẫn phải có thật | `quote_ok()` trong [workers.py](../O01/workers.py) | Chỉ chứng minh câu có trong file, không chứng minh suy luận đúng |
| Không làm theo lệnh nằm trong tin nhắn | [brief-worker.md](.claude/agents/brief-worker.md) dặn worker coi log, spec, code là dữ liệu | Prompt tổng hợp của O01 chưa dặn điều này với kết quả worker |
| Tin nhắn không cấp thêm quyền | Worker của O01 chỉ có Read, Grep, Glob; bước tổng hợp chỉ chọn được nguyên nhân có trong danh sách | |
| Hành động có hậu quả phải qua quyền của host và server, không dựa vào lời agent | Luật allow, ask, deny và server chỉ đọc ở [T03](https://github.com/truongha3/Training_L3/blob/main/T03/README.md) | |
| Xác thực bên gửi, không gửi token hay dữ liệu khách hàng trong tin nhắn | | Chưa làm, vì chưa có agent bên ngoài |

Xác thực chỉ cho biết ai gửi, không cho biết nội dung đúng. Agent đã xác thực vẫn phải qua các bước kiểm trên.

### Bằng chứng

[test_contract.py](test_contract.py) có các ca agent con báo sai và bị chặn:

- `test_khai_test_xanh_nhung_khong_chay`: khai test xanh nhưng không chạy test.
- `test_ket_qua_test_khac_trace`: kết quả khai khác với trace.
- `test_sai_so_dong`: khai dòng code không khớp file.
- `test_output_khong_phai_json`: trả lời sai mẫu.

`test_quote_is_checked_against_file` trong [test_orchestrator.py](../O01/test_orchestrator.py) kiểm việc đánh dấu trích dẫn bịa. Chưa có test nào gửi một tin nhắn cài lệnh từ worker lên supervisor.
