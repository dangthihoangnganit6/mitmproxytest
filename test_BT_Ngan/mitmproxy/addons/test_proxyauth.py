import binascii
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy.addons import proxyauth
from mitmproxy.net.http import status_codes
from mitmproxy.proxy.layers import modes
from mitmproxy.proxy.mode_specs import ProxyMode
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# PA-CFT-01: configure - any mode
def test_configure_any():
    pa = proxyauth.ProxyAuth()
    with taddons.context(pa) as tctx:
        tctx.configure(pa, proxyauth="any")
        assert isinstance(pa.validator, proxyauth.AcceptAll)


# PA-CFT-02: configure - htpasswd mode
def test_configure_htpasswd(tmp_path):
    pa = proxyauth.ProxyAuth()
    htfile = tmp_path / "test.htpasswd"
    htfile.write_text("")
    with taddons.context(pa) as tctx:
        with mock.patch("mitmproxy.utils.htpasswd.HtpasswdFile.from_file"):
            tctx.configure(pa, proxyauth=f"@{htfile}")
            assert isinstance(pa.validator, proxyauth.Htpasswd)


# PA-CFT-03: configure - ldap mode
def test_configure_ldap():
    pa = proxyauth.ProxyAuth()
    with taddons.context(pa) as tctx:
        with mock.patch("ldap3.Server"), mock.patch("ldap3.Connection"):
            tctx.configure(pa, proxyauth="ldap:ldap.example.com:admin:secret:dc=example,dc=com")
            assert isinstance(pa.validator, proxyauth.Ldap)


# PA-CFT-04: configure - single user
def test_configure_single_user():
    pa = proxyauth.ProxyAuth()
    with taddons.context(pa) as tctx:
        tctx.configure(pa, proxyauth="alice:secret123")
        assert isinstance(pa.validator, proxyauth.SingleUser)
        assert pa.validator("alice", "secret123") is True
        assert pa.validator("alice", "wrong") is False


# PA-CFT-05: configure - invalid spec
def test_configure_invalid_spec():
    pa = proxyauth.ProxyAuth()
    with taddons.context(pa) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(pa, proxyauth="no_colon_and_not_any")


# PA-CFT-06: configure - None disables auth
def test_configure_none():
    pa = proxyauth.ProxyAuth()
    with taddons.context(pa) as tctx:
        tctx.configure(pa, proxyauth=None)
        assert pa.validator is None


# PA-CFT-07: socks5_auth - valid credentials
def test_socks5_auth_valid():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    data = modes.Socks5AuthData(client_conn=mock.Mock(), username="bob", password="password")
    pa.socks5_auth(data)
    assert data.valid is True
    assert pa.authenticated[data.client_conn] == ("bob", "password")


# PA-CFT-08: socks5_auth - invalid credentials
def test_socks5_auth_invalid():
    pa = proxyauth.ProxyAuth()
    pa.validator = mock.Mock(return_value=False)
    data = modes.Socks5AuthData(client_conn=mock.Mock(), username="bob", password="wrong")
    pa.socks5_auth(data)
    assert data.valid is False
    assert data.client_conn not in pa.authenticated


# PA-CFT-09: http_connect - successful authentication caches client connection
def test_http_connect_success():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    f = tflow.tflow()
    f.client_conn.proxy_mode = ProxyMode.parse("regular")
    f.request.headers["Proxy-Authorization"] = proxyauth.mkauth("user", "pass")

    pa.http_connect(f)
    assert f.client_conn in pa.authenticated
    assert pa.authenticated[f.client_conn] == ("user", "pass")


# PA-CFT-10: requestheaders - connection already authenticated by prior CONNECT
def test_requestheaders_already_authenticated():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    f = tflow.tflow()
    pa.authenticated[f.client_conn] = ("cached_user", "cached_pass")

    pa.requestheaders(f)
    assert f.metadata["proxyauth"] == ("cached_user", "cached_pass")
    assert f.response is None


# PA-CFT-11: requestheaders - replay flow is skipped
def test_requestheaders_is_replay():
    pa = proxyauth.ProxyAuth()
    pa.validator = mock.Mock(return_value=False)
    f = tflow.tflow()
    f.is_replay = "request"

    pa.requestheaders(f)
    assert f.response is None


# PA-CFT-11b: requestheaders - non-replay flow triggers authenticate_http
def test_requestheaders_not_replay_calls_authenticate_http():
    pa = proxyauth.ProxyAuth()
    pa.validator = mock.Mock(return_value=False)
    f = tflow.tflow()
    f.is_replay = None
    f.client_conn.proxy_mode = ProxyMode.parse("regular")

    pa.requestheaders(f)
    assert f.response is not None
    assert f.response.status_code == status_codes.PROXY_AUTH_REQUIRED


# PA-CFT-12: authenticate_http - proxy mode (407 Proxy Authentication Required)
def test_authenticate_http_proxy_missing_header():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    f = tflow.tflow()
    f.client_conn.proxy_mode = ProxyMode.parse("regular")

    assert pa.authenticate_http(f) is False
    assert f.response is not None
    assert f.response.status_code == status_codes.PROXY_AUTH_REQUIRED
    assert "Proxy-Authenticate" in f.response.headers


# PA-CFT-13: authenticate_http - server mode (401 Unauthorized)
def test_authenticate_http_server_missing_header():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    f = tflow.tflow()
    f.client_conn.proxy_mode = ProxyMode.parse("reverse:http://upstream.com")

    assert pa.authenticate_http(f) is False
    assert f.response is not None
    assert f.response.status_code == status_codes.UNAUTHORIZED
    assert "WWW-Authenticate" in f.response.headers


# PA-CFT-14: authenticate_http - bad header / scheme exception handling
def test_authenticate_http_bad_auth_header():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    f = tflow.tflow()
    f.client_conn.proxy_mode = ProxyMode.parse("regular")
    f.request.headers["Proxy-Authorization"] = "Bearer token_not_basic"

    assert pa.authenticate_http(f) is False
    assert f.response.status_code == status_codes.PROXY_AUTH_REQUIRED


# PA-CFT-15: authenticate_http - success removes auth header and records metadata
def test_authenticate_http_success_removes_header():
    pa = proxyauth.ProxyAuth()
    pa.validator = proxyauth.AcceptAll()
    f = tflow.tflow()
    f.client_conn.proxy_mode = ProxyMode.parse("regular")
    f.request.headers["Proxy-Authorization"] = proxyauth.mkauth("john", "doe")

    assert pa.authenticate_http(f) is True
    assert f.metadata["proxyauth"] == ("john", "doe")
    assert "Proxy-Authorization" not in f.request.headers
    assert f.response is None


# PA-CFT-16: parse_http_basic_auth - non-basic scheme raises ValueError
def test_parse_http_basic_auth_invalid_scheme():
    with pytest.raises(ValueError, match="Unknown scheme"):
        proxyauth.parse_http_basic_auth("Negotiate kerberos_token")


# PA-CFT-17: parse_http_basic_auth - corrupt base64 raises ValueError
def test_parse_http_basic_auth_corrupt_base64():
    with pytest.raises(ValueError):
        proxyauth.parse_http_basic_auth("Basic !!!not_base64!!!")


# PA-CFT-18: SingleUser - invalid specification missing colon
def test_single_user_invalid_spec():
    with pytest.raises(exceptions.OptionsError):
        proxyauth.SingleUser("just_username")


# PA-CFT-19: Htpasswd - missing htpasswd file raises OptionsError
def test_htpasswd_file_not_found():
    with pytest.raises(exceptions.OptionsError):
        proxyauth.Htpasswd("@/this/file/does/not/exist")


# PA-CFT-19b: Htpasswd.__call__ - checks password
def test_htpasswd_call(tmp_path):
    ht = tmp_path / "passwd"
    ht.write_text("testuser:{SHA}W6ph5Mm5Pz8GgiULbPgzG37mj9g=\n")
    v = proxyauth.Htpasswd(f"@{ht}")
    assert v("testuser", "password") is True
    assert v("testuser", "wrong_password") is False


# PA-CFT-20: Ldap.parse_spec - with and without explicit port
def test_ldap_parse_spec_with_and_without_port():
    use_ssl, url, port, user, pwd, dn, key = proxyauth.Ldap.parse_spec(
        "ldap:ldap.example.com:389:admin:pass:dc=corp"
    )
    assert port == 389
    assert key == "cn"
    assert use_ssl is False

    use_ssl2, url2, port2, user2, pwd2, dn2, key2 = proxyauth.Ldap.parse_spec(
        "ldaps:ldap.example.com:admin:pass:dc=corp"
    )
    assert port2 is None
    assert use_ssl2 is True


# PA-CFT-21: Ldap.parse_spec - custom search_filter_key
def test_ldap_parse_spec_custom_filter_key():
    *_, dn, key = proxyauth.Ldap.parse_spec(
        "ldap:server:admin:pass:ou=users?search_filter_key=sAMAccountName"
    )
    assert dn == "ou=users"
    assert key == "sAMAccountName"


# PA-CFT-22: Ldap.parse_spec - invalid security scheme raises OptionsError
def test_ldap_parse_spec_security_scheme():
    with pytest.raises(exceptions.OptionsError):
        proxyauth.Ldap.parse_spec("http:server:admin:pass:dc=org")
    with pytest.raises(exceptions.OptionsError):
        proxyauth.Ldap.parse_spec("ldap:server:admin:pass:dc=org?wrong_filter_key=val")


# PA-CFT-23: Ldap.__call__ - empty username or password returns False
def test_ldap_call_empty_credentials():
    with mock.patch("ldap3.Server"), mock.patch("ldap3.Connection"):
        validator = proxyauth.Ldap("ldap:server:admin:pass:dc=org")
        assert validator("", "password") is False
        assert validator("user", "") is False


# PA-CFT-24: Ldap.__call__ - user not found in search response returns False
def test_ldap_call_user_not_found():
    with mock.patch("ldap3.Server"), mock.patch("ldap3.Connection") as mock_conn:
        instance = mock_conn.return_value
        instance.response = []  # No search results
        validator = proxyauth.Ldap("ldap:server:admin:pass:dc=org")
        assert validator("unknown_user", "password") is False


# PA-CFT-25: Ldap.__call__ - successful authentication returns True
def test_ldap_call_success():
    with mock.patch("ldap3.Server"), mock.patch("ldap3.Connection") as mock_conn:
        instance = mock_conn.return_value
        instance.response = [{"dn": "cn=alice,dc=org"}]
        validator = proxyauth.Ldap("ldap:server:admin:pass:dc=org")
        assert validator("alice", "correct_password") is True
