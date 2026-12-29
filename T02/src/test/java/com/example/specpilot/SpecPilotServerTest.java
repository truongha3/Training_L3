package com.example.specpilot;

import static org.assertj.core.api.Assertions.assertThat;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import io.modelcontextprotocol.spec.McpSchema.PromptMessage;
import io.modelcontextprotocol.spec.McpSchema.Role;
import io.modelcontextprotocol.spec.McpSchema.TextContent;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest(properties = "spring.ai.mcp.server.stdio=false")
class SpecPilotServerTest {

    @Autowired
    DbTools tools;
    @Autowired
    DbResources resources;
    @Autowired
    DbPrompts prompts;

    @Test
    void timTheoTenBangVaTenCot() {
        CallToolResult result = tools.searchTables("CUSTOMER");

        assertThat(result.isError()).isFalse();
        assertThat(text(result)).contains("- customers", "- orders (cột khớp: customer_id)")
                .doesNotContain("order_items");
    }

    @Test
    void timKhongThayKhongPhaiLoi() {
        CallToolResult result = tools.searchTables("invoice");

        assertThat(result.isError()).isFalse();
        assertThat(text(result)).contains("Không có bảng nào khớp 'invoice'");
    }

    @Test
    void tuKhoaSaiDangBiTuChoi() {
        assertThat(tools.searchTables("a; DROP TABLE orders").isError()).isTrue();
    }

    @Test
    void xemCauTrucBang() {
        CallToolResult result = tools.describeTable("orders");

        assertThat(result.isError()).isFalse();
        assertThat(text(result)).contains("- id BIGINT NOT NULL PK", "- note VARCHAR(500) NULL")
                .doesNotContain("product_name");
    }

    @Test
    void saiTenBangThiChiSangToolTimKiem() {
        CallToolResult result = tools.describeTable("order");

        assertThat(result.isError()).isTrue();
        assertThat(text(result)).contains("Không có bảng 'order'", "db_search_tables");
    }

    @Test
    void resourceCoDuCacBang() {
        assertThat(resources.schema()).contains("Bảng customers:", "Bảng orders:", "Bảng order_items:");
    }

    @Test
    void promptChenTenBang() {
        PromptMessage message = prompts.createDto("orders");

        assertThat(message.role()).isEqualTo(Role.USER);
        assertThat(((TextContent) message.content()).text()).contains("\"orders\"", "db_describe_table");
    }

    private static String text(CallToolResult result) {
        return ((TextContent) result.content().get(0)).text();
    }
}
