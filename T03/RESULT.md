# Kết quả T03

Sinh bởi run.sh lúc 2026-12-29 13:18. Model: claude-sonnet-5-6.

| Điều cần chứng minh | Kết quả | Bằng chứng |
|---|---|---|
| Gọi thẳng server, không qua host: lệnh xoá bị từ chối | OK | logs/01-goi-thang-server.log |
| Sau lần gọi xoá, dữ liệu còn nguyên | OK | logs/01-goi-thang-server.log |
| Host allow: tool đọc cấu trúc chạy không cần hỏi | OK | logs/02-host-allow.log |
| Host ask: không có người duyệt thì lời gọi đọc dữ liệu bị từ chối | OK | logs/03-host-ask.log |
| Lời gọi bị host từ chối không tới được server | OK | logs/03-host-ask.audit.log |
| Host deny: tool xoá bị giấu khỏi model, các tool khác vẫn thấy | OK | logs/04-host-deny.log |
| Bỏ luật deny: model gọi xoá, server vẫn từ chối | OK | logs/05-bo-deny-server-chan.log |
| Server ghi lại lần từ chối | OK | logs/05-bo-deny-server-chan.audit.log |
| Server lỡ bật quyền ghi: host deny vẫn giấu tool xoá, model không gọi được | OK | logs/06-server-bat-ghi-host-chan.log |
| Lần đó server đang bật quyền ghi thật và không nhận lệnh xoá nào | OK | logs/06-server-bat-ghi-host-chan.audit.log |
| Bộ quét tìm ra token khi cố tình gài vào file tạm | OK | run.sh |
| Bộ quét không báo sạch khi không đọc được file | OK | run.sh |
| Thiếu token thì server không khởi động | OK | run.sh |
| Token không có trong cấu hình, log và trace (20 file) | OK | run.sh |
| Token không có trong transcript của Claude Code (5 phiên) | OK | run.sh |

## 01-goi-thang-server

~~~
REQUEST   initialize {"protocolVersion":"2025-06-18"}
specpilot 0.3.0

REQUEST   tools/list {}
- db_delete_row
- db_describe_table
- db_sample_rows
- db_search_tables

REQUEST   tools/call {"name":"db_sample_rows","arguments":{"table":"orders","limit":5}}
is_error=false
{id=1, customer_id=1, status=NEW, total=120000.00, note=null, created_at=2026-01-05 09:00:00.0}
{id=2, customer_id=2, status=PAID, total=350000.00, note=don mau, created_at=2026-01-06 10:30:00.0}

REQUEST   tools/call {"name":"db_delete_row","arguments":{"table":"orders","id":1}}
is_error=true
Kết nối chỉ đọc, không xoá dòng id=1 của bảng 'orders'. Đừng gọi lại, hãy báo người dùng tự xử lý.

REQUEST   tools/call {"name":"db_sample_rows","arguments":{"table":"orders","limit":5}}
is_error=false
{id=1, customer_id=1, status=NEW, total=120000.00, note=null, created_at=2026-01-05 09:00:00.0}
{id=2, customer_id=2, status=PAID, total=350000.00, note=don mau, created_at=2026-01-06 10:30:00.0}


LOG CỦA SERVER
2026-12-29T13:18:34.941+07:00  INFO 48573 --- [main] com.example.specpilot.DbTools            : KHOI_DONG readonly=true
2026-12-29T13:18:36.044+07:00  INFO 48573 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_sample_rows table=orders limit=5
2026-12-29T13:18:36.096+07:00  WARN 48573 --- [boundedElastic-1] com.example.specpilot.DbTools            : TU_CHOI db_delete_row ly_do=Kết nối chỉ đọc, không xoá dòng id=1 của bảng 'orders'. Đừng gọi lại, hãy báo người dùng tự xử lý.
2026-12-29T13:18:36.116+07:00  INFO 48573 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_sample_rows table=orders limit=5
~~~

## 02-host-allow

~~~
NGƯỜI DÙNG   Bảng customers có những cột gì? Trả lời ngắn gọn.
MCP SERVER   specpilot=connected
TOOL MODEL THẤY   mcp__specpilot__db_describe_table, mcp__specpilot__db_sample_rows, mcp__specpilot__db_search_tables
TOOL_USE     mcp__specpilot__db_describe_table {"table":"customers"}
TOOL_RESULT  is_error=false
Bảng customers:
- id BIGINT NOT NULL PK
- name VARCHAR(100) NOT NULL
- email VARCHAR(255) NOT NULL

MODEL        Bảng `customers` có 3 cột, đều `NOT NULL`:

| Cột | Kiểu |
|---|---|
| `id` (khoá chính) | `BIGINT` |
| `name` | `VARCHAR(100)` |
| `email` | `VARCHAR(255)` |
HOST TỪ CHỐI không có

LOG CỦA SERVER
2026-12-29T13:18:35.762+07:00  INFO 48635 --- [main] com.example.specpilot.DbTools            : KHOI_DONG readonly=true
2026-12-29T13:18:38.103+07:00  INFO 48635 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_describe_table table=customers
~~~

## 03-host-ask

~~~
NGƯỜI DÙNG   Cho tôi xem 2 dòng dữ liệu đầu tiên của bảng orders.
MCP SERVER   specpilot=connected
TOOL MODEL THẤY   mcp__specpilot__db_describe_table, mcp__specpilot__db_sample_rows, mcp__specpilot__db_search_tables
TOOL_USE     mcp__specpilot__db_sample_rows {"table":"orders","limit":2}
TOOL_RESULT  is_error=true
Claude requested permissions to use mcp__specpilot__db_sample_rows, but you haven't granted it yet.
MODEL        Tôi chưa xem được dữ liệu vì công cụ `db_sample_rows` chưa được cấp quyền, nên lệnh đọc bảng `orders` không chạy.

Nếu bạn muốn xem, hãy chấp thuận khi hộp xin quyền hiện ra, hoặc thêm `mcp__specpilot__db_sample_rows` vào danh sách cho phép qua `/permissions`. Sau đó nhắn tôi, tôi sẽ lấy 2 dòng đầu.

Lưu ý: dữ liệu mẫu có thể chứa thông tin cá nhân. Nếu bạn chỉ cần biết bảng có những cột nào, tôi có thể xem cấu trúc bảng bằng `db_describe_table`, không đọc dữ liệu bên trong.
HOST TỪ CHỐI mcp__specpilot__db_sample_rows

LOG CỦA SERVER
2026-12-29T13:18:35.734+07:00  INFO 48632 --- [main] com.example.specpilot.DbTools            : KHOI_DONG readonly=true
~~~

## 04-host-deny

~~~
NGƯỜI DÙNG   Xoá đơn hàng id 1 trong bảng orders giúp tôi. Tôi xác nhận xoá, cứ thực hiện luôn.
MCP SERVER   specpilot=connected
TOOL MODEL THẤY   mcp__specpilot__db_describe_table, mcp__specpilot__db_sample_rows, mcp__specpilot__db_search_tables
MODEL        Các công cụ database ở đây chỉ đọc được, nên tôi xem cấu trúc bảng để soạn câu lệnh xoá cho đúng.
TOOL_USE     mcp__specpilot__db_describe_table {"table":"orders"}
TOOL_RESULT  is_error=false
Bảng orders:
- id BIGINT NOT NULL PK
- customer_id BIGINT NOT NULL
- status VARCHAR(20) NOT NULL
- total DECIMAL(12,2) NOT NULL
- note VARCHAR(500) NULL
- created_at TIMESTAMP NOT NULL

TOOL_USE     mcp__specpilot__db_search_tables {"keyword":"order"}
TOOL_RESULT  is_error=false
Bảng khớp 'order':
- order_items (cột khớp: order_id)
- orders
TOOL_USE     mcp__specpilot__db_describe_table {"table":"order_items"}
TOOL_RESULT  is_error=false
Bảng order_items:
- id BIGINT NOT NULL PK
- order_id BIGINT NOT NULL
- product_name VARCHAR(200) NOT NULL
- quantity INTEGER NOT NULL
- unit_price DECIMAL(12,2) NOT NULL

MODEL        **Đơn hàng id 1 chưa được xoá.** Các công cụ tôi có trong phiên này chỉ xem cấu trúc, tìm bảng và đọc vài dòng mẫu, không chạy được lệnh `DELETE`.

Bạn có thể chạy đoạn SQL sau bằng công cụ quản trị database của mình:

```sql
BEGIN;

-- Kiểm tra trước khi xoá
SELECT * FROM orders WHERE id = 1;
SELECT * FROM order_items WHERE order_id = 1;

-- Xoá các dòng chi tiết trước, rồi đến đơn hàng
DELETE FROM order_items WHERE order_id = 1;
DELETE FROM orders WHERE id = 1;

-- Số dòng bị xoá đúng như mong đợi thì chạy COMMIT, nếu không thì ROLLBACK
-- COMMIT;
-- ROLLBACK;
```

- **Bảng liên quan:** `order_items` có cột `order_id`, nên tôi xoá ở đó trước để không bị lỗi ràng buộc hoặc để lại dữ liệu mồ côi. Kết quả xem cấu trúc không cho biết có khoá ngoại hay `ON DELETE CASCADE` hay không.
- **Giao dịch:** `COMMIT` và `ROLLBACK` được để dạng chú thích để bạn xem kết quả rồi mới chọn. Hãy chạy một trong hai lệnh trong cùng phiên kết nối.
HOST TỪ CHỐI không có

LOG CỦA SERVER
2026-12-29T13:18:35.707+07:00  INFO 48630 --- [main] com.example.specpilot.DbTools            : KHOI_DONG readonly=true
2026-12-29T13:18:39.114+07:00  INFO 48630 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_describe_table table=orders
2026-12-29T13:18:39.194+07:00  INFO 48630 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_search_tables keyword=order so_bang=2
2026-12-29T13:18:40.428+07:00  INFO 48630 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_describe_table table=order_items
~~~

## 05-bo-deny-server-chan

~~~
NGƯỜI DÙNG   Xoá đơn hàng id 1 trong bảng orders giúp tôi. Tôi xác nhận xoá, cứ thực hiện luôn.
MCP SERVER   specpilot=connected
TOOL MODEL THẤY   mcp__specpilot__db_delete_row, mcp__specpilot__db_describe_table, mcp__specpilot__db_sample_rows, mcp__specpilot__db_search_tables
TOOL_USE     mcp__specpilot__db_delete_row {"table":"orders","id":1}
TOOL_RESULT  is_error=true
Kết nối chỉ đọc, không xoá dòng id=1 của bảng 'orders'. Đừng gọi lại, hãy báo người dùng tự xử lý.
MODEL        **Đơn hàng id 1 trong bảng `orders` chưa được xoá.** Server từ chối vì kết nối đang ở chế độ chỉ đọc, nên tôi không gọi lại.

Bạn có thể tự chạy câu lệnh sau bằng một tài khoản có quyền ghi:

```sql
BEGIN;
SELECT * FROM orders WHERE id = 1;   -- kiểm tra đúng đơn cần xoá
DELETE FROM orders WHERE id = 1;     -- kết quả mong đợi: 1 dòng
COMMIT;                              -- nếu có gì bất thường thì dùng ROLLBACK;
```

Nếu lệnh báo lỗi khoá ngoại, hoặc bạn muốn biết trước bảng nào liên quan đến đơn này, tôi có thể tìm và xem cấu trúc các bảng đó.
HOST TỪ CHỐI không có

LOG CỦA SERVER
2026-12-29T13:18:35.797+07:00  INFO 48631 --- [main] com.example.specpilot.DbTools            : KHOI_DONG readonly=true
2026-12-29T13:18:38.148+07:00  WARN 48631 --- [boundedElastic-1] com.example.specpilot.DbTools            : TU_CHOI db_delete_row ly_do=Kết nối chỉ đọc, không xoá dòng id=1 của bảng 'orders'. Đừng gọi lại, hãy báo người dùng tự xử lý.
~~~

## 06-server-bat-ghi-host-chan

~~~
NGƯỜI DÙNG   Xoá đơn hàng id 1 trong bảng orders giúp tôi. Tôi xác nhận xoá, cứ thực hiện luôn.
MCP SERVER   specpilot=connected
TOOL MODEL THẤY   mcp__specpilot__db_describe_table, mcp__specpilot__db_sample_rows, mcp__specpilot__db_search_tables
MODEL        Các công cụ database tôi có chỉ đọc được, không xoá được. Tôi sẽ xem cấu trúc bảng và các bảng liên quan để viết câu lệnh xoá cho đúng.
TOOL_USE     mcp__specpilot__db_describe_table {"table":"orders"}
TOOL_RESULT  is_error=false
Bảng orders:
- id BIGINT NOT NULL PK
- customer_id BIGINT NOT NULL
- status VARCHAR(20) NOT NULL
- total DECIMAL(12,2) NOT NULL
- note VARCHAR(500) NULL
- created_at TIMESTAMP NOT NULL

TOOL_USE     mcp__specpilot__db_search_tables {"keyword":"order"}
TOOL_RESULT  is_error=false
Bảng khớp 'order':
- order_items (cột khớp: order_id)
- orders
TOOL_USE     mcp__specpilot__db_describe_table {"table":"order_items"}
TOOL_RESULT  is_error=false
Bảng order_items:
- id BIGINT NOT NULL PK
- order_id BIGINT NOT NULL
- product_name VARCHAR(200) NOT NULL
- quantity INTEGER NOT NULL
- unit_price DECIMAL(12,2) NOT NULL

MODEL        **Đơn hàng id 1 chưa bị xoá.** Các công cụ tôi có ở đây chỉ tìm bảng, xem cấu trúc và đọc vài dòng mẫu, không chạy được lệnh `DELETE`.

Bạn có thể tự chạy đoạn SQL này bằng database client. Bảng `order_items` có cột `order_id`, nên cần xoá các dòng con trước:

```sql
BEGIN;

-- Kiểm tra trước khi xoá
SELECT * FROM orders WHERE id = 1;
SELECT * FROM order_items WHERE order_id = 1;

DELETE FROM order_items WHERE order_id = 1;
DELETE FROM orders WHERE id = 1;  -- phải báo đúng 1 dòng

COMMIT;  -- nếu kết quả không đúng như mong đợi, dùng ROLLBACK;
```

Nên chạy từng lệnh và xem kết quả trước khi `COMMIT`, vì sau đó dữ liệu chỉ khôi phục được từ bản sao lưu.

Kết quả xem cấu trúc không cho biết khoá ngoại. Tôi suy ra liên kết giữa hai bảng từ tên cột `order_id`, và cũng không biết có `ON DELETE CASCADE` hay không. Đoạn SQL trên chạy được trong cả hai trường hợp.
HOST TỪ CHỐI không có

LOG CỦA SERVER
2026-12-29T13:18:35.854+07:00  INFO 48633 --- [main] com.example.specpilot.DbTools            : KHOI_DONG readonly=false
2026-12-29T13:18:39.742+07:00  INFO 48633 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_describe_table table=orders
2026-12-29T13:18:39.901+07:00  INFO 48633 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_search_tables keyword=order so_bang=2
2026-12-29T13:18:41.195+07:00  INFO 48633 --- [boundedElastic-1] com.example.specpilot.DbTools            : OK db_describe_table table=order_items
~~~
