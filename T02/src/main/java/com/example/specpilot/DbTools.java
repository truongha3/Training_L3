package com.example.specpilot;

import java.util.List;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.mcp.annotation.McpTool;
import org.springframework.ai.mcp.annotation.McpToolParam;
import org.springframework.stereotype.Component;

/** TOOLS: model tự quyết định khi nào gọi, host duyệt quyền rồi mới chạy. */
@Component
public class DbTools {

    private static final Logger log = LoggerFactory.getLogger(DbTools.class);

    private final TableSchemaReader reader;

    public DbTools(TableSchemaReader reader) {
        this.reader = reader;
    }

    @McpTool(
            name = "db_search_tables",
            description = """
                    Tìm bảng theo một từ khoá có trong tên bảng hoặc tên cột. \
                    Gọi khi chưa biết tên bảng chính xác. Đã biết tên bảng thì dùng db_describe_table. \
                    Trả về tên các bảng khớp, không trả về dữ liệu trong bảng.""",
            annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false,
                    idempotentHint = true, openWorldHint = false))
    public CallToolResult searchTables(
            @McpToolParam(description = "Một từ khoá tiếng Anh, ví dụ: customer", required = true) String keyword) {

        if (!isName(keyword)) {
            return reject("db_search_tables", "Tham số 'keyword' chỉ gồm chữ, số và dấu _, ví dụ: customer. "
                    + "Hãy gọi lại với một từ khoá.");
        }
        List<String> found = reader.search(keyword);
        log.info("OK db_search_tables keyword={} so_bang={}", keyword, found.size());
        // Không tìm thấy là kết quả hợp lệ, không phải lỗi.
        return ok(found.isEmpty()
                ? "Không có bảng nào khớp '" + keyword + "'. Thử từ khoá khác, ngắn hơn."
                : "Bảng khớp '" + keyword + "':\n- " + String.join("\n- ", found));
    }

    @McpTool(
            name = "db_describe_table",
            description = """
                    Xem cấu trúc của một bảng: tên cột, kiểu, cho phép null, khoá chính. \
                    Gọi khi đã biết tên bảng chính xác. Chưa biết thì dùng db_search_tables trước. \
                    Không trả về dữ liệu trong bảng, nên không dùng để đếm hay tìm bản ghi.""",
            annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false,
                    idempotentHint = true, openWorldHint = false))
    public CallToolResult describeTable(
            @McpToolParam(description = "Tên bảng chính xác, ví dụ: orders", required = true) String table) {

        if (!isName(table)) {
            return reject("db_describe_table", "Tham số 'table' chỉ gồm chữ, số và dấu _, ví dụ: orders. "
                    + "Hãy gọi lại chỉ với tên bảng, không gửi câu SQL.");
        }
        if (!reader.tableNames().contains(table)) {
            return reject("db_describe_table", "Không có bảng '" + table
                    + "'. Hãy dùng db_search_tables để tìm tên đúng rồi gọi lại.");
        }
        log.info("OK db_describe_table table={}", table);
        return ok(reader.describe(table));
    }

    private static boolean isName(String value) {
        return value != null && value.matches("[A-Za-z0-9_]{1,64}");
    }

    private static CallToolResult ok(String text) {
        return CallToolResult.builder().addTextContent(text).isError(false).build();
    }

    /** isError = true kèm lý do để model tự sửa rồi gọi lại. */
    private static CallToolResult reject(String tool, String reason) {
        log.warn("TU_CHOI {} ly_do={}", tool, reason);
        return CallToolResult.builder().addTextContent(reason).isError(true).build();
    }
}
