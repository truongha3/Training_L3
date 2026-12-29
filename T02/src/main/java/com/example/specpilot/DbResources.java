package com.example.specpilot;

import java.util.stream.Collectors;

import org.springframework.ai.mcp.annotation.McpResource;
import org.springframework.stereotype.Component;

/** RESOURCES: dữ liệu để đọc, có URI. Người dùng hoặc app chọn đưa vào context, model không cần gọi tool. */
@Component
public class DbResources {

    private final TableSchemaReader reader;

    public DbResources(TableSchemaReader reader) {
        this.reader = reader;
    }

    @McpResource(
            uri = "db://schema",
            name = "schema",
            description = "Cấu trúc của tất cả các bảng trong database",
            mimeType = "text/plain")
    public String schema() {
        return reader.tableNames().stream().map(reader::describe).collect(Collectors.joining("\n"));
    }
}
