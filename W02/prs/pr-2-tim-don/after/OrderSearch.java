package com.example.shop.admin;

import java.util.List;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
public class OrderSearch {

    private static final int PAGE_SIZE = 20;

    private final JdbcClient jdbc;

    public OrderSearch(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** sort đã được kiểm ở controller. */
    public List<OrderRow> search(String receiver, String sort, int page) {
        String sql = "SELECT id, receiver_name, total, created_at FROM orders"
                + " WHERE receiver_name LIKE :receiver"
                + " ORDER BY " + sort
                + " LIMIT :size OFFSET :offset";
        return jdbc.sql(sql)
                .param("receiver", "%" + receiver + "%")
                .param("size", PAGE_SIZE)
                .param("offset", page * PAGE_SIZE)
                .query(OrderRow.class)
                .list();
    }
}
