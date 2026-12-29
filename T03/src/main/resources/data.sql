-- Dữ liệu giả lập, không phải khách hàng thật.
INSERT INTO customers (name, email) VALUES
    ('Khach Mau A', 'a@example.com'),
    ('Khach Mau B', 'b@example.com');
INSERT INTO orders (customer_id, status, total, note, created_at) VALUES
    (1, 'NEW',  120000, NULL,       '2026-01-05 09:00:00'),
    (2, 'PAID', 350000, 'don mau', '2026-01-06 10:30:00');
