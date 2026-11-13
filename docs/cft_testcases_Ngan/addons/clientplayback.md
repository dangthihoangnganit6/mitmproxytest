# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.clientplayback.ClientPlayback`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CP-CFT-01** | `check` | C3: `f.live == True` | Flow có cờ `live = True` | Trả về `"Can't replay live flow."` | `test_check_live_flow` |
| **CP-CFT-02** | `check` | C3: `f == self.inflight` | Flow đang trong trạng thái phát lại `inflight` | Trả về `"Can't replay live flow."` | `test_check_inflight_flow` |
| **CP-CFT-03** | `check` | C2: `f.intercepted == True` | Flow có cờ `intercepted = True` | Trả về `"Can't replay intercepted flow."` | `test_check_intercepted_flow` |
| **CP-CFT-04** | `check` | C2: `isinstance(f, http.HTTPFlow) == False` | Đối tượng `flow.Flow` không phải HTTPFlow (ví dụ TCPFlow) | Trả về `"Can only replay HTTP flows."` | `test_check_non_http_flow` |
| **CP-CFT-05** | `check` | C2: `not f.request` | `HTTPFlow` có `request = None` | Trả về `"Can't replay flow with missing request."` | `test_check_missing_request` |
| **CP-CFT-06** | `check` | C2: `f.request.raw_content is None` | `HTTPFlow` có `raw_content = None` | Trả về `"Can't replay flow with missing content."` | `test_check_missing_raw_content` |
| **CP-CFT-07** | `check` | C2: `f.websocket is not None` | `HTTPFlow` có thuộc tính `websocket != None` | Trả về `"Can't replay WebSocket flows."` | `test_check_websocket_flow` |
| **CP-CFT-08** | `check` | Tất cả điều kiện False (Hợp lệ) | Flow HTTP hoàn chỉnh, offline, có request & raw_content | Trả về `None` | `test_check_valid_flow` |
| **CP-CFT-09** | `count` | C2: `inflight is None` vs `inflight is not None` | Hàng đợi có 1 flow + `self.inflight = f` | `count()` trả về 2 | `test_count_with_and_without_inflight` |
| **CP-CFT-10** | `start_replay` | C2: `err is not None` (Flow không hợp lệ) | Danh sách truyền vào flow bị `live=True` | Ghi log warning; không đưa vào hàng đợi `queue` | `test_start_replay_invalid_flow_skipped` |
| **CP-CFT-11** | `start_replay` | C2: `err is None` (Flow hợp lệ) | Danh sách truyền vào flow HTTP hợp lệ | Khởi tạo lại `is_replay="request"`, `response=None`, đưa vào queue | `test_start_replay_valid_flow_enqueued` |
| **CP-CFT-12** | `stop_replay` | Vòng lặp `while True` lấy toàn bộ flow ra khỏi queue | Queue chứa 2 flow | Revert từng flow; queue rỗng; kích hoạt UpdateHook | `test_stop_replay_clears_queue` |
| **CP-CFT-13** | `load_file` | C2: Đọc file thành công vs `except FlowReadException` | Đường dẫn file không tồn tại | Ném `exceptions.CommandError` | `test_load_file_exception` |
| **CP-CFT-14** | `configure` | C3: `"client_replay" in updated` AND `client_replay` file không tồn tại | Cấu hình option `client_replay` với đường dẫn hỏng | Ném ngoại lệ `exceptions.OptionsError` | `test_configure_client_replay_file_error` |
| **CP-CFT-15** | `configure` | C2: `client_replay_concurrency not in [-1, 1]` | Cấu hình `client_replay_concurrency = 5` | Ném ngoại lệ `exceptions.OptionsError` | `test_configure_invalid_concurrency` |
| **CP-CFT-16** | `configure` | C2: `client_replay_concurrency in [-1, 1]` | Cấu hình `client_replay_concurrency = -1` và `1` | Chấp nhận cấu hình không ném lỗi | `test_configure_valid_concurrency` |
| **CP-CFT-17** | `ReplayHandler` | C2: `flow.request.scheme == "https"` vs `"http"` | Flow với scheme https | `context.server.tls = True` và `sni = host` | `test_replay_handler_https_scheme` |
| **CP-CFT-18** | `ReplayHandler` | C3: `options.mode` AND `mode[0].startswith("upstream:")` | Mode cấu hình `"upstream:http://proxy:8080"` | Layer là `HTTPMode.upstream`, gán `context.server.via` | `test_replay_handler_upstream_mode` |
| **CP-CFT-19** | `MockServer` | C2: `event is events.Start`, C3: `content` có dữ liệu | Phát sinh `events.Start()` với `raw_content = b"hello"` | Yield `RequestHeaders`, `RequestData`, `RequestEndOfMessage` | `test_mock_server_start_with_content` |
| **CP-CFT-20** | `playback` | C2: Ngoại lệ trong vòng lặp phát lại (`try/except Exception`) | Mock `ReplayHandler` raise `RuntimeError` | Bắt ngoại lệ, ghi log lỗi, gọi `task_done()`, không dừng loop | `test_playback_exception_handling` |
