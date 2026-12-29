package com.example.specpilot;

import io.modelcontextprotocol.spec.McpSchema.PromptMessage;
import io.modelcontextprotocol.spec.McpSchema.Role;
import io.modelcontextprotocol.spec.McpSchema.TextContent;
import org.springframework.ai.mcp.annotation.McpArg;
import org.springframework.ai.mcp.annotation.McpPrompt;
import org.springframework.stereotype.Component;

/** PROMPTS: mẫu câu lệnh do người dùng chọn. Trong Claude Code nó hiện thành slash command. */
@Component
public class DbPrompts {

    @McpPrompt(name = "tao_dto", description = "Tạo Java record DTO từ một bảng trong database")
    public PromptMessage createDto(
            @McpArg(name = "table", description = "Tên bảng, ví dụ: orders", required = true) String table) {
        String text = """
                Tạo một Java record làm DTO cho bảng "%s".
                1. Gọi db_describe_table để lấy cấu trúc thật, không đoán cột.
                2. Tên field dùng camelCase. Cột NOT NULL gắn @NotNull, VARCHAR(n) gắn @Size(max = n).
                3. Chỉ trả về code, không giải thích.""".formatted(table);
        // Trả về String thì thư viện gán role = assistant. Đây là lời của người dùng nên phải là user.
        return PromptMessage.builder(Role.USER, TextContent.builder(text).build()).build();
    }
}
