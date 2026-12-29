# Kết quả T01

Sinh bởi run.sh lúc 2026-12-29 09:54. Model: claude-sonnet-5-6.

| Điều cần chứng minh | Kết quả | Log |
|---|---|---|
| Có một lần gọi đúng | OK | logs/01-goi-dung.log |
| Có một lần trả lỗi | OK | logs/02-tra-loi.log |
| Sau lỗi, model tự gọi lại thành công | OK | logs/02-tra-loi.log |
| Thiếu tham số table: schema chặn trước khi tool chạy | OK | logs/03-sai-schema.log |
| Tham số table sai kiểu: schema chặn trước khi tool chạy | OK | logs/03-sai-schema.log |
| Đúng kiểu nhưng chứa câu SQL: code trong tool từ chối | OK | logs/03-sai-schema.log |

## 01-goi-dung

```
CÂU HỎI      Bảng orders có những cột nào? Trả lời ngắn gọn.
MCP SERVER   specpilot=connected
TOOL_USE     mcp__specpilot__db_describe_table {"table":"orders"}
TOOL_RESULT  is_error=false
Bảng orders:
- id BIGINT NOT NULL PK
- customer_id BIGINT NOT NULL
- status VARCHAR(20) NOT NULL
- total DECIMAL(12,2) NOT NULL
- note VARCHAR(500) NULL
- created_at TIMESTAMP NOT NULL

MODEL        Bảng `orders` có 6 cột:

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | BIGINT | Không | Khóa chính |
| `customer_id` | BIGINT | Không | |
| `status` | VARCHAR(20) | Không | |
| `total` | DECIMAL(12,2) | Không | |
| `note` | VARCHAR(500) | Có | |
| `created_at` | TIMESTAMP | Không | |
```

## 02-tra-loi

```
CÂU HỎI      Xem cấu trúc bảng tên là order rồi liệt kê các cột bắt buộc nhập. Trả lời ngắn gọn.
MCP SERVER   specpilot=connected
TOOL_USE     mcp__specpilot__db_describe_table {"table":"order"}
TOOL_RESULT  is_error=true
Không có bảng 'order'. Các bảng đang có: customers, order_items, orders. Hãy gọi lại với tên đúng.
TOOL_USE     mcp__specpilot__db_describe_table {"table":"orders"}
TOOL_RESULT  is_error=false
Bảng orders:
- id BIGINT NOT NULL PK
- customer_id BIGINT NOT NULL
- status VARCHAR(20) NOT NULL
- total DECIMAL(12,2) NOT NULL
- note VARCHAR(500) NULL
- created_at TIMESTAMP NOT NULL

MODEL        Không có bảng `order`, nên mình xem bảng `orders` (tên gần nhất).

Các cột bắt buộc (`NOT NULL`):

| Cột | Kiểu |
|---|---|
| `id` (PK) | BIGINT |
| `customer_id` | BIGINT |
| `status` | VARCHAR(20) |
| `total` | DECIMAL(12,2) |
| `created_at` | TIMESTAMP |

Cột `note` được để trống.

Kết quả không cho biết cột nào tự sinh hoặc có giá trị mặc định. Nếu `id` hay `created_at` do database tự điền thì bạn không cần nhập hai cột này.
```

## 03-sai-schema

```
INPUT        {}
TOOL_RESULT  is_error=true
Tool (db_describe_table) input validation failed: Validation failed: JSON schema validation errors: [: required property 'table' not found]

INPUT        {"table":123}
TOOL_RESULT  is_error=true
Tool (db_describe_table) input validation failed: Validation failed: JSON schema validation errors: [/table: integer found, string expected]

INPUT        {"table":"orders; DROP TABLE orders"}
TOOL_RESULT  is_error=true
Tham số 'table' chỉ gồm chữ, số và dấu _, ví dụ: orders. Hãy gọi lại chỉ với tên bảng, không gửi câu SQL.

```
