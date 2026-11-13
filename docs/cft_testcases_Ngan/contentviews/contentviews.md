# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.contentviews` (JSON, XML/HTML, URL-encoded, Multipart, DNS)
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CV-CFT-01** | `JSON.render_priority` | C2: `not data == True` (Dữ liệu rỗng) | `data = b""` | Trả về độ ưu tiên `0` | `test_json_render_priority_empty_data` |
| **CV-CFT-02** | `JSON.render_priority` | C3: `metadata.content_type == "application/json"` | `content_type = "application/json"` | Trả về độ ưu tiên `1` | `test_json_render_priority_standard_content_type` |
| **CV-CFT-03** | `JSON.render_priority` | C3: `content_type.startswith("application/")` AND `endswith("json")` | `content_type = "application/problem+json"` | Trả về độ ưu tiên `1` | `test_json_render_priority_structured_suffix` |
| **CV-CFT-04** | `JSON.render_priority` | C2: Content-type không liên quan đến JSON | `content_type = "text/plain"` | Trả về độ ưu tiên `0` | `test_json_render_priority_unmatched` |
| **CV-CFT-05** | `JSON.prettify` | C2: Dữ liệu JSON hợp lệ | `data = b'{"a": 1, "b": [true]}'` | Trả về chuỗi JSON thụt lề 4 space chuẩn | `test_json_prettify_valid` |
| **CV-CFT-06** | `JSON.prettify` | C2: Dữ liệu JSON không hợp lệ | `data = b'{"invalid_json": '` | Ném ngoại lệ `json.JSONDecodeError` | `test_json_prettify_invalid_raises` |
| **CV-CFT-07** | `XML.render_priority` | C2: `not data == True` | `data = b""` | Trả về `0` | `test_xml_render_priority_empty` |
| **CV-CFT-08** | `XML.render_priority` | C3: `content_type in ("text/xml", "text/html")` | `content_type = "text/xml"` | Trả về độ ưu tiên `1` | `test_xml_render_priority_content_type` |
| **CV-CFT-09** | `XML.render_priority` | C3: Heuristic `strutils.is_xml(data) == True` | `content_type = None`, `data = b"<?xml version='1.0'?><root/>"` | Trả về độ ưu tiên `0.4` | `test_xml_render_priority_heuristic_xml` |
| **CV-CFT-10** | `XML.prettify` | C2: `metadata.http_message != None` | `http_message` chứa text HTML | Đọc text từ `http_message.get_text()`, format chuẩn | `test_xml_prettify_from_http_message` |
| **CV-CFT-11** | `XML.prettify` | C2: `metadata.http_message == None` | Dữ liệu XML dạng thô bytes | Decode UTF-8 với backslashreplace và format | `test_xml_prettify_from_raw_bytes` |
| **CV-CFT-12** | `URLEncoded.render_priority` | C3: `bool(data) == True` AND `content_type == "application/x-www-form-urlencoded"` | Form data chuẩn, có nội dung | Trả về `1.0` | `test_urlencoded_render_priority_match` |
| **CV-CFT-13** | `URLEncoded.render_priority` | C3: `bool(data) == False` (Dữ liệu rỗng) | Data rỗng với content-type urlencoded | Trả về `0.0` | `test_urlencoded_render_priority_empty_data` |
| **CV-CFT-14** | `URLEncoded.prettify` | C2: Trùng lặp key trong form data | `data = b"k=v1&k=v2&other=3"` | Hợp nhất repeated keys và xuất YAML | `test_urlencoded_prettify_repeated_keys` |
| **CV-CFT-15** | `Multipart.render_priority` | C3: `bool(data) == True` AND `content_type == "multipart/form-data"` | Content-type multipart hợp lệ | Trả về `1.0` | `test_multipart_render_priority_match` |
| **CV-CFT-16** | `Multipart.prettify` | C2: `not metadata.http_message` | `metadata.http_message = None` | Ném ngoại lệ `ValueError("Not an HTTP message")` | `test_multipart_prettify_missing_http_message` |
| **CV-CFT-17** | `Multipart.prettify` | C2: Payload multipart hợp lệ | `http_message` có boundary và multipart payload | Parse thành công và dump cấu trúc YAML | `test_multipart_prettify_valid` |
| **CV-CFT-18** | `DNS.render_priority` | C2: `metadata.content_type == "application/dns-message"` | `content_type = "application/dns-message"` | Trả về `1.0` | `test_dns_render_priority_content_type` |
| **CV-CFT-19** | `DNS.render_priority` | C2: Flow port là 53 hoặc 5353 | Destination port là 53 | Trả về `1.0` | `test_dns_render_priority_dns_port` |
| **CV-CFT-20** | `DNS.prettify` & `reencode` | C2: `_is_dns_tcp == True` (Cắt 2 bytes length prefix) vs `False` (UDP) | DNS qua TCP vs UDP | Cắt 2 bytes prefix khi TCP, pack lại TCP khi reencode | `test_dns_prettify_and_reencode_tcp_vs_udp` |
