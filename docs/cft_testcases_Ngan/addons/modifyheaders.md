# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.modifyheaders.ModifyHeaders`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MH-CFT-01** | `read_replacement` | C2: `replacement_str.startswith("@") == True` (File tồn tại) | `replacement_str = "@/path/to/header.txt"` với nội dung `"val_from_file"` | Trả về bytes đọc từ file `b"val_from_file"` | `test_read_replacement_from_file_success` |
| **MH-CFT-02** | `read_replacement` | C2: `replacement_str.startswith("@") == True` (File không tồn tại) | `replacement_str = "@/nonexistent/file"` | Ném ngoại lệ `OSError` (`FileNotFoundError`) | `test_read_replacement_from_file_not_found` |
| **MH-CFT-03** | `read_replacement` | C2: `replacement_str.startswith("@") == False` | `replacement_str = "simple_val\n"` | Trả về bytes sau khi escape `b"simple_val\n"` | `test_read_replacement_literal_string` |
| **MH-CFT-04** | `parse_modify_spec` | C2: `subject_is_regex == True` (Regex hợp lệ) | Spec `"/~q/user-[0-9]+/admin"` với regex hợp lệ | Trả về `ModifySpec` thành công | `test_parse_modify_spec_regex_valid` |
| **MH-CFT-05** | `parse_modify_spec` | C2: `subject_is_regex == True` (Regex sai cú pháp) | Spec `"/~q/[invalid_regex/admin"` | Ném ngoại lệ `ValueError("Invalid regular expression")` | `test_parse_modify_spec_regex_invalid` |
| **MH-CFT-06** | `parse_modify_spec` | C2: `subject_is_regex == False` | Spec `"/header/value"` (chỉ định chuỗi thuần) | Bỏ qua biên dịch regex, parse thành công | `test_parse_modify_spec_non_regex` |
| **MH-CFT-07** | `parse_modify_spec` | C2: `spec.read_replacement()` ném `OSError` | Spec `@/path/missing` khi cấu hình | Ném ngoại lệ `ValueError("Invalid file path")` | `test_parse_modify_spec_file_not_found` |
| **MH-CFT-08** | `configure` | C2: `"modify_headers" in updated` parse thành công | Option `modify_headers=["/~q/foo/bar"]` | Gán danh sách `self.replacements` gồm 1 `ModifySpec` | `test_configure_valid_option` |
| **MH-CFT-09** | `configure` | C2: `ValueError` trong lúc parse spec | Option `modify_headers=["invalid_syntax_spec"]` | Bắt `ValueError`, ném `exceptions.OptionsError` | `test_configure_invalid_option_raises` |
| **MH-CFT-10** | `requestheaders` | C3: `flow.response != None` | Flow đã có response | Return ngay lập tức, không thay đổi request headers | `test_requestheaders_skip_if_has_response` |
| **MH-CFT-11** | `requestheaders` | C3: `flow.error != None` | Flow bị lỗi (`flow.error` khác `None`) | Return ngay lập tức, không thay đổi request headers | `test_requestheaders_skip_if_error` |
| **MH-CFT-12** | `requestheaders` | C3: `flow.live == False` | Flow không còn live (offline replay) | Return ngay lập tức, không thay đổi request headers | `test_requestheaders_skip_if_not_live` |
| **MH-CFT-13** | `responseheaders` | C3: `flow.error != None` | Flow response có `flow.error != None` | Return ngay lập tức, không thay đổi response headers | `test_responseheaders_skip_if_error` |
| **MH-CFT-14** | `responseheaders` | C3: `flow.live == False` | Flow response có `flow.live == False` | Return ngay lập tức, không thay đổi response headers | `test_responseheaders_skip_if_not_live` |
| **MH-CFT-15** | `run` | C2: `matches[i] == False` (Không khớp flowfilter) | Filter `~s` (response) nhưng chạy trên `requestheaders` | Header không bị xóa và không bị ghi đè | `test_run_filter_not_matching` |
| **MH-CFT-16** | `run` | C2: `matches[i] == True`, C2: `replacement` có giá trị | Filter khớp `~q`, cấu hình sửa `Authorization` thành `Bearer 123` | Xóa giá trị cũ, thêm giá trị mới `Bearer 123` | `test_run_modify_header_success` |
| **MH-CFT-17** | `run` | C2: `matches[i] == True`, C2: `replacement == b""` (Chuỗi rỗng) | Cấu hình `/Authorization/` (replacement rỗng) | Xóa bỏ hoàn toàn header `Authorization`, không thêm lại | `test_run_remove_header_when_empty_replacement` |
| **MH-CFT-18** | `run` | C2: `read_replacement()` ném `OSError` trong khi chạy | File đính kèm bị xóa sau khi cấu hình addon | Ghi log cảnh báo `logging.warning`, giữ nguyên header | `test_run_file_deleted_runtime_error` |
| **MH-CFT-19** | `run` | C2: Nhiều rule áp dụng tuần tự trên cùng một header | Cấu hình 2 rule cùng match: `add-1` và `add-2` | Header chứa cả 2 giá trị sau khi xử lý | `test_run_multiple_matching_rules` |
