import logging
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy.addons import modifyheaders
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# MH-CFT-01: read_replacement - from existing file (@path)
def test_read_replacement_from_file_success(tmp_path):
    fpath = tmp_path / "header.txt"
    fpath.write_text("token_from_file")
    spec = modifyheaders.ModifySpec(mock.Mock(), b"auth", f"@{fpath}")
    assert spec.read_replacement() == b"token_from_file"


# MH-CFT-02: read_replacement - missing file (@path) raises OSError
def test_read_replacement_from_file_not_found():
    spec = modifyheaders.ModifySpec(mock.Mock(), b"auth", "@/path/to/missing/file.txt")
    with pytest.raises(OSError):
        spec.read_replacement()


# MH-CFT-03: read_replacement - literal string
def test_read_replacement_literal_string():
    spec = modifyheaders.ModifySpec(mock.Mock(), b"auth", "simple_token")
    assert spec.read_replacement() == b"simple_token"


# MH-CFT-04: parse_modify_spec - valid regex
def test_parse_modify_spec_regex_valid():
    spec = modifyheaders.parse_modify_spec("/~q/user-[0-9]+/admin", subject_is_regex=True)
    assert spec.subject == b"user-[0-9]+"
    assert spec.read_replacement() == b"admin"


# MH-CFT-05: parse_modify_spec - invalid regex raises ValueError
def test_parse_modify_spec_regex_invalid():
    with pytest.raises(ValueError, match="Invalid regular expression"):
        modifyheaders.parse_modify_spec("/~q/[invalid_regex/admin", subject_is_regex=True)


# MH-CFT-06: parse_modify_spec - subject_is_regex is False
def test_parse_modify_spec_non_regex():
    spec = modifyheaders.parse_modify_spec("/header/value", subject_is_regex=False)
    assert spec.subject == b"header"
    assert spec.read_replacement() == b"value"


# MH-CFT-07: parse_modify_spec - file replacement not found raises ValueError
def test_parse_modify_spec_file_not_found(tmp_path):
    missing_file = tmp_path / "does_not_exist.txt"
    with pytest.raises(ValueError, match="Invalid file path"):
        modifyheaders.parse_modify_spec(f"/~q/foo/@{missing_file}", subject_is_regex=False)


# MH-CFT-08: configure - valid modify_headers option
def test_configure_valid_option():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~q/X-Header/NewValue"])
        assert len(mh.replacements) == 1
        assert mh.replacements[0].subject == b"X-Header"


# MH-CFT-09: configure - invalid modify_headers option raises OptionsError
def test_configure_invalid_option_raises():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(mh, modify_headers=["/"])


# MH-CFT-10: requestheaders - skip if flow.response is not None
def test_requestheaders_skip_if_has_response():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~q/X-Test/Modified"])
        f = tflow.tflow(resp=True)
        f.request.headers["X-Test"] = "Original"
        mh.requestheaders(f)
        assert f.request.headers["X-Test"] == "Original"


# MH-CFT-11: requestheaders - skip if flow.error is not None
def test_requestheaders_skip_if_error():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~q/X-Test/Modified"])
        f = tflow.tflow(err=True)
        f.request.headers["X-Test"] = "Original"
        mh.requestheaders(f)
        assert f.request.headers["X-Test"] == "Original"


# MH-CFT-12: requestheaders - skip if not flow.live
def test_requestheaders_skip_if_not_live():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~q/X-Test/Modified"])
        f = tflow.tflow()
        f.live = False
        f.request.headers["X-Test"] = "Original"
        mh.requestheaders(f)
        assert f.request.headers["X-Test"] == "Original"


# MH-CFT-13: responseheaders - skip if flow.error is not None
def test_responseheaders_skip_if_error():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~s/X-Test/Modified"])
        f = tflow.tflow(resp=True, err=True)
        f.response.headers["X-Test"] = "Original"
        mh.responseheaders(f)
        assert f.response.headers["X-Test"] == "Original"


# MH-CFT-14: responseheaders - skip if not flow.live
def test_responseheaders_skip_if_not_live():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~s/X-Test/Modified"])
        f = tflow.tflow(resp=True)
        f.live = False
        f.response.headers["X-Test"] = "Original"
        mh.responseheaders(f)
        assert f.response.headers["X-Test"] == "Original"


# MH-CFT-15: run - filter does not match flow
def test_run_filter_not_matching():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        # Filter ~s only matches response
        tctx.configure(mh, modify_headers=["/~s/X-Test/Modified"])
        f = tflow.tflow()
        f.request.headers["X-Test"] = "Original"
        mh.requestheaders(f)
        assert f.request.headers["X-Test"] == "Original"


# MH-CFT-16: run - filter matches and replaces header value
def test_run_modify_header_success():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~q/X-Test/NewValue"])
        f = tflow.tflow()
        f.request.headers["X-Test"] = "Original"
        mh.requestheaders(f)
        assert f.request.headers["X-Test"] == "NewValue"


# MH-CFT-17: run - filter matches with empty replacement removes header
def test_run_remove_header_when_empty_replacement():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~q/X-Remove/"])
        f = tflow.tflow()
        f.request.headers["X-Remove"] = "DeleteMe"
        mh.requestheaders(f)
        assert "X-Remove" not in f.request.headers


# MH-CFT-18: run - file deleted during runtime logs warning and continues
def test_run_file_deleted_runtime_error(tmp_path, caplog):
    mh = modifyheaders.ModifyHeaders()
    fpath = tmp_path / "dynamic_hdr.txt"
    fpath.write_text("initial")

    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=[f"/~q/X-File/@{fpath}"])
        # Remove file after configure succeeded
        fpath.unlink()

        f = tflow.tflow()
        f.request.headers["X-File"] = "Original"
        with caplog.at_level(logging.WARNING):
            mh.requestheaders(f)
            assert "Could not read replacement file" in caplog.text


# MH-CFT-19: run - multiple rules applied sequentially
def test_run_multiple_matching_rules():
    mh = modifyheaders.ModifyHeaders()
    with taddons.context(mh) as tctx:
        tctx.configure(mh, modify_headers=["/~s/Set-Cookie/cookie1", "/~s/Set-Cookie/cookie2"])
        f = tflow.tflow(resp=True)
        mh.responseheaders(f)
        assert f.response.headers.get_all("Set-Cookie") == ["cookie1", "cookie2"]


# MH-CFT-20: configure - unrelated options update bypasses parsing
def test_configure_unrelated_options_branch():
    mh = modifyheaders.ModifyHeaders()
    mh.configure({"some_other_option"})
    assert mh.replacements == []
