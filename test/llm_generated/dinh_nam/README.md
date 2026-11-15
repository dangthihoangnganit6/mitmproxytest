# Backend White-box CFT Test Suite (Vùng C - Đỗ Đình Nam)

## 1. Giới thiệu

Thư mục này chứa toàn bộ các bài unit test hộp trắng (Control Flow Testing - CFT) được sinh và tối ưu cho **Vùng C: Proxy Engine, Application, Core Architecture & UI Backend** của dự án `mitmproxy`:
- `test_certs_c3.py`: Kiểm thử máy cấp chứng thư `CertStore`, cấp phát FQDN (`DNSName`) và SANs IP (`IPAddress`).
- `test_command_lexer_c3.py`: Kiểm thử hàm phân tích và xử lý chuỗi lệnh `quote()` và ma trận chân trị nguyên tử C3 cho `unquote()`.
- `test_flowfilter_c3.py`: Kiểm thử ma trận điều kiện nguyên tử Boolean cho bộ lọc luồng giao thức `~m`, `~c`, `~d` và toán tử `&`, `|`, `!`.
- `test_optmanager_c3.py`: Kiểm thử phân nhánh kiểm tra kiểu dữ liệu và cơ chế hoàn nguyên trạng thái nguyên tử (`rollback()`).
- `web/`: Chứa các bài kiểm thử Jest/React frontend cho UI components thuộc Vùng C (`ModalSpec.tsx` và `FormatSpec.ts`).

## 2. Hướng dẫn thực thi

```powershell
uv run pytest test/llm_generated/dinh_nam/ -v
```

Hoặc đo độ bao phủ phân nhánh C2:
```powershell
uv run pytest test/llm_generated/dinh_nam/ --cov=mitmproxy.certs --cov=mitmproxy.command_lexer --cov=mitmproxy.flowfilter --cov=mitmproxy.optmanager --cov-branch --cov-report=term-missing
```

- **Kết quả thực thi:** 47 passed / 47 tests (100% Executable, 0 lỗi).
- **Độ bao phủ C2:** 99% - 100% trên các module mục tiêu.
