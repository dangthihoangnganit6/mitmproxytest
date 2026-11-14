import pytest

from mitmproxy import exceptions
from mitmproxy.addons import mapremote
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# MR-CFT-01: parse_map_remote_spec - valid regex
def test_parse_spec_valid_regex():
    spec = mapremote.parse_map_remote_spec(r":example\.org/(.*):mitmproxy.org/\1")
    assert spec.subject == r"example\.org/(.*)"
    assert spec.replacement == r"mitmproxy.org/\1"


# MR-CFT-02: parse_map_remote_spec - invalid regex raises ValueError
def test_parse_spec_invalid_regex():
    with pytest.raises(ValueError, match="Invalid regular expression"):
        mapremote.parse_map_remote_spec(":[invalid_regex:example.com")


# MR-CFT-03: configure - valid option
def test_configure_valid_option():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=[":example.org:mitmproxy.org"])
        assert len(mr.replacements) == 1
        assert mr.replacements[0].subject == "example.org"


# MR-CFT-04: configure - invalid option raises OptionsError
def test_configure_invalid_option_raises():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(mr, map_remote=["bad_spec_without_separators"])


# MR-CFT-05: request - skip if flow.response is not None
def test_request_skip_if_has_response():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=[":example.org:mitmproxy.org"])
        f = tflow.tflow(resp=True)
        f.request.url = "http://example.org/test"
        mr.request(f)
        assert f.request.url == "http://example.org/test"


# MR-CFT-06: request - skip if flow.error is not None
def test_request_skip_if_error():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=[":example.org:mitmproxy.org"])
        f = tflow.tflow(err=True)
        f.request.url = "http://example.org/test"
        mr.request(f)
        assert f.request.url == "http://example.org/test"


# MR-CFT-07: request - skip if not flow.live
def test_request_skip_if_not_live():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=[":example.org:mitmproxy.org"])
        f = tflow.tflow()
        f.live = False
        f.request.url = "http://example.org/test"
        mr.request(f)
        assert f.request.url == "http://example.org/test"


# MR-CFT-08: request - filter does not match flow
def test_request_filter_not_matching():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=["/~s/example.org/mitmproxy.org"])
        f = tflow.tflow()
        f.request.url = "http://example.org/test"
        mr.request(f)
        assert f.request.url == "http://example.org/test"


# MR-CFT-09: request - matching spec updates url and host header
def test_request_match_updates_url_and_host():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=[r":example\.org:mitmproxy.org"])
        f = tflow.tflow()
        f.request.url = "http://example.org/path"
        f.request.headers["Host"] = "example.org"
        mr.request(f)
        assert f.request.url == "http://mitmproxy.org/path"
        assert f.request.headers["Host"] == "mitmproxy.org"


# MR-CFT-10: request - replacement results in unchanged url
def test_request_match_url_unchanged():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        # Regex matches but replacement is identical
        tctx.configure(mr, map_remote=[":example.org:example.org"])
        f = tflow.tflow()
        f.request.url = "http://example.org/path"
        f.request.headers["Host"] = "custom_host"
        mr.request(f)
        assert f.request.url == "http://example.org/path"
        # Host header is preserved because url != new_url was False
        assert f.request.headers["Host"] == "custom_host"


# MR-CFT-11: request - regex group replacement
def test_request_regex_groups_replacement():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(
            mr,
            map_remote=[r":api\.example\.org/(v[0-9]+)/(.*):backend.internal/\1/\2"],
        )
        f = tflow.tflow()
        f.request.url = "http://api.example.org/v2/users/get"
        mr.request(f)
        assert f.request.url == "http://backend.internal/v2/users/get"


# MR-CFT-12: request - updates destination port
def test_request_updates_destination_port():
    mr = mapremote.MapRemote()
    with taddons.context(mr) as tctx:
        tctx.configure(mr, map_remote=["|http://old.com|http://new.com:8443"])
        f = tflow.tflow()
        f.request.url = "http://old.com/service"
        mr.request(f)
        assert f.request.url == "http://new.com:8443/service"
        assert f.request.port == 8443


# MR-CFT-13: configure - unrelated options update bypasses parsing
def test_configure_unrelated_options_branch():
    mr = mapremote.MapRemote()
    mr.configure({"some_other_option"})
    assert mr.replacements == []
