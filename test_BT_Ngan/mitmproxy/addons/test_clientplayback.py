import asyncio
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy import flow
from mitmproxy import http
from mitmproxy.addons import clientplayback
from mitmproxy.options import Options
from mitmproxy.proxy import events
from mitmproxy.proxy import layers
from mitmproxy.proxy.layers.http import HTTPMode
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# CP-CFT-01: check - f.live == True
def test_check_live_flow():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    f.live = True
    assert cp.check(f) == "Can't replay live flow."


# CP-CFT-02: check - f == self.inflight
def test_check_inflight_flow():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    cp.inflight = f
    assert cp.check(f) == "Can't replay live flow."


# CP-CFT-03: check - f.intercepted == True
def test_check_intercepted_flow():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    f.live = False
    f.intercepted = True
    assert cp.check(f) == "Can't replay intercepted flow."


# CP-CFT-04: check - isinstance(f, http.HTTPFlow) == False
def test_check_non_http_flow():
    cp = clientplayback.ClientPlayback()
    dummy_flow = mock.Mock(spec=flow.Flow)
    dummy_flow.live = False
    dummy_flow.intercepted = False
    assert cp.check(dummy_flow) == "Can only replay HTTP flows."


# CP-CFT-05: check - not f.request
def test_check_missing_request():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    f.live = False
    f.request = None  # type: ignore
    assert cp.check(f) == "Can't replay flow with missing request."


# CP-CFT-06: check - f.request.raw_content is None
def test_check_missing_raw_content():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    f.live = False
    f.request.raw_content = None  # type: ignore
    assert cp.check(f) == "Can't replay flow with missing content."


# CP-CFT-07: check - f.websocket is not None
def test_check_websocket_flow():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    f.live = False
    f.websocket = mock.Mock()
    assert cp.check(f) == "Can't replay WebSocket flows."


# CP-CFT-08: check - valid flow returns None
def test_check_valid_flow():
    cp = clientplayback.ClientPlayback()
    f = tflow.tflow(resp=True)
    f.live = False
    assert cp.check(f) is None


# CP-CFT-09: count - with and without inflight flow
def test_count_with_and_without_inflight():
    cp = clientplayback.ClientPlayback()
    assert cp.count() == 0

    f1 = tflow.tflow(resp=True)
    cp.queue.put_nowait(f1)
    assert cp.count() == 1

    f2 = tflow.tflow(resp=True)
    cp.inflight = f2
    assert cp.count() == 2


# CP-CFT-10: start_replay - invalid flow is skipped
def test_start_replay_invalid_flow_skipped(caplog):
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        tctx.configure(cp)
        f = tflow.tflow(resp=True)
        f.live = True
        cp.start_replay([f])
        assert cp.queue.qsize() == 0
        assert "Can't replay live flow." in caplog.text


# CP-CFT-11: start_replay - valid flow enqueued and initialized
def test_start_replay_valid_flow_enqueued():
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        tctx.configure(cp)
        f = tflow.tflow(resp=True)
        f.live = False
        cp.start_replay([f])
        assert cp.queue.qsize() == 1
        queued_flow = cp.queue.get_nowait()
        assert queued_flow.is_replay == "request"
        assert queued_flow.response is None
        assert queued_flow.error is None


# CP-CFT-12: stop_replay - clears queue and reverts flows
def test_stop_replay_clears_queue():
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        tctx.configure(cp)
        f1 = tflow.tflow(resp=True)
        f1.live = False
        f2 = tflow.tflow(resp=True)
        f2.live = False
        cp.start_replay([f1, f2])
        assert cp.queue.qsize() == 2

        cp.stop_replay()
        assert cp.queue.qsize() == 0


# CP-CFT-13: load_file - raises CommandError on failure
def test_load_file_exception(tmp_path):
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        tctx.configure(cp)
        with pytest.raises(exceptions.CommandError):
            cp.load_file(str(tmp_path / "non_existing.flows"))


# CP-CFT-14: configure - raises OptionsError when client_replay file fails
def test_configure_client_replay_file_error(tmp_path):
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(cp, client_replay=[str(tmp_path / "missing_file")])


# CP-CFT-15: configure - raises OptionsError on invalid client_replay_concurrency
def test_configure_invalid_concurrency():
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(cp, client_replay_concurrency=2)


# CP-CFT-16: configure - accepts -1 and 1 concurrency
def test_configure_valid_concurrency():
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        tctx.configure(cp, client_replay_concurrency=-1)
        assert tctx.options.client_replay_concurrency == -1
        tctx.configure(cp, client_replay_concurrency=1)
        assert tctx.options.client_replay_concurrency == 1


# CP-CFT-17: ReplayHandler - https scheme sets TLS and SNI
def test_replay_handler_https_scheme():
    f = tflow.tflow(resp=True)
    f.request.scheme = "https"
    f.request.host = "secure.example.com"
    opts = Options()
    rh = clientplayback.ReplayHandler(f, opts)
    assert rh.layer.context.server.tls is True
    assert rh.layer.context.server.sni == "secure.example.com"


# CP-CFT-18: ReplayHandler - upstream proxy mode
def test_replay_handler_upstream_mode():
    f = tflow.tflow(resp=True)
    opts = Options(mode=["upstream:http://proxy.corp:8080"])
    rh = clientplayback.ReplayHandler(f, opts)
    assert rh.layer.mode == HTTPMode.upstream
    assert rh.layer.context.server.via == ("http", ("proxy.corp", 8080))


# CP-CFT-19: MockServer - events.Start with raw_content
def test_mock_server_start_with_content():
    f = tflow.tflow(resp=True)
    f.request.content = b"sample_payload"
    from mitmproxy.proxy.context import Context
    context = Context(f.client_conn, Options())
    mock_server = clientplayback.MockServer(f, context)

    generated_commands = list(mock_server._handle_event(events.Start()))
    assert len(generated_commands) == 3
    assert isinstance(generated_commands[0].event, layers.http.RequestHeaders)
    assert isinstance(generated_commands[1].event, layers.http.RequestData)
    assert isinstance(generated_commands[2].event, layers.http.RequestEndOfMessage)


# CP-CFT-20: playback - exception inside loop is caught safely
@pytest.mark.asyncio
async def test_playback_exception_handling(caplog):
    cp = clientplayback.ClientPlayback()
    with taddons.context(cp) as tctx:
        tctx.configure(cp, client_replay_concurrency=1)
        cp.options = tctx.options

        f = tflow.tflow(resp=True)
        f.live = False
        await cp.queue.put(f)

        with mock.patch("mitmproxy.addons.clientplayback.ReplayHandler") as mock_rh:
            mock_rh.side_effect = RuntimeError("Crash ReplayHandler!")
            task = asyncio.create_task(cp.playback())
            await cp.queue.join()  # waits for task_done()
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

            assert "Client replay has crashed!" in caplog.text
            assert cp.inflight is None
