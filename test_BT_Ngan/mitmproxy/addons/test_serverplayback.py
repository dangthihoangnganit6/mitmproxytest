import logging
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy import flow
from mitmproxy import http
from mitmproxy import io
from mitmproxy.addons import serverplayback
from mitmproxy.test import taddons
from mitmproxy.test import tflow


def _dump_flows(path, flows):
    with open(path, "wb") as f:
        w = io.FlowWriter(f)
        for i in flows:
            w.add(i)


# SP-CFT-01: add_flows - isinstance(f, http.HTTPFlow) == True
def test_add_flows_http_flow():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        f = tflow.tflow(resp=True)
        sp.add_flows([f])
        assert sp.count() == 1
        assert len(sp.flowmap) == 1


# SP-CFT-02: add_flows - isinstance(f, http.HTTPFlow) == False
def test_add_flows_non_http_flow():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        dummy_flow = mock.Mock(spec=flow.Flow)
        sp.add_flows([dummy_flow])
        assert sp.count() == 0
        assert len(sp.flowmap) == 0


# SP-CFT-03: load_file - Try block success
def test_load_file_success(tmp_path):
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        file_path = tmp_path / "saved_flows"
        _dump_flows(file_path, [tflow.tflow(resp=True)])

        sp.load_file(str(file_path))
        assert sp.count() == 1


# SP-CFT-04: load_file - Except FlowReadException -> CommandError
def test_load_file_read_error(tmp_path):
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        bad_path = tmp_path / "not_found.flows"
        with pytest.raises(exceptions.CommandError):
            sp.load_file(str(bad_path))


# SP-CFT-05: clear and count
def test_clear_and_count():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        f1 = tflow.tflow(resp=True)
        f2 = tflow.tflow(resp=True)
        f2.request.path = "/other"
        sp.add_flows([f1, f2])
        assert sp.count() == 2

        sp.clear()
        assert sp.count() == 0
        assert sp.flowmap == {}


# SP-CFT-06: _hash - multipart_form with server_replay_ignore_payload_params
def test_hash_multipart_form_ignore_payload_params():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(
            sp,
            server_replay_ignore_content=False,
            server_replay_ignore_payload_params=["ignored_field"],
        )
        f1 = tflow.tflow(resp=True)
        f1.request.headers["content-type"] = "multipart/form-data; boundary=boundary"
        f1.request.multipart_form = [(b"ignored_field", b"val1"), (b"keep_field", b"val2")]

        f2 = tflow.tflow(resp=True)
        f2.request.headers["content-type"] = "multipart/form-data; boundary=boundary"
        f2.request.multipart_form = [(b"ignored_field", b"DIFFERENT"), (b"keep_field", b"val2")]

        # Branch C3: ignored_field is excluded, keeping same hash
        assert sp._hash(f1) == sp._hash(f2)


# SP-CFT-07: _hash - urlencoded_form with server_replay_ignore_payload_params
def test_hash_urlencoded_form_ignore_payload_params():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(
            sp,
            server_replay_ignore_content=False,
            server_replay_ignore_payload_params=["ignored_param"],
        )
        f1 = tflow.tflow(resp=True)
        f1.request.headers["content-type"] = "application/x-www-form-urlencoded"
        f1.request.urlencoded_form = [("ignored_param", "1"), ("keep_param", "2")]

        f2 = tflow.tflow(resp=True)
        f2.request.headers["content-type"] = "application/x-www-form-urlencoded"
        f2.request.urlencoded_form = [("ignored_param", "999"), ("keep_param", "2")]

        assert sp._hash(f1) == sp._hash(f2)


# SP-CFT-08: _hash - raw content fallback
def test_hash_raw_content():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_ignore_content=False)
        f1 = tflow.tflow(resp=True)
        f1.request.content = b"content_a"
        f2 = tflow.tflow(resp=True)
        f2.request.content = b"content_b"

        assert sp._hash(f1) != sp._hash(f2)


# SP-CFT-09: _hash - server_replay_ignore_content == True
def test_hash_ignore_content_true():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_ignore_content=True)
        f1 = tflow.tflow(resp=True)
        f1.request.content = b"body_one"
        f2 = tflow.tflow(resp=True)
        f2.request.content = b"body_two"

        assert sp._hash(f1) == sp._hash(f2)


# SP-CFT-10: _hash - server_replay_ignore_host True vs False
def test_hash_ignore_host():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        f1 = tflow.tflow(resp=True)
        f1.request.host = "host_a.com"
        f2 = tflow.tflow(resp=True)
        f2.request.host = "host_b.com"

        tctx.configure(sp, server_replay_ignore_host=False)
        assert sp._hash(f1) != sp._hash(f2)

        tctx.configure(sp, server_replay_ignore_host=True)
        assert sp._hash(f1) == sp._hash(f2)


# SP-CFT-11: _hash - server_replay_ignore_port True vs False
def test_hash_ignore_port():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        f1 = tflow.tflow(resp=True)
        f1.request.port = 80
        f2 = tflow.tflow(resp=True)
        f2.request.port = 8080

        tctx.configure(sp, server_replay_ignore_port=False)
        assert sp._hash(f1) != sp._hash(f2)

        tctx.configure(sp, server_replay_ignore_port=True)
        assert sp._hash(f1) == sp._hash(f2)


# SP-CFT-12: _hash - server_replay_ignore_params
def test_hash_ignore_query_params():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_ignore_params=["token"])
        f1 = tflow.tflow(resp=True)
        f1.request.url = "http://example.com/api?token=abc&page=1"
        f2 = tflow.tflow(resp=True)
        f2.request.url = "http://example.com/api?token=xyz&page=1"

        assert sp._hash(f1) == sp._hash(f2)


# SP-CFT-13: _hash - server_replay_use_headers
def test_hash_use_headers():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_use_headers=["X-Version"])
        f1 = tflow.tflow(resp=True)
        f1.request.headers["X-Version"] = "1.0"
        f2 = tflow.tflow(resp=True)
        f2.request.headers["X-Version"] = "2.0"

        assert sp._hash(f1) != sp._hash(f2)


# SP-CFT-14: next_flow - hash not in flowmap
def test_next_flow_not_in_flowmap():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        f = tflow.tflow(resp=True)
        assert sp.next_flow(f) is None


# SP-CFT-15: next_flow - Condition reuse == True
def test_next_flow_reuse_true():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_reuse=True)
        f = tflow.tflow(resp=True)
        sp.load_flows([f])

        # Flow is returned but remains in flowmap
        res1 = sp.next_flow(f)
        assert res1 == f
        res2 = sp.next_flow(f)
        assert res2 == f
        assert sp.count() == 1


# SP-CFT-16: next_flow - pop when list has remaining items
def test_next_flow_pop_success_remaining():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_reuse=False)
        f1 = tflow.tflow(resp=True)
        f2 = tflow.tflow(resp=True)
        sp.load_flows([f1, f2])

        res = sp.next_flow(f1)
        assert res == f1
        assert sp.count() == 1  # f2 remains


# SP-CFT-17: next_flow - pop when last item is consumed (clean up hash entry)
def test_next_flow_pop_empty_cleanup():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_reuse=False)
        f = tflow.tflow(resp=True)
        sp.load_flows([f])

        res = sp.next_flow(f)
        assert res == f
        assert sp.count() == 0
        assert sp.flowmap == {}


# SP-CFT-18: next_flow - pop skips flow without response in while loop
def test_next_flow_pop_skip_empty_response():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_reuse=False)
        f_no_resp = tflow.tflow(resp=False)
        f_has_resp = tflow.tflow(resp=True)
        sp.load_flows([f_no_resp, f_has_resp])

        res = sp.next_flow(f_has_resp)
        assert res == f_has_resp
        assert sp.count() == 0


# SP-CFT-19: next_flow - pop all flows missing response -> delete hash and return None
def test_next_flow_pop_all_missing_response():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_reuse=False)
        f_no_resp = tflow.tflow(resp=False)
        sp.load_flows([f_no_resp])

        res = sp.next_flow(f_no_resp)
        assert res is None
        assert sp.flowmap == {}


# SP-CFT-20: configure - server_replay_kill_extra deprecation warning
def test_configure_kill_extra_warning(caplog):
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        with caplog.at_level(logging.WARNING):
            tctx.configure(sp, server_replay_kill_extra=True)
            assert "server_replay_kill_extra has been deprecated" in caplog.text


# SP-CFT-21: configure - initial load from server_replay file success
def test_configure_read_file_success(tmp_path):
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        fpath = tmp_path / "replay_data"
        _dump_flows(fpath, [tflow.tflow(resp=True)])

        tctx.configure(sp, server_replay=[str(fpath)])
        assert sp.configured is True
        assert sp.count() == 1


# SP-CFT-22: configure - initial load OptionsError on read failure
def test_configure_read_file_error(tmp_path):
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(sp, server_replay=[str(tmp_path / "missing")])


# SP-CFT-23: configure - recompute_hashes triggered by HASH_OPTIONS
def test_configure_recompute_hashes_triggered():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        f = tflow.tflow(resp=True)
        sp.load_flows([f])

        with mock.patch.object(sp, "recompute_hashes") as mock_recompute:
            tctx.configure(sp, server_replay_ignore_host=True)
            assert mock_recompute.called


# SP-CFT-24: request - flowmap is empty
def test_request_empty_flowmap():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp)
        f = tflow.tflow(resp=False)
        sp.request(f)
        assert f.response is None


# SP-CFT-25: request - matched flow with server_replay_refresh == True
def test_request_match_with_refresh():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_refresh=True)
        saved = tflow.tflow(resp=True)
        sp.load_flows([saved])

        incoming = tflow.tflow(resp=False)
        with mock.patch.object(http.Response, "refresh") as mock_refresh:
            sp.request(incoming)
            assert mock_refresh.called
            assert incoming.response is not None
            assert incoming.is_replay == "response"


# SP-CFT-26: request - matched flow with server_replay_refresh == False
def test_request_match_without_refresh():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_refresh=False)
        saved = tflow.tflow(resp=True)
        sp.load_flows([saved])

        incoming = tflow.tflow(resp=False)
        with mock.patch.object(http.Response, "refresh") as mock_refresh:
            sp.request(incoming)
            assert not mock_refresh.called
            assert incoming.response is not None
            assert incoming.is_replay == "response"


# SP-CFT-27: request - non-match and server_replay_extra == 'kill'
def test_request_non_match_extra_kill():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_extra="kill")
        saved = tflow.tflow(resp=True)
        saved.request.path = "/saved"
        sp.load_flows([saved])

        incoming = tflow.tflow(resp=False)
        incoming.request.path = "/different"
        sp.request(incoming)
        assert incoming.error is not None
        assert "killed" in incoming.error.msg.lower()


# SP-CFT-28: request - non-match and server_replay_kill_extra == True (legacy option)
def test_request_non_match_legacy_kill_extra():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_kill_extra=True, server_replay_extra="forward")
        saved = tflow.tflow(resp=True)
        saved.request.path = "/saved"
        sp.load_flows([saved])

        incoming = tflow.tflow(resp=False)
        incoming.request.path = "/different"
        sp.request(incoming)
        assert incoming.error is not None


# SP-CFT-29: request - non-match and numeric status code response
def test_request_non_match_status_code():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_extra="404")
        saved = tflow.tflow(resp=True)
        saved.request.path = "/saved"
        sp.load_flows([saved])

        incoming = tflow.tflow(resp=False)
        incoming.request.path = "/different"
        sp.request(incoming)
        assert incoming.response is not None
        assert incoming.response.status_code == 404
        assert incoming.is_replay == "response"


# SP-CFT-30: request - non-match and server_replay_extra == 'forward'
def test_request_non_match_forward():
    sp = serverplayback.ServerPlayback()
    with taddons.context(sp) as tctx:
        tctx.configure(sp, server_replay_extra="forward")
        saved = tflow.tflow(resp=True)
        saved.request.path = "/saved"
        sp.load_flows([saved])

        incoming = tflow.tflow(resp=False)
        incoming.request.path = "/different"
        sp.request(incoming)
        assert incoming.response is None
        assert incoming.error is None
