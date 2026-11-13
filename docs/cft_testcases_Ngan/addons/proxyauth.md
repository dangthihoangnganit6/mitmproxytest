# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.proxyauth.ProxyAuth`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PA-CFT-01** | `configure` | C2: `auth == "any"` | Option `proxyauth="any"` | Khởi tạo validator `AcceptAll` | `test_configure_any` |
| **PA-CFT-02** | `configure` | C2: `auth.startswith("@")` | Option `proxyauth="@path/to/htpasswd"` | Khởi tạo validator `Htpasswd` | `test_configure_htpasswd` |
| **PA-CFT-03** | `configure` | C2: `auth.startswith("ldap")` | Option `proxyauth="ldap:ldap.org:admin:pass:dc=org"` | Khởi tạo validator `Ldap` | `test_configure_ldap` |
| **PA-CFT-04** | `configure` | C2: `":" in auth` (Single user) | Option `proxyauth="alice:secret"` | Khởi tạo validator `SingleUser` | `test_configure_single_user` |
| **PA-CFT-05** | `configure` | C2: Chuỗi định dạng auth không hợp lệ | Option `proxyauth="invalid_spec_without_colon"` | Ném `exceptions.OptionsError` | `test_configure_invalid_spec` |
| **PA-CFT-06** | `configure` | C2: `auth is None` | Option `proxyauth=None` | `self.validator = None` | `test_configure_none` |
| **PA-CFT-07** | `socks5_auth` | C3: `self.validator` AND `validator(...) == True` | Validator thành công với user/pass SOCKS5 | `data.valid = True`, lưu client_conn vào `self.authenticated` | `test_socks5_auth_valid` |
| **PA-CFT-08** | `socks5_auth` | C3: `self.validator` AND `validator(...) == False` | Validator từ chối credentials SOCKS5 | `data.valid` giữ nguyên False, không lưu vào `authenticated` | `test_socks5_auth_invalid` |
| **PA-CFT-09** | `http_connect` | C3: `self.validator` AND `authenticate_http(f) == True` | HTTP CONNECT kèm header auth hợp lệ | Xác thực thành công, lưu client connection vào `authenticated` | `test_http_connect_success` |
| **PA-CFT-10** | `requestheaders` | C2: `f.client_conn in self.authenticated` | Request tiếp theo trên connection đã qua CONNECT | Lấy creds từ `authenticated` gán vào metadata, không bắt đăng nhập lại | `test_requestheaders_already_authenticated` |
| **PA-CFT-11** | `requestheaders` | C2: `f.is_replay == True` | Request được replay lại | Bỏ qua xác thực (`pass`), không gọi `authenticate_http` | `test_requestheaders_is_replay` |
| **PA-CFT-12** | `authenticate_http` | C2: `is_http_proxy == True` (Regular / Upstream proxy) | Mode `regular`, thiếu header `Proxy-Authorization` | Trả về `False`, tạo response `407 Proxy Authentication Required` | `test_authenticate_http_proxy_missing_header` |
| **PA-CFT-13** | `authenticate_http` | C2: `is_http_proxy == False` (Reverse proxy) | Mode `reverse`, thiếu header `Authorization` | Trả về `False`, tạo response `401 Unauthorized` | `test_authenticate_http_server_missing_header` |
| **PA-CFT-14** | `authenticate_http` | C2: Exception giải mã basic auth (Sai scheme / Bad Base64) | Header `Proxy-Authorization: Bearer xyz` | Bắt exception, gán `is_valid=False`, trả về response 407 | `test_authenticate_http_bad_auth_header` |
| **PA-CFT-15** | `authenticate_http` | C2: `is_valid == True` | Header chứa user/pass đúng `alice:secret` | Trả về `True`, gán metadata, xóa header Authorization khỏi request | `test_authenticate_http_success_removes_header` |
| **PA-CFT-16** | `parse_http_basic_auth` | C2: `scheme.lower() != "basic"` | Chuỗi auth `"Digest abcdef"` | Ném `ValueError("Unknown scheme")` | `test_parse_http_basic_auth_invalid_scheme` |
| **PA-CFT-17** | `parse_http_basic_auth` | C2: Base64 decoding error | Chuỗi auth `"basic invalid_base64!!!"` | Ném `ValueError` từ `binascii.Error` | `test_parse_http_basic_auth_corrupt_base64` |
| **PA-CFT-18** | `SingleUser` | C2: Constructor không có dấu `:` | Spec `"username_only"` | Ném `exceptions.OptionsError` | `test_single_user_invalid_spec` |
| **PA-CFT-19** | `Htpasswd` | C2: File htpasswd không tồn tại | Đường dẫn file `@/nonexistent/htpasswd` | Ném `exceptions.OptionsError` | `test_htpasswd_file_not_found` |
| **PA-CFT-20** | `Ldap.parse_spec` | C2: `spec.count(":") > 4` (Có port) vs `count <= 4` (Không port) | Spec `ldap:svr:389:u:p:ou=it` vs `ldap:svr:u:p:ou=it` | Parse đúng port số `389` vs `port=None` | `test_ldap_parse_spec_with_and_without_port` |
| **PA-CFT-21** | `Ldap.parse_spec` | C2: `?` trong subtree search filter key | Spec `ldap:svr:u:p:ou=it?search_filter_key=mail` | Gán `filter_key = "mail"` | `test_ldap_parse_spec_custom_filter_key` |
| **PA-CFT-22** | `Ldap.parse_spec` | C2: Scheme `ldaps` vs `ldap` vs scheme lạ | Scheme `ldaps` -> `use_ssl=True`, scheme `http` -> ném lỗi | Set `use_ssl=True` hoặc ném `exceptions.OptionsError` | `test_ldap_parse_spec_security_scheme` |
| **PA-CFT-23** | `Ldap.__call__` | C3: `not username` OR `not password` | Username rỗng hoặc Password rỗng | Trả về `False` ngay lập tức, không truy vấn LDAP | `test_ldap_call_empty_credentials` |
| **PA-CFT-24** | `Ldap.__call__` | C2: `self.conn.response` rỗng (Không tìm thấy user) | Mock LDAP search không trả về record | Trả về `False` | `test_ldap_call_user_not_found` |
| **PA-CFT-25** | `Ldap.__call__` | C2: Bind thành công với password người dùng | Mock LDAP bind trả về instance hợp lệ | Trả về `True` | `test_ldap_call_success` |
