package com.example.specpilot;

import static org.assertj.core.api.Assertions.assertThat;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import io.modelcontextprotocol.spec.McpSchema.TextContent;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

@SpringBootTest(properties = {
        "spring.ai.mcp.server.stdio=false",
        "spring.datasource.password=chi-dung-trong-test",
        "specpilot.readonly=true",
        "logging.file.name=target/test.log"})
@Transactional
class PermissionTest {

    @Autowired
    DbTools tools;
    @Autowired
    TableSchemaReader reader;
    @Autowired
    RowStore rows;

    @Test
    void chiDocThiTuChoiXoaVaDuLieuConNguyen() {
        CallToolResult result = tools.deleteRow("orders", 1);

        assertThat(result.isError()).isTrue();
        assertThat(text(result)).contains("Kết nối chỉ đọc");
        assertThat(rows.sample("orders", 5)).hasSize(2);
    }

    /** Chứng minh cờ readonly là thứ chặn, không phải tool xoá bị hỏng. */
    @Test
    void tatChiDocThiXoaDuoc() {
        CallToolResult result = new DbTools(reader, rows, false).deleteRow("orders", 1);

        assertThat(result.isError()).isFalse();
        assertThat(rows.sample("orders", 5)).hasSize(1);
    }

    @Test
    void tenBangChuaCauSqlBiTuChoi() {
        String attack = "orders; DROP TABLE orders";

        assertThat(tools.sampleRows(attack, 1).isError()).isTrue();
        assertThat(new DbTools(reader, rows, false).deleteRow(attack, 1).isError()).isTrue();
        assertThat(reader.tableNames()).contains("orders");
    }

    @Test
    void gioiHanSoDong() {
        assertThat(tools.sampleRows("orders", 5).isError()).isFalse();
        assertThat(tools.sampleRows("orders", 6).isError()).isTrue();
        assertThat(tools.sampleRows("orders", 0).isError()).isTrue();
    }

    private static String text(CallToolResult result) {
        return ((TextContent) result.content().get(0)).text();
    }
}
