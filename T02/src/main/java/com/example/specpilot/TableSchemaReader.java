package com.example.specpilot;

import java.sql.Connection;
import java.sql.DatabaseMetaData;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

import org.springframework.jdbc.core.ConnectionCallback;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Chỉ đọc metadata qua JDBC, không nhận câu SQL từ bên ngoài. */
@Component
public class TableSchemaReader {

    private final JdbcTemplate jdbc;

    public TableSchemaReader(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public List<String> tableNames() {
        return jdbc.execute((ConnectionCallback<List<String>>) con -> {
            List<String> names = new ArrayList<>();
            try (ResultSet rs = con.getMetaData()
                    .getTables(con.getCatalog(), con.getSchema(), "%", new String[] {"TABLE", "BASE TABLE"})) {
                while (rs.next()) {
                    names.add(rs.getString("TABLE_NAME"));
                }
            }
            return names;
        });
    }

    /** Tìm bảng có tên bảng hoặc tên cột chứa từ khoá, không phân biệt hoa thường. */
    public List<String> search(String keyword) {
        String key = keyword.toLowerCase(Locale.ROOT);
        List<String> found = new ArrayList<>();
        for (String table : tableNames()) {
            List<String> columns = columnNames(table).stream()
                    .filter(column -> column.toLowerCase(Locale.ROOT).contains(key)).toList();
            if (!columns.isEmpty()) {
                found.add(table + " (cột khớp: " + String.join(", ", columns) + ")");
            } else if (table.toLowerCase(Locale.ROOT).contains(key)) {
                found.add(table);
            }
        }
        return found;
    }

    private List<String> columnNames(String table) {
        return jdbc.execute((ConnectionCallback<List<String>>) con -> {
            List<String> names = new ArrayList<>();
            try (ResultSet rs = con.getMetaData().getColumns(con.getCatalog(), con.getSchema(), table, "%")) {
                while (rs.next()) {
                    if (table.equals(rs.getString("TABLE_NAME"))) {
                        names.add(rs.getString("COLUMN_NAME"));
                    }
                }
            }
            return names;
        });
    }

    public String describe(String table) {
        return jdbc.execute((ConnectionCallback<String>) con -> {
            Set<String> keys = primaryKeys(con, table);
            StringBuilder out = new StringBuilder("Bảng ").append(table).append(":\n");
            try (ResultSet rs = con.getMetaData().getColumns(con.getCatalog(), con.getSchema(), table, "%")) {
                while (rs.next()) {
                    // Dấu _ trong tên bảng là ký tự đại diện của JDBC, nên lọc lại cho đúng bảng.
                    if (!table.equals(rs.getString("TABLE_NAME"))) {
                        continue;
                    }
                    String column = rs.getString("COLUMN_NAME");
                    out.append("- ").append(column).append(' ').append(type(rs))
                            .append(rs.getInt("NULLABLE") == DatabaseMetaData.columnNoNulls ? " NOT NULL" : " NULL")
                            .append(keys.contains(column) ? " PK" : "")
                            .append('\n');
                }
            }
            return out.toString();
        });
    }

    private Set<String> primaryKeys(Connection con, String table) throws SQLException {
        Set<String> keys = new HashSet<>();
        try (ResultSet rs = con.getMetaData().getPrimaryKeys(con.getCatalog(), con.getSchema(), table)) {
            while (rs.next()) {
                keys.add(rs.getString("COLUMN_NAME"));
            }
        }
        return keys;
    }

    private String type(ResultSet rs) throws SQLException {
        String name = rs.getString("TYPE_NAME");
        return switch (rs.getInt("DATA_TYPE")) {
            // H2 gọi là CHARACTER VARYING, MySQL gọi là VARCHAR: thống nhất một tên cho model.
            case java.sql.Types.VARCHAR -> "VARCHAR(" + rs.getInt("COLUMN_SIZE") + ")";
            case java.sql.Types.DECIMAL, java.sql.Types.NUMERIC ->
                    name + "(" + rs.getInt("COLUMN_SIZE") + "," + rs.getInt("DECIMAL_DIGITS") + ")";
            default -> name;
        };
    }
}
