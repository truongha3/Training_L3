# T02 MCP architecture

## Đề

**T02** MCP architecture

Hiểu vai trò host, client, server và dựng được một MCP server đơn giản. Bài mẫu: server tìm kiếm issue.

**Cần nộp:** Link repo MCP server, kèm ảnh hoặc video client gọi được server.

**Tiêu chí:**

- Phân biệt được tools, resources và prompts
- Giải thích được khi nào dùng stdio, khi nào dùng Streamable HTTP

## Bài làm

MCP server `specpilot`: tra cấu trúc database để viết spec và DTO. Viết bằng Java, Spring AI, chạy qua stdio, Claude Code là host.

Đề gợi ý bài mẫu tìm kiếm issue. Bài này giữ cùng cơ chế (tìm theo từ khoá rồi xem chi tiết) nhưng đổi sang tìm bảng, nối tiếp T01. Phần đọc schema chép từ T01 để thư mục này chạy độc lập.

**Dữ liệu giả lập:** 3 bảng `customers`, `orders`, `order_items` trong [schema.sql](src/main/resources/schema.sql), chạy trên H2 trong bộ nhớ. Không có dữ liệu khách hàng.

### Host, client, server

| Vai trò | Trong bài này | Làm gì |
|---|---|---|
| Host | Claude Code | Chạy model, duyệt quyền gọi tool, quản lý các client |
| Client | Kết nối bên trong Claude Code, mỗi server một client | Bắt tay `initialize`, gửi request JSON-RPC, nhận kết quả |
| Server | `specpilot-mcp.jar` | Công bố và thực thi tool, resource, prompt |

Model không nói chuyện thẳng với server: model đề xuất, host duyệt, client gửi.

### Tools, resources, prompts

| | Ai chọn dùng | Dùng để | Trong bài này |
|---|---|---|---|
| Tool | Model | Làm một việc có tham số, có thể gây tác dụng phụ | `db_search_tables`, `db_describe_table` ([DbTools.java](src/main/java/com/example/specpilot/DbTools.java)), cả hai chỉ đọc |
| Resource | App hoặc người dùng | Đưa dữ liệu có URI vào context để đọc | `db://schema` ([DbResources.java](src/main/java/com/example/specpilot/DbResources.java)) |
| Prompt | Người dùng | Chạy một mẫu câu lệnh soạn sẵn | `tao_dto(table)` ([DbPrompts.java](src/main/java/com/example/specpilot/DbPrompts.java)) |

Cùng là cấu trúc bảng nhưng có hai đường: tool khi model tự thấy cần một bảng, resource khi người dùng muốn đưa sẵn cả schema vào.

### stdio hay Streamable HTTP

| | stdio | Streamable HTTP |
|---|---|---|
| Cách chạy | Host tự mở server thành tiến trình con, trao đổi qua stdin/stdout | Server chạy riêng, client gọi qua một endpoint HTTP |
| Dùng khi | Server ở cùng máy, một người dùng, cần đọc file hoặc database local | Server đặt ở xa, nhiều người dùng chung |
| Xác thực | Không có lớp đăng nhập riêng, server chạy với quyền của người mở nó | Cần xác thực (OAuth), HTTPS, kiểm header `Origin` |
| Lưu ý | stdout chỉ dành cho message, log phải ghi ra stderr hoặc file | Phải lo triển khai, giới hạn truy cập, theo dõi |

Bài này dùng stdio vì server chạy trên máy từng người và chỉ phục vụ người đó. Log được ghi vào `logs/server.log`, tắt hẳn log ra stdout trong [application.yml](src/main/resources/application.yml).

Khi cả team dùng chung một server thì chuyển sang Streamable HTTP: đổi dependency sang `spring-ai-starter-mcp-server-webmvc`, bỏ `stdio: true` (mặc định của `spring.ai.mcp.server.protocol` đã là `streamable`), bỏ `web-application-type: none`, rồi thêm xác thực và HTTPS. Phần này chưa chạy thử.

## Cách chạy

Cần Java từ 17, Claude Code đã đăng nhập, `jq`. Lần build đầu cần mạng để tải thư viện.

```bash
cd T02
sh mvnw -q package   # build và chạy test
bash run.sh          # ghi logs/ và RESULT.md
```

Đổi model: `MODEL=opus bash run.sh`. Kết quả lần chạy gần nhất ở [RESULT.md](RESULT.md), do script sinh từ log.

Thử tay trong Claude Code:

```bash
claude --mcp-config mcp.json --strict-mcp-config
```

| Gõ | Thấy gì |
|---|---|
| `/mcp` | `specpilot` đã kết nối |
| `Thông tin khách hàng nằm ở bảng nào, có những cột gì?` | Model tự gọi tool, Claude Code hỏi quyền |
| `@`, chọn `specpilot:db://schema`, rồi hỏi `có mấy bảng?` | Resource được đính kèm vào câu hỏi |
| `/mcp__specpilot__tao_dto orders` | Prompt chạy như slash command |

Ảnh chụp khi thử tay (model Opus 5.6):

Model tự gọi tool của `specpilot` 2 lần rồi trả lời:

![Claude Code gọi tool của specpilot](claude-code.png)

Người dùng đính kèm resource bằng `@specpilot:db://schema`:

![Claude Code đọc resource db://schema](claude-code2.png)

## Giới hạn

- Mỗi câu hỏi qua model chạy 1 lần. Chưa đo tỉ lệ model chọn đúng tool và tham số.
- `run.sh` chỉ kiểm resource bằng cách gửi request thẳng tới server, vì `claude -p` không đính kèm `@specpilot:db://schema`. Phần dùng trong Claude Code được thử tay 1 lần, xem ảnh ở mục Cách chạy.
- `db://schema` trả về mọi bảng. Database lớn thì tốn context, cần tách mỗi bảng một URI.
- `db_search_tables` chỉ khớp chuỗi trong tên bảng và tên cột, không hiểu từ đồng nghĩa hay tiếng Việt. Model phải tự đổi "khách hàng" thành `customer`.
- Prompt chèn nguyên tham số `table` vào câu lệnh, chưa kiểm dạng tên.
- Chưa có phân quyền ngoài việc chỉ có tool đọc. Phần này thuộc T03.
- Mới chạy trên H2 và qua stdio, chưa thử MySQL thật và Streamable HTTP.

## Dùng lại cho project

- `mcp.json` là mẫu cho `.mcp.json` của harness. Thay `datasource` bằng database dev với tài khoản chỉ có quyền đọc và thêm JDBC driver.
- Prompt `tao_dto` là mẫu để đóng gói việc lặp lại của team thành slash command.
- Hàm `protocol` trong `run.sh` kiểm được một MCP server stdio mà không tốn lượt gọi model.

## Điều học được

- Khi cần thông tin chính xác từ database thì phải có code chạy thật để lấy, không để model tự tạo ra. Trong log 02, model gọi `db_search_tables` rồi `db_describe_table` mới trả lời các cột của `customers`.
- Model chỉ chọn tool và tham số. Claude Code (host) duyệt quyền và chuyển lời gọi, MCP server mới là bên chạy code đọc database, rồi kết quả được đưa lại cho model.
- Tool, resource và prompt khác nhau ở chỗ ai chọn dùng: tool do model chọn, resource do app hoặc người dùng chọn (gõ `@`), prompt do người dùng chọn (gõ `/`).
- Bài này dùng stdio vì server chạy cùng máy và chỉ phục vụ một người. Nếu cả team dùng chung thì chuyển sang Streamable HTTP, kèm xác thực và HTTPS.
