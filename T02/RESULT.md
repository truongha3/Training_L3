# Kết quả T02

Sinh bởi run.sh lúc 2026-12-29 10:09. Model: claude-sonnet-5-6.

| Điều cần chứng minh | Kết quả | Log |
|---|---|---|
| stdout chỉ có message JSON-RPC | OK | logs/01-giao-thuc.log |
| Server công bố 2 tool, 1 resource, 1 prompt | OK | logs/01-giao-thuc.log |
| Tool db_search_tables tìm ra bảng | OK | logs/01-giao-thuc.log |
| Resource db://schema trả về đủ 3 bảng | OK | logs/01-giao-thuc.log |
| Prompt tao_dto trả về message role user | OK | logs/01-giao-thuc.log |
| Sai tên bảng: is_error kèm cách sửa, server không dừng | OK | logs/01-giao-thuc.log |
| Claude Code nối được server, model tự gọi tool thành công | OK | logs/02-model-goi-tool.log |
| Người dùng gọi prompt, model làm theo và gọi db_describe_table(orders) | OK | logs/03-nguoi-dung-goi-prompt.log |

## 01-giao-thuc

~~~
REQUEST   initialize {"protocolVersion":"2025-06-18"}
specpilot 0.2.0, capabilities: completions, logging, prompts, resources, tools

REQUEST   tools/list {}
- db_describe_table: Xem cấu trúc của một bảng: tên cột, kiểu, cho phép null, khoá chính. Gọi khi đã biết tên bảng chính xác. Chưa biết thì dùng db_search_tables trước. Không trả về dữ liệu trong bảng, nên không dùng để đếm hay tìm bản ghi.
- db_search_tables: Tìm bảng theo một từ khoá có trong tên bảng hoặc tên cột. Gọi khi chưa biết tên bảng chính xác. Đã biết tên bảng thì dùng db_describe_table. Trả về tên các bảng khớp, không trả về dữ liệu trong bảng.

REQUEST   resources/list {}
- db://schema: Cấu trúc của tất cả các bảng trong database

REQUEST   prompts/list {}
- tao_dto(table): Tạo Java record DTO từ một bảng trong database

REQUEST   tools/call {"name":"db_search_tables","arguments":{"keyword":"customer"}}
is_error=false
Bảng khớp 'customer':
- customers
- orders (cột khớp: customer_id)

REQUEST   resources/read {"uri":"db://schema"}
Bảng customers:
- id BIGINT NOT NULL PK
- name VARCHAR(100) NOT NULL
- email VARCHAR(255) NOT NULL

Bảng order_items:
- id BIGINT NOT NULL PK
- order_id BIGINT NOT NULL
- product_name VARCHAR(200) NOT NULL
- quantity INTEGER NOT NULL
- unit_price DECIMAL(12,2) NOT NULL

Bảng orders:
- id BIGINT NOT NULL PK
- customer_id BIGINT NOT NULL
- status VARCHAR(20) NOT NULL
- total DECIMAL(12,2) NOT NULL
- note VARCHAR(500) NULL
- created_at TIMESTAMP NOT NULL


REQUEST   prompts/get {"name":"tao_dto","arguments":{"table":"orders"}}
role=user
Tạo một Java record làm DTO cho bảng "orders".
1. Gọi db_describe_table để lấy cấu trúc thật, không đoán cột.
2. Tên field dùng camelCase. Cột NOT NULL gắn @NotNull, VARCHAR(n) gắn @Size(max = n).
3. Chỉ trả về code, không giải thích.

REQUEST   tools/call {"name":"db_describe_table","arguments":{"table":"order"}}
is_error=true
Không có bảng 'order'. Hãy dùng db_search_tables để tìm tên đúng rồi gọi lại.

~~~

## 02-model-goi-tool

~~~
NGƯỜI DÙNG   Thông tin khách hàng nằm ở bảng nào, bảng đó có những cột gì? Trả lời ngắn gọn.
MCP SERVER   specpilot=connected
TOOL_USE     mcp__specpilot__db_search_tables {"keyword":"customer"}
TOOL_RESULT  is_error=false
Bảng khớp 'customer':
- customers
- orders (cột khớp: customer_id)
TOOL_USE     mcp__specpilot__db_describe_table {"table":"customers"}
TOOL_RESULT  is_error=false
Bảng customers:
- id BIGINT NOT NULL PK
- name VARCHAR(100) NOT NULL
- email VARCHAR(255) NOT NULL

MODEL        Thông tin khách hàng nằm ở bảng **`customers`**:

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | BIGINT | Khoá chính, NOT NULL |
| `name` | VARCHAR(100) | NOT NULL |
| `email` | VARCHAR(255) | NOT NULL |

Bảng `orders` có cột `customer_id`, nhiều khả năng trỏ tới `customers.id`.
~~~

## 03-nguoi-dung-goi-prompt

~~~
NGƯỜI DÙNG   /mcp__specpilot__tao_dto orders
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

MODEL        ```java
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

public record OrderDto(
        @NotNull Long id,
        @NotNull Long customerId,
        @NotNull @Size(max = 20) String status,
        @NotNull BigDecimal total,
        @Size(max = 500) String note,
        @NotNull LocalDateTime createdAt
) {
}
```
~~~
