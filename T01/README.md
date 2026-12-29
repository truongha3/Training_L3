# T01 Tool schemas

## Đề

**T01** Tool schemas

Model đề xuất tool và tham số, host kiểm tra rồi mới chạy. Bài mẫu: tra trạng thái issue.

**Cần nộp:** Link code định nghĩa tool, kèm log một lần gọi đúng và một lần trả lỗi.

**Tiêu chí:**

- Mô tả tool rõ ràng, input được validate theo schema
- Lỗi trả về là is_error kèm lý do để model sửa được

## Bài làm

Tool `db_describe_table(table)`: xem cấu trúc một bảng (cột, kiểu, null, khoá chính). Viết bằng Java, Spring AI, chạy thành MCP server qua stdio, Claude Code là host.

Đề gợi ý bài mẫu tra trạng thái issue. Bài này giữ cùng cơ chế nhưng đổi sang tra cấu trúc bảng, để dùng được khi viết spec và DTO.

Ba vai trong bài này:

- **Model** đề xuất tool và tham số.
- **Claude Code (host)** duyệt quyền: `run.sh` chỉ cho phép đúng tool này qua `--allowedTools`.
- **MCP server** validate: SDK kiểm theo schema, rồi code trong tool kiểm nội dung.

**Dữ liệu giả lập:** 3 bảng `customers`, `orders`, `order_items` trong [schema.sql](src/main/resources/schema.sql), chạy trên H2 trong bộ nhớ. Không có dữ liệu khách hàng.

| Tiêu chí | Nằm ở đâu |
|---|---|
| Mô tả tool rõ ràng | `description` trong [DbSchemaTools.java](src/main/java/com/example/specpilot/DbSchemaTools.java): làm gì, khi nào gọi, khi nào không |
| Input được validate theo schema | MCP SDK chặn input thiếu `table` hoặc sai kiểu trước khi tool chạy. Sau đó code kiểm tiếp dạng tên và bảng có tồn tại không. Log: `logs/03-sai-schema.log` |
| Lỗi là is_error kèm lý do | Hàm `reject`: trả `isError = true`, nêu các bảng đang có và cách gọi lại. Log: `logs/02-tra-loi.log` |

## Cách chạy

Cần Java từ 17, Claude Code đã đăng nhập, `jq`. Lần build đầu cần mạng để tải thư viện.

```bash
cd T01
sh mvnw -q package   # build và chạy test
bash run.sh          # ghi logs/ và RESULT.md
```

Đổi model: `MODEL=opus bash run.sh`. Kết quả lần chạy gần nhất ở [RESULT.md](RESULT.md), do script sinh từ log.

## Giới hạn

- Chỉ có 1 tool và 2 câu hỏi qua model, mỗi câu chạy 1 lần. Chưa đo tỉ lệ model chọn đúng tool và tham số.
- Log 03 do script gửi thẳng tới server, không phải do model gọi.
- Tham số thừa không bị từ chối, vì schema chưa có `additionalProperties: false`.
- Quy tắc tên bảng (chữ, số, dấu `_`) nằm trong code, chưa khai trong schema, nên model chỉ biết sau khi bị từ chối.
- Lỗi sai schema do SDK sinh ra bằng tiếng Anh, chưa kèm gợi ý sửa như lỗi do code trả về.
- Tool được cấp quyền sẵn, nên log chưa có lần nào host từ chối.
- Mới chạy trên H2, chưa thử với MySQL thật.
- Trước khi nối database thật cần làm thêm: giới hạn danh sách bảng trong thông báo lỗi (hiện trả về mọi tên bảng), xử lý và test lỗi mất kết nối.

## Dùng lại cho project

- MCP server chỉ đọc cho `.mcp.json` của harness: đổi `datasource` sang database dev với tài khoản chỉ có quyền đọc, và thêm JDBC driver tương ứng.
- Mẫu hàm `reject` (lý do, giá trị hợp lệ, cách gọi lại) dùng được cho các tool khác.

## Điều học được

- Claude Code (host) là bên quyết định tool có được chạy hay không. Model chỉ gợi ý tool và chọn tham số.
- Lỗi tool nên trả `is_error` kèm lý do để model biết sai ở đâu và tự sửa, ví dụ `order` thành `orders` trong log 02. Nếu exception làm vòng lặp dừng luôn thì phải chạy lại từ đầu, tốn token.
- Schema chỉ kiểm input có đủ trường và đúng kiểu, nên phải validate thêm bằng code để chắc chắn nội dung đúng. Ví dụ `order` đúng kiểu chuỗi nhưng không có bảng đó.
