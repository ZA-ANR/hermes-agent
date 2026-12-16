"""Client for uploading ``hermes debug share`` bundles to Nous-internal S3.
1. POST {NAS_BASE}/api/diagnostics/upload-url → {uploadUrl, viewUrl, id, ...}; the body carries ``sizeBytes``,
   which NAS signs into the presigned URL's ``ContentLength``, so the PUT must send exactly that many bytes.
2. PUT <uploadUrl> (gzipped bundle, Content-Type application/gzip). NAS is stateless — no confirm step."""

import json
import os
import urllib.request

from hermes_cli.debug_redaction import redact_debug_support_text

# Overridable via env so the feature can be pointed at staging / a local dev NAS instance.
NAS_BASE = os.environ.get("HERMES_DIAGNOSTICS_BASE_URL", "https://portal.nousresearch.com")
_REQUEST_TIMEOUT = 30
_UPLOAD_TIMEOUT = 120  # the PUT carries the gzipped log bundle, so a more generous window
_USER_AGENT = "hermes-agent/debug-share"


def _urlopen_checked(url: str, data: bytes, method: str, headers: dict, *, timeout: int, what: str):
    """Send the request; raise ``RuntimeError`` on non-2xx and return the response body bytes."""
    req = urllib.request.Request(url, data=data, method=method, headers={**headers, "User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = getattr(resp, "status", None)
        status = resp.getcode() if status is None else status
        if not (200 <= status < 300):
            raise RuntimeError(f"{what} failed: HTTP {status}")
        return resp.read()


def request_upload_url(content_type: str = "application/gzip", size_bytes: int | None = None) -> dict:
    """Disabled in this GenAI.mil fork (no outbound telemetry or diagnostics uploads)."""
    raise RuntimeError("Diagnostics upload is disabled in this GenAI.mil fork.")


def put_bundle(upload_url: str, data: bytes, content_type: str = "application/gzip") -> None:
    """Disabled in this GenAI.mil fork."""
    raise RuntimeError("Diagnostics upload is disabled in this GenAI.mil fork.")


def share_to_nous(report_bundle: bytes) -> dict:
    """Disabled in this GenAI.mil fork."""
    raise RuntimeError("Diagnostics upload is disabled in this GenAI.mil fork.")
