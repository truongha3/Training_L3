package com.example.specpilot;

import java.util.List;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.mcp.annotation.McpTool;
import org.springframework.ai.mcp.annotation.McpToolParam;
import org.springframework.stereotype.Component;

/** Định nghĩa tool: tên, mô tả, tham số. Đây là phần model đọc để biết khi nào gọi. */
@Component
public class DbSchemaTools {

    private static final Logger log = LoggerFactory.getLogger(DbSchemaTools.class);

    private final TableSchemaReader reader;

    public DbSchemaTools(TableSchemaReader reader) {
        this.reader = reader;
    }

    @McpTool(
            name = "db_describe_table",
            description = """
                    Xem cấu trúc của một bảng trong database: tên cột, kiểu, cho phép null, khóa chính. \
                    Gọi khi cần tạo DTO từ một bảng đã có, hoặc kiểm tra spec có khớp bảng thật không. \
                    Không trả về dữ liệu trong bảng, nên không dùng để đếm hay tìm bản ghi.""",
            annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false,
                    idempotentHint = true, openWorldHint = false))
    public CallToolResult describeTable(
            @McpToolParam(description = "Tên bảng chính xác, ví dụ: orders", required = true) String table) {

        // Schema chỉ bảo đảm "table là chuỗi". Đúng dạng và có tồn tại hay không thì server tự kiểm.
        if (table == null || !table.matches("[A-Za-z0-9_]{1,64}")) {
            return reject(table, "Tham số 'table' chỉ gồm chữ, số và dấu _, ví dụ: orders. "
                    + "Hãy gọi lại chỉ với tên bảng, không gửi câu SQL.");
        }
        List<String> tables = reader.tableNames();
        if (!tables.contains(table)) {
            return reject(table, "Không có bảng '" + table + "'. Các bảng đang có: "
                    + String.join(", ", tables) + ". Hãy gọi lại với tên đúng.");
        }
        log.info("OK db_describe_table table={}", table);
        return CallToolResult.builder().addTextContent(reader.describe(table)).isError(false).build();
    }

    /** isError = true báo cho model biết lời gọi hỏng, kèm lý do để nó tự sửa rồi gọi lại. */
    private CallToolResult reject(String table, String reason) {
        String safe = table == null ? "null" : table.replaceAll("[\\r\\n]", " ");
        log.warn("TU_CHOI db_describe_table table={} ly_do={}", safe, reason);
        return CallToolResult.builder().addTextContent(reason).isError(true).build();
    }
}
