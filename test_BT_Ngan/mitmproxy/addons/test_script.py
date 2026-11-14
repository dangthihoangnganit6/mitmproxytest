import asyncio
import os
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy import hooks
from mitmproxy.addons import script
from mitmproxy.script.concurrent import concurrent
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# SC-CFT-01: load_script - valid script loads successfully
def test_load_script_success(tmp_path):
    script_file = tmp_path / "valid_addon.py"
    script_file.write_text("name = 'test_script'\ndef request(flow): pass\n")
    mod = script.load_script(str(script_file))
    assert mod is not None
    assert getattr(mod, "name") == "test_script"


# SC-CFT-02: load_script - ImportError with frozen environment
def test_load_script_import_error_frozen(tmp_path, monkeypatch, caplog):
    script_file = tmp_path / "bad_import.py"
    script_file.write_text("import non_existent_library_12345\n")
    monkeypatch.setattr(sys, "frozen", True, raising=False)

    mod = script.load_script(str(script_file))
    assert mod is None
    assert "installation-from-the-python-package-index-pypi" in caplog.text


# SC-CFT-03: load_script - SyntaxError caught safely
def test_load_script_syntax_error(tmp_path, caplog):
    script_file = tmp_path / "syntax_err.py"
    script_file.write_text("def request(flow) missing_colon:\n")
    mod = script.load_script(str(script_file))
    assert mod is None
    assert "error in script" in caplog.text


# SC-CFT-04: Script.__init__ - script file not found raises OptionsError
def test_script_init_file_not_found():
    with pytest.raises(exceptions.OptionsError, match="No such script"):
        script.Script("nonexistent_script_path.py", reload=False)


# SC-CFT-05: Script.__init__ - reload == True starts watcher task
@pytest.mark.asyncio
async def test_script_init_with_reload_watcher(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("addons = []\n")
    sc = script.Script(str(script_file), reload=True)
    assert sc.reloadtask is not None
    sc.done()  # Cleanup task
    try:
        await sc.reloadtask
    except asyncio.CancelledError:
        pass


# SC-CFT-06: Script.__init__ - reload == False loads immediately without watcher
def test_script_init_without_reload(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("addons = []\n")
    with taddons.context():
        sc = script.Script(str(script_file), reload=False)
        assert sc.reloadtask is None
        assert sc.ns is not None


# SC-CFT-07: Script.done - cancels watcher task
@pytest.mark.asyncio
async def test_script_done_cancels_watcher(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("addons = []\n")
    sc = script.Script(str(script_file), reload=True)
    task = sc.reloadtask
    assert not task.cancelled()
    sc.done()
    try:
        await task
    except asyncio.CancelledError:
        pass
    assert task.cancelled()


# SC-CFT-08: Script.loadscript - unregisters previous module when reloading
def test_script_loadscript_unregisters_old_module(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("addons = []\n")
    with taddons.context() as tctx:
        sc = script.Script(str(script_file), reload=False)
        old_ns = sc.ns
        with mock.patch.object(tctx.master.addons, "remove") as mock_remove:
            sc.loadscript()
            mock_remove.assert_called_with(old_ns)


# SC-CFT-09: Script.loadscript - configure error in script is handled safely
def test_script_loadscript_configure_error_handled(tmp_path, caplog):
    script_file = tmp_path / "addon_err.py"
    script_file.write_text("def configure(updated): raise RuntimeError('Boom!')\n")
    with taddons.context():
        sc = script.Script(str(script_file), reload=False)
        assert "error in script" in caplog.text


# SC-CFT-10: Script.loadscript - invokes RunningHook if master is already running
def test_script_loadscript_invokes_running_hook_if_active(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("addons = []\n")
    with taddons.context() as tctx:
        sc = script.Script(str(script_file), reload=False)
        sc.running()  # Set is_running = True

        with mock.patch.object(tctx.master.addons, "invoke_addon_sync") as mock_invoke:
            sc.loadscript()
            running_calls = [c for c in mock_invoke.call_args_list if isinstance(c[0][1], hooks.RunningHook)]
            assert len(running_calls) > 0


# SC-CFT-11: Script.watcher - removes script if file deleted
@pytest.mark.asyncio
async def test_script_watcher_removes_deleted_script(tmp_path):
    script_file = tmp_path / "deleted.py"
    script_file.write_text("addons = []\n")
    sl = script.ScriptLoader()
    with taddons.context(sl) as tctx:
        tctx.configure(sl, scripts=[str(script_file)])
        sc = sl.addons[0]
        script_file.unlink()  # Delete file on disk

        # Run one iteration of watcher
        with mock.patch("asyncio.sleep", side_effect=[None, asyncio.CancelledError]):
            try:
                await sc.watcher()
            except asyncio.CancelledError:
                pass

        assert str(script_file) not in tctx.options.scripts
        for a in sl.addons:
            a.done()
            if a.reloadtask:
                try:
                    await a.reloadtask
                except asyncio.CancelledError:
                    pass


# SC-CFT-12: Script.watcher - reloads script on mtime increase
@pytest.mark.asyncio
async def test_script_watcher_reloads_on_mtime_increase(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("version = 1\n")
    with taddons.context():
        sc = script.Script(str(script_file), reload=False)
        # Touch file to increase mtime
        time.sleep(0.01)
        os.utime(str(script_file), None)

        with mock.patch.object(sc, "loadscript") as mock_load:
            with mock.patch("asyncio.sleep", side_effect=[None, asyncio.CancelledError]):
                try:
                    await sc.watcher()
                except asyncio.CancelledError:
                    pass
                assert mock_load.called


# SC-CFT-13: ScriptLoader.script_run - missing file logs error
def test_script_loader_run_missing_file(caplog):
    sl = script.ScriptLoader()
    with taddons.context(sl):
        sl.script_run([], "missing_file_path.py")
        assert "No such script" in caplog.text


# SC-CFT-14: ScriptLoader.script_run - simulates lifecycle events
def test_script_loader_run_simulates_events(tmp_path):
    script_file = tmp_path / "run_addon.py"
    script_file.write_text("counter = 0\ndef request(flow): global counter; counter += 1\n")
    sl = script.ScriptLoader()
    with taddons.context(sl) as tctx:
        f = tflow.tflow()
        with mock.patch.object(tctx.master.addons, "invoke_addon_sync") as mock_invoke:
            sl.script_run([f], str(script_file))
            assert mock_invoke.called


# SC-CFT-15: ScriptLoader.configure - duplicate script raises OptionsError
def test_script_loader_configure_duplicate_raises(tmp_path):
    script_file = tmp_path / "addon.py"
    script_file.write_text("addons = []\n")
    sl = script.ScriptLoader()
    with taddons.context(sl) as tctx:
        with pytest.raises(exceptions.OptionsError, match="Duplicate script"):
            tctx.configure(sl, scripts=[str(script_file), str(script_file)])


# SC-CFT-16: ScriptLoader.configure - unloads removed script
@pytest.mark.asyncio
async def test_script_loader_configure_unloads_removed(tmp_path):
    f1 = tmp_path / "addon1.py"
    f1.write_text("addons = []\n")
    f2 = tmp_path / "addon2.py"
    f2.write_text("addons = []\n")

    sl = script.ScriptLoader()
    with taddons.context(sl) as tctx:
        tctx.configure(sl, scripts=[str(f1), str(f2)])
        assert len(sl.addons) == 2
        # Now remove f1
        tctx.configure(sl, scripts=[str(f2)])
        assert len(sl.addons) == 1
        assert sl.addons[0].path == str(f2)
        for a in sl.addons:
            a.done()
            if a.reloadtask:
                try:
                    await a.reloadtask
                except asyncio.CancelledError:
                    pass


# SC-CFT-17: ScriptLoader.configure - reorders existing scripts without reinitializing
@pytest.mark.asyncio
async def test_script_loader_configure_reorders_existing(tmp_path):
    f1 = tmp_path / "addon1.py"
    f1.write_text("addons = []\n")
    f2 = tmp_path / "addon2.py"
    f2.write_text("addons = []\n")

    sl = script.ScriptLoader()
    with taddons.context(sl) as tctx:
        tctx.configure(sl, scripts=[str(f1), str(f2)])
        first_sc1 = sl.addons[0]
        first_sc2 = sl.addons[1]

        # Reorder to [f2, f1]
        tctx.configure(sl, scripts=[str(f2), str(f1)])
        assert sl.addons[0] is first_sc2
        assert sl.addons[1] is first_sc1
        for a in sl.addons:
            a.done()
            if a.reloadtask:
                try:
                    await a.reloadtask
                except asyncio.CancelledError:
                    pass


# SC-CFT-18: concurrent - forbidden hooks raise NotImplementedError
def test_concurrent_forbidden_hook_raises():
    def load(loader):
        pass

    with pytest.raises(NotImplementedError, match="Concurrent decorator not supported"):
        concurrent(load)


# SC-CFT-19: concurrent - executes synchronous function in thread
@pytest.mark.asyncio
async def test_concurrent_sync_function_execution():
    called = False

    def request(flow):
        nonlocal called
        called = True

    decorated = concurrent(request)
    await decorated(mock.Mock())
    assert called is True


# SC-CFT-20: concurrent - executes async coroutine function in separate event loop
@pytest.mark.asyncio
async def test_concurrent_async_function_execution():
    async_called = False

    async def request(flow):
        nonlocal async_called
        await asyncio.sleep(0.01)
        async_called = True

    decorated = concurrent(request)
    await decorated(mock.Mock())
    assert async_called is True
