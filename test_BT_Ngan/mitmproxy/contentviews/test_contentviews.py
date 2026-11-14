import json
from unittest import mock

import pytest

from mitmproxy import dns
from mitmproxy.contentviews import Metadata
from mitmproxy.contentviews._view_dns import dns as dns_view
from mitmproxy.contentviews._view_json import json_view
from mitmproxy.contentviews._view_multipart import multipart as multipart_view
from mitmproxy.contentviews._view_urlencoded import urlencoded as urlencoded_view
from mitmproxy.contentviews._view_xml_html import xml_html as xml_html_view
from mitmproxy.test import tflow


# CV-CFT-01: JSON render_priority - empty data returns 0
def test_json_render_priority_empty_data():
    meta = Metadata(content_type="application/json")
    assert json_view.render_priority(b"", meta) == 0


# CV-CFT-02: JSON render_priority - standard application/json returns 1
def test_json_render_priority_standard_content_type():
    meta = Metadata(content_type="application/json")
    assert json_view.render_priority(b'{"key": "value"}', meta) == 1


# CV-CFT-03: JSON render_priority - structured syntax suffix (application/*+json)
def test_json_render_priority_structured_suffix():
    meta = Metadata(content_type="application/problem+json")
    assert json_view.render_priority(b'{"err": "code"}', meta) == 1


# CV-CFT-04: JSON render_priority - unmatched content-type returns 0
def test_json_render_priority_unmatched():
    meta = Metadata(content_type="text/plain")
    assert json_view.render_priority(b'{"key": "value"}', meta) == 0


# CV-CFT-05: JSON prettify - valid data formatted with 4-space indent
def test_json_prettify_valid():
    data = b'{"msg": "hello", "code": 200}'
    out = json_view.prettify(data, Metadata())
    parsed = json.loads(out)
    assert parsed["msg"] == "hello"
    assert "    " in out  # 4-space indentation


# CV-CFT-06: JSON prettify - invalid data raises JSONDecodeError
def test_json_prettify_invalid_raises():
    with pytest.raises(json.JSONDecodeError):
        json_view.prettify(b"invalid { json", Metadata())


# CV-CFT-07: XML render_priority - empty data returns 0
def test_xml_render_priority_empty():
    meta = Metadata(content_type="text/xml")
    assert xml_html_view.render_priority(b"", meta) == 0


# CV-CFT-08: XML render_priority - text/xml or text/html returns 1
def test_xml_render_priority_content_type():
    meta = Metadata(content_type="text/xml")
    assert xml_html_view.render_priority(b"<tag/>", meta) == 1
    meta_html = Metadata(content_type="text/html")
    assert xml_html_view.render_priority(b"<html></html>", meta_html) == 1


# CV-CFT-09: XML render_priority - heuristic is_xml returns 0.4
def test_xml_render_priority_heuristic_xml():
    meta = Metadata(content_type=None)
    data = b"<?xml version='1.0'?><users><user>Alice</user></users>"
    assert xml_html_view.render_priority(data, meta) == 0.4


# CV-CFT-10: XML prettify - from http_message text
def test_xml_prettify_from_http_message():
    f = tflow.tflow(resp=True)
    f.response.text = "<root><item>val</item></root>"
    meta = Metadata(http_message=f.response)
    out = xml_html_view.prettify(b"", meta)
    assert "<root>" in out
    assert "<item>" in out


# CV-CFT-11: XML prettify - from raw bytes
def test_xml_prettify_from_raw_bytes():
    data = b"<div><span>text</span></div>"
    out = xml_html_view.prettify(data, Metadata())
    assert "<div>" in out
    assert "<span>" in out


# CV-CFT-12: URLEncoded render_priority - match returns 1.0
def test_urlencoded_render_priority_match():
    meta = Metadata(content_type="application/x-www-form-urlencoded")
    assert urlencoded_view.render_priority(b"a=1&b=2", meta) == 1.0


# CV-CFT-13: URLEncoded render_priority - empty data returns 0.0
def test_urlencoded_render_priority_empty_data():
    meta = Metadata(content_type="application/x-www-form-urlencoded")
    assert urlencoded_view.render_priority(b"", meta) == 0.0


# CV-CFT-14: URLEncoded prettify - handles repeated keys
def test_urlencoded_prettify_repeated_keys():
    data = b"k=val1&k=val2&single=item"
    out = urlencoded_view.prettify(data, Metadata())
    assert "val1" in out
    assert "val2" in out
    assert "single" in out


# CV-CFT-15: Multipart render_priority - match returns 1.0
def test_multipart_render_priority_match():
    meta = Metadata(content_type="multipart/form-data")
    assert multipart_view.render_priority(b"boundary_data", meta) == 1.0


# CV-CFT-16: Multipart prettify - missing http_message raises ValueError
def test_multipart_prettify_missing_http_message():
    with pytest.raises(ValueError, match="Not an HTTP message"):
        multipart_view.prettify(b"sample_data", Metadata(http_message=None))


# CV-CFT-17: Multipart prettify - valid decode
def test_multipart_prettify_valid():
    boundary = "---------------------------974767299852498929531610575"
    content = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="field1"\r\n\r\n'
        "value1\r\n"
        f"--{boundary}--\r\n"
    ).encode()

    f = tflow.tflow()
    f.request.headers["content-type"] = f"multipart/form-data; boundary={boundary}"
    meta = Metadata(http_message=f.request)

    out = multipart_view.prettify(content, meta)
    assert "field1" in out
    assert "value1" in out


# CV-CFT-18: DNS render_priority - content_type application/dns-message
def test_dns_render_priority_content_type():
    meta = Metadata(content_type="application/dns-message")
    assert dns_view.render_priority(b"data", meta) == 1.0


# CV-CFT-19: DNS render_priority - port 53 / 5353
def test_dns_render_priority_dns_port():
    f = tflow.tflow()
    f.server_conn = mock.Mock()
    f.server_conn.address = ("8.8.8.8", 53)
    meta = Metadata(flow=f)
    assert dns_view.render_priority(b"data", meta) == 1.0


# CV-CFT-20: DNS prettify and reencode - TCP cuts length prefix vs UDP
def test_dns_prettify_and_reencode_tcp_vs_udp():
    dns_msg = dns.DNSMessage(
        id=123,
        query=True,
        op_code=dns.op_codes.QUERY,
        authoritative_answer=False,
        truncation=False,
        recursion_desired=True,
        recursion_available=False,
        reserved=0,
        response_code=dns.response_codes.NOERROR,
        questions=[dns.Question("example.com", dns.types.A, dns.classes.IN)],
        answers=[],
        authorities=[],
        additionals=[],
    )
    packed_udp = dns_msg.packed
    # For TCP, prefix with 2-byte big-endian length
    packed_tcp = len(packed_udp).to_bytes(2, "big") + packed_udp

    meta_tcp = Metadata(tcp_message=mock.Mock())
    out_tcp = dns_view.prettify(packed_tcp, meta_tcp)
    assert "example.com" in out_tcp

    reencoded_tcp = dns_view.reencode(out_tcp, meta_tcp)
    assert len(reencoded_tcp) == len(packed_tcp)

    # For UDP, no prefix
    meta_udp = Metadata()
    out_udp = dns_view.prettify(packed_udp, meta_udp)
    assert "example.com" in out_udp
    reencoded_udp = dns_view.reencode(out_udp, meta_udp)
    assert len(reencoded_udp) == len(packed_udp)
