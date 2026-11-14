import logging
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy.addons import modifybody
from mitmproxy.addons import proxyserver
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# MB-CFT-01: configure - valid option
def test_configure_valid():
    mb = modifybody.ModifyBody()
    with taddons.context(mb, proxyserver.Proxyserver()) as tctx:
        tctx.configure(mb, modify_body=["/~q/foo/bar"])
        assert len(mb.replacements) == 1
        assert mb.replacements[0].subject == b"foo"


# MB-CFT-02: configure - invalid option raises OptionsError
def test_configure_invalid_raises():
    mb = modifybody.ModifyBody()
    with taddons.context(mb, proxyserver.Proxyserver()) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(mb, modify_body=["/"])


# MB-CFT-03: configure - stream and modify conflict alert
def test_configure_stream_conflict_alert(caplog):
    mb = modifybody.ModifyBody()
    with taddons.context(mb, proxyserver.Proxyserver()) as tctx:
        with caplog.at_level(logging.INFO):
            tctx.configure(mb, stream_large_bodies="1m", modify_body=["/~q/foo/bar"])
            assert "Streamed bodies will not be modified" in caplog.text


# MB-CFT-04: request - skip if flow.response is not None
def test_request_skip_if_has_response():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~q/original/modified"])
        f = tflow.tflow(resp=True)
        f.request.content = b"original"
        mb.request(f)
        assert f.request.content == b"original"


# MB-CFT-05: request - skip if flow.error is not None
def test_request_skip_if_error():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~q/original/modified"])
        f = tflow.tflow(err=True)
        f.request.content = b"original"
        mb.request(f)
        assert f.request.content == b"original"


# MB-CFT-06: request - skip if not flow.live
def test_request_skip_if_not_live():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~q/original/modified"])
        f = tflow.tflow()
        f.live = False
        f.request.content = b"original"
        mb.request(f)
        assert f.request.content == b"original"


# MB-CFT-07: response - skip if flow.error is not None
def test_response_skip_if_error():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~s/original/modified"])
        f = tflow.tflow(resp=True, err=True)
        f.response.content = b"original"
        mb.response(f)
        assert f.response.content == b"original"


# MB-CFT-08: response - skip if not flow.live
def test_response_skip_if_not_live():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~s/original/modified"])
        f = tflow.tflow(resp=True)
        f.live = False
        f.response.content = b"original"
        mb.response(f)
        assert f.response.content == b"original"


# MB-CFT-09: run - filter does not match flow
def test_run_filter_not_matching():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~s/foo/bar"])
        f = tflow.tflow()
        f.request.content = b"foo"
        mb.request(f)
        assert f.request.content == b"foo"


# MB-CFT-10: run - file read error at runtime logs warning
def test_run_file_read_oserror_warning(tmp_path, caplog):
    mb = modifybody.ModifyBody()
    fpath = tmp_path / "body.txt"
    fpath.write_bytes(b"initial")

    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=[f"/~q/placeholder/@{fpath}"])
        fpath.unlink()

        f = tflow.tflow()
        f.request.content = b"placeholder text"
        with caplog.at_level(logging.WARNING):
            mb.request(f)
            assert "Could not read replacement file" in caplog.text
            assert f.request.content == b"placeholder text"


# MB-CFT-11: run - modify response body
def test_run_modify_response_body():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~s/hello/world"])
        f = tflow.tflow(resp=True)
        f.response.content = b"hello everyone"
        mb.response(f)
        assert f.response.content == b"world everyone"


# MB-CFT-12: run - modify request body
def test_run_modify_request_body():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~q/user_old/user_new"])
        f = tflow.tflow()
        f.request.content = b"data: user_old"
        mb.request(f)
        assert f.request.content == b"data: user_new"


# MB-CFT-13: run - modify using file replacement
def test_run_modify_using_file_replacement(tmp_path):
    mb = modifybody.ModifyBody()
    fpath = tmp_path / "payload.bin"
    fpath.write_bytes(b"<xml>replaced</xml>")

    with taddons.context(mb, proxyserver.Proxyserver()) as tctx:
        tctx.configure(mb, modify_body=[f"|~q|old_tag|@{fpath.as_posix()}"])
        f = tflow.tflow()
        f.request.content = b"old_tag"
        mb.request(f)
        assert f.request.content == b"<xml>replaced</xml>"


# MB-CFT-14: run - multiline dotall replacement
def test_run_multiline_dotall_replacement():
    mb = modifybody.ModifyBody()
    with taddons.context(mb) as tctx:
        tctx.configure(mb, modify_body=["/~q/START.*END/DONE"])
        f = tflow.tflow()
        f.request.content = b"START\nline1\nline2\nEND"
        mb.request(f)
        assert f.request.content == b"DONE"
