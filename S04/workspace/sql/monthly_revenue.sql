SELECT c.name, SUM(o.total) AS revenue
FROM orders o
LEFT JOIN customer c ON c.id = o.customer_id
WHERE DATE_FORMAT(o.created_at, '%Y-%m') = '2026-12'
GROUP BY c.name
ORDER BY revenue DESC;
