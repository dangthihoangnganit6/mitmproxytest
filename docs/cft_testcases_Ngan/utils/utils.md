# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.utils` & `mitmproxy.contrib.imghdr`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **UT-CFT-01** | `always_bytes` | C2: `val is None` / `val is bytes` / `val is str` | Lần lượt truyền `None`, `b"bytes"`, `"str"` | Trả về `None`, `b"bytes"`, `b"str"` tương ứng | `test_always_bytes_valid_types` |
| **UT-CFT-02** | `always_bytes` | C2: Sai kiểu dữ liệu đầu vào | Truyền `12345` (int) | Ném ngoại lệ `TypeError` | `test_always_bytes_invalid_type_raises` |
| **UT-CFT-03** | `always_str` | C2: `val is None` / `val is str` / `val is bytes` | Lần lượt truyền `None`, `"str"`, `b"bytes"` | Trả về `None`, `"str"`, `"bytes"` | `test_always_str_valid_types` |
| **UT-CFT-04** | `always_str` | C2: Sai kiểu dữ liệu đầu vào | Truyền `[1, 2, 3]` (list) | Ném ngoại lệ `TypeError` | `test_always_str_invalid_type_raises` |
| **UT-CFT-05** | `escape_control_characters` | C2: `keep_spacing == True` vs `False` | Chuỗi chứa `\x00`, `\t`, `\n` | `keep_spacing=True` giữ lại tab/newline; `False` thay bằng `.` | `test_escape_control_characters_keep_spacing` |
| **UT-CFT-06** | `escape_control_characters` | C2: `not isinstance(text, str)` | Truyền bytes `b"text"` | Ném ngoại lệ `ValueError` | `test_escape_control_characters_invalid_type` |
| **UT-CFT-07** | `bytes_to_escaped_str` | C2: `not isinstance(data, bytes)` | Truyền string `"not_bytes"` | Ném ngoại lệ `ValueError` | `test_bytes_to_escaped_str_invalid_type` |
| **UT-CFT-08** | `bytes_to_escaped_str` | C2: `escape_single_quotes == True` vs `False` | Dữ liệu chứa ký tự `'` | Escape `\'` khi True; giữ nguyên `'` khi False | `test_bytes_to_escaped_str_single_quotes` |
| **UT-CFT-09** | `escaped_str_to_bytes` | C2: Giải mã chuỗi escape hợp lệ vs `not isinstance(str)` | Chuỗi `"\\x41\\x42"` vs `123` | Trả về `b"AB"` hoặc ném `ValueError` | `test_escaped_str_to_bytes` |
| **UT-CFT-10** | `is_mostly_bin` | C2: `not s` (Dữ liệu rỗng) | `s = b""` | Trả về `False` | `test_is_mostly_bin_empty` |
| **UT-CFT-11** | `is_mostly_bin` | C2: Dữ liệu nhị phân (>30% control chars) | `b"\x00\x01\x02\x03\x04"` | Trả về `True` | `test_is_mostly_bin_binary_data` |
| **UT-CFT-12** | `pretty_size` | C2: `size < 1024` (Bytes đơn vị b) | `size = 512` | Trả về `"512b"` | `test_pretty_size_under_1kb` |
| **UT-CFT-13** | `pretty_size` | C2: `s < 99.95` (Một chữ số thập phân) vs `>= 99.95` | `size = 1536` (1.5k) vs `150 * 1024` (150k) | Trả về `"1.5k"` vs `"150k"` | `test_pretty_size_units` |
| **UT-CFT-14** | `parse_size` | C2: `s is None` | `s = None` | Trả về `None` | `test_parse_size_none` |
| **UT-CFT-15** | `parse_size` | C2: Parse số nguyên thuần vs có hậu tố đơn vị | `"1024"` vs `"2k"` vs `"5m"` | Trả về `1024`, `2048`, `5242880` | `test_parse_size_suffixes` |
| **UT-CFT-16** | `parse_size` | C2: Cú pháp không hợp lệ | `"invalid_size_str"` | Ném ngoại lệ `ValueError("Invalid size specification.")` | `test_parse_size_invalid_raises` |
| **UT-CFT-17** | `pretty_duration` | C2: `secs is None` | `secs = None` | Trả về chuỗi rỗng `""` | `test_pretty_duration_none` |
| **UT-CFT-18** | `pretty_duration` | C2: Phân nhánh định dạng giây (>=100, >=10, >=1, <1s) | `120s`, `15.5s`, `1.23s`, `0.05s` | Trả về `"120s"`, `"15.5s"`, `"1.23s"`, `"50ms"` | `test_pretty_duration_ranges` |
| **UT-CFT-19** | `parse_spec` | C2: `len(parts) == 2` (Không có filter) | `":old:new"` | Trả về `(flowfilter.match_all, "old", "new")` | `test_parse_spec_two_parts` |
| **UT-CFT-20** | `parse_spec` | C2: `len(parts) == 3` (Có flow filter) | `":~q:old:new"` | Trả về `(parsed_filter, "old", "new")` | `test_parse_spec_three_parts` |
| **UT-CFT-21** | `parse_spec` | C2: Số tham số không hợp lệ (`len != 2 and len != 3`) | `":single_part"` | Ném `ValueError("Invalid number of parameters")` | `test_parse_spec_invalid_parts_raises` |
| **UT-CFT-22** | `imghdr.what` | C2: Nhận diện định dạng JPEG, PNG, GIF, WEBP | Header nhị phân chuẩn của từng loại ảnh | Trả về `"jpeg"`, `"png"`, `"gif"`, `"webp"` | `test_imghdr_known_formats` |
| **UT-CFT-23** | `imghdr.what` | C2: Dữ liệu không phải hình ảnh đã biết | Header không xác định `b"unknown_header_bytes"` | Trả về `None` | `test_imghdr_unknown_format` |
