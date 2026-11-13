# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.modifybody.ModifyBody`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MB-CFT-01** | `configure` | C2: `"modify_body" in updated` parse thành công | Option `modify_body=["/~q/old/new"]` | Lưu 1 `ModifySpec` vào `self.replacements` | `test_configure_valid` |
| **MB-CFT-02** | `configure` | C2: `ValueError` khi parse `modify_body` | Option `modify_body=["/invalid_sep"]` | Ném `exceptions.OptionsError` | `test_configure_invalid_raises` |
| **MB-CFT-03** | `configure` | C3: Xảy ra xung đột `modify_body` AND `stream_large_bodies` | Cấu hình đồng thời `modify_body` và `stream_large_bodies="1m"` | Ghi log cảnh báo `ALERT` về xung đột | `test_configure_stream_conflict_alert` |
| **MB-CFT-04** | `request` | C3: `flow.response != None` | Request flow đã có response | Return ngay lập tức, request content giữ nguyên | `test_request_skip_if_has_response` |
| **MB-CFT-05** | `request` | C3: `flow.error != None` | Request flow có lỗi | Return ngay lập tức, request content giữ nguyên | `test_request_skip_if_error` |
| **MB-CFT-06** | `request` | C3: `flow.live == False` | Request flow offline (not live) | Return ngay lập tức, request content giữ nguyên | `test_request_skip_if_not_live` |
| **MB-CFT-07** | `response` | C3: `flow.error != None` | Response flow có lỗi | Return ngay lập tức, response content giữ nguyên | `test_response_skip_if_error` |
| **MB-CFT-08** | `response` | C3: `flow.live == False` | Response flow offline (not live) | Return ngay lập tức, response content giữ nguyên | `test_response_skip_if_not_live` |
| **MB-CFT-09** | `run` | C2: `spec.matches(flow) == False` | Filter không khớp với flow | Content giữ nguyên không thay đổi | `test_run_filter_not_matching` |
| **MB-CFT-10** | `run` | C2: `read_replacement()` ném `OSError` trong runtime | File `@path` bị xóa khi đang chạy | Bắt `OSError`, ghi log warning, bỏ qua thay thế | `test_run_file_read_oserror_warning` |
| **MB-CFT-11** | `run` | C2: `flow.response != None` (Áp dụng lên response body) | Cấu hình thay thế regex trên response body | `flow.response.content` được thay thế bằng regex | `test_run_modify_response_body` |
| **MB-CFT-12** | `run` | C2: `flow.response == None` (Áp dụng lên request body) | Cấu hình thay thế regex trên request body | `flow.request.content` được thay thế bằng regex | `test_run_modify_request_body` |
| **MB-CFT-13** | `run` | C2: Thay thế nội dung bằng file payload `@path` | `modify_body=["/~q/placeholder/@file.bin"]` | Nội dung được thay thế bằng bytes của file | `test_run_modify_using_file_replacement` |
| **MB-CFT-14** | `run` | C2: Regex flag `re.DOTALL` khớp qua nhiều dòng | Body chứa `\n` giữa các từ khớp regex `foo.*bar` | Toàn bộ khối nhiều dòng được thay thế chính xác | `test_run_multiline_dotall_replacement` |
