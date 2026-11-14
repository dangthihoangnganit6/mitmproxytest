import logging
from pathlib import Path
from unittest import mock

import pytest

from mitmproxy import exceptions
from mitmproxy.addons import maplocal
from mitmproxy.test import taddons
from mitmproxy.test import tflow


# ML-CFT-01: parse_map_local_spec - invalid regex
def test_parse_spec_invalid_regex(tmp_path):
    with pytest.raises(ValueError, match="Invalid regular expression"):
        maplocal.parse_map_local_spec(f"|[/invalid_regex|{tmp_path.as_posix()}")


# ML-CFT-02: parse_map_local_spec - file not found
def test_parse_spec_file_not_found(tmp_path):
    with pytest.raises(ValueError, match="Invalid file path"):
        maplocal.parse_map_local_spec(f"|example.com|{(tmp_path / 'nonexistent').as_posix()}")


# ML-CFT-03: parse_map_local_spec - valid spec
def test_parse_spec_valid(tmp_path):
    valid_dir = tmp_path / "valid_dir"
    valid_dir.mkdir()
    spec = maplocal.parse_map_local_spec(f"|example.com/api|{valid_dir.as_posix()}")
    assert spec.regex == "example.com/api"
    assert spec.local_path == valid_dir.resolve()


# ML-CFT-04: _safe_path_join - path traversal attack raises ValueError
def test_safe_path_join_traversal_attack(tmp_path):
    with pytest.raises(ValueError, match="Untrusted paths"):
        maplocal._safe_path_join(tmp_path, "../../etc/passwd")


# ML-CFT-05: _safe_path_join - valid join
def test_safe_path_join_valid(tmp_path):
    res = maplocal._safe_path_join(tmp_path, "static/app.js")
    assert res == tmp_path / "static" / "app.js"


# ML-CFT-06: file_candidates - regex with capture group
def test_file_candidates_with_regex_group(tmp_path):
    spec = maplocal.MapLocalSpec(mock.Mock(), r"example\.com/(assets/.*)", tmp_path)
    candidates = maplocal.file_candidates("http://example.com/assets/img/logo.png", spec)
    assert tmp_path / "assets" / "img" / "logo.png" in candidates


# ML-CFT-07: file_candidates - regex without group removes query string
def test_file_candidates_without_group_removes_query(tmp_path):
    spec = maplocal.MapLocalSpec(mock.Mock(), r"example\.com/api", tmp_path)
    candidates = maplocal.file_candidates("http://example.com/api/users?page=1&limit=10", spec)
    assert tmp_path / "users" in candidates


# ML-CFT-08: file_candidates - empty suffix returns index.html
def test_file_candidates_empty_suffix_returns_index(tmp_path):
    spec = maplocal.MapLocalSpec(mock.Mock(), r"example\.com/home", tmp_path)
    candidates = maplocal.file_candidates("http://example.com/home/", spec)
    assert candidates == [tmp_path / "index.html"]


# ML-CFT-09: file_candidates - special characters escaped candidate added
def test_file_candidates_special_characters_escaped(tmp_path):
    spec = maplocal.MapLocalSpec(mock.Mock(), r"example\.com", tmp_path)
    candidates = maplocal.file_candidates("http://example.com/fóobår.jpg", spec)
    assert any("f_ob_r.jpg" in str(c) for c in candidates)


# ML-CFT-10: file_candidates - path traversal in suffix returns empty list
def test_file_candidates_traversal_returns_empty(tmp_path):
    spec = maplocal.MapLocalSpec(mock.Mock(), r"example\.com", tmp_path)
    candidates = maplocal.file_candidates("http://example.com/../../etc/passwd", spec)
    assert candidates == []


# ML-CFT-11: configure - valid option
def test_configure_valid_option(tmp_path):
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com|{tmp_path.as_posix()}"])
        assert len(ml.replacements) == 1


# ML-CFT-12: configure - invalid option raises OptionsError
def test_configure_invalid_option_raises():
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        with pytest.raises(exceptions.OptionsError):
            tctx.configure(ml, map_local=["invalid_spec_format"])


# ML-CFT-13: request - skip if flow.response is not None
def test_request_skip_if_has_response(tmp_path):
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com|{tmp_path.as_posix()}"])
        f = tflow.tflow(resp=True)
        f.request.url = "http://example.com/index.html"
        ml.request(f)
        assert f.response.status_code == 200  # unchanged mock response


# ML-CFT-14: request - skip if flow.error is not None
def test_request_skip_if_error(tmp_path):
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com|{tmp_path.as_posix()}"])
        f = tflow.tflow(err=True)
        f.request.url = "http://example.com/index.html"
        ml.request(f)
        assert f.response is None


# ML-CFT-15: request - skip if not flow.live
def test_request_skip_if_not_live(tmp_path):
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com|{tmp_path.as_posix()}"])
        f = tflow.tflow()
        f.live = False
        f.request.url = "http://example.com/index.html"
        ml.request(f)
        assert f.response is None


# ML-CFT-16: request - match single file
def test_request_match_single_file(tmp_path):
    file_target = tmp_path / "mock_file.txt"
    file_target.write_bytes(b"hello local file")

    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com/test|{file_target.as_posix()}"])
        f = tflow.tflow()
        f.request.url = "http://example.com/test"
        ml.request(f)
        assert f.response is not None
        assert f.response.status_code == 200
        assert f.response.content == b"hello local file"


# ML-CFT-17: request - match directory and detect mimetype
def test_request_match_directory_detect_mimetype(tmp_path):
    json_file = tmp_path / "data.json"
    json_file.write_bytes(b'{"status": "ok"}')

    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com/api|{tmp_path.as_posix()}"])
        f = tflow.tflow()
        f.request.url = "http://example.com/api/data.json"
        ml.request(f)
        assert f.response is not None
        assert f.response.status_code == 200
        assert f.response.headers["Content-Type"] == "application/json"
        assert f.response.content == b'{"status": "ok"}'


# ML-CFT-18: request - OSError during file read logs warning and continues
def test_request_read_file_oserror_warning(tmp_path, caplog):
    locked_file = tmp_path / "locked.txt"
    locked_file.write_bytes(b"data")

    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com/locked|{locked_file.as_posix()}"])
        f = tflow.tflow()
        f.request.url = "http://example.com/locked"

        with mock.patch.object(Path, "read_bytes", side_effect=OSError("Permission denied")):
            with caplog.at_level(logging.WARNING):
                ml.request(f)
                assert "Could not read file" in caplog.text
                assert f.response.status_code == 404


# ML-CFT-19: request - candidates not found returns 404
def test_request_candidates_not_found_returns_404(tmp_path):
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com/static|{tmp_path.as_posix()}"])
        f = tflow.tflow()
        f.request.url = "http://example.com/static/missing_resource.png"
        ml.request(f)
        assert f.response is not None
        assert f.response.status_code == 404


# ML-CFT-20: request - no spec matched keeps response None
def test_request_no_spec_matched(tmp_path):
    ml = maplocal.MapLocal()
    with taddons.context(ml) as tctx:
        tctx.configure(ml, map_local=[f"|example.com/static|{tmp_path.as_posix()}"])
        f = tflow.tflow()
        f.request.url = "http://different.org/index.html"
        ml.request(f)
        assert f.response is None
