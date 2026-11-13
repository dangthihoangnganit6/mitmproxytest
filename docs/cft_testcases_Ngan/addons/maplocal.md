# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.maplocal.MapLocal`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ML-CFT-01** | `parse_map_local_spec` | C2: Regex không hợp lệ ném `re.error` | Spec `":[/invalid:file.txt"` | Ném ngoại lệ `ValueError("Invalid regular expression")` | `test_parse_spec_invalid_regex` |
| **ML-CFT-02** | `parse_map_local_spec` | C2: Đường dẫn file không tồn tại ném `FileNotFoundError` | Spec `":regex:/nonexistent/path"` | Ném ngoại lệ `ValueError("Invalid file path")` | `test_parse_spec_file_not_found` |
| **ML-CFT-03** | `parse_map_local_spec` | C2: Cú pháp hợp lệ và đường dẫn file tồn tại | Spec `":example.com/api:/valid/dir"` | Trả về `MapLocalSpec` thành công | `test_parse_spec_valid` |
| **ML-CFT-04** | `_safe_path_join` | C2: `safe_join` trả về `None` (Path traversal) | `untrusted = "../../etc/passwd"` | Ném ngoại lệ `ValueError("Untrusted paths.")` | `test_safe_path_join_traversal_attack` |
| **ML-CFT-05** | `_safe_path_join` | C2: `safe_join` hợp lệ | `root = /var/www`, `untrusted = "static/app.js"` | Trả về `Path("/var/www/static/app.js")` | `test_safe_path_join_valid` |
| **ML-CFT-06** | `file_candidates` | C2: `m.groups() == True` (Regex có capture group) | Regex `":example.com/(images/.*):/dir"` | `suffix` lấy từ `group(1)` | `test_file_candidates_with_regex_group` |
| **ML-CFT-07** | `file_candidates` | C2: `m.groups() == False` (Không capture group, loại query string) | URL có `?query=1&token=abc` | Bỏ query string và strip gạch chéo `/` | `test_file_candidates_without_group_removes_query` |
| **ML-CFT-08** | `file_candidates` | C2: `suffix == ""` (Truy cập root/thư mục gốc) | URL `https://example.com/` khớp pattern gốc | Trả về danh sách chứa duy nhất `local_path / "index.html"` | `test_file_candidates_empty_suffix_returns_index` |
| **ML-CFT-09** | `file_candidates` | C2: `decoded_suffix != escaped_suffix` (Ký tự đặc biệt) | URL chứa ký tự tiếng việt hoặc dấu cách `fóobår.jpg` | Tạo thêm các candidate đã thay thế ký tự an toàn `_` | `test_file_candidates_special_characters_escaped` |
| **ML-CFT-10** | `file_candidates` | C2: Ngoại lệ `ValueError` từ `_safe_path_join` | URL chứa payload directory traversal `%2e%2e%2f` | Bắt `ValueError`, trả về danh sách rỗng `[]` | `test_file_candidates_traversal_returns_empty` |
| **ML-CFT-11** | `configure` | C2: `"map_local" in updated` parse thành công | Option `map_local=[":regex:/valid_dir"]` | `self.replacements` lưu danh sách spec | `test_configure_valid_option` |
| **ML-CFT-12** | `configure` | C2: Parse spec thất bại ném `ValueError` | Option `map_local=["bad_spec"]` | Ném `exceptions.OptionsError` | `test_configure_invalid_option_raises` |
| **ML-CFT-13** | `request` | C3: `flow.response != None` | Request flow đã có response trước đó | Return ngay lập tức, không xử lý map_local | `test_request_skip_if_has_response` |
| **ML-CFT-14** | `request` | C3: `flow.error != None` | Request flow có cờ lỗi | Return ngay lập tức, không xử lý map_local | `test_request_skip_if_error` |
| **ML-CFT-15** | `request` | C3: `flow.live == False` | Request flow offline (replay) | Return ngay lập tức, không xử lý map_local | `test_request_skip_if_not_live` |
| **ML-CFT-16** | `request` | C2: Khớp file cụ thể `spec.local_path.is_file() == True` | Option map tới đúng 1 file tĩnh `index.html` | Đọc trực tiếp file, gán response 200 | `test_request_match_single_file` |
| **ML-CFT-17** | `request` | C2: Khớp thư mục, suy đoán đúng `Content-Type` MIME | File `sample.json` trong thư mục mapped | Response 200 có header `Content-Type: application/json` | `test_request_match_directory_detect_mimetype` |
| **ML-CFT-18** | `request` | C2: Đọc file bị lỗi `OSError` trong runtime | File candidate bị khóa hoặc mất quyền đọc | Bắt `OSError`, ghi warning, tiếp tục candidate tiếp theo | `test_request_read_file_oserror_warning` |
| **ML-CFT-19** | `request` | C2: `all_candidates` có nhưng không file nào tồn tại (404) | URL yêu cầu file không có trong thư mục mapped | Tạo response HTTP `404 Not Found` | `test_request_candidates_not_found_returns_404` |
| **ML-CFT-20** | `request` | C2: Không có spec nào khớp với URL request | URL không khớp với bất kỳ rule regex nào | Flow không bị can thiệp, `flow.response` là `None` | `test_request_no_spec_matched` |
