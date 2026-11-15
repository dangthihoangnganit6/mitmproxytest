"""
LLM Generated Test Suite for mitmproxy.certs (Vùng C - Đỗ Đình Nam)
Mục tiêu kiểm thử: Phân tích điều kiện phân nhánh C2 và điều kiện nguyên tử C3 cho Quản lý Chứng chỉ SSL/TLS.
Quy tắc lưu: test/llm_generated/dinh_nam/test_certs_c3.py
"""
import ipaddress
import tempfile
from pathlib import Path
from cryptography import x509
import pytest
from mitmproxy import certs


class TestCertsC3:
    """
    Kiểm thử chuyên sâu C2 & C3 cho module mitmproxy.certs:
    - Điều kiện tải hoặc tạo mới Dummy CA (CertStore initialization)
    - Xử lý phân giải Common Name (CN) và Subject Alternative Names (SAN)
    - Xử lý điều kiện rẽ nhánh cho địa chỉ IP vs FQDN Domain Name
    - Kiểm tra thuộc tính chứng chỉ và thời hạn hết hạn
    """

    @pytest.fixture
    def temp_cadir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    # -------------------------------------------------------------------------
    # 1. BẢNG KIỂM TRA ĐIỀU KIỆN C3: TẢI HOẶC KHỞI TẠO CA TRONG CERTSTORE
    # Điều kiện:
    # C1: file mitmproxy-ca.pem tồn tại
    # C2: file hợp lệ (parsable as x509 cert)
    # C3: private key tương ứng tồn tại và khớp với cert
    # -------------------------------------------------------------------------
    def test_certstore_create_default_ca(self, temp_cadir):
        """Khi thư mục rỗng, CertStore phải tự động sinh CA mới hợp lệ với key_size chỉ định."""
        store = certs.CertStore.from_store(str(temp_cadir), "mitmproxy", 2048)
        assert store.default_ca is not None
        assert (temp_cadir / "mitmproxy-ca.pem").exists()

        # Kiểm tra Subject CN và Organization
        assert store.default_ca.cn == "mitmproxy"
        assert store.default_ca.organization == "mitmproxy"
        assert not store.default_ca.has_expired()

    def test_certstore_get_cert_for_domain(self, temp_cadir):
        """Kiểm thử sinh chứng chỉ con cho tên miền cụ thể với GeneralNames hiện đại."""
        store = certs.CertStore.from_store(str(temp_cadir), "mitmproxy", 2048)
        sans = [x509.DNSName("example.com"), x509.DNSName("*.example.com")]
        entry = store.get_cert("example.com", sans)

        assert entry is not None
        assert entry.cert is not None
        assert entry.cert.cn == "example.com"
        assert x509.DNSName("example.com") in entry.cert.altnames
        assert x509.DNSName("*.example.com") in entry.cert.altnames

    # -------------------------------------------------------------------------
    # 2. KIỂM THỬ XỬ LÝ ĐỊA CHỈ IP TRONG SAN (SUBJECT ALTERNATIVE NAMES)
    # Điều kiện rẽ nhánh:
    # C1: host là chuỗi IPv4/IPv6 hợp lệ (ip_address check)
    # C2: host là chuỗi FQDN thông thường
    # -------------------------------------------------------------------------
    @pytest.mark.parametrize(
        "host, sans, is_ip",
        [
            ("192.168.1.1", [x509.IPAddress(ipaddress.ip_address("192.168.1.1"))], True),
            ("127.0.0.1", [x509.IPAddress(ipaddress.ip_address("127.0.0.1")), x509.DNSName("localhost")], True),
            ("sub.domain.local", [x509.DNSName("sub.domain.local")], False),
        ],
    )
    def test_san_ip_and_fqdn_conditions(self, temp_cadir, host, sans, is_ip):
        """Kiểm tra điều kiện phân nhánh giữa IP address và FQDN trong SAN."""
        store = certs.CertStore.from_store(str(temp_cadir), "mitmproxy", 2048)
        entry = store.get_cert(host, sans)
        assert entry is not None
        assert entry.cert is not None
        assert entry.cert.cn == host
        if is_ip:
            assert any(isinstance(name, x509.IPAddress) for name in entry.cert.altnames)
        else:
            assert any(isinstance(name, x509.DNSName) for name in entry.cert.altnames)
