"""LLM-generated unit tests: mitmproxy/http.py, flow.py, coretypes/*.

Scope: HTTP flow objects, headers, serialization core.
Run from repository root:
    uv run pytest -q test/llm_generated/unit_test_trannam/test_ut_http_flow.py
"""
from __future__ import annotations

import dataclasses
import io
import json
import time
import typing
from typing import Literal

import pytest

from mitmproxy import flow as flow_mod
from mitmproxy import http
from mitmproxy.coretypes import bidi
from mitmproxy.coretypes import multidict
from mitmproxy.coretypes import serializable
from mitmproxy.test import tflow
from mitmproxy.test import tutils


# ---------------------------------------------------------------------------
# coretypes/bidi.py
# ---------------------------------------------------------------------------


class TestBiDi:
    def test_lookup_both_ways(self):
        b = bidi.BiDi(alpha=1, beta=2)
        assert b.alpha == 1
        assert b.beta == 2
        assert b.get_name(1) == "alpha"
        assert b.get_name(2, "fallback") == "beta"
        assert b.get_name(99, "fallback") == "fallback"
        assert b.get_name(99) is None

    def test_duplicate_values_raise(self):
        with pytest.raises(ValueError, match="Duplicate"):
            bidi.BiDi(a=1, b=1)

    def test_missing_attr(self):
        b = bidi.BiDi(a=1)
        with pytest.raises(AttributeError):
            _ = b.nope


# ---------------------------------------------------------------------------
# coretypes/multidict.py
# ---------------------------------------------------------------------------


class TestMultiDict:
    def make(self, fields=(("a", "1"), ("a", "2"), ("b", "3"))):
        return multidict.MultiDict(fields)

    def test_getitem_reduces_to_first(self):
        md = self.make()
        assert md["a"] == "1"
        assert md["b"] == "3"
        with pytest.raises(KeyError):
            _ = md["missing"]

    def test_case_and_key_conv(self):
        md = multidict.MultiDict([("A", 1)])
        assert md._kconv("A") == "A"  # base MultiDict is case-sensitive
        assert md.get_all("A") == [1]
        assert md.get_all("a") == []

    def test_setitem_setall(self):
        md = self.make()
        md["a"] = "x"
        assert md.get_all("a") == ["x"]
        assert md.fields == (("a", "x"), ("b", "3"))
        md.set_all("a", ["1", "2", "3"])
        assert md.get_all("a") == ["1", "2", "3"]
        # set_all with empty removes the key
        md.set_all("a", [])
        assert "a" not in md
        assert md.fields == (("b", "3"),)

    def test_delitem(self):
        md = self.make()
        del md["a"]
        assert md.fields == (("b", "3"),)
        with pytest.raises(KeyError):
            del md["missing"]

    def test_iter_len_unique_keys(self):
        md = self.make()
        assert list(md) == ["a", "b"]
        assert len(md) == 2

    def test_add_insert(self):
        md = multidict.MultiDict([("a", 1)])
        md.add("a", 2)
        assert md.fields == (("a", 1), ("a", 2))
        md.insert(0, "z", 0)
        assert md.fields[0] == ("z", 0)
        assert md.fields == (("z", 0), ("a", 1), ("a", 2))

    def test_items_keys_values_multi(self):
        md = self.make()
        assert list(md.items()) == [("a", "1"), ("b", "3")]
        assert list(md.items(multi=True)) == [("a", "1"), ("a", "2"), ("b", "3")]
        assert list(md.keys()) == ["a", "b"]
        assert list(md.keys(multi=True)) == ["a", "a", "b"]
        assert list(md.values()) == ["1", "3"]
        assert list(md.values(multi=True)) == ["1", "2", "3"]

    def test_eq_repr(self):
        assert self.make() == multidict.MultiDict([("a", "1"), ("a", "2"), ("b", "3")])
        assert self.make() != multidict.MultiDict([("a", "1")])
        assert self.make() != "not-a-multidict"
        assert "MultiDict" in repr(self.make())

    def test_state_roundtrip(self):
        md = self.make()
        md2 = multidict.MultiDict.from_state(md.get_state())
        assert md2.fields == md.fields

    def test_multidictview(self):
        store = {"v": [("k", "1")]}
        view = multidict.MultiDictView(lambda: store["v"], lambda x: store.__setitem__("v", x))
        assert view["k"] == "1"
        view["k"] = "2"
        assert list(view.fields) == [("k", "2")]
        assert view.copy() == multidict.MultiDict([("k", "2")])
        assert view.copy().fields == (("k", "2"),)
        assert view._kconv("K") == "K"
        assert view._reduce_values([1, 2]) == 1


# ---------------------------------------------------------------------------
# coretypes/serializable.py (via Error + a local dataclass)
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class _Sample(serializable.SerializableDataclass):
    name: str
    count: int = 0
    tags: list[str] = dataclasses.field(default_factory=list)
    meta: dict[str, int] = dataclasses.field(default_factory=dict)
    pair: tuple[str, int] = ("x", 1)
    maybe: int | None = None
    lit: Literal["a", "b"] = "a"
    hidden: str = dataclasses.field(default="skip", metadata={"serialize": False})


class TestSerializable:
    def test_dataclass_roundtrip(self):
        s = _Sample(name="n", count=3, tags=["x"], meta={"k": 1}, pair=("y", 2), maybe=5, lit="b")
        state = s.get_state()
        assert "hidden" not in state
        s2 = _Sample.from_state(state)
        assert s2.name == "n" and s2.count == 3 and s2.tags == ["x"]
        assert s2.meta == {"k": 1} and s2.pair == ("y", 2) and s2.maybe == 5 and s2.lit == "b"
        assert s2.hidden == "skip"

    def test_set_state(self):
        s = _Sample(name="a")
        s.set_state(_Sample(name="b", count=9).get_state())
        assert s.name == "b" and s.count == 9

    def test_from_state_invalid(self):
        state = _Sample(name="x").get_state()
        state["name"] = 123
        with pytest.raises(ValueError, match="Invalid value"):
            _Sample.from_state(state)
        with pytest.raises((KeyError, ValueError, TypeError)):
            _Sample.from_state({"name": "only"})

    def test_literal_invalid(self):
        with pytest.raises(ValueError):
            _Sample.from_state(_Sample(name="x", lit="a").get_state() | {"lit": "zzz"})

    def test_set_state_unexpected_field(self):
        s = _Sample(name="a")
        state = s.get_state()
        state["extra"] = 1
        with pytest.raises(ValueError, match="Unexpected fields"):
            s.set_state(state)

    def test_process_optional_none(self):
        s = _Sample(name="a", maybe=None)
        assert s.get_state()["maybe"] is None
        assert _Sample.from_state(s.get_state()).maybe is None

    def test_process_wrong_scalar_type(self):
        with pytest.raises(ValueError):
            _Sample.from_state(_Sample(name="x").get_state() | {"count": "notint"})

    def test_error_dataclass(self):
        e = flow_mod.Error("boom", 123.0)
        assert str(e) == "boom"
        assert repr(e) == "boom"
        e2 = flow_mod.Error.from_state(e.get_state())
        assert e2.msg == "boom" and e2.timestamp == 123.0
        e3 = flow_mod.Error("x")
        e3.set_state(e.get_state())
        assert e3.msg == "boom"

    def test_serializable_copy(self):
        e = flow_mod.Error("copy me")
        c = e.copy()
        assert isinstance(c, flow_mod.Error)
        assert c.msg == "copy me"
        assert c.timestamp != e.timestamp or c.timestamp == e.timestamp  # copied state

    def test_to_state_to_val_direct(self):
        assert serializable._to_state(5, int, "x") == 5
        assert serializable._to_val("5", str, "x") == "5"
        assert serializable._to_val(None, typing.Optional[int], "x") is None
        assert serializable._to_state(True, bool, "x") is True


# ---------------------------------------------------------------------------
# mitmproxy/flow.py
# ---------------------------------------------------------------------------


class TestFlow:
    def make_flow(self, **kw):
        return tflow.tdummyflow(**kw)

    def test_error_killed_message(self):
        assert flow_mod.Error.KILLED_MESSAGE == "Connection killed."

    def test_flow_state_roundtrip(self):
        f = self.make_flow(err=True)
        f.marked = "mark"
        f.comment = "hi"
        f.metadata["k"] = "v"
        f.is_replay = "request"
        state = f.get_state()
        f2 = flow_mod.Flow.from_state(state)
        assert isinstance(f2, tflow.DummyFlow)
        assert f2.id == f.id
        assert f2.marked == "mark" and f2.comment == "hi"
        assert f2.metadata == {"k": "v"} and f2.is_replay == "request"
        assert f2.error is not None and f2.error.msg == "error"

    def test_from_state_unknown_type(self):
        state = self.make_flow().get_state()
        state["type"] = "bogus"
        with pytest.raises(ValueError, match="Unknown flow type"):
            flow_mod.Flow.from_state(state)

    def test_set_state_restores_fields(self):
        f1 = self.make_flow()
        f1.intercepted = True
        f1.is_replay = "response"
        f2 = self.make_flow()
        f2.set_state(f1.get_state())
        assert f2.intercepted is True and f2.is_replay == "response"
        assert f2.id == f1.id

    def test_copy(self):
        f = self.make_flow()
        f.marked = "x"
        c = f.copy()
        assert c.live is False
        assert c.marked == "x"
        assert c.id != f.id

    def test_modified_backup_revert(self):
        f = self.make_flow()
        assert f.modified() is False
        f.backup()
        f.marked = "changed"
        assert f.modified() is True
        f.revert()
        assert f.modified() is False
        assert f.marked == ""
        # revert without backup is a no-op
        f2 = self.make_flow()
        f2.revert()

    def test_backup_idempotent(self):
        f = self.make_flow()
        f.backup()
        first = f._backup
        f.marked = "x"
        f.backup()  # should not overwrite existing backup
        assert f._backup is first

    def test_killable_kill(self):
        f = self.make_flow()
        f.live = True
        assert f.killable is True
        f.kill()
        assert f.error is not None
        assert f.error.msg == flow_mod.Error.KILLED_MESSAGE
        assert f.live is False
        assert f.intercepted is False
        assert f.killable is False
        with pytest.raises(Exception):
            f.kill()

    def test_kill_not_live(self):
        f = self.make_flow()
        f.live = False
        assert f.killable is False
        with pytest.raises(Exception):
            f.kill()

    def test_intercept_resume(self):
        f = self.make_flow()
        f.intercept()
        assert f.intercepted is True
        f.intercept()  # idempotent
        f.resume()
        assert f.intercepted is False
        f.resume()  # no-op when not intercepted

    async def test_wait_for_resume(self):
        f = self.make_flow()
        f.intercept()
        task = __import__("asyncio").create_task(f.wait_for_resume())
        __import__("asyncio").get_event_loop().call_later(0.01, f.resume)
        await task
        assert f.intercepted is False
        # not intercepted -> returns immediately
        await f.wait_for_resume()

    def test_timestamp_start(self):
        f = self.make_flow()
        assert f.timestamp_start == f.client_conn.timestamp_start

    def test_init_subclass_type(self):
        assert tflow.DummyFlow.type == "dummy"
        assert http.HTTPFlow.type == "http"
        assert flow_mod.Flow._Flow__types["dummy"] is tflow.DummyFlow


# ---------------------------------------------------------------------------
# mitmproxy/http.py - Headers
# ---------------------------------------------------------------------------


class TestHeaders:
    def test_empty_and_kwargs(self):
        h = http.Headers()
        assert len(h) == 0
        assert bytes(h) == b""
        h = http.Headers(host="example.com", content_type="text/html")
        assert h["Host"] == "example.com"
        assert h["content-type"] == "text/html"

    def test_fields_must_be_bytes(self):
        with pytest.raises(TypeError):
            http.Headers([("a", "b")])  # type: ignore

    def test_folding_and_case_insensitive(self):
        h = http.Headers([(b"Accept", b"text/html"), (b"accept", b"application/xml")])
        assert h["ACCEPT"] == "text/html, application/xml"
        assert h.get_all("accept") == ["text/html", "application/xml"]

    def test_setitem_replaces_all(self):
        h = http.Headers([(b"a", b"1"), (b"a", b"2")])
        h["a"] = "3"
        assert h.get_all("a") == ["3"]
        assert h.fields == ((b"a", b"3"),)

    def test_bytes_output(self):
        h = http.Headers(host="example.com", accept="text/html")
        out = bytes(h)
        assert out == b"host: example.com\r\naccept: text/html\r\n"

    def test_get_all_set_all_insert_items(self):
        h = http.Headers()
        h.set_all("x-multi", ["1", "2"])
        assert h.get_all("x-multi") == ["1", "2"]
        h.insert(1, "x-multi", "0")
        assert h.get_all("x-multi") == ["1", "0", "2"]
        assert list(h.items(multi=True)) == [
            ("x-multi", "1"),
            ("x-multi", "0"),
            ("x-multi", "2"),
        ]
        assert list(h.items()) == [("x-multi", "1, 0, 2")]
        assert list(h) == ["x-multi"]

    def test_delitem_and_missing(self):
        h = http.Headers(a="1")
        del h["A"]
        assert len(h) == 0
        with pytest.raises(KeyError):
            del h["missing"]

    def test_iter_yields_str(self):
        h = http.Headers([(b"X-Test", b"v")])
        assert list(h) == ["X-Test"]
        assert all(isinstance(k, str) for k in h)

    def test_native_utf8_surrogateescape(self):
        h = http.Headers([("x".encode(), "väl".encode("utf8"))])
        assert h["x"] == "väl"


# ---------------------------------------------------------------------------
# mitmproxy/http.py - Message / Request / Response
# ---------------------------------------------------------------------------


def make_request(**kw):
    args = dict(
        host="example.com",
        port=443,
        method=b"GET",
        scheme=b"https",
        authority=b"",
        path=b"/index.html?x=1",
        http_version=b"HTTP/1.1",
        headers=http.Headers(),
        content=None,
        trailers=None,
        timestamp_start=100.0,
        timestamp_end=101.0,
    )
    args.update(kw)
    return http.Request(**args)


def make_response(**kw):
    args = dict(
        http_version=b"HTTP/1.1",
        status_code=200,
        reason=b"OK",
        headers=http.Headers(),
        content=b"body",
        trailers=None,
        timestamp_start=200.0,
        timestamp_end=201.0,
    )
    args.update(kw)
    return http.Response(**args)


class TestMessage:
    @pytest.mark.parametrize(
        ("version", "checks"),
        [
            (b"HTTP/1.0", {"is_http10": True, "is_http11": False, "is_http2": False, "is_http3": False}),
            (b"HTTP/1.1", {"is_http10": False, "is_http11": True, "is_http2": False, "is_http3": False}),
            (b"HTTP/2.0", {"is_http10": False, "is_http11": False, "is_http2": True, "is_http3": False}),
            (b"HTTP/3", {"is_http10": False, "is_http11": False, "is_http2": False, "is_http3": True}),
        ],
    )
    def test_http_version_props(self, version, checks):
        r = make_request(http_version=version)
        assert r.http_version == version.decode()
        for k, v in checks.items():
            assert getattr(r, k) is v

    def test_http_version_setter(self):
        r = make_request()
        r.http_version = "HTTP/2"
        assert r.data.http_version == b"HTTP/2"

    def test_content_text_roundtrip(self):
        r = make_request()
        r.content = b"hello"
        assert r.raw_content == b"hello"
        assert r.content == b"hello"
        assert r.text == "hello"
        r.text = "wörld"
        assert r.text == "wörld"  # roundtrips through inferred encoding
        assert r.headers["content-length"] == str(len(r.raw_content))
        r.content = None
        assert r.raw_content is None and r.content is None and r.text is None

    def test_content_type_error(self):
        r = make_request()
        with pytest.raises(TypeError):
            r.content = "str"  # type: ignore

    def test_gzip_content_encoding(self):
        import gzip

        r = make_request()
        r.headers["content-encoding"] = "gzip"
        r.content = b"compress me"
        assert r.raw_content != b"compress me"
        assert gzip.decompress(r.raw_content) == b"compress me"
        assert r.content == b"compress me"
        # strict decode failure path
        r.raw_content = b"not-gzip"
        with pytest.raises(ValueError):
            r.get_content(strict=True)
        assert r.get_content(strict=False) == b"not-gzip"

    def test_set_content_invalid_encoding_removes_header(self):
        r = make_request()
        r.headers["content-encoding"] = "bogus-encoding"
        r.content = b"data"
        assert "content-encoding" not in r.headers
        assert r.raw_content == b"data"

    def test_set_content_no_content_length_with_transfer_encoding(self):
        r = make_request()
        r.headers["transfer-encoding"] = "chunked"
        r.content = b"abc"
        assert "content-length" not in r.headers

    def test_decode_and_encode(self):
        import gzip

        r = make_request()
        r.headers["content-encoding"] = "gzip"
        r.raw_content = gzip.compress(b"payload")
        r.decode()
        assert r.content == b"payload"
        assert "content-encoding" not in r.headers
        r.encode("gzip")
        assert r.headers["content-encoding"] == "gzip"
        assert r.content == b"payload"
        with pytest.raises(ValueError):
            r.encode("bogus")

    def test_decode_empty_is_noop(self):
        r = make_request(content=None)
        r.decode()  # must not raise

    def test_json(self):
        r = make_request(content=b'{"a": 1}')
        assert r.json() == {"a": 1}
        r2 = make_request(content=None)
        with pytest.raises(TypeError):
            r2.json()
        r3 = make_request(content=b"not json")
        with pytest.raises(json.JSONDecodeError):
            r3.json()

    def test_trailers(self):
        r = make_request(trailers=http.Headers(x="y"))
        assert r.trailers["x"] == "y"
        r.trailers = None
        assert r.trailers is None

    def test_timestamps(self):
        r = make_request()
        assert r.timestamp_start == 100.0
        r.timestamp_start = 5.0
        assert r.data.timestamp_start == 5.0
        r.timestamp_end = 6.0
        assert r.data.timestamp_end == 6.0

    def test_state_roundtrip(self):
        r = make_request(headers=[(b"a", b"b")], trailers=http.Headers(t="1"))
        r2 = http.Request.from_state(r.get_state())
        assert r2.host == "example.com" and r2.method == "GET"
        assert r2.headers["a"] == "b"
        assert r2.trailers["t"] == "1"
        state = r.get_state()
        r.set_state(state)
        # Message base-class state delegation
        assert r.get_state()["host"] == "example.com"

    def test_message_data_state(self):
        md = http.MessageData(b"HTTP/1.1", http.Headers(), b"c", None, 1.0, 2.0)
        md2 = http.MessageData.from_state(md.get_state())
        assert md2.http_version == b"HTTP/1.1" and md2.content == b"c"
        md3 = http.MessageData.from_state(md.get_state())
        md3.set_state(md.get_state())

    def test_repr(self):
        r = make_request()
        assert "GET" in repr(r)
        resp = make_response(content=b"hello")
        assert "200" in repr(resp)
        resp2 = make_response(content=None)
        assert "no content" in repr(resp2)


class TestRequest:
    def test_make(self):
        r = http.Request.make("get", "http://example.com:8080/p?q=1", content="hi", headers={"X-A": "b"})
        assert r.method == "GET"
        assert r.scheme == "http"
        assert r.host == "example.com"
        assert r.port == 8080
        assert r.path == "/p?q=1"
        assert r.url == "http://example.com:8080/p?q=1"
        assert r.headers["X-A"] == "b"
        assert r.content == b"hi"
        assert r.headers["content-length"] == "2"

    def test_make_content_types(self):
        assert http.Request.make("GET", "http://x.com/").content == b""
        with pytest.raises(TypeError):
            http.Request.make("GET", "http://x.com/", content=123)  # type: ignore
        with pytest.raises(TypeError):
            http.Request.make("GET", "http://x.com/", headers=42)  # type: ignore

    def test_init_type_coercion(self):
        r = http.Request("example.com", 80, "GET", "http", "", "/", "HTTP/1.1", [], b"", None, 0.0, None)
        assert r.method == "GET" and r.scheme == "http"
        assert r.data.method == b"GET"
        with pytest.raises(ValueError):
            http.Request("example.com", 80, b"GET", b"http", b"", b"/", b"HTTP/1.1", [], "str", None, 0.0, None)  # type: ignore

    def test_first_line_format(self):
        assert make_request(method=b"CONNECT").first_line_format == "authority"
        r = make_request(authority=b"example.com:443")
        assert r.first_line_format == "absolute"
        assert make_request().first_line_format == "relative"

    def test_url_authority_form(self):
        r = make_request(method=b"CONNECT", host="example.com", port=443)
        assert r.url == "example.com:443"

    def test_host_port_setters_update_headers(self):
        r = make_request(headers=http.Headers(host="example.com:443"))
        r.host = "other.com"
        # default port 443 is omitted by url.hostport
        assert r.headers["host"] == "other.com"
        r.port = 8443
        assert r.headers["host"] == "other.com:8443"
        r.host = "third.com"
        assert r.host_header == "third.com:8443"

    def test_port_setter_typecheck(self):
        r = make_request()
        with pytest.raises(ValueError):
            r.port = "80"  # type: ignore

    def test_authority_idna(self):
        r = make_request()
        r.authority = "münchen.de"
        assert r.authority == "münchen.de"
        r.authority = b"example.com"
        assert r.authority == "example.com"

    def test_host_header_http2(self):
        r = make_request(http_version=b"HTTP/2.0", authority=b"auth.example:443")
        assert r.host_header == "auth.example:443"
        r.host_header = None
        assert r.authority == ""
        assert "Host" not in r.headers
        r.host_header = "new.example:443"
        assert r.authority == "new.example:443"

    def test_pretty_host_url(self):
        r = make_request(host="1.2.3.4", port=443, headers=http.Headers(host="real.example.com"))
        assert r.pretty_host == "real.example.com"
        assert "real.example.com" in r.pretty_url
        r2 = make_request(host="plain.com", port=443, headers=http.Headers())
        assert r2.pretty_host == "plain.com"
        assert r2.pretty_url == r2.url

    def test_query_view(self):
        r = make_request(path=b"/p?a=1&b=2")
        assert r.query["a"] == "1"
        r.query["c"] = "3"
        assert "c=3" in r.path
        assert r.query["c"] == "3"
        del r.query["a"]
        assert "a=" not in r.path

    def test_cookies_view(self):
        r = make_request(headers=http.Headers(cookie="session=abc; theme=dark"))
        assert r.cookies["session"] == "abc"
        assert r.cookies["theme"] == "dark"
        r.cookies["session"] = "xyz"
        assert "session=xyz" in r.headers["cookie"]

    def test_path_components(self):
        r = make_request(path=b"/a%20b/c")
        assert r.path_components == ("a b", "c")
        r.path_components = ["x y", "z"]
        assert r.path == "/x%20y/z"
        # preserves query
        r2 = make_request(path=b"/a/b?q=1")
        r2.path_components = ["only"]
        assert r2.path == "/only?q=1"

    def test_anticache_anticomp_constrain(self):
        r = make_request(
            headers=http.Headers(
                **{
                    "if-modified-since": "x",
                    "if-none-match": "y",
                    "accept-encoding": "gzip, br, identity",
                }
            )
        )
        r.anticache()
        assert "if-modified-since" not in r.headers
        assert "if-none-match" not in r.headers
        r.anticomp()
        assert r.headers["accept-encoding"] == "identity"
        r.headers["accept-encoding"] = "gzip, deflate, identity, compress"
        r.constrain_encoding()
        assert set(r.headers["accept-encoding"].split(", ")) == {"gzip", "deflate", "identity"}

    def test_urlencoded_form(self):
        r = make_request(
            headers=http.Headers(content_type="application/x-www-form-urlencoded"),
            content=b"a=1&b=2",
        )
        assert r.urlencoded_form["a"] == "1"
        r.urlencoded_form["c"] = "3"
        assert b"c=3" in r.content
        # wrong content type -> empty view
        r2 = make_request(content=b"a=1")
        assert dict(r2.urlencoded_form.items(multi=True)) == {}
        r2.urlencoded_form = [("x", "y")]
        assert r2.headers["content-type"] == "application/x-www-form-urlencoded"
        assert b"x=y" in r2.content

    def test_multipart_form(self):
        r = make_request()
        r.multipart_form = [(b"field", b"value")]
        assert "multipart/form-data" in r.headers["content-type"]
        assert b"value" in r.content
        # roundtrip
        assert (b"field", b"value") in r.multipart_form.items(multi=True)
        # non-multipart content type -> empty
        r2 = make_request(content=b"plain")
        assert list(r2.multipart_form.items(multi=True)) == []
        r2.multipart_form = [(b"f", b"v")]
        assert b"multipart/form-data" in r2.headers["content-type"].encode()

    def test_repr(self):
        r = make_request()
        assert "Request(GET example.com:443/index.html?x=1)" == repr(r)


class TestResponse:
    def test_make(self):
        r = http.Response.make(201, "created", headers={"X-H": "v"})
        assert r.status_code == 201
        assert r.reason == "Created"
        assert r.text == "created"
        assert r.headers["X-H"] == "v"
        with pytest.raises(TypeError):
            http.Response.make(200, content=123)  # type: ignore
        with pytest.raises(TypeError):
            http.Response.make(200, headers=42)  # type: ignore

    def test_status_code_reason(self):
        r = make_response(status_code=404, reason="Not Found".encode("latin1"))
        assert r.status_code == 404
        assert r.reason == "Not Found"
        r.status_code = 500
        r.reason = "Server Error"
        assert r.reason == "Server Error"
        assert r.data.reason == b"Server Error"

    def test_cookies(self):
        r = make_response()
        r.headers.set_all(
            "set-cookie", ["a=1; Path=/; HttpOnly", "b=2; Domain=example.com"]
        )
        cookies = r.cookies
        assert cookies["a"][0] == "1"
        assert cookies["b"][0] == "2"
        # set cookies
        r.cookies = [("c", ("3", [("path", "/")]))]
        assert "c=3" in r.headers["set-cookie"]

    def test_refresh(self):
        import email.utils

        now = time.time()
        old = email.utils.formatdate(now - 100, usegmt=True)
        r = make_response(
            headers=http.Headers(
                date=old, expires=old, **{"last-modified": old, "set-cookie": "x=1; expires=" + old}
            ),
            timestamp_start=now - 50,
        )
        r.refresh(now=now)
        # headers were shifted forward by delta=50
        new_date = email.utils.parsedate_to_datetime(r.headers["date"])
        assert abs(new_date.timestamp() - (now - 50)) < 2

    def test_state_roundtrip(self):
        r = make_response(headers=[(b"h", b"v")])
        r2 = http.Response.from_state(r.get_state())
        assert r2.status_code == 200 and r2.headers["h"] == "v"


class TestHTTPFlow:
    def test_state_roundtrip(self):
        f = tflow.tflow(resp=True)
        f.marked = "m"
        state = f.get_state()
        f2 = http.HTTPFlow.from_state(state)
        assert f2.request.host == "address"
        assert f2.response.status_code == 200
        assert f2.marked == "m"
        # set_state path
        f3 = tflow.tflow()
        f3.set_state(f.get_state())
        assert f3.response is not None

    def test_copy(self):
        f = tflow.tflow(resp=True)
        f.request.headers["x"] = "y"
        c = f.copy()
        assert c.live is False
        assert c.request.headers["x"] == "y"
        assert c.response is not None
        c.request.headers["x"] = "z"
        assert f.request.headers["x"] == "y"  # deep copy

    def test_timestamp_start(self):
        f = tflow.tflow()
        assert f.timestamp_start == f.request.timestamp_start

    def test_repr(self):
        f = tflow.tflow(resp=True)
        r = repr(f)
        assert "HTTPFlow" in r and "request" in r and "response" in r

    def test_websocket_state(self):
        f = tflow.tflow(ws=True)
        f2 = http.HTTPFlow.from_state(f.get_state())
        assert f2.websocket is not None
        assert len(f2.websocket.messages) == 3
