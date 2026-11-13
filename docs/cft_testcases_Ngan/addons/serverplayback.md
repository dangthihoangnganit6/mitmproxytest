# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.serverplayback.ServerPlayback`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SP-CFT-01** | `add_flows` | Vòng lặp `for f in flows` + Nhánh C2 `isinstance(f, http.HTTPFlow) == True` | Danh sách chứa 1 `http.HTTPFlow` hợp lệ | Flow được thêm vào `flowmap` theo hash; kích hoạt `UpdateHook` | `test_add_flows_http_flow` |
| **SP-CFT-02** | `add_flows` | Nhánh C2 `isinstance(f, http.HTTPFlow) == False` | Danh sách chứa đối tượng không phải `HTTPFlow` (ví dụ `flow.Flow`) | Bỏ qua không thêm vào `flowmap`; `flowmap` vẫn rỗng | `test_add_flows_non_http_flow` |
| **SP-CFT-03** | `load_file` | Nhánh C2 `try` thành công khi đọc file flow | Đường dẫn file hợp lệ (ghi bằng `FlowWriter`) | Nạp flows thành công, `flowmap` có dữ liệu | `test_load_file_success` |
| **SP-CFT-04** | `load_file` | Nhánh C2 `except FlowReadException` | Đường dẫn file không tồn tại hoặc lỗi đọc flow | Ném ngoại lệ `exceptions.CommandError` | `test_load_file_read_error` |
| **SP-CFT-05** | `clear` & `count` | Đồ thị tuần tự: xóa flowmap và tính tổng số flow còn lại | `flowmap` đang chứa 2 flow | `count()` trả về 2 -> sau `clear()` trả về 0, `flowmap` rỗng | `test_clear_and_count` |
| **SP-CFT-06** | `_hash` | C2: `server_replay_ignore_content == False`, C3: `ignore_payload_params == True` AND `multipart_form != None` | `multipart_form` chứa param bị bỏ qua và param giữ lại | Hash chỉ chứa param giữ lại; bỏ qua param cấu hình | `test_hash_multipart_form_ignore_payload_params` |
| **SP-CFT-07** | `_hash` | C2: `server_replay_ignore_content == False`, C3: `ignore_payload_params == True` AND `urlencoded_form != None` | `urlencoded_form` chứa param bị bỏ qua và param giữ lại | Hash chỉ chứa param giữ lại; bỏ qua param cấu hình | `test_hash_urlencoded_form_ignore_payload_params` |
| **SP-CFT-08** | `_hash` | C2: `server_replay_ignore_content == False`, C3: `multipart_form == None` AND `urlencoded_form == None` | Request thô dạng text (`raw_content` bytes) | `key` hash chứa chuỗi `str(r.raw_content)` | `test_hash_raw_content` |
| **SP-CFT-09** | `_hash` | C2: `server_replay_ignore_content == True` | `server_replay_ignore_content=True`, 2 flow khác biệt payload | 2 flow sinh ra cùng một hash | `test_hash_ignore_content_true` |
| **SP-CFT-10** | `_hash` | C2: `server_replay_ignore_host == True` vs `False` | 2 flow khác hostname | Cùng hash khi `ignore_host=True`, khác hash khi `False` | `test_hash_ignore_host` |
| **SP-CFT-11** | `_hash` | C2: `server_replay_ignore_port == True` vs `False` | 2 flow khác destination port (80 vs 8080) | Cùng hash khi `ignore_port=True`, khác hash khi `False` | `test_hash_ignore_port` |
| **SP-CFT-12** | `_hash` | C2/C3: `ignore_params` chứa param vs không chứa | URL query có param bị bỏ qua và param giữ lại | Param trong `ignore_params` bị loại khỏi key hash | `test_hash_ignore_query_params` |
| **SP-CFT-13** | `_hash` | C2: `server_replay_use_headers` có giá trị | `server_replay_use_headers=["x-test-header"]` | Khác header value sinh ra 2 hash khác nhau | `test_hash_use_headers` |
| **SP-CFT-14** | `next_flow` | C2: `hash not in self.flowmap` | Request chưa từng được lưu trong `flowmap` | Trả về `None` | `test_next_flow_not_in_flowmap` |
| **SP-CFT-15** | `next_flow` | C3: `server_replay_reuse == True` OR `server_replay_nopop == True` | `server_replay_reuse=True`, gọi `next_flow` 2 lần | Trả về flow khớp cả 2 lần; flow không bị xóa khỏi map | `test_next_flow_reuse_true` |
| **SP-CFT-16** | `next_flow` | C3: `server_replay_reuse == False`, C2: Flow đầu tiên có `response` | Lấy flow ra khỏi hàng đợi (`pop(0)`), còn 1 flow trong list | Trả về flow đầu tiên; list rút ngắn; `flowmap` vẫn còn hash | `test_next_flow_pop_success_remaining` |
| **SP-CFT-17** | `next_flow` | C3: `server_replay_reuse == False`, C2: Sau khi pop thì list rỗng | Lấy flow duy nhất trong bucket | Trả về flow; bucket rỗng bị `del self.flowmap[hash]` | `test_next_flow_pop_empty_cleanup` |
| **SP-CFT-18** | `next_flow` | C2: Vòng lặp `while not ret.response` tìm flow có response | Flow đầu không có response, flow sau có response | Pop bỏ flow thiếu response, trả về flow hợp lệ tiếp theo | `test_next_flow_pop_skip_empty_response` |
| **SP-CFT-19** | `next_flow` | C2: Vòng lặp `while not ret.response` cạn list không có response | Tất cả flow trong bucket đều có `response = None` | Xóa hash khỏi `flowmap`, trả về `None` | `test_next_flow_pop_all_missing_response` |
| **SP-CFT-20** | `configure` | C2: `server_replay_kill_extra == True` | Option `server_replay_kill_extra=True` | Ghi log cảnh báo deprecation | `test_configure_kill_extra_warning` |
| **SP-CFT-21** | `configure` | C3: `not self.configured` AND `server_replay` path hợp lệ | Cấu hình lần đầu với danh sách file replay | Đọc flows, set `configured = True`, nạp flows vào flowmap | `test_configure_read_file_success` |
| **SP-CFT-22** | `configure` | C3: `not self.configured` AND `server_replay` lỗi file | File chỉ định không đọc được (`FlowReadException`) | Ném ngoại lệ `exceptions.OptionsError` | `test_configure_read_file_error` |
| **SP-CFT-23** | `configure` | C2: `any(option in updated for option in HASH_OPTIONS) == True` | `updated` chứa `"server_replay_ignore_host"` | Gọi `recompute_hashes()`, tính toán lại toàn bộ flowmap | `test_configure_recompute_hashes_triggered` |
| **SP-CFT-24** | `request` | C2: `not self.flowmap` (Hàng đợi rỗng) | `flowmap` rỗng | Không làm gì, flow giữ nguyên | `test_request_empty_flowmap` |
| **SP-CFT-25** | `request` | C2: `rflow != None`, C2: `server_replay_refresh == True` | Khớp flow replay, `server_replay_refresh=True` | `f.response` được gán bản sao đã refresh date/cookie, `is_replay='response'` | `test_request_match_with_refresh` |
| **SP-CFT-26** | `request` | C2: `rflow != None`, C2: `server_replay_refresh == False` | Khớp flow replay, `server_replay_refresh=False` | `f.response` được gán bản sao nguyên bản (không refresh) | `test_request_match_without_refresh` |
| **SP-CFT-27** | `request` | C3: `rflow is None` AND `server_replay_extra == "kill"` | Không khớp flow, cấu hình `server_replay_extra="kill"` | Gọi `f.kill()`, ghi log warning | `test_request_non_match_extra_kill` |
| **SP-CFT-28** | `request` | C3: `rflow is None` AND `server_replay_kill_extra == True` | Không khớp flow, cờ cũ `server_replay_kill_extra=True` | Gọi `f.kill()`, ghi log warning | `test_request_non_match_legacy_kill_extra` |
| **SP-CFT-29** | `request` | C2: `rflow is None` AND `server_replay_extra == "404"` | Không khớp flow, cấu hình mã trạng thái HTTP `"404"` | `f.response` được tạo với status 404, `is_replay='response'` | `test_request_non_match_status_code` |
| **SP-CFT-30** | `request` | C2: `rflow is None` AND `server_replay_extra == "forward"` | Không khớp flow, cấu hình `"forward"` | Request không bị kill, `f.response` vẫn là `None` | `test_request_non_match_forward` |
