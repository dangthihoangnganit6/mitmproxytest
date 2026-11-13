import ipaddress
import logging
from pathlib import Path
from unittest import mock

import pytest
from OpenSSL import SSL

from mitmproxy import certs
from mitmproxy import connection
from mitmproxy import exceptions
from mitmproxy import tls
from mitmproxy.addons import tlsconfig
from mitmproxy.net import tls as net_tls
from mitmproxy.proxy import context
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# TC-CFT-01: _default_ciphers - insecure min TLS version includes @SECLEVEL=0
def test_default_ciphers_insecure_seclevel_0():
    ciphers = tlsconfig._default_ciphers(net_tls.Version.TLS1)
    assert ciphers[0] == "@SECLEVEL=0"
    ciphers_1_1 = tlsconfig._default_ciphers(net_tls.Version.TLS1_1)
    assert ciphers_1_1[0] == "@SECLEVEL=0"


# TC-CFT-02: _default_ciphers - secure min TLS version excludes @SECLEVEL=0
def test_default_ciphers_secure():
    ciphers = tlsconfig._default_ciphers(net_tls.Version.TLS1_2)
    assert "@SECLEVEL=0" not in ciphers
    ciphers_1_3 = tlsconfig._default_ciphers(net_tls.Version.TLS1_3)
    assert "@SECLEVEL=0" not in ciphers_1_3


# TC-CFT-03: alpn_select_callback - client_alpn matched
def test_alpn_select_client_alpn_matched():
    conn = mock.Mock()
    conn.get_app_data.return_value = tlsconfig.AppData(
        client_alpn=b"custom-proto", server_alpn=b"h2", http2=True
    )
    res = tlsconfig.alpn_select_callback(conn, [b"h2", b"custom-proto"])
    assert res == b"custom-proto"


# TC-CFT-04: alpn_select_callback - client_alpn not in options
def test_alpn_select_client_alpn_not_in_options():
    conn = mock.Mock()
    conn.get_app_data.return_value = tlsconfig.AppData(
        client_alpn=b"missing-proto", server_alpn=b"h2", http2=True
    )
    res = tlsconfig.alpn_select_callback(conn, [b"h2", b"http/1.1"])
    assert res == SSL.NO_OVERLAPPING_PROTOCOLS


# TC-CFT-05: alpn_select_callback - server_alpn matched
def test_alpn_select_server_alpn_matched():
    conn = mock.Mock()
    conn.get_app_data.return_value = tlsconfig.AppData(
        client_alpn=None, server_alpn=b"h2", http2=True
    )
    res = tlsconfig.alpn_select_callback(conn, [b"http/1.1", b"h2"])
    assert res == b"h2"


# TC-CFT-06: alpn_select_callback - server_alpn empty refused
def test_alpn_select_server_alpn_empty_refused():
    conn = mock.Mock()
    conn.get_app_data.return_value = tlsconfig.AppData(
        client_alpn=None, server_alpn=b"", http2=True
    )
    res = tlsconfig.alpn_select_callback(conn, [b"h2", b"http/1.1"])
    assert res == SSL.NO_OVERLAPPING_PROTOCOLS


# TC-CFT-07: alpn_select_callback - http2 disabled falls back to http1
def test_alpn_select_http2_disabled_fallback_http1():
    conn = mock.Mock()
    conn.get_app_data.return_value = tlsconfig.AppData(
        client_alpn=None, server_alpn=None, http2=False
    )
    res = tlsconfig.alpn_select_callback(conn, [b"h2", b"http/1.1"])
    assert res == b"http/1.1"


# TC-CFT-08: alpn_select_callback - no overlapping protocols
def test_alpn_select_no_overlapping_protocols():
    conn = mock.Mock()
    conn.get_app_data.return_value = tlsconfig.AppData(
        client_alpn=None, server_alpn=None, http2=True
    )
    res = tlsconfig.alpn_select_callback(conn, [b"ftp", b"smtp"])
    assert res == SSL.NO_OVERLAPPING_PROTOCOLS


# TC-CFT-09: configure - certs wildcard
def test_configure_certs_wildcard(tmp_path):
    tc = tlsconfig.TlsConfig()
    cert_path = tmp_path / "cert.pem"
    cert_path.write_text("dummy")

    with taddons.context(tc) as tctx:
        with mock.patch("mitmproxy.certs.CertStore.from_store") as mock_store:
            instance = mock_store.return_value
            tctx.configure(tc, confdir=str(tmp_path), certs=[str(cert_path)])
            instance.add_cert_file.assert_called_with("*", cert_path, passphrase=None)


# TC-CFT-10: configure - certs specific domain
def test_configure_certs_specific_domain(tmp_path):
    tc = tlsconfig.TlsConfig()
    cert_path = tmp_path / "cert.pem"
    cert_path.write_text("dummy")

    with taddons.context(tc) as tctx:
        with mock.patch("mitmproxy.certs.CertStore.from_store") as mock_store:
            instance = mock_store.return_value
            tctx.configure(tc, confdir=str(tmp_path), certs=[f"example.com={cert_path}"])
            instance.add_cert_file.assert_called_with("example.com", cert_path, passphrase=None)


# TC-CFT-11: configure - cert file does not exist
def test_configure_certs_file_not_found(tmp_path):
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        with mock.patch("mitmproxy.certs.CertStore.from_store"):
            with pytest.raises(exceptions.OptionsError, match="Certificate file does not exist"):
                tctx.configure(tc, confdir=str(tmp_path), certs=[str(tmp_path / "nonexistent.pem")])


# TC-CFT-12: configure - cert file invalid format raises OptionsError
def test_configure_certs_invalid_format(tmp_path):
    tc = tlsconfig.TlsConfig()
    bad_cert = tmp_path / "bad.pem"
    bad_cert.write_text("corrupted content")

    with taddons.context(tc) as tctx:
        with mock.patch("mitmproxy.certs.CertStore.from_store") as mock_store:
            mock_store.return_value.add_cert_file.side_effect = ValueError("Invalid PEM format")
            with pytest.raises(exceptions.OptionsError, match="Invalid certificate format"):
                tctx.configure(tc, confdir=str(tmp_path), certs=[str(bad_cert)])


# TC-CFT-13: configure - invalid ecdh curve raises OptionsError
def test_configure_invalid_ecdh_curve(tmp_path):
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        with pytest.raises(exceptions.OptionsError, match="Invalid ECDH curve"):
            tctx.configure(tc, tls_ecdh_curve_client="nonexistent_curve")


# TC-CFT-14: configure - valid ecdh curve succeeds
def test_configure_valid_ecdh_curve(tmp_path):
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc, tls_ecdh_curve_client="prime256v1")
        assert tctx.options.tls_ecdh_curve_client == "prime256v1"


# TC-CFT-15: configure - warn seclevel missing
def test_configure_warn_seclevel_missing(caplog, tmp_path):
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        with caplog.at_level(logging.WARNING):
            tctx.configure(
                tc,
                tls_version_client_min="TLS1",
                ciphers_client="AES128-SHA",
            )
            assert 'must include "@SECLEVEL=0"' in caplog.text


# TC-CFT-16: tls_clienthello - eager strategy establishes server tls first
def test_tls_clienthello_eager_strategy():
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc, connection_strategy="eager")
        client_conn = mock.Mock()
        server_conn = mock.Mock(tls=True)
        conn_ctx = mock.Mock(server=server_conn, client=client_conn)
        ch_data = tls.ClientHelloData(conn_ctx, mock.Mock())

        tc.tls_clienthello(ch_data)
        assert ch_data.establish_server_tls_first is True


# TC-CFT-17: tls_start_client - existing ssl_conn returns early
def test_tls_start_client_existing_ssl_conn():
    tc = tlsconfig.TlsConfig()
    tls_start = mock.Mock(ssl_conn=mock.Mock())
    tc.tls_start_client(tls_start)
    # Remains unchanged, returns early
    assert tls_start.ssl_conn is not None


# TC-CFT-18: tls_start_client - custom client ciphers configured
def test_tls_start_client_custom_ciphers():
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc, ciphers_client="ECDHE-RSA-AES128-GCM-SHA256")
        client = connection.Client(peername=("127.0.0.1", 50000), sockname=("127.0.0.1", 8080))
        server = connection.Server(address=("example.com", 443))
        conn_ctx = context.Context(client, tctx.options)
        conn_ctx.server = server

        tc.get_cert = mock.Mock()
        tc.certstore = mock.Mock(dhparams=None)

        tls_start = tls.TlsData(conn=client, context=conn_ctx, is_dtls=False)
        with mock.patch("mitmproxy.net.tls.create_client_proxy_context") as mock_create_ctx:
            with mock.patch("OpenSSL.SSL.Connection"):
                tc.tls_start_client(tls_start)
                assert mock_create_ctx.call_args[1]["cipher_list"] == ("ECDHE-RSA-AES128-GCM-SHA256",)


# TC-CFT-19: tls_start_server - IP address SNI calls set1_ip
def test_tls_start_server_ip_address_sni():
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc)
        client = connection.Client(peername=("127.0.0.1", 50000), sockname=("127.0.0.1", 8080))
        server = connection.Server(address=("192.168.1.1", 443))
        server.sni = "192.168.1.1"
        conn_ctx = context.Context(client, tctx.options)

        tls_start = tls.TlsData(conn=server, context=conn_ctx, is_dtls=False)
        with mock.patch("mitmproxy.net.tls.create_proxy_server_context"):
            with mock.patch("OpenSSL.SSL.Connection") as mock_conn_cls:
                mock_ssl_conn = mock_conn_cls.return_value
                with mock.patch("OpenSSL.SSL._lib.X509_VERIFY_PARAM_set1_ip", return_value=1) as mock_set1_ip:
                    tc.tls_start_server(tls_start)
                    assert mock_set1_ip.called
                    assert not mock_ssl_conn.set_tlsext_host_name.called


# TC-CFT-20: tls_start_server - Hostname SNI calls set_tlsext_host_name
def test_tls_start_server_dns_name_sni():
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc)
        client = connection.Client(peername=("127.0.0.1", 50000), sockname=("127.0.0.1", 8080))
        server = connection.Server(address=("example.com", 443))
        server.sni = "example.com"
        conn_ctx = context.Context(client, tctx.options)

        tls_start = tls.TlsData(conn=server, context=conn_ctx, is_dtls=False)
        with mock.patch("mitmproxy.net.tls.create_proxy_server_context"):
            with mock.patch("OpenSSL.SSL.Connection") as mock_conn_cls:
                mock_ssl_conn = mock_conn_cls.return_value
                with mock.patch("OpenSSL.SSL._lib.X509_VERIFY_PARAM_set1_host", return_value=1):
                    tc.tls_start_server(tls_start)
                    mock_ssl_conn.set_tlsext_host_name.assert_called_with(b"example.com")


# TC-CFT-21: tls_start_server - Missing SNI with verification enabled raises ValueError
def test_tls_start_server_missing_sni_raises():
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc, ssl_insecure=False)
        client = connection.Client(peername=("127.0.0.1", 50000), sockname=("127.0.0.1", 8080))
        client.sni = None
        server = connection.Server(address=("1.2.3.4", 443))
        server.sni = ""  # empty SNI
        conn_ctx = context.Context(client, tctx.options)

        tls_start = tls.TlsData(conn=server, context=conn_ctx, is_dtls=False)
        with mock.patch("mitmproxy.net.tls.create_proxy_server_context"):
            with mock.patch("OpenSSL.SSL.Connection"):
                with pytest.raises(ValueError, match="Cannot validate certificate hostname without SNI"):
                    tc.tls_start_server(tls_start)


# TC-CFT-22: request - magic CRL path returns 200 with CRL data
def test_request_magic_crl_path():
    tc = tlsconfig.TlsConfig()
    tc.certstore = mock.Mock()
    tc.certstore.default_ca.serial = 12345
    tc.certstore.default_crl = b"dummy_crl_bytes"

    f = tflow.tflow()
    f.request.path = "/mitmproxy-12345.crl"
    tc.request(f)

    assert f.response is not None
    assert f.response.status_code == 200
    assert f.response.content == b"dummy_crl_bytes"
    assert f.response.headers["Content-Type"] == "application/pkix-crl"


# TC-CFT-23: request - emudhra revocation hosts blocked
def test_request_emudhra_revocation_killed():
    tc = tlsconfig.TlsConfig()
    with taddons.context(tc) as tctx:
        tctx.configure(tc, emudhra=True)
        tc.certstore = mock.Mock()
        tc.certstore.default_ca.serial = 999

        f = tflow.tflow()
        f.request.host = "ocsp-a.emsign.com"
        tc.request(f)
        assert f.error is not None
