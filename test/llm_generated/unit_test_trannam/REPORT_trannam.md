# BÁO CÁO TỔNG HỢP — Trần Nam

**Môn học:** Kiểm thử và Đảm bảo chất lượng phần mềm
**Đối tượng kiểm thử:** mitmproxy 13.0.0.dev @ commit `41185f340dad8067b6138f06d6c738bfd4c5c0e0`
**Phạm vi chức năng:** Core, command processing, filtering, addon business logic (block, blocklist, intercept, cut, maplocal, mapremote, modifybody, modifyheaders, stickyauth, stickycookie), HTTP flow modifications
**Yêu cầu phi chức năng:** NFR-SEC-01 — Secure TLS Communication (tiêu chí 1: TLS Transport Security)

---

## PHẦN 1 — UNIT TEST SỦA DỤNG LLM

### 1.1. Phạm vi file đã kiểm thử

Tất cả file thuộc phạm vi được chức năng của Trần Nam đều có test, không chỉ file đại diện:

| Nhóm | File |
|---|---|
| Core / command | `mitmproxy/command.py`, `command_lexer.py`, `types.py` |
| Filtering | `mitmproxy/flowfilter.py` |
| HTTP flow | `mitmproxy/flow.py`, `http.py`, `coretypes/{bidi,multidict,serializable}.py` |
| Addon block/intercept | `addons/{block,blocklist,intercept,cut}.py` |
| Addon map/modify | `addons/{maplocal,mapremote,modifybody,modifyheaders}.py` |
| Addon sticky | `addons/{stickyauth,stickycookie}.py` |

### 1.2. Test cases đã sinh

| File test | Số test function | Nội dung chính |
|---|---|---|
| `test_ut_command.py` | 36 | Parse command, escape/quote, `Command`/`Token`/`utils`, `parse_known_args`, error paths |
| `test_ut_flowfilter.py` | 36 | Mọi toán tử filter (`~`, `!`, `&`, `|`), `url`, `header`, `body`, `responsecode`, regex, negation, error handling |
| `test_ut_http_flow.py` | 87 | `flow.py` serialization/state, `http.Request/Response`, headers, `content`, `HttpFlow`, timestamp, `coretypes` (MultiDict, bidi, serializable) |
| `test_ut_addons_flow.py` | 31 | block, blocklist (load/block/unblock), intercept patterns, cut streaming |
| `test_ut_addons_modify.py` | 47 | modifybody/modifyheaders regex replace, maplocal file serving + helpers, mapremote, stickyauth, stickycookie |

**Tổng: 237 test function → 292 test case (có parametrization), tất cả PASS.**

Lệnh chạy: `uv run pytest -q test/llm_generated/unit_test_trannam`

### 1.3. Độ phủ theo function

Coverage đo bằng `coverage.py` (JSON: `llm_testing/results/unit_test_trannam/coverage.json`), phân tích per-function bằng `llm_testing/tools/function_coverage.py`. Kết quả đầy đủ: `function_coverage.md` / `function_coverage.json`.

| File | File coverage | Function stmt coverage |
|---|---|---|
| command.py | 96.9% | — |
| command_lexer.py | 100% | — |
| flowfilter.py | 96.4% | — |
| types.py | 89.1% | — |
| flow.py | 98.6% | — |
| http.py | 93.9% | — |
| coretypes/* | 87–100% | — |
| addons/* | 93–100% | — |
| **TỔNG (chỉ tính function)** | | **87.4% (1621/1855 statements), 246/377 function đạt 100%** |

**Cách tính độ phủ từng function:** mỗi function được parse bằng AST; tập statement line của function (trừ nested function) được đối chiếu với `executed_lines`/`missing_lines` của coverage.py. Function có 0 statement đo được (ví dụ chỉ chứa docstring/`pass`) không tính. Function-level = `covered statements / total statements`.

**Phân loại unit-testable:** các function được chọn là hàm có logic thuần (parse, match, transform, serialize) — gọi trực tiếp không cần network/event loop. Các hàm phụ thuộc I/O (socket, event loop, master) được kiểm thử gián tiếp qua addon `request`/`response` hooks với `tflow`/`treq`/`tresp` helpers, hoặc loại khỏi unit scope vì thuộc integration test.

**Hàm coverage thấp/không đạt:** chủ yếu là error path hiếm gặp (exception trong `__exit__`, nhánh `pragma: no cover`), property setter edge-case, và code path phụ thuộc trạng thái runtime không tái hiện được trong unit test — chi tiết trong `function_coverage.md`.

---

## PHẦN 2 — KIỂM THỬ PHI CHỨC NĂNG: NFR-SEC-01 (TLS Transport Security)

### 2.1. Tiêu chí chọn

OWASP ASVS 5.0.0, Chapter V12 — Secure Communication, đối chiếu OWASP TLS Cheat Sheet và RFC 9325.

| Mã | Cấp | Tiêu chí | Kết quả |
|---|---|---|---|
| V12.1.1 | L1 | Chỉ bật TLS version được khuyến nghị | **PASS** |
| V12.1.2 | L2 | Cipher suite khuyến nghị, ưu tiên cipher mạnh | (Ngân phụ trách) |
| V12.3.2 | L2 | Client xác thực cert server | (Đình Nam phụ trách) |

Phạm vi Trần Nam: **V12.1.1**.

### 2.2. Môi trường mô phỏng

| Thành phần | Cấu hình |
|---|---|
| OS | Windows 11 (môi trường local; tc/netem chỉ áp dụng Linux) |
| Python | 3.15.0rc3 (OpenSSL 4.0.3) |
| Client TLS | OpenSSL 3.2.4 (MinGW) — `openssl s_client`, `curl` |
| mitmproxy | 13.0.0.dev @ `41185f3`, `mitmdump -p 18080 --set ssl_insecure` |
| Origin A | `127.0.0.1:18443` — TLS server **max TLS 1.1** (self-signed) |
| Origin B | `127.0.0.1:18444` — TLS server **min TLS 1.2** |
| Network | Loopback 127.0.0.1; băng thông/latency shaping (tc 20mbit/20ms) không áp dụng được trên Windows — handshake protocol test không phụ thuộc băng thông |
| Ghi chú | `ssl_insecure` chỉ bật để tách biệt V12.1.1 khỏi V12.3.2 (cert validation do thành viên khác test) |

Công cụ/script: `llm_testing/security/origin_servers.py`, `tls_version_test.py`; kết quả: `llm_testing/results/security_trannam/tls_version_results.json`.

### 2.3. Kết quả đo — Client → Proxy leg

`openssl s_client -connect localhost:18444 -proxy 127.0.0.1:18080 -tlsX`

| Test | Protocol | Kết quả | Bằng chứng |
|---|---|---|---|
| SEC-P01 | TLS 1.0 | **REJECTED** | `unexpected eof` — proxy đóng kết nối; client OpenSSL 3.x không còn offer được SSLv3/TLS1.0 ở security level mặc định (`@SECLEVEL=0` vẫn bị proxy từ chối) |
| SEC-P02 | TLS 1.1 | **REJECTED** | `unexpected eof` — TLS server context phía client (`tls_version_client_min`, default TLS1.2) từ chối handshake |
| SEC-P03 | TLS 1.2 | **ACCEPTED** | `CONNECTION ESTABLISHED`, `Protocol version: TLSv1.2`, `ECDHE-RSA-AES128-GCM-SHA256` |
| SEC-P04 | TLS 1.3 | **ACCEPTED** | `CONNECTION ESTABLISHED`, `Protocol version: TLSv1.3`, `TLS_AES_256_GCM_SHA384` |

### 2.4. Kết quả đo — Proxy → Upstream leg

`curl --proxy http://127.0.0.1:18080 https://localhost:<port>/ -k`

| Test | Origin | Kết quả | Bằng chứng |
|---|---|---|---|
| SEC-U01 | TLS ≤ 1.1 only | **REJECTED** | `tlsv1 alert protocol version` (alert 70) trong handshake proxy→upstream; curl: `Recv failure: Connection was aborted` |
| SEC-U02 | TLS ≥ 1.2 | **ACCEPTED** | HTTP 200 |
| SEC-U03 | TLS 1.3 capable | **ACCEPTED** | TLS 1.3 negotiate được khi cả hai phía hỗ trợ |

### 2.5. Bằng chứng mã nguồn

- `mitmproxy/net/tls.py`: `DEFAULT_MIN_VERSION = Version.TLS1_2`; `INSECURE_TLS_MIN_VERSIONS = (TLS1, TLS1_1)` chỉ dùng khi user chủ động set `tls_version_client/server_min` xuống các giá trị insecure.
- `mitmproxy/addons/tlsconfig.py`: `tls_start_client` và `tls_start_server` đều truyền `min_version=Version[options.tls_version_*_min]` (default = TLS1.2) vào `create_client_proxy_context`/`create_proxy_server_context`.

### 2.6. Kết luận V12.1.1

**PASS.** Cả hai chiều TLS của mitmproxy đều enforce minimum TLS 1.2:

- TLS 1.0/1.1 không thể thiết lập kết nối (client→proxy bị từ chối bởi TLS server context; proxy→upstream bị từ chối bởi TLS client context, origin cũ nhận alert `protocol version`).
- TLS 1.2 và 1.3 hoạt động; TLS 1.3 được ưu tiên khi cả hai phía hỗ trợ.
- Không quan sát thấy downgrade attack hay tự động hạ cấp xuống giao thức không an toàn.
- SSLv3 không thể được offer bởi bất kỳ TLS stack hiện đại nào (client OpenSSL 3.2.4 trả `no protocols available`).

**Lưu ý phạm vi:** kết quả PASS chỉ cho tiêu chí V12.1.1 trong cấu hình mặc định (`ssl_insecure` chỉ dùng để cô lập biến). Việc `ssl_insecure=true` bypass cert validation là vấn đề của V12.3.2 — không ảnh hưởng kết luận protocol version. Cipher suite (V12.1.2) cần đánh giá riêng vì `_DEFAULT_CIPHERS` trong `tlsconfig.py` chứa cả cipher legacy (AES-CBC, 3DES, RSA key transport) — cần handshake thực tế để kết luận cipher nào thực sự được negotiate.

---

## PHẦN 3 — FILE KẾT QUẢ

| Artifact | Đường dẫn |
|---|---|
| Unit tests | `test/llm_generated/unit_test_trannam/test_ut_*.py` |
| Coverage JSON | `llm_testing/results/unit_test_trannam/coverage.json` |
| Per-function coverage | `llm_testing/results/unit_test_trannam/function_coverage.{json,md}` |
| Scope inventory | `llm_testing/inventory/trannam_scope.txt` |
| Coverage tool | `llm_testing/tools/function_coverage.py` |
| Security test scripts | `llm_testing/security/{origin_servers,tls_version_test}.py` |
| Security results | `llm_testing/results/security_trannam/tls_version_results.json` |
