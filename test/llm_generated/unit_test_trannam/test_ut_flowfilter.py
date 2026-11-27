"""LLM-generated unit tests: mitmproxy/flowfilter.py.

Scope: flow filter expression parsing and matching.
Run from repository root:
    uv run pytest -q test/llm_generated/unit_test_trannam/test_ut_flowfilter.py
"""
from __future__ import annotations

import io

import pytest

from mitmproxy import flowfilter
from mitmproxy import http
from mitmproxy.test import tflow
from mitmproxy.test import tutils


def httpflow(**kwargs):
    return tflow.tflow(**kwargs)


class TestParse:
    def test_empty_raises(self):
        with pytest.raises(ValueError, match="Empty filter"):
            flowfilter.parse("")

    @pytest.mark.parametrize("expr", ["~x", "~u [", "~c abc", "~q ~"])
    def test_invalid_raises(self, expr):
        with pytest.raises(ValueError, match="Invalid filter expression"):
            flowfilter.parse(expr)

    def test_bad_regex_raises(self):
        with pytest.raises(ValueError, match="Invalid filter expression"):
            flowfilter.parse("~u [unclosed")

    def test_parse_returns_callable_with_pattern(self):
        f = flowfilter.parse("~u example")
        assert callable(f)
        assert f.pattern == "~u example"

    def test_parse_single_token_not_wrapped(self):
        # single-atom expressions return the token itself, not FAnd
        f = flowfilter.parse("~u example")
        assert isinstance(f, flowfilter.FUrl)

    def test_parse_multiple_wrapped_in_fand(self):
        f = flowfilter.parse("~q ~s")
        assert isinstance(f, flowfilter.FAnd)


class TestMatch:
    def test_match_none_filter(self):
        assert flowfilter.match(None, httpflow()) is True

    def test_match_string_compiles(self):
        assert flowfilter.match("~u address", httpflow()) is True
        assert flowfilter.match("~u nonexistent", httpflow()) is False

    def test_match_compiled_filter(self):
        flt = flowfilter.parse("~m GET")
        assert flowfilter.match(flt, httpflow()) is True

    def test_match_all(self):
        for f in [
            httpflow(),
            httpflow(resp=True),
            httpflow(err=True),
            tflow.ttcpflow(),
            tflow.tudpflow(),
            tflow.tdnsflow(),
            tflow.tdummyflow(),
        ]:
            assert flowfilter.match(flowfilter.match_all, f) is True


class TestUnaryFilters:
    def test_fall(self):
        assert flowfilter.match("~all", httpflow()) is True
        assert flowfilter.match("~all", tflow.tdummyflow()) is True

    def test_fhttp(self):
        assert flowfilter.match("~http", httpflow()) is True
        assert flowfilter.match("~http", tflow.ttcpflow()) is False

    def test_fwebsocket(self):
        assert flowfilter.match("~websocket", httpflow(ws=True)) is True
        assert flowfilter.match("~websocket", httpflow()) is False

    def test_ftcp_fudp_fdns(self):
        assert flowfilter.match("~tcp", tflow.ttcpflow()) is True
        assert flowfilter.match("~tcp", httpflow()) is False
        assert flowfilter.match("~udp", tflow.tudpflow()) is True
        assert flowfilter.match("~udp", httpflow()) is False
        assert flowfilter.match("~dns", tflow.tdnsflow()) is True
        assert flowfilter.match("~dns", httpflow()) is False

    def test_freq_fresp(self):
        assert flowfilter.match("~q", httpflow()) is True
        assert flowfilter.match("~s", httpflow()) is False
        assert flowfilter.match("~s", httpflow(resp=True)) is True
        assert flowfilter.match("~q", httpflow(resp=True)) is False
        # DNS flows are also covered by ~q/~s
        assert flowfilter.match("~q", tflow.tdnsflow()) is True
        assert flowfilter.match("~s", tflow.tdnsflow(resp=True)) is True

    def test_fmarked(self):
        f = httpflow()
        f.marked = ":grapes:"
        assert flowfilter.match("~marked", f) is True
        assert flowfilter.match("~marked", httpflow()) is False

    def test_ferr(self):
        assert flowfilter.match("~e", httpflow(err=True)) is True
        assert flowfilter.match("~e", httpflow()) is False

    def test_freplay(self):
        f = httpflow()
        f.is_replay = "request"
        assert flowfilter.match("~replay", f) is True
        assert flowfilter.match("~replayq", f) is True
        assert flowfilter.match("~replays", f) is False
        f.is_replay = "response"
        assert flowfilter.match("~replays", f) is True
        f.is_replay = None
        assert flowfilter.match("~replay", f) is False


class TestRegexFilters:
    def test_fasset(self):
        f = httpflow(resp=True)
        f.response.headers["content-type"] = "image/png"
        assert flowfilter.match("~a", f) is True
        f.response.headers["content-type"] = "text/html"
        assert flowfilter.match("~a", f) is False
        assert flowfilter.match("~a", httpflow()) is False  # no response

    def test_fcontenttype_variants(self):
        f = httpflow()
        f.request.headers["content-type"] = "application/json"
        assert flowfilter.match("~t json", f) is True
        assert flowfilter.match("~tq json", f) is True
        assert flowfilter.match("~ts json", f) is False
        f.response = tutils.tresp()
        f.response.headers["content-type"] = "text/css"
        assert flowfilter.match("~ts css", f) is True
        assert flowfilter.match("~t css", f) is True

    def test_fhead_variants(self):
        f = httpflow()
        f.request.headers["x-test"] = "special-value"
        assert flowfilter.match("~hq special-value", f) is True
        assert flowfilter.match("~hs special-value", f) is False
        f.response = tutils.tresp()
        f.response.headers["x-resp"] = "other-value"
        assert flowfilter.match("~hs other-value", f) is True
        assert flowfilter.match("~h value", f) is True

    def test_fbod_variants_http(self):
        f = httpflow(resp=True)
        f.request.content = b"request-body-marker"
        f.response.content = b"response-body-marker"
        f.response.headers.pop("content-encoding", None)
        assert flowfilter.match("~b marker", f) is True
        assert flowfilter.match("~bq request-body", f) is True
        assert flowfilter.match("~bs response-body", f) is True
        assert flowfilter.match("~bs request-body", f) is False

    def test_fbod_tcp_udp_dns(self):
        assert flowfilter.match("~b hello", tflow.ttcpflow()) is True
        assert flowfilter.match("~bq hello", tflow.ttcpflow()) is True
        assert flowfilter.match('~bs "it\'s me"', tflow.ttcpflow()) is True
        assert flowfilter.match("~b hello", tflow.tudpflow()) is True
        assert flowfilter.match("~b dns", tflow.tdnsflow()) is True
        assert flowfilter.match("~bq dns", tflow.tdnsflow()) is True
        assert flowfilter.match("~bs dns", tflow.tdnsflow(resp=True)) is True

    def test_fbod_websocket(self):
        f = httpflow(ws=True)
        assert flowfilter.match('~b "hello binary"', f) is True
        assert flowfilter.match('~bq "hello binary"', f) is True  # from_client msg
        assert flowfilter.match('~bs "it\'s me"', f) is True

    def test_fmethod_fdomain_furl(self):
        f = httpflow()
        f.request.method = "POST"
        assert flowfilter.match("~m POST", f) is True
        assert flowfilter.match("~m GET", f) is False
        assert flowfilter.match("~d address", f) is True
        assert flowfilter.match("~d example.com", f) is False
        assert flowfilter.match("~u /path", f) is True
        # naked URL regex
        assert flowfilter.match("/path", f) is True
        assert flowfilter.match("~u http://address:22/path", f) is True

    def test_furl_dns(self):
        f = tflow.tdnsflow()
        assert flowfilter.match("~u dns.google", f) is True
        assert flowfilter.match("~u other.name", f) is False

    def test_fsrc_fdst(self):
        f = httpflow()
        assert flowfilter.match("~src 127.0.0.1:22", f) is True
        assert flowfilter.match("~src 10.0.0.1", f) is False
        assert flowfilter.match("~dst address:22", f) is True
        assert flowfilter.match("~dst other:1", f) is False
        # no peername/address -> False
        f2 = tflow.tflow(client_conn=False, server_conn=False)
        assert flowfilter.match("~src x", f2) is False
        assert flowfilter.match("~dst x", f2) is False

    def test_fmeta_fmarker_fcomment(self):
        f = httpflow()
        f.metadata["foo"] = "bar"
        f.marked = "mymark"
        f.comment = "a comment"
        assert flowfilter.match('~meta "foo: bar"', f) is True
        assert flowfilter.match("~meta nope", f) is False
        assert flowfilter.match("~marker mymark", f) is True
        assert flowfilter.match('~comment "a comment"', f) is True
        assert flowfilter.match('~comment "absent"', f) is False

    def test_fcode(self):
        f = httpflow(resp=True)
        f.response.status_code = 418
        assert flowfilter.match("~c 418", f) is True
        assert flowfilter.match("~c 200", f) is False
        assert flowfilter.match("~c 418", httpflow()) is False


class TestBooleanCombinators:
    def test_and_or_not(self):
        f = httpflow(resp=True)
        assert flowfilter.match("~q | ~s", f) is True
        assert flowfilter.match("~q & ~s", f) is False
        assert flowfilter.match("!~s", f) is False
        assert flowfilter.match("!~q", f) is True
        assert flowfilter.match("(~q | ~s) & ~c 200", f) is True
        assert flowfilter.match("~q ~s", f) is False
        assert flowfilter.match("~q | ~s ~all", f) is True

    def test_parenthesized_grouping(self):
        f = httpflow()
        assert flowfilter.match("!(~q & ~s)", f) is True
        assert flowfilter.match("!(~q | ~s)", f) is False


class TestStrAndDump:
    @pytest.mark.parametrize(
        ("expr", "expected_substr"),
        [
            ("~u foo", "url matches"),
            ("~m bar", "method matches"),
            ("~d baz", "domain matches"),
            ("~c 200", "response code is 200"),
            ("~q", "has no response"),
            ("~s", "has response"),
            ("~all", "all flows"),
            ("~http", "is an HTTP Flow"),
            ("~tcp", "is a TCP Flow"),
            ("~udp", "is a UDP Flow"),
            ("~dns", "is a DNS Flow"),
            ("~websocket", "is a Websocket Flow"),
            ("~a", "is asset"),
            ("~e", "has error"),
            ("~marked", "is marked"),
            ("~replay", "flow has been replayed"),
            ("~replayq", "request has been replayed"),
            ("~replays", "response has been replayed"),
            ("~src x", "source address matches"),
            ("~dst x", "destination address matches"),
            ("~meta x", "flow metadata matches"),
            ("~marker x", "marker matches"),
            ("~comment x", "comment matches"),
            ("~t x", "content type matches"),
            ("~tq x", "req. content type matches"),
            ("~ts x", "resp. content type matches"),
            ("~h x", "header matches"),
            ("~hq x", "req. header matches"),
            ("~hs x", "resp. header matches"),
            ("~b x", "body matches"),
            ("~bq x", "body request matches"),
            ("~bs x", "body response matches"),
        ],
    )
    def test_str(self, expr, expected_substr):
        assert expected_substr in str(flowfilter.parse(expr))

    def test_dump(self):
        out = io.StringIO()
        flowfilter.parse("~q & ~u foo").dump(fp=out)
        text = out.getvalue()
        assert "FAnd" in text
        assert "FReq" in text
        assert "FUrl" in text

    def test_dump_nested(self):
        out = io.StringIO()
        flowfilter.parse("!(~q | ~s)").dump(fp=out)
        assert "FNot" in out.getvalue()
        assert "FOr" in out.getvalue()

    def test_regex_str_property(self):
        f = flowfilter.parse("~u foo")
        assert f.regex_str.startswith("/foo/")
        assert "i" in f.regex_str  # case-insensitive by default

    def test_help_table(self):
        codes = {c for c, _ in flowfilter.help}
        for expected in ["~q", "~s", "~u regex", "~c int", "!", "&", "|"]:
            assert expected in codes
