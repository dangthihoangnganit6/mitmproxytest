# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.mapremote.MapRemote`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MR-CFT-01** | `parse_map_remote_spec` | C2: Regex hợp lệ | Spec `":example.org/(.*):mitmproxy.org/\\1"` | Trả về `MapRemoteSpec` thành công | `test_parse_spec_valid_regex` |
| **MR-CFT-02** | `parse_map_remote_spec` | C2: Regex không hợp lệ ném `re.error` | Spec `":[/invalid_regex:example.com"` | Ném ngoại lệ `ValueError("Invalid regular expression")` | `test_parse_spec_invalid_regex` |
| **MR-CFT-03** | `configure` | C2: `"map_remote" in updated` parse thành công | Option `map_remote=[":example.org:mitmproxy.org"]` | Nạp danh sách `self.replacements` gồm 1 `MapRemoteSpec` | `test_configure_valid_option` |
| **MR-CFT-04** | `configure` | C2: Parse option thất bại ném `ValueError` | Option `map_remote=["invalid_spec_format"]` | Ném `exceptions.OptionsError` | `test_configure_invalid_option_raises` |
| **MR-CFT-05** | `request` | C3: `flow.response != None` | Request flow đã có response trước | Return ngay lập tức, không chỉnh sửa URL | `test_request_skip_if_has_response` |
| **MR-CFT-06** | `request` | C3: `flow.error != None` | Request flow có cờ lỗi | Return ngay lập tức, không chỉnh sửa URL | `test_request_skip_if_error` |
| **MR-CFT-07** | `request` | C3: `flow.live == False` | Request flow offline (replay) | Return ngay lập tức, không chỉnh sửa URL | `test_request_skip_if_not_live` |
| **MR-CFT-08** | `request` | C2: `spec.matches(flow) == False` | Flow không khớp filter của spec | URL giữ nguyên, không thay đổi | `test_request_filter_not_matching` |
| **MR-CFT-09** | `request` | C2: `spec.matches(flow) == True` AND `url != new_url` | URL khớp regex và được thay thế sang host mới | `flow.request.url` cập nhật URL mới; header `Host` tự động cập nhật | `test_request_match_updates_url_and_host` |
| **MR-CFT-10** | `request` | C2: `spec.matches(flow) == True` AND `url == new_url` (Không thay đổi) | Pattern regex không tạo ra sự khác biệt trên URL | Nhánh `url != new_url` là False, không gán lại `flow.request.url` | `test_request_match_url_unchanged` |
| **MR-CFT-11** | `request` | C2: Thay thế regex group `\1`, `\2` | Regex `":example.org/api/(v[0-9]+)/(.*):backend.internal/\\1/\\2"` | URL ánh xạ chính xác các group con | `test_request_regex_groups_replacement` |
| **MR-CFT-12** | `request` | C2: Cập nhật cổng đích mới (Port mapping) | Map từ `http://old.com` sang `http://new.com:8443` | `flow.request.port` đổi thành `8443` | `test_request_updates_destination_port` |
