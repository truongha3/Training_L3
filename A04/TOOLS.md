# Danh sách tool

`--tools` quyết định tool nào được nạp. `allow` chỉ là tự duyệt, không giới hạn bộ tool, nên bài này dùng cả hai.

| Tool | Vì sao cần | Lập kế hoạch | Thực thi |
| --- | --- | --- | --- |
| Read | Đọc log, spec, code | cho | cho |
| Glob | Tìm file | cho | cho |
| Grep | Tìm chỗ dùng | cho | cho |
| Edit | Sửa code | không nạp | chỉ `src/main/**`; test, spec, `pom.xml` bị deny |
| Write | Không cần tạo file mới | không nạp | không nạp |
| Bash | Chỉ cần để chạy test, và harness tự chạy | không nạp | không nạp, deny |
| WebFetch, WebSearch | Mọi thông tin đã có trong repo | không nạp | không nạp, deny |

Bỏ Bash là quyết định quan trọng nhất: có Bash thì luật chặn Edit lên test có thể bị lách bằng `sed`.
