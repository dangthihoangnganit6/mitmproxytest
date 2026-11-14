import io
import pytest

from mitmproxy import flowfilter
from mitmproxy.contrib import imghdr
from mitmproxy.utils import human
from mitmproxy.utils import spec
from mitmproxy.utils import strutils


# UT-CFT-01: always_bytes - valid types
def test_always_bytes_valid_types():
    assert strutils.always_bytes(None) is None
    assert strutils.always_bytes(b"hello") == b"hello"
    assert strutils.always_bytes("hello") == b"hello"


# UT-CFT-02: always_bytes - invalid type raises TypeError
def test_always_bytes_invalid_type_raises():
    with pytest.raises(TypeError, match="Expected str or bytes"):
        strutils.always_bytes(12345)


# UT-CFT-03: always_str - valid types
def test_always_str_valid_types():
    assert strutils.always_str(None) is None
    assert strutils.always_str("hello") == "hello"
    assert strutils.always_str(b"hello") == "hello"


# UT-CFT-04: always_str - invalid type raises TypeError
def test_always_str_invalid_type_raises():
    with pytest.raises(TypeError, match="Expected str or bytes"):
        strutils.always_str(["not", "str"])


# UT-CFT-05: escape_control_characters - keep_spacing True vs False
def test_escape_control_characters_keep_spacing():
    raw = "line1\tvalue\n\x00\x01line2"
    with_spacing = strutils.escape_control_characters(raw, keep_spacing=True)
    assert "\t" in with_spacing
    assert "\n" in with_spacing
    assert ".." in with_spacing  # \x00\x01 replaced by ..

    no_spacing = strutils.escape_control_characters(raw, keep_spacing=False)
    assert "\t" not in no_spacing
    assert "\n" not in no_spacing


# UT-CFT-06: escape_control_characters - invalid type raises ValueError
def test_escape_control_characters_invalid_type():
    with pytest.raises(ValueError, match="text type must be unicode"):
        strutils.escape_control_characters(b"bytes_input")


# UT-CFT-07: bytes_to_escaped_str - invalid type raises ValueError
def test_bytes_to_escaped_str_invalid_type():
    with pytest.raises(ValueError, match="data must be bytes"):
        strutils.bytes_to_escaped_str("not_bytes")


# UT-CFT-08: bytes_to_escaped_str - single quotes handling
def test_bytes_to_escaped_str_single_quotes():
    raw = b"it's a test"
    res1 = strutils.bytes_to_escaped_str(raw, escape_single_quotes=False)
    assert res1 == "it's a test"

    res2 = strutils.bytes_to_escaped_str(raw, escape_single_quotes=True)
    assert res2 == "it\\'s a test"


# UT-CFT-09: escaped_str_to_bytes - unescaping
def test_escaped_str_to_bytes():
    assert strutils.escaped_str_to_bytes(r"\x41\x42") == b"AB"
    with pytest.raises(ValueError, match="data must be str"):
        strutils.escaped_str_to_bytes(12345)


# UT-CFT-10: is_mostly_bin - empty data returns False
def test_is_mostly_bin_empty():
    assert strutils.is_mostly_bin(b"") is False


# UT-CFT-11: is_mostly_bin - binary data returns True
def test_is_mostly_bin_binary_data():
    bin_data = b"\x00\x01\x02\x03\x04\x05\x06\x07\x08"
    assert strutils.is_mostly_bin(bin_data) is True
    ascii_data = b"Hello world, this is a plain ASCII text."
    assert strutils.is_mostly_bin(ascii_data) is False


# UT-CFT-12: pretty_size - size under 1KB
def test_pretty_size_under_1kb():
    assert human.pretty_size(0) == "0b"
    assert human.pretty_size(512) == "512b"


# UT-CFT-13: pretty_size - units scaling
def test_pretty_size_units():
    assert human.pretty_size(1536) == "1.5k"
    assert human.pretty_size(150 * 1024) == "150k"
    assert human.pretty_size(10 * 1024 * 1024) == "10.0m"


# UT-CFT-14: parse_size - None returns None
def test_parse_size_none():
    assert human.parse_size(None) is None


# UT-CFT-15: parse_size - numeric string and suffixes
def test_parse_size_suffixes():
    assert human.parse_size("1024") == 1024
    assert human.parse_size("2k") == 2048
    assert human.parse_size("5m") == 5 * 1024 * 1024
    assert human.parse_size("1g") == 1024 * 1024 * 1024


# UT-CFT-16: parse_size - invalid string raises ValueError
def test_parse_size_invalid_raises():
    with pytest.raises(ValueError, match="Invalid size specification"):
        human.parse_size("not_a_size")


# UT-CFT-17: pretty_duration - None returns empty string
def test_pretty_duration_none():
    assert human.pretty_duration(None) == ""


# UT-CFT-18: pretty_duration - ranges formatting
def test_pretty_duration_ranges():
    assert human.pretty_duration(120.0) == "120s"
    assert human.pretty_duration(15.5) == "15.5s"
    assert human.pretty_duration(1.23) == "1.23s"
    assert human.pretty_duration(0.05) == "50ms"


# UT-CFT-19: parse_spec - two parts format
def test_parse_spec_two_parts():
    flt, subj, repl = spec.parse_spec(":old_val:new_val")
    assert flt == flowfilter.match_all
    assert subj == "old_val"
    assert repl == "new_val"


# UT-CFT-20: parse_spec - three parts with flow filter
def test_parse_spec_three_parts():
    flt, subj, repl = spec.parse_spec(":~q:old_val:new_val")
    assert callable(flt)
    assert subj == "old_val"
    assert repl == "new_val"


# UT-CFT-21: parse_spec - invalid parts count raises ValueError
def test_parse_spec_invalid_parts_raises():
    with pytest.raises(ValueError, match="Invalid number of parameters"):
        spec.parse_spec(":single_parameter")


# UT-CFT-22: imghdr.what - detects standard image types
def test_imghdr_known_formats():
    # JPEG magic
    jpeg_data = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01" + b"\x00" * 20
    assert imghdr.what(None, h=jpeg_data) == "jpeg"

    # PNG magic
    png_data = b"\211PNG\r\n\032\n" + b"\x00" * 24
    assert imghdr.what(None, h=png_data) == "png"

    # GIF magic
    gif_data = b"GIF89a" + b"\x00" * 26
    assert imghdr.what(None, h=gif_data) == "gif"

    # WEBP magic
    webp_data = b"RIFF____WEBP" + b"\x00" * 20
    assert imghdr.what(None, h=webp_data) == "webp"


# UT-CFT-23: imghdr.what - unknown format returns None
def test_imghdr_unknown_format():
    unknown_data = b"SOME_RANDOM_TEXT_DATA_THAT_IS_NOT_AN_IMAGE"
    assert imghdr.what(None, h=unknown_data) is None
