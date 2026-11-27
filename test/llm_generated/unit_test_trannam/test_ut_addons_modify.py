"""LLM-generated unit tests: mitmproxy/addons/{maplocal,mapremote,modifybody,
modifyheaders,stickyauth,stickycookie}.py.

Run from repository root:
    uv run pytest -q test/llm_generated/unit_test_trannam/test_ut_addons_modify.py
"""
from __future__ import annotations

from pathlib import Path

import pytest

from mitmproxy.addons import maplocal
from mitmproxy.addons import mapremote
from mitmproxy.addons import modifybody
from mitmproxy.addons import modifyheaders
from mitmproxy.addons import proxyserver
from mitmproxy.addons import stickyauth
from mitmproxy import flowfilter
from mitmproxy.addons import stickycookie
from mitmproxy.exceptions import OptionsError
from mitmproxy.test import taddons
from mitmproxy.test import tflow
from mitmproxy.test.tutils import treq
from mitmproxy.test.tutils import tresp


# ---------------------------------------------------------------------------
# maplocal.py
# ---------------------------------------------------------------------------


class TestMapLocalSpec:
    def test_parse_ok(self, tmp_path):
        f = tmp_path / "index.html"
        f.write_text("hi")
        spec = maplocal.parse_map_local_spec(f"|//example.com|{f}")
        assert spec.regex == "//example.com"
        assert spec.local_path == f.resolve()

    def test_parse_bad_regex(self, tmp_path):
        with pytest.raises(ValueError, match="Invalid regular expression"):
            maplocal.parse_map_local_spec("|~u x|/[|y")

    def test_parse_missing_file(self):
        with pytest.raises(ValueError, match="Invalid file path"):
            maplocal.parse_map_local_spec("|//example.com|/nonexistent-dir-xyz/file")

    def test_safe_path_join(self, tmp_path):
        assert maplocal._safe_path_join(tmp_path, "a/b") == tmp_path / "a" / "b"
        with pytest.raises(ValueError):
            maplocal._safe_path_join(tmp_path, "../escape")


class TestFileCandidates:
    def spec(self, tmp_path, regex="//example.com"):
        return maplocal.MapLocalSpec(None, regex, tmp_path)  # type: ignore

    def test_no_suffix_gives_index(self, tmp_path):
        spec = self.spec(tmp_path, "//example\\.com$")
        c = maplocal.file_candidates("https://example.com", spec)
        assert c == [tmp_path / "index.html"]

    def test_suffix_candidates(self, tmp_path):
        spec = self.spec(tmp_path, "//example.com")
        c = maplocal.file_candidates("https://example.com/foo/bar.jpg?x=1", spec)
        assert c[0] == tmp_path / "foo" / "bar.jpg"
        assert c[1] == tmp_path / "foo" / "bar.jpg" / "index.html"

    def test_url_decoding_and_escaping(self, tmp_path):
        spec = self.spec(tmp_path, "//example.com")
        c = maplocal.file_candidates("https://example.com/a%20b/c+d", spec)
        # decoded variant first (+ is literal in path, only %20 decoded)
        assert c[0] == tmp_path / "a b" / "c+d"
        # escaped variant replaces unsafe chars with _
        assert tmp_path / "a_b" / "c_d" in c

    def test_unsafe_path_returns_empty(self, tmp_path):
        spec = self.spec(tmp_path, "//example.com")
        c = maplocal.file_candidates("https://example.com/../evil", spec)
        assert c == []


class TestMapLocal:
    def test_request_serves_file(self, tmp_path):
        f = tmp_path / "index.html"
        f.write_text("local-content")
        ml = maplocal.MapLocal()
        with taddons.context(ml) as tctx:
            tctx.configure(ml, map_local=[f"|//address|{tmp_path}"])
            flow = tflow.tflow(req=treq(host="address", port=80, path=b"/"))
            ml.request(flow)
            assert flow.response is not None
            assert flow.response.status_code == 200
            assert flow.response.content == b"local-content"
            assert "text/html" in flow.response.headers["content-type"]

    def test_request_404_when_missing(self, tmp_path):
        (tmp_path / "other.txt").write_text("x")
        ml = maplocal.MapLocal()
        with taddons.context(ml) as tctx:
            tctx.configure(ml, map_local=[f"|//address|{tmp_path}"])
            flow = tflow.tflow(req=treq(host="address", port=80, path=b"/missing"))
            ml.request(flow)
            assert flow.response is not None
            assert flow.response.status_code == 404

    def test_request_skips_dead_or_answered(self, tmp_path):
        ml = maplocal.MapLocal()
        with taddons.context(ml) as tctx:
            tctx.configure(ml, map_local=[f"|//address|{tmp_path}"])
            f = tflow.tflow(resp=True)
            old = f.response
            ml.request(f)
            assert f.response is old
            f2 = tflow.tflow(err=True)
            ml.request(f2)
            assert f2.response is None

    def test_configure_bad_option(self, tmp_path):
        ml = maplocal.MapLocal()
        with taddons.context(ml) as tctx:
            with pytest.raises(OptionsError):
                tctx.configure(ml, map_local=["bad"])


# ---------------------------------------------------------------------------
# mapremote.py
# ---------------------------------------------------------------------------


class TestMapRemote:
    def test_parse_ok(self):
        spec = mapremote.parse_map_remote_spec("|//example.com|https://new.com|")
        assert spec.subject == "https://new.com"

    def test_parse_bad_regex(self):
        with pytest.raises(ValueError, match="Invalid regular expression"):
            mapremote.parse_map_remote_spec("|~u x|/[|y")

    def test_request_rewrites_url(self):
        mr = mapremote.MapRemote()
        with taddons.context(mr) as tctx:
            tctx.configure(mr, map_remote=["|~u address|address:22|other:81"])
            flow = tflow.tflow(req=treq(host="address", port=22, scheme=b"http"))
            mr.request(flow)
            assert flow.request.pretty_url == "http://other:81/path"

    def test_request_no_match_keeps_url(self):
        mr = mapremote.MapRemote()
        with taddons.context(mr) as tctx:
            tctx.configure(mr, map_remote=["|~u other.com|other|x|"])
            flow = tflow.tflow()
            url = flow.request.pretty_url
            mr.request(flow)
            assert flow.request.pretty_url == url

    def test_request_skips_answered(self):
        mr = mapremote.MapRemote()
        with taddons.context(mr) as tctx:
            tctx.configure(mr, map_remote=["|~u address|address|other"])
            flow = tflow.tflow(resp=True)
            old_url = flow.request.pretty_url
            mr.request(flow)
            assert flow.request.pretty_url == old_url

    def test_configure_bad_option(self):
        mr = mapremote.MapRemote()
        with taddons.context(mr) as tctx:
            with pytest.raises(OptionsError):
                tctx.configure(mr, map_remote=["bad"])


# ---------------------------------------------------------------------------
# modifyheaders.py
# ---------------------------------------------------------------------------


class TestModifySpec:
    def test_parse_modify_spec_plain(self):
        spec = modifyheaders.parse_modify_spec("|~u foo|X-Header|value", False)
        assert spec.subject == b"X-Header"
        assert spec.replacement_str == "value"

    def test_read_replacement_plain_and_file(self, tmp_path):
        spec = modifyheaders.ModifySpec(flowfilter.match_all, b"h", "plain")  # type: ignore
        assert spec.read_replacement() == b"plain"
        f = tmp_path / "rep.txt"
        f.write_bytes(b"file-content")
        spec2 = modifyheaders.ModifySpec(flowfilter.match_all, b"h", "@" + str(f))  # type: ignore
        assert spec2.read_replacement() == b"file-content"
        with pytest.raises(OSError):
            modifyheaders.ModifySpec(flowfilter.match_all, b"h", "@/nonexistent/x").read_replacement()  # type: ignore

    def test_parse_modify_spec_bad_regex(self):
        with pytest.raises(ValueError, match="Invalid regular expression"):
            modifyheaders.parse_modify_spec("|~u x|/[|y", True)

    def test_parse_modify_spec_bad_file(self):
        with pytest.raises(ValueError, match="Invalid file path"):
            modifyheaders.parse_modify_spec("|//x|h|@/nonexistent-dir-xyz/f", False)


class TestModifyHeaders:
    def test_run_sets_and_unsets(self):
        mh = modifyheaders.ModifyHeaders()
        mh.replacements = [
            modifyheaders.ModifySpec(flowfilter.match_all, b"X-Old", "newval"),  # type: ignore
            modifyheaders.ModifySpec(flowfilter.match_all, b"X-Del", ""),  # type: ignore
        ]
        f = tflow.tflow()
        f.request.headers["X-Old"] = "old"
        f.request.headers["X-Del"] = "gone"
        f.request.headers["X-Keep"] = "stay"
        mh.requestheaders(f)
        assert f.request.headers["X-Old"] == "newval"
        assert "X-Del" not in f.request.headers
        assert f.request.headers["X-Keep"] == "stay"

    def test_run_filter_mismatch(self):
        mh = modifyheaders.ModifyHeaders()
        mh.replacements = [
            modifyheaders.ModifySpec(flowfilter.parse("~u other.com"), b"X-H", "v")  # type: ignore
        ]
        f = tflow.tflow()
        mh.requestheaders(f)
        assert "X-H" not in f.request.headers

    def test_run_multiple_same_header(self):
        mh = modifyheaders.ModifyHeaders()
        mh.replacements = [modifyheaders.ModifySpec(flowfilter.match_all, b"X-M", "1"), modifyheaders.ModifySpec(flowfilter.match_all, b"X-M", "2")]  # type: ignore
        f = tflow.tflow()
        mh.requestheaders(f)
        # both specs match the original flow; unset clears once, then both values are added
        assert f.request.headers.get_all("X-M") == ["1", "2"]

    def test_requestheaders_guards(self):
        mh = modifyheaders.ModifyHeaders()
        mh.replacements = [modifyheaders.ModifySpec(flowfilter.match_all, b"X-H", "v")]  # type: ignore
        # has response -> skip
        f = tflow.tflow(resp=True)
        mh.requestheaders(f)
        assert "X-H" not in f.request.headers.headers.get_all("X-H") if False else "X-H" not in f.request.headers
        # error -> skip
        f2 = tflow.tflow(err=True)
        mh.requestheaders(f2)
        assert "X-H" not in f2.request.headers
        # not live -> skip
        f3 = tflow.tflow(live=False)
        mh.requestheaders(f3)
        assert "X-H" not in f3.request.headers

    def test_responseheaders(self):
        mh = modifyheaders.ModifyHeaders()
        mh.replacements = [modifyheaders.ModifySpec(flowfilter.match_all, b"X-Resp", "yes")]  # type: ignore
        f = tflow.tflow(resp=True)
        mh.responseheaders(f)
        assert f.response.headers["X-Resp"] == "yes"
        # request without response -> responseheaders would fail on None; use error flow
        f2 = tflow.tflow(err=True, resp=True)
        f2.response = None
        # error -> skip before touching response
        mh.responseheaders(f2)

    def test_configure(self):
        mh = modifyheaders.ModifyHeaders()
        with taddons.context(mh) as tctx:
            tctx.configure(mh, modify_headers=["|//x|X-A|1"])
            assert len(mh.replacements) == 1
            with pytest.raises(OptionsError):
                tctx.configure(mh, modify_headers=["bad"])


# ---------------------------------------------------------------------------
# modifybody.py
# ---------------------------------------------------------------------------


class TestModifyBody:
    def test_run_replaces_request_body(self):
        mb = modifybody.ModifyBody()
        mb.replacements = [
            modifyheaders.ModifySpec(flowfilter.match_all, b"foo", "bar")  # type: ignore
        ]
        f = tflow.tflow()
        f.request.content = b"foo baz foo"
        mb.request(f)
        assert f.request.content == b"bar baz bar"

    def test_run_replaces_response_body(self):
        mb = modifybody.ModifyBody()
        mb.replacements = [modifyheaders.ModifySpec(flowfilter.match_all, b"old", "new")]  # type: ignore
        f = tflow.tflow(resp=True)
        f.response.content = b"old data"
        f.response.headers.pop("content-encoding", None)
        mb.response(f)
        assert f.response.content == b"new data"

    def test_run_file_replacement(self, tmp_path):
        rep = tmp_path / "rep.bin"
        rep.write_bytes(b"FILEDATA")
        mb = modifybody.ModifyBody()
        mb.replacements = [
            modifyheaders.ModifySpec(flowfilter.match_all, b"x", "@" + str(rep))  # type: ignore
        ]
        f = tflow.tflow()
        f.request.content = b"x"
        mb.run(f)
        assert f.request.content == b"FILEDATA"

    def test_run_regex_dotall(self):
        mb = modifybody.ModifyBody()
        mb.replacements = [modifyheaders.ModifySpec(flowfilter.match_all, b"a.b", "X")]  # type: ignore
        f = tflow.tflow()
        f.request.content = b"a\nb"
        mb.run(f)
        assert f.request.content == b"X"  # DOTALL allows . to match \n

    def test_guards(self):
        mb = modifybody.ModifyBody()
        mb.replacements = [modifyheaders.ModifySpec(flowfilter.match_all, b"a", "b")]  # type: ignore
        # request with response present -> request() skips
        f = tflow.tflow(resp=True)
        f.request.content = b"a"
        mb.request(f)
        assert f.request.content == b"a"
        # response with error -> skip
        f2 = tflow.tflow(err=True, resp=True)
        f2.error = f2.error
        mb.response(f2)
        # not live -> skip
        f3 = tflow.tflow(live=False)
        f3.request.content = b"a"
        mb.request(f3)
        assert f3.request.content == b"a"

    def test_configure(self, tmp_path):
        mb = modifybody.ModifyBody()
        with taddons.context(mb) as tctx:
            tctx.configure(mb, modify_body=[f"|//x|a|b"])
            assert len(mb.replacements) == 1
            with pytest.raises(OptionsError):
                tctx.configure(mb, modify_body=["bad"])

    def test_stream_conflict_logged(self, caplog):
        caplog.set_level("DEBUG")
        mb = modifybody.ModifyBody()
        with taddons.context(mb, proxyserver.Proxyserver()) as tctx:
            tctx.configure(mb, stream_large_bodies="3m", modify_body=["|//x|a|b"])
            assert "Streamed bodies will not be modified" in caplog.text


# ---------------------------------------------------------------------------
# stickyauth.py
# ---------------------------------------------------------------------------


class TestStickyAuth:
    def test_configure(self):
        sa = stickyauth.StickyAuth()
        with taddons.context(sa) as tctx:
            tctx.configure(sa, stickyauth="~u example.org")
            assert sa.flt is not None
            tctx.configure(sa, stickyauth=None)
            assert sa.flt is None
            with pytest.raises(OptionsError):
                tctx.configure(sa, stickyauth="~x")

    def test_stores_and_replays_auth(self):
        sa = stickyauth.StickyAuth()
        with taddons.context(sa) as tctx:
            tctx.configure(sa, stickyauth="~u example.org")
            # first request carries authorization -> stored per host
            f1 = tflow.tflow(req=treq(host="example.org", scheme=b"https", port=443))
            f1.request.headers["authorization"] = "Bearer tok123"
            sa.request(f1)
            assert sa.hosts["example.org"] == "Bearer tok123"
            # second matching request without auth gets it injected
            f2 = tflow.tflow(req=treq(host="example.org", scheme=b"https", port=443, path=b"/other"))
            assert "authorization" not in f2.request.headers
            sa.request(f2)
            assert f2.request.headers["authorization"] == "Bearer tok123"
            # non-matching filter -> no injection
            f3 = tflow.tflow(req=treq(host="other.com"))
            sa.hosts["other.com"] = "Bearer x"
            sa.request(f3)
            assert "authorization" not in f3.request.headers

    def test_no_filter_noop(self):
        sa = stickyauth.StickyAuth()
        sa.flt = None
        f = tflow.tflow()
        f.request.headers["authorization"] = "Bearer z"
        sa.request(f)
        assert sa.hosts == {}


# ---------------------------------------------------------------------------
# stickycookie.py
# ---------------------------------------------------------------------------


class TestStickyCookieHelpers:
    def test_ckey(self):
        f = tflow.tflow(req=treq(host="example.com", port=8080))
        assert stickycookie.ckey({}, f) == ("example.com", 8080, "/")
        assert stickycookie.ckey({"domain": "d.com", "path": "/app"}, f) == ("d.com", 8080, "/app")

    def test_domain_match(self):
        assert stickycookie.domain_match("example.com", "example.com") is True
        # RFC2965 domain-match: subdomain requires leading-dot domain
        assert stickycookie.domain_match("sub.example.com", ".example.com") is True
        assert stickycookie.domain_match("sub.example.com", "example.com") is False
        assert stickycookie.domain_match("example.com", "sub.example.com") is False
        assert stickycookie.domain_match("other.com", "example.com") is False


class TestStickyCookie:
    def make_flow_with_cookie(self, set_cookie="sess=abc; Path=/"):
        f = tflow.tflow(resp=True, req=treq(host="example.com", port=80))
        f.response.headers.set_all("set-cookie", [set_cookie])
        return f

    def test_response_stores_cookie(self):
        sc = stickycookie.StickyCookie()
        sc.flt = flowfilter.match_all
        f = self.make_flow_with_cookie()
        sc.response(f)
        assert ("example.com", 80, "/") in sc.jar
        assert sc.jar[("example.com", 80, "/")]["sess"] == "abc"

    def test_response_domain_attr(self):
        sc = stickycookie.StickyCookie()
        sc.flt = flowfilter.match_all
        f = self.make_flow_with_cookie("sess=abc; Domain=example.com; Path=/x")
        sc.response(f)
        assert ("example.com", 80, "/x") in sc.jar

    def test_response_expired_removes(self):
        sc = stickycookie.StickyCookie()
        sc.flt = flowfilter.match_all
        f = self.make_flow_with_cookie("sess=abc; Path=/; Max-Age=-1")
        # first store a live cookie
        f2 = self.make_flow_with_cookie("sess=abc; Path=/")
        sc.response(f2)
        assert sc.jar
        sc.response(f)  # expired -> removed
        assert ("example.com", 80, "/") not in sc.jar

    def test_request_injects_cookie(self):
        sc = stickycookie.StickyCookie()
        sc.flt = flowfilter.match_all
        f = self.make_flow_with_cookie()
        sc.response(f)
        req = tflow.tflow(req=treq(host="example.com", port=80, path=b"/page"))
        sc.request(req)
        assert req.metadata["stickycookie"] is True
        assert "sess=abc" in req.request.headers["cookie"]

    def test_request_domain_port_path_matching(self):
        sc = stickycookie.StickyCookie()
        sc.flt = flowfilter.match_all
        f = self.make_flow_with_cookie("sess=abc; Path=/app")
        sc.response(f)
        # wrong port -> no cookie
        req = tflow.tflow(req=treq(host="example.com", port=8080, path=b"/app/x"))
        sc.request(req)
        assert "cookie" not in req.request.headers
        # right port, path outside /app -> no cookie
        req2 = tflow.tflow(req=treq(host="example.com", port=80, path=b"/other"))
        sc.request(req2)
        assert "cookie" not in req2.request.headers
        # matching -> cookie
        req3 = tflow.tflow(req=treq(host="example.com", port=80, path=b"/app/page"))
        sc.request(req3)
        assert "sess=abc" in req3.request.headers["cookie"]

    def test_request_filter_nomatch(self):
        sc = stickycookie.StickyCookie()
        sc.flt = flowfilter.parse("~u other.com")
        f = self.make_flow_with_cookie()
        sc.response(f)
        req = tflow.tflow(req=treq(host="example.com", port=80))
        sc.request(req)
        assert "cookie" not in req.request.headers

    def test_configure(self):
        sc = stickycookie.StickyCookie()
        with taddons.context(sc) as tctx:
            tctx.configure(sc, stickycookie="~u example.com")
            assert sc.flt is not None
            tctx.configure(sc, stickycookie=None)
            assert sc.flt is None
            with pytest.raises(OptionsError):
                tctx.configure(sc, stickycookie="~x")
