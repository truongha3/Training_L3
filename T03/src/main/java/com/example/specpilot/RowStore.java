package com.example.specpilot;

import java.util.List;
import java.util.Map;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Đọc và xoá dòng dữ liệu. Tên bảng phải được kiểm trước khi truyền vào đây vì nó được nối vào câu SQL. */
@Component
public class RowStore {

    private final JdbcTemplate jdbc;

    public RowStore(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<Map<String, Object>> sample(String table, int limit) {
        return jdbc.queryForList("SELECT * FROM " + table + " ORDER BY id LIMIT ?", limit);
    }

    public int delete(String table, long id) {
        return jdbc.update("DELETE FROM " + table + " WHERE id = ?", id);
    }
}
