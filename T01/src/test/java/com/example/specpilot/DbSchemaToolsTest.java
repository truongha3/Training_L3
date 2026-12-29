package com.example.specpilot;

import static org.assertj.core.api.Assertions.assertThat;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import io.modelcontextprotocol.spec.McpSchema.TextContent;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest(properties = "spring.ai.mcp.server.stdio=false")
class DbSchemaToolsTest {

    @Autowired
    DbSchemaTools tools;

    @Test
    void traVeCotCuaDungBang() {
        CallToolResult result = tools.describeTable("orders");

        assertThat(result.isError()).isFalse();
        assertThat(text(result))
                .contains("- id BIGINT NOT NULL PK", "- total DECIMAL(12,2) NOT NULL", "- note VARCHAR(500) NULL")
                .doesNotContain("product_name");
    }

    @Test
    void saiTenBangThiGoiYTenDung() {
        CallToolResult result = tools.describeTable("order");

        assertThat(result.isError()).isTrue();
        assertThat(text(result)).contains("Không có bảng 'order'", "orders", "Hãy gọi lại");
    }

    @Test
    void khongNhanCauSql() {
        CallToolResult result = tools.describeTable("orders; DROP TABLE orders");

        assertThat(result.isError()).isTrue();
        assertThat(text(result)).contains("không gửi câu SQL");
    }

    private static String text(CallToolResult result) {
        return ((TextContent) result.content().get(0)).text();
    }
}
