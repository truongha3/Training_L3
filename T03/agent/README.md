# Vòng lặp tool use

Nối Messages API với MCP server `specpilot` của T03. Chỉ dùng thư viện chuẩn của Python.

| File | Nội dung |
|---|---|
| [loop.py](loop.py) | Vòng lặp, client MCP, đổi schema sang strict, dựng request |
| [test_loop.py](test_loop.py) | 10 test với API giả chạy HTTP trên máy, tool thật. Log: [agent-unit-test.txt](../logs/agent-unit-test.txt) |
| [RESULT.md](RESULT.md) | Chạy thật với `llama3.2` qua Ollama. Log đầy đủ: [agent-local.jsonl](../logs/agent-local.jsonl) |
| [request-mau.json](request-mau.json) | Request mẫu cho `claude-sonnet-5-6`, dựng bằng `build_request`, chưa gửi đi |

## Trả `tool_result` (AG 03)

| Yêu cầu | Trong `loop.py` | Đã kiểm bằng |
|---|---|---|
| Đúng id, ở message kế tiếp | `run_tool`, `run` | Test và model thật |
| Kết quả song song nằm chung một message | `run`: chạy bằng `ThreadPoolExecutor`, gửi một lần | Test và model thật (4 lời gọi một lượt) |
| Tool lỗi thành `is_error` kèm cách xử lý | `run_tool`: lỗi từ server, tool không được phép, quá giờ, lỗi lạ | Test đủ 4 loại, model thật gặp lỗi từ server |
| Lượt bị cắt thì không chạy tool | `run`: chỉ chạy khi `stop_reason` là `tool_use` | Test |

`protocol_errors` kiểm lại toàn bộ lịch sử sau mỗi lần chạy.

## `tool_choice` và strict (PE 11)

- `build_request` chỉ nhận `auto` hoặc `none`. Claude Opus 5.5, Sonnet 5.5 trở lên trả 400 với `any` và `tool`, nên hàm này báo lỗi trước khi gửi.
- `auto` không bảo đảm có lời gọi tool. Model trả lời thẳng thì vòng lặp nhắc một lần trong prompt, vẫn không gọi thì dừng với `no_tool_call`.
- `none` dùng ở lượt cuối, để model trả lời bằng chữ thay vì gọi thêm tool.
- Mọi tool có `strict: true`. Schema của MCP server không gửi thẳng được: có `$schema`, `format: int64`, thiếu `additionalProperties: false`. `strict_schema` đổi lại; ràng buộc strict không hỗ trợ được chép vào mô tả, server vẫn là nơi kiểm.

**Phần này chưa chạy với Claude thật** vì không có API key. Bằng chứng là test kiểm request: API giả từ chối ép gọi tool, schema sai và `tool_result` lệch, theo [tài liệu strict](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use) và [quy tắc schema](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules).

## Cách chạy

Trong `T03/`, cần đã build `target/specpilot-mcp.jar`.

```bash
python3 agent/test_loop.py   # không cần model
python3 agent/loop.py        # cần Ollama đang chạy và model llama3.2
```

Với Claude: đặt `LLM_BASE_URL=https://api.anthropic.com`, `LLM_MODEL=claude-sonnet-5-6` và `ANTHROPIC_API_KEY` trong biến môi trường. Key chỉ được gửi tới `api.anthropic.com`.

## Giới hạn

- API giả do bài này tự viết theo tài liệu, chỉ có những luật cần kiểm. Nó không thay được một lần gọi API thật.
- Model local không áp strict: ở log lỗi, `llama3.2` gọi `db_search_tables` thiếu `keyword`, server phải tự từ chối.
- `llama3.2` là model nhỏ. Có lần nó trả lời sai cột dù tool đã báo lỗi rõ. Bài này chỉ chấm giao thức, không chấm câu trả lời.
- Vòng lặp chỉ có giới hạn số lượt. Giới hạn token và chi phí xem A01.
