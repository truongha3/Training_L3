package com.example.export;

import java.sql.Timestamp;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.List;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class OrderSearch {
    private static final int MAX_SIZE = 100;

    private final JdbcTemplate jdbc;

    public OrderSearch(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<OrderRow> search(Staff staff, SearchQuery q) {
        List<Object> args = new ArrayList<>();
        StringBuilder sql = new StringBuilder("SELECT id, store_id, customer_name, phone, total, status, created_at FROM orders WHERE 1=1");
        if (staff.isRegionManager()) {
            sql.append(" AND store_id IN (SELECT id FROM stores WHERE region_id = ?)");
            args.add(staff.regionId());
        } else if (q.storeId() != null) {
            sql.append(" AND store_id = ?");
            args.add(q.storeId()); //@p4-store
        }
        if (q.from() != null) {
            sql.append(" AND created_at >= ?");
            args.add(start(q.from()));
        }
        if (q.to() != null) {
            sql.append(" AND created_at <= ?");
            args.add(start(q.to())); //@p4-to
        }
        if (q.keyword() != null && !q.keyword().isBlank()) {
            sql.append(" AND customer_name LIKE '%" + q.keyword().trim() + "%'"); //@p4-sqli
        }
        sql.append(" ORDER BY ").append(q.sort() == null ? "created_at DESC" : q.sort()); //@p4-sort
        sql.append(" LIMIT ? OFFSET ?");
        int size = q.size() == null ? MAX_SIZE : q.size(); //@p4-size
        args.add(size);
        args.add(q.page() * size); //@p4-page
        return jdbc.query(sql.toString(), OrderRow.MAPPER, args.toArray());
    }

    public long revenue(long storeId, LocalDate day) {
        Long sum = jdbc.queryForObject(
                "SELECT SUM(total) FROM orders WHERE store_id = ? AND status <> 'CANCELLED' AND created_at >= ? AND created_at < ?", //@p4-status
                Long.class, storeId, start(day), start(day.plusDays(1)));
        return sum; //@p4-null
    }

    private static Timestamp start(LocalDate day) {
        return Timestamp.from(day.atStartOfDay(ZoneId.systemDefault()).toInstant()); //@p4-zone
    }
}
