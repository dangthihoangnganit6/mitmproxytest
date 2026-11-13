# TÀI LIỆU ĐẶC TẢ TEST CASE KIỂM THỬ LUỒNG ĐIỀU KHIỂN (CFT)
## Module: `mitmproxy.addons.tlsconfig.TlsConfig`
- **Mục tiêu**: Đạt độ phủ nhánh (Branch Coverage - C2) và phủ điều kiện con (Condition Coverage - C3) tối đa.
- **Phương pháp**: Control Flow Testing (CFT) - White-box Testing.

---

### BẢNG ĐẶC TẢ TEST CASE CFT

| Test ID | Hàm / Method | Nút quyết định & Đường đi CFG (Branch C2 / Condition C3) | Trạng thái đầu vào / Mock | Kết quả kỳ vọng | Tên hàm Unit Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-CFT-01** | `_default_ciphers` | C2: `min_tls_version in INSECURE_TLS_MIN_VERSIONS == True` | `min_tls_version = TLS1` hoặc `TLS1_1` | Bổ sung `@SECLEVEL=0` vào danh sách cipher suites | `test_default_ciphers_insecure_seclevel_0` |
| **TC-CFT-02** | `_default_ciphers` | C2: `min_tls_version in INSECURE_TLS_MIN_VERSIONS == False` | `min_tls_version = TLS1_2` hoặc `TLS1_3` | Trả về `_DEFAULT_CIPHERS` tiêu chuẩn (không có `@SECLEVEL=0`) | `test_default_ciphers_secure` |
| **TC-CFT-03** | `alpn_select_callback` | C2: `client_alpn != None` AND `client_alpn in options` | `client_alpn = b"custom-proto"`, `options = [b"h2", b"custom-proto"]` | Trả về `b"custom-proto"` | `test_alpn_select_client_alpn_matched` |
| **TC-CFT-04** | `alpn_select_callback` | C2: `client_alpn != None` AND `client_alpn not in options` | `client_alpn = b"custom"`, `options = [b"http/1.1"]` | Trả về `SSL.NO_OVERLAPPING_PROTOCOLS` | `test_alpn_select_client_alpn_not_in_options` |
| **TC-CFT-05** | `alpn_select_callback` | C2: `server_alpn` có và khớp trong options | `server_alpn = b"h2"`, `options = [b"http/1.1", b"h2"]` | Trả về `b"h2"` | `test_alpn_select_server_alpn_matched` |
| **TC-CFT-06** | `alpn_select_callback` | C2: `server_alpn == b""` (Server từ chối đàm phán ALPN) | `server_alpn = b""`, client có gửi options ALPN | Trả về `SSL.NO_OVERLAPPING_PROTOCOLS` | `test_alpn_select_server_alpn_empty_refused` |
| **TC-CFT-07** | `alpn_select_callback` | C2: `http2 == True` vs `False` (Fall back sang HTTP ALPN) | `http2=False`, `options = [b"h2", b"http/1.1"]` | Bỏ qua `h2`, chọn `b"http/1.1"` | `test_alpn_select_http2_disabled_fallback_http1` |
| **TC-CFT-08** | `alpn_select_callback` | C2: Không trùng bất kỳ ALPN nào trong `http_alpns` | `options = [b"unknown-alpn"]` | Trả về `SSL.NO_OVERLAPPING_PROTOCOLS` | `test_alpn_select_no_overlapping_protocols` |
| **TC-CFT-09** | `configure` | C2: `certs` wildcard `parts == ["*", path]` | Option `certs=["/path/to/cert.pem"]` (không có dấu `=`) | Map cert cho domain wildcard `"*"` | `test_configure_certs_wildcard` |
| **TC-CFT-10** | `configure` | C2: `certs` domain cụ thể `parts == ["example.com", path]` | Option `certs=["example.com=/path/to/cert.pem"]` | Map cert cho domain `"example.com"` | `test_configure_certs_specific_domain` |
| **TC-CFT-11** | `configure` | C2: File cert không tồn tại `not cert.exists()` | Option `certs=["/path/nonexistent.pem"]` | Ném ngoại lệ `exceptions.OptionsError("Certificate file does not exist")` | `test_configure_certs_file_not_found` |
| **TC-CFT-12** | `configure` | C2: File cert sai định dạng (`ValueError`) | File văn bản rỗng hoặc hỏng khóa PEM | Ném ngoại lệ `exceptions.OptionsError("Invalid certificate format")` | `test_configure_certs_invalid_format` |
| **TC-CFT-13** | `configure` | C2: `tls_ecdh_curve` không hợp lệ | Option `tls_ecdh_curve_client="invalid_curve"` | Ném ngoại lệ `exceptions.OptionsError("Invalid ECDH curve")` | `test_configure_invalid_ecdh_curve` |
| **TC-CFT-14** | `configure` | C2: `tls_ecdh_curve` hợp lệ | Option `tls_ecdh_curve_client="prime256v1"` | Cấu hình thành công, không ném lỗi | `test_configure_valid_ecdh_curve` |
| **TC-CFT-15** | `configure` | C3: Cảnh báo thiếu `@SECLEVEL=0` khi dùng TLS cũ | `tls_version_client_min="TLS1"`, `ciphers_client="AES128-SHA"` | Ghi log cảnh báo `logger.warning` về `@SECLEVEL=0` | `test_configure_warn_seclevel_missing` |
| **TC-CFT-16** | `tls_clienthello` | C3: `establish_server_tls_first` (C2: True vs False) | `server.tls = True` AND `connection_strategy = "eager"` | Gán `establish_server_tls_first = True` | `test_tls_clienthello_eager_strategy` |
| **TC-CFT-17** | `tls_start_client` | C2: `tls_start.ssl_conn is not None` | Addon khác đã tạo sẵn `ssl_conn` | Return sớm, không tạo lại context | `test_tls_start_client_existing_ssl_conn` |
| **TC-CFT-18** | `tls_start_client` | C2: `ciphers_client` tùy biến vs mặc định | Option `ciphers_client="ECDHE-RSA-AES128-GCM-SHA256"` | Gán đúng cipher list được chỉ định | `test_tls_start_client_custom_ciphers` |
| **TC-CFT-19** | `tls_start_server` | C2: `server.sni` là địa chỉ IP literals (IPv4/IPv6) | `server.sni = "192.168.1.1"` | Gọi `X509_VERIFY_PARAM_set1_ip`, không gọi `set_tlsext_host_name` | `test_tls_start_server_ip_address_sni` |
| **TC-CFT-20** | `tls_start_server` | C2: `server.sni` là Hostname thông thường | `server.sni = "example.com"` | Gọi `set_tlsext_host_name` và `X509_VERIFY_PARAM_set1_host` | `test_tls_start_server_dns_name_sni` |
| **TC-CFT-21** | `tls_start_server` | C2: Không có SNI và `verify != VERIFY_NONE` | `server.sni = None`, client không có SNI, bật verify cert | Ném `ValueError("Cannot validate certificate hostname without SNI")` | `test_tls_start_server_missing_sni_raises` |
| **TC-CFT-22** | `request` | C2: Request đường dẫn chứa token magic CRL | Path kết thúc bằng `crl_path()` | Trả về response 200 kèm nội dung CRL | `test_request_magic_crl_path` |
| **TC-CFT-23** | `request` | C2: Chặn truy vấn OCSP/CRL khi bật eMudhra | `emudhra=True`, host trong `_EMUDHRA_REVOCATION_HOSTS` | Gọi `flow.kill()` chặn truy vấn | `test_request_emudhra_revocation_killed` |
