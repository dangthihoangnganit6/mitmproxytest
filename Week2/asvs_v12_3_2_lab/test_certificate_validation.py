"""End-to-end certificate validation checks against the running Docker lab."""

import os
import subprocess
from pathlib import Path

import pytest


LAB_DIR = Path(__file__).resolve().parent
DOCKER = os.environ.get("ASVS_DOCKER", "docker")


@pytest.mark.parametrize(
    ("host", "proxy", "expected_status", "expected_body"),
    [
        pytest.param("valid.test", "proxy", 200, "Directory listing for /", id="SEC-C01-valid"),
        pytest.param("selfsigned.test", "proxy", 502, "self-signed certificate", id="SEC-C02-selfsigned"),
        pytest.param("expired.test", "proxy", 502, "certificate has expired", id="SEC-C03-expired"),
        pytest.param("wronghost.test", "proxy", 502, "hostname mismatch", id="SEC-C04-wronghost"),
        pytest.param("selfsigned.test", "proxy-insecure", 200, "Directory listing for /", id="SEC-C05-insecure-control"),
    ],
)
def test_upstream_certificate(host, proxy, expected_status, expected_body):
    """Check the final HTTP status and response, not CONNECT status or curl exit alone."""
    command = [
        DOCKER, "compose", "-f", str(LAB_DIR / "compose.yaml"),
        "exec", "-T", "client", "curl", "--silent", "--show-error",
        "--noproxy", "invalid.test", "--max-time", "20",
        "--proxy", f"http://{proxy}:8080",
        "--cacert", "/state/mitmproxy-ca-cert.pem",
        "--write-out", "\nASVS_HTTP_STATUS=%{http_code}", f"https://{host}/",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=35)
    except (OSError, subprocess.TimeoutExpired) as exc:
        pytest.fail(f"Docker/curl could not run: {exc}")

    assert result.returncode == 0, (
        f"curl or Docker failed: exit={result.returncode}\n{result.stderr}\n{result.stdout}"
    )
    body, separator, status = result.stdout.rpartition("\nASVS_HTTP_STATUS=")
    assert separator, f"Missing final HTTP status: {result.stdout!r}"
    assert status.strip() == str(expected_status), (
        f"{host} via {proxy}: expected HTTP {expected_status}, got {status!r}\n{body}"
    )
    assert expected_body.lower() in body.lower(), (
        f"{host} via {proxy}: expected {expected_body!r} in response body:\n{body}"
    )
