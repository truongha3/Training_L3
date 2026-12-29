package com.example.specpilot;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

/**
 * Dừng khởi động khi thiếu token. Spring Boot không tự báo lỗi: nó giữ nguyên chuỗi "${SPECPILOT_DB_TOKEN}"
 * làm mật khẩu. Thông báo lỗi không được chứa giá trị token.
 */
@Component
class TokenCheck {

    TokenCheck(@Value("${spring.datasource.password}") String token) {
        // Host không có biến này thì có thể truyền nguyên chuỗi "${...}" sang cho server.
        if (token.isBlank() || token.startsWith("${")) {
            throw new IllegalStateException("Thiếu biến môi trường SPECPILOT_DB_TOKEN");
        }
    }
}
