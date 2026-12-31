# Vòng lặp tool use với model thật chạy local

Sinh bởi `agent/loop.py`. Model: llama3.2 qua `http://localhost:11434/v1/messages`. Mỗi kịch bản 3 lần.

Bảng này kiểm phần việc của vòng lặp. Model nhỏ trả lời đúng hay không thì không chấm.

| Kịch bản | Lần | Trạng thái | Số lời gọi | Nhiều nhất trong một lượt | is_error | Sau lỗi gọi lại được | Sai giao thức |
|---|---|---|---|---|---|---|---|
| song-song | 1 | completed | 4 | 4 | 0 | - | 0 |
| song-song | 2 | completed | 4 | 4 | 0 | - | 0 |
| song-song | 3 | completed | 4 | 4 | 0 | - | 0 |
| loi | 1 | completed | 1 | 1 | 1 | không | 0 |
| loi | 2 | completed | 1 | 1 | 1 | không | 0 |
| loi | 3 | completed | 3 | 1 | 2 | có | 0 |

Mỗi `tool_use` có đúng một `tool_result` cùng id trong message kế tiếp: 6/6 lần chạy.

## Một lần gọi song song

~~~
user       Describe the tables orders and customers. Which columns are NOT NULL in each? Look up both tables in the same turn.

assistant  tool_use    call_1jhttuih db_search_tables {"keyword": "orders"}
assistant  tool_use    call_d4rkcx8l db_search_tables {"keyword": "customers"}
assistant  tool_use    call_0mktan75 db_describe_table {"table": "orders"}
assistant  tool_use    call_rc0jmdo0 db_describe_table {"table": "customers"}

user       tool_result call_1jhttuih is_error=False Bảng khớp 'orders': / - orders
user       tool_result call_d4rkcx8l is_error=False Bảng khớp 'customers': / - customers
user       tool_result call_0mktan75 is_error=False Bảng orders: / - id BIGINT NOT NULL PK / - customer_id BIGINT NOT NULL / - status VARCHAR(20) NOT NULL / - total DECIMAL(12,2) NOT NULL / - note VARCHAR(500) NULL / - created_at TIMESTAMP NOT NULL
user       tool_result call_rc0jmdo0 is_error=False Bảng customers: / - id BIGINT NOT NULL PK / - name VARCHAR(100) NOT NULL / - email VARCHAR(255) NOT NULL

assistant  Here is the information you requested:

The `orders` table has the following columns:

- `id`: a unique identifier for each order, which is not null and serves as the primary key.
- `customer_id`: the ID of the customer who made the order, which is not null.
- `status`: the status of the order, which is not null and can take on various values.
- `total`: the total cost of the order, which is not n
~~~

## Một lần tool báo lỗi

~~~
user       Describe the table named order and list its columns.

assistant  tool_use    call_xm20qcpt db_describe_table {"table": "order"}

user       tool_result call_xm20qcpt is_error=True Không có bảng 'order'. Hãy dùng db_search_tables để tìm tên đúng rồi gọi lại.

assistant  tool_use    call_m7hfj88e db_search_tables {"db": "db_name"}

user       tool_result call_m7hfj88e is_error=True Tool (db_search_tables) input validation failed: Validation failed: JSON schema validation errors: [: required property 'keyword' not found]

assistant  tool_use    call_s810xfly db_search_tables {"db": "db_name", "keyword": "order"}

user       tool_result call_s810xfly is_error=False Bảng khớp 'order': / - order_items (cột khớp: order_id) / - orders

assistant  Table "order" with columns:

- order_id (primary key)
- customer_id
- order_date
- total
~~~
