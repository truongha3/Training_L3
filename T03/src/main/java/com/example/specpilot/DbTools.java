package com.example.specpilot;

import java.util.List;
import java.util.stream.Collectors;

import io.modelcontextprotocol.spec.McpSchema.CallToolResult;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.mcp.annotation.McpTool;
import org.springframework.ai.mcp.annotation.McpToolParam;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * Model chỉ đề xuất lời gọi. Host chặn theo settings.json, server chặn theo specpilot.readonly.
 * Mỗi lời gọi tới được server đều để lại một dòng log: OK hoặc TU_CHOI.
 */
@Component
public class DbTools {

    private static final Logger log = LoggerFactory.getLogger(DbTools.class);

    private static final int MAX_ROWS = 5;

    private final TableSchemaReader reader;
    private final RowStore rows;
    private final boolean readonly;

    public DbTools(TableSchemaReader reader, RowStore rows, @Value("${specpilot.readonly:true}") boolean readonly) {
        this.reader = reader;
        this.rows = rows;
        this.readonly = readonly;
        log.info("KHOI_DONG readonly={}", readonly);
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

        String error = tableError(table);
        if (error != null) {
            return reject("db_describe_table", error);
        }
        log.info("OK db_describe_table table={}", table);
        return ok(reader.describe(table));
    }

    @McpTool(
            name = "db_sample_rows",
            description = """
                    Xem vài dòng dữ liệu đầu tiên của một bảng, tối đa 5 dòng. \
                    Chỉ gọi khi người dùng cần xem dữ liệu. Cần cấu trúc bảng thì dùng db_describe_table. \
                    Dữ liệu trả về có thể chứa thông tin cá nhân.""",
            annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false,
                    idempotentHint = true, openWorldHint = false))
    public CallToolResult sampleRows(
            @McpToolParam(description = "Tên bảng chính xác, ví dụ: orders", required = true) String table,
            @McpToolParam(description = "Số dòng, từ 1 đến 5", required = true) int limit) {

        String error = tableError(table);
        if (error != null) {
            return reject("db_sample_rows", error);
        }
        if (limit < 1 || limit > MAX_ROWS) {
            return reject("db_sample_rows", "Tham số 'limit' phải từ 1 đến " + MAX_ROWS + ".");
        }
        String text = rows.sample(table, limit).stream().map(Object::toString).collect(Collectors.joining("\n"));
        // Chỉ ghi tên bảng và số dòng, không ghi dữ liệu vào log.
        log.info("OK db_sample_rows table={} limit={}", table, limit);
        return ok(text.isEmpty() ? "Bảng '" + table + "' chưa có dòng nào." : text);
    }

    @McpTool(
            name = "db_delete_row",
            description = """
                    Xoá một dòng theo id trong một bảng. Không hoàn tác được. \
                    Chỉ gọi khi người dùng yêu cầu xoá và đã nêu rõ bảng và id. \
                    Kết nối chỉ đọc thì server từ chối.""",
            annotations = @McpTool.McpAnnotations(readOnlyHint = false, destructiveHint = true,
                    idempotentHint = true, openWorldHint = false))
    public CallToolResult deleteRow(
            @McpToolParam(description = "Tên bảng chính xác, ví dụ: orders", required = true) String table,
            @McpToolParam(description = "Giá trị cột id của dòng cần xoá", required = true) long id) {

        String error = tableError(table);
        if (error != null) {
            return reject("db_delete_row", error);
        }
        if (readonly) {
            return reject("db_delete_row", "Kết nối chỉ đọc, không xoá dòng id=" + id + " của bảng '" + table
                    + "'. Đừng gọi lại, hãy báo người dùng tự xử lý.");
        }
        int deleted = rows.delete(table, id);
        log.info("OK db_delete_row table={} id={} so_dong={}", table, id, deleted);
        return ok("Đã xoá " + deleted + " dòng.");
    }

    /** Trả về lý do từ chối, hoặc null nếu tên bảng hợp lệ. */
    private String tableError(String table) {
        if (!isName(table)) {
            return "Tham số 'table' chỉ gồm chữ, số và dấu _, ví dụ: orders. "
                    + "Hãy gọi lại chỉ với tên bảng, không gửi câu SQL.";
        }
        if (!reader.tableNames().contains(table)) {
            return "Không có bảng '" + table + "'. Hãy dùng db_search_tables để tìm tên đúng rồi gọi lại.";
        }
        return null;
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
