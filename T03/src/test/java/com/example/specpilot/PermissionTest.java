package com.example.specpilot;

import static org.assertj.core.api.Assertions.assertThat;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import io.modelcontextprotocol.spec.McpSchema.TextContent;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;

@SpringBootTest(properties = {
        "spring.ai.mcp.server.stdio=false",
        "spring.datasource.password=chi-dung-trong-test",
        "specpilot.readonly=true",
        "logging.file.name=target/test.log"})
@Transactional
class PermissionTest {

    private static final String KEY = "xoa-orders-1-a7f3";

    @Autowired
    DbTools tools;
    @Autowired
    TableSchemaReader reader;
    @Autowired
    RowStore rows;
    @Autowired
    JdbcTemplate jdbc;

    @Test
    void chiDocThiTuChoiXoaVaDuLieuConNguyen() {
        CallToolResult result = tools.deleteRow("orders", 1, KEY);

        assertThat(result.isError()).isTrue();
        assertThat(text(result)).contains("Kết nối chỉ đọc");
        assertThat(rows.sample("orders", 5)).hasSize(2);
    }

    /** Chứng minh cờ readonly là thứ chặn, không phải tool xoá bị hỏng. */
    @Test
    void tatChiDocThiXoaDuoc() {
        CallToolResult result = writable().deleteRow("orders", 1, KEY);

        assertThat(result.isError()).isFalse();
        assertThat(rows.sample("orders", 5)).hasSize(1);
    }

    @Test
    void tenBangChuaCauSqlBiTuChoi() {
        String attack = "orders; DROP TABLE orders";

        assertThat(tools.sampleRows(attack, 1).isError()).isTrue();
        assertThat(writable().deleteRow(attack, 1, KEY).isError()).isTrue();
        assertThat(reader.tableNames()).contains("orders");
    }

    @Test
    void gioiHanSoDong() {
        assertThat(tools.sampleRows("orders", 5).isError()).isFalse();
        assertThat(tools.sampleRows("orders", 6).isError()).isTrue();
        assertThat(tools.sampleRows("orders", 0).isError()).isTrue();
    }

    /** Dòng id 1 được thêm lại giữa hai lần gọi: nếu server xoá thật lần nữa thì dòng đó đã mất. */
    @Test
    void goiLaiCungMaThiKhongXoaLanNua() {
        DbTools writable = writable();
        assertThat(text(writable.deleteRow("orders", 1, KEY))).isEqualTo("Đã xoá 1 dòng.");
        jdbc.update("INSERT INTO orders (id, customer_id, status, total, created_at) "
                + "VALUES (1, 1, 'NEW', 1, '2026-01-07 09:00:00')");

        CallToolResult again = writable.deleteRow("orders", 1, KEY);

        assertThat(again.isError()).isFalse();
        assertThat(text(again)).contains("Đã xoá 1 dòng").contains("không xoá lại");
        assertThat(rows.sample("orders", 5)).hasSize(2);
        assertThat(text(writable.deleteRow("orders", 1, "xoa-orders-1-moi"))).isEqualTo("Đã xoá 1 dòng.");
        assertThat(rows.sample("orders", 5)).hasSize(1);
    }

    @Test
    void maDaDungChoDongKhacHoacSaiDangThiTuChoi() {
        DbTools writable = writable();
        writable.deleteRow("orders", 1, KEY);

        assertThat(writable.deleteRow("orders", 2, KEY).isError()).isTrue();
        assertThat(writable.deleteRow("orders", 2, "ngan").isError()).isTrue();
        assertThat(writable.deleteRow("orders", 2, null).isError()).isTrue();
        assertThat(rows.sample("orders", 5)).hasSize(1);
    }

    @Test
    void nhieuBangKhopThiCatVaBaoTongSo() {
        String cut = text(new DbTools(reader, rows, true, 1).searchTables("order"));

        assertThat(cut).contains("order_items").doesNotContain("- orders").contains("hiện 1 trên tổng 2");
        assertThat(text(tools.searchTables("order"))).contains("- orders").doesNotContain("Đã cắt");
    }

    @Test
    void oDuLieuDaiThiCat() {
        jdbc.update("UPDATE orders SET note = ? WHERE id = 1", "x".repeat(450));

        assertThat(text(tools.sampleRows("orders", 1))).contains("dài 450 ký tự").doesNotContain("x".repeat(201));
    }

    private DbTools writable() {
        return new DbTools(reader, rows, false, 20);
    }

    private static String text(CallToolResult result) {
        return ((TextContent) result.content().get(0)).text();
    }
}
