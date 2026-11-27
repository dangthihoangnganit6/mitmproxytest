"""LLM-generated unit tests: mitmproxy/addons/{block,blocklist,intercept,cut}.py.

Run from repository root:
    uv run pytest -q test/llm_generated/unit_test_trannam/test_ut_addons_flow.py
"""
from __future__ import annotations

import csv
from types import SimpleNamespace

import pytest

from mitmproxy.addons import block
from mitmproxy.addons import blocklist
from mitmproxy.addons import cut
from mitmproxy.addons import intercept
from mitmproxy.exceptions import CommandError
from mitmproxy.exceptions import OptionsError
from mitmproxy.test import taddons
from mitmproxy.test import tflow
from mitmproxy.test.tutils import treq


def fake_client(peername=("8.8.8.8", 12345), proxy_mode=None):
    return SimpleNamespace(peername=peername, proxy_mode=proxy_mode or object(), error=None)


# ---------------------------------------------------------------------------
# block.py
# ---------------------------------------------------------------------------


class TestBlock:
    def test_loopback_never_blocked(self):
        b = block.Block()
        with taddons.context(b) as tctx:
            tctx.configure(b, block_global=True, block_private=True)
            c = fake_client(peername=("127.0.0.1", 1234))
            b.client_connected(c)
            assert c.error is None

    def test_global_blocked(self):
        b = block.Block()
        with taddons.context(b) as tctx:
            tctx.configure(b, block_global=True, block_private=False)
            c = fake_client(peername=("8.8.8.8", 1234))
            b.client_connected(c)
            assert c.error == "Connection killed by block_global."

    def test_private_blocked(self):
        b = block.Block()
        with taddons.context(b) as tctx:
            tctx.configure(b, block_global=False, block_private=True)
            c = fake_client(peername=("192.168.1.5", 1234))
            b.client_connected(c)
            assert c.error == "Connection killed by block_private."

    def test_private_not_blocked_when_option_off(self):
        b = block.Block()
        with taddons.context(b) as tctx:
            tctx.configure(b, block_global=False, block_private=False)
            c = fake_client(peername=("192.168.1.5", 1234))
            b.client_connected(c)
            assert c.error is None

    def test_ipv6_mapped_and_scope(self):
        b = block.Block()
        with taddons.context(b) as tctx:
            tctx.configure(b, block_global=True, block_private=False)
            # IPv4-mapped IPv6 global address is still global
            c = fake_client(peername=("::ffff:8.8.8.8", 1234))
            b.client_connected(c)
            assert c.error == "Connection killed by block_global."
            # link-local with zone id parses via rsplit("%")
            c2 = fake_client(peername=("fe80::1%eth0", 1234))
            b.client_connected(c2)
            assert c2.error is None  # link-local is not global

    def test_local_mode_exempt(self):
        from mitmproxy.proxy import mode_specs

        b = block.Block()
        with taddons.context(b) as tctx:
            tctx.configure(b, block_global=True, block_private=True)
            c = fake_client(peername=("8.8.8.8", 1), proxy_mode=mode_specs.LocalMode.parse("local:redir"))
            b.client_connected(c)
            assert c.error is None


# ---------------------------------------------------------------------------
# blocklist.py
# ---------------------------------------------------------------------------


class TestBlockListParse:
    @pytest.mark.parametrize(
        ("option", "status", "err"),
        [
            ("|~u example.org|404", 404, None),
            (":~d ~d ~d:200", None, "Invalid filter"),
            ("/~u index.html/TOOMANY/300", None, "Invalid number of parameters"),
            ("/~u index.html/abc", None, "Invalid HTTP status code"),
        ],
    )
    def test_parse_spec(self, option, status, err):
        if err:
            with pytest.raises(ValueError, match=err):
                blocklist.parse_spec(option)
        else:
            spec = blocklist.parse_spec(option)
            assert spec.status_code == status


class TestBlockList:
    def test_request_blocked(self):
        bl = blocklist.BlockList()
        with taddons.context(bl) as tctx:
            tctx.configure(bl, block_list=["|~u example.org|404"])
            f = tflow.tflow(req=treq(host="example.org", scheme=b"https", port=443))
            bl.request(f)
            assert f.response is not None
            assert f.response.status_code == 404
            assert f.metadata["blocklisted"] is True

    def test_request_not_matching(self):
        bl = blocklist.BlockList()
        with taddons.context(bl) as tctx:
            tctx.configure(bl, block_list=["|~u example.org|404"])
            f = tflow.tflow(req=treq(host="other.com"))
            bl.request(f)
            assert f.response is None

    def test_status_444_kills(self):
        bl = blocklist.BlockList()
        with taddons.context(bl) as tctx:
            tctx.configure(bl, block_list=["|~u example.org|444"])
            f = tflow.tflow(req=treq(host="example.org"))
            bl.request(f)
            assert f.error is not None
            assert f.live is False

    def test_skips_when_response_error_or_dead(self):
        bl = blocklist.BlockList()
        with taddons.context(bl) as tctx:
            tctx.configure(bl, block_list=["|~u example.org|404"])
            # already has response -> untouched
            f = tflow.tflow(resp=True, req=treq(host="example.org"))
            old = f.response
            bl.request(f)
            assert f.response is old
            # has error -> untouched
            f2 = tflow.tflow(err=True, req=treq(host="example.org"))
            bl.request(f2)
            assert f2.error.msg == "error" and f2.response is None
            # not live -> untouched
            f3 = tflow.tflow(live=False, req=treq(host="example.org"))
            bl.request(f3)
            assert f3.response is None

    def test_configure_bad_option_raises(self):
        bl = blocklist.BlockList()
        with taddons.context(bl) as tctx:
            with pytest.raises(OptionsError):
                tctx.configure(bl, block_list=["bad-spec-no-seps"])


# ---------------------------------------------------------------------------
# intercept.py
# ---------------------------------------------------------------------------


class TestIntercept:
    def test_configure_sets_filter(self):
        i = intercept.Intercept()
        with taddons.context(i) as tctx:
            tctx.configure(i, intercept="~u example.org")
            assert i.filt is not None
            assert tctx.options.intercept_active is True
            tctx.configure(i, intercept=None)
            assert i.filt is None
            assert tctx.options.intercept_active is False

    def test_configure_bad_filter(self):
        i = intercept.Intercept()
        with taddons.context(i) as tctx:
            with pytest.raises(OptionsError):
                tctx.configure(i, intercept="~x")

    def test_should_intercept(self):
        i = intercept.Intercept()
        with taddons.context(i) as tctx:
            tctx.configure(i, intercept="~u example.org")
            f = tflow.tflow(req=treq(host="example.org", scheme=b"https", port=443))
            assert i.should_intercept(f) is True
            f2 = tflow.tflow(req=treq(host="other.com"))
            assert i.should_intercept(f2) is False
            # replayed flows are not intercepted
            f3 = tflow.tflow(req=treq(host="example.org", scheme=b"https", port=443))
            f3.is_replay = "request"
            assert i.should_intercept(f3) is False
            # inactive option -> no intercept
            tctx.configure(i, intercept=None)
            assert i.should_intercept(f) is False

    def test_process_flow_and_handlers(self):
        i = intercept.Intercept()
        with taddons.context(i) as tctx:
            tctx.configure(i, intercept="~all")
            f = tflow.tflow()
            i.request(f)
            assert f.intercepted is True
            f.resume()
            i.response(f)
            assert f.intercepted is True
            f.resume()
            i.tcp_message(f)
            assert f.intercepted is True
            f.resume()
            i.udp_message(f)
            i.dns_request(f)
            i.dns_response(f)
            i.websocket_message(f)
            assert f.intercepted is True


# ---------------------------------------------------------------------------
# cut.py
# ---------------------------------------------------------------------------


class TestCutHelpers:
    def test_headername(self):
        assert cut.headername("header[foo]") == "foo"
        assert cut.headername("header[  spaced  ]") == "spaced"
        with pytest.raises(CommandError):
            cut.headername("host")
        with pytest.raises(CommandError):
            cut.headername("header[unclosed")

    def test_is_addr(self):
        assert cut.is_addr(("h", 1)) is True
        assert cut.is_addr(("h",)) is False
        assert cut.is_addr("x") is False

    def test_extract_scalars(self):
        f = tflow.tflow()
        assert cut.extract("request.method", f) == "GET"
        assert cut.extract("request.host", f) == "address"
        assert cut.extract("request.port", f) == "22"
        assert cut.extract("request.scheme", f) == "http"
        assert cut.extract("request.path", f) == "/path"
        assert cut.extract("client_conn.peername.port", f) == "22"
        assert cut.extract("client_conn.peername.host", f) == "127.0.0.1"
        assert cut.extract("server_conn.address.host", f) == "address"
        assert cut.extract("server_conn.address.port", f) == "22"

    def test_extract_header(self):
        f = tflow.tflow()
        assert cut.extract("request.header[header]", f) == "qvalue"
        assert cut.extract("request.header[missing]", f) == ""
        assert cut.extract("response.header[header-response]", tflow.tflow(resp=True)) == "svalue"

    def test_extract_bytes_and_bool(self):
        f = tflow.tflow()
        # request.content is bytes -> returned raw
        assert cut.extract("request.content", f) == b"content"
        # bool -> "true"/"false"
        f.client_conn.tls = True
        assert cut.extract("client_conn.tls_established", f) in ("true", "false")
        assert cut.extract_str("request.content", f) == repr(b"content")

    def test_extract_internal_attr_rejected(self):
        f = tflow.tflow()
        with pytest.raises(CommandError, match="internal"):
            cut.extract("request._private", f)

    def test_extract_missing_returns_empty(self):
        f = tflow.tflow()
        assert cut.extract("request.nonexistent_attr", f) == ""

    def test_extract_websocket_content(self):
        f = tflow.tflow(ws=True)
        out = cut.extract("request.content", f)
        assert isinstance(out, bytes)
        assert b"hello" in out

    def test_extract_str_bytes_repr(self):
        f = tflow.tflow()
        assert cut.extract_str("request.content", f).startswith("b'")
        assert cut.extract_str("request.method", f) == "GET"


class TestCutCommands:
    def test_cut_command(self):
        c = cut.Cut()
        f1, f2 = tflow.tflow(), tflow.tflow()
        ret = c.cut([f1, f2], ["request.method", "request.host"])
        assert ret == [["GET", "address"], ["GET", "address"]]

    def test_save_single_raw(self, tmp_path):
        c = cut.Cut()
        f = tflow.tflow()
        p = tmp_path / "out.bin"
        c.save([f], ["request.content"], str(p))
        assert p.read_bytes() == b"content"

    def test_save_csv(self, tmp_path):
        c = cut.Cut()
        f1, f2 = tflow.tflow(), tflow.tflow(req=treq(host="other.org"))
        p = tmp_path / "out.csv"
        c.save([f1, f2], ["request.method", "request.host"], str(p))
        rows = list(csv.reader(p.open()))
        assert rows == [["GET", "address"], ["GET", "other.org"]]

    def test_save_append(self, tmp_path):
        c = cut.Cut()
        f = tflow.tflow()
        p = tmp_path / "out.txt"
        p.write_bytes(b"existing")
        c.save([f], ["request.method"], "+" + str(p))
        assert p.read_bytes() == b"existing\nGET"

    def test_save_bad_path_logs_error(self, tmp_path):
        c = cut.Cut()
        f = tflow.tflow()
        # directory path -> OSError -> logged, not raised
        c.save([f], ["request.method"], str(tmp_path))

    def test_clip(self, monkeypatch):
        captured = {}
        monkeypatch.setattr(cut.pyperclip, "copy", lambda s: captured.setdefault("v", s))
        c = cut.Cut()
        f = tflow.tflow()
        c.clip([f], ["request.method"])
        assert captured["v"] == "GET"
        captured.clear()
        c.clip([f, tflow.tflow()], ["request.method", "request.host"])
        assert "GET,address" in captured["v"]
