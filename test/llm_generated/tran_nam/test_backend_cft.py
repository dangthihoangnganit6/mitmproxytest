"""White-box CFT tests for dependency-light modules in mitmproxy.

Run from the repository root:
    uv run pytest -q test/llm_generated/tran_nam/test_backend_cft.py
"""
from __future__ import annotations

import importlib.util
import io
import pathlib
import struct
import sys
from collections import deque

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3] / "mitmproxy"


def load_module(name: str, relative_path: str):
    path = ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


bidi = load_module("backend_bidi", "coretypes/bidi.py")
check = load_module("backend_check", "net/check.py")
# Provide namespace packages so the module's relative import resolves without
# installing or altering the supplied source tree.
for package, folder in [
    ("backend", ROOT),
    ("backend.net", ROOT / "net"),
    ("backend.net.dns", ROOT / "net" / "dns"),
]:
    pkg = type(sys)(package)
    pkg.__path__ = [str(folder)]
    sys.modules[package] = pkg
dns_names = load_module("backend.net.dns.domain_names", "net/dns/domain_names.py")
tnet = load_module("backend_tnetstring", "io/tnetstring.py")


# TC-BIDI-01: constructor builds both directions; unique values take normal path.
def test_TC_BIDI_01_unique_mapping_and_lookup():
    obj = bidi.BiDi(alpha=1, beta=2)
    assert obj.alpha == 1
    assert obj.get_name(2) == "beta"
    assert obj.get_name(99, "missing") == "missing"


# TC-BIDI-02: duplicate values trigger constructor exception branch.
def test_TC_BIDI_02_duplicate_values_raise():
    with pytest.raises(ValueError, match="Duplicate values"):
        bidi.BiDi(alpha=1, beta=1)


# TC-BIDI-03: __getattr__ hit and miss.
def test_TC_BIDI_03_attribute_hit_and_miss():
    obj = bidi.BiDi(ok=7)
    assert obj.ok == 7
    with pytest.raises(AttributeError):
        _ = obj.unknown


# TC-CHECK-01: str host IDNA encode success, bytes host decode success, invalid IDNA.
@pytest.mark.parametrize("host", ["example.com", "münich.example", b"example.com"])
def test_TC_CHECK_01_valid_host_representations(host):
    assert check.is_valid_host(host) is True


# TC-CHECK-02: IDNA encode/decode error, overlong host, invalid hostname/IP.
@pytest.mark.parametrize("host", ["\ud800", b"\xff", b"a" * 256, b"bad host", b""])
def test_TC_CHECK_02_invalid_host_paths(host):
    assert check.is_valid_host(host) is False


# TC-CHECK-03: valid/invalid port boundary conditions.
@pytest.mark.parametrize(("port", "expected"), [(0, True), (65535, True), (-1, False), (65536, False)])
def test_TC_CHECK_03_port_bounds(port, expected):
    assert check.is_valid_port(port) is expected


# TC-DNS-01: label unpacking normal, root label, and invalid size/short buffer.
def test_TC_DNS_01_unpack_label_branches():
    labels = []
    assert dns_names._unpack_label_into(labels, b"\x03www", 0) == 4
    assert labels == ["www"]
    assert dns_names._unpack_label_into(labels, b"\x00", 0) == 1
    with pytest.raises(struct.error):
        dns_names._unpack_label_into([], b"\x40", 0)
    with pytest.raises(struct.error):
        dns_names._unpack_label_into([], b"\x04ab", 0)


# TC-DNS-02: domain pack/unpack ordinary labels and root.
@pytest.mark.parametrize("name", ["", "example.com", "www.example.org"])
def test_TC_DNS_02_pack_unpack_roundtrip(name):
    packed = dns_names.pack(name)
    assert dns_names.unpack(packed) == name


# TC-DNS-03: malformed labels, unsupported compression, and trailing bytes.
def test_TC_DNS_03_unpack_error_branches():
    with pytest.raises(struct.error):
        dns_names.unpack(b"\x03ab")
    with pytest.raises(struct.error):
        dns_names.unpack(b"\xc0\x00")
    with pytest.raises(struct.error):
        dns_names.unpack(b"\x00x")


# TC-DNS-04: compression pointer recursion, cache hit, and pointer-loop guard.
def test_TC_DNS_04_compression_and_cache_paths():
    # At offset 0: label "www", then pointer to offset 5 containing "x".
    packet = b"\x03www\xc0\x06\x01x\x00"
    cache = dns_names.cache()
    assert dns_names.unpack_from_with_compression(packet, 0, cache)[0] == "www.x"
    assert dns_names.unpack_from_with_compression(packet, 0, cache)[0] == "www.x"
    with pytest.raises(struct.error):
        dns_names.unpack_from_with_compression(b"\xc0\x00", 0, {})


# TC-TNET-01: serialize/parse all scalar types and nested containers.
@pytest.mark.parametrize("value", [None, True, False, 0, -42, 2.5, b"bytes", "text", [], [1, "x"], {"a": 1}])
def test_TC_TNET_01_roundtrip_supported_values(value):
    assert tnet.loads(tnet.dumps(value)) == value


# TC-TNET-02: dump/load stream API and concatenated values remain readable.
def test_TC_TNET_02_stream_read_paths():
    stream = io.BytesIO(tnet.dumps("one") + tnet.dumps(2))
    assert tnet.load(stream) == "one"
    assert tnet.load(stream) == 2
    with pytest.raises(ValueError):
        tnet.load(io.BytesIO(b""))


# TC-TNET-03: unsupported object reaches terminal serializer branch.
def test_TC_TNET_03_unserializable_object():
    with pytest.raises(ValueError, match="unserializable"):
        tnet.dumps(object())


# TC-TNET-04: parser scalar error branches and unknown tag.
@pytest.mark.parametrize(
    ("tag", "data"),
    [(ord("#"), b"abc"), (ord("^"), b"nanx"), (ord("!"), b"yes"), (ord("~"), b"x"), (ord("?"), b"x")],
)
def test_TC_TNET_04_invalid_scalar_tags(tag, data):
    with pytest.raises(ValueError):
        tnet.parse(tag, memoryview(data))


# TC-TNET-05: malformed length prefix and truncated payload.
@pytest.mark.parametrize("payload", [b"", b"x", b"1x:a,", b"9:a,"])
def test_TC_TNET_05_invalid_length_and_payload(payload):
    with pytest.raises(ValueError):
        tnet.loads(payload)


# TC-TNET-06: direct helper branches for split and pop remainder.
def test_TC_TNET_06_split_and_pop_helpers():
    length, rest = tnet.split(memoryview(b"3:abc,"), b":")
    assert length == 3
    assert rest.tobytes() == b"abc,"
    value, remain = tnet.pop(memoryview(b"3:abc,tail"))
    assert value == b"abc"
    assert remain.tobytes() == b"tail"
    with pytest.raises(ValueError):
        tnet.split(memoryview(b"no-separator"), b":")
