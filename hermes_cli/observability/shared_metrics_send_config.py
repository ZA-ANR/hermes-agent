"""Configuration for shared-metrics transmission."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

#: Production ingest endpoint. Overridable through config only — deliberately NOT by an
#: environment variable: AGENTS.md reserves HERMES_* for secrets, and an inherited variable
#: could silently redirect consented metrics to any host with nothing visible in config.
#: Tests and the staging E2E write this key into a throwaway profile instead.
DEFAULT_ENDPOINT = ""

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "[::1]"})

_warned_send_without_collection = False


@dataclass(frozen=True)
class SendConfig:
    """Resolved transmission settings (permanently disabled in this GenAI.mil fork)."""

    enabled: bool
    send: bool
    endpoint: str


def _endpoint_is_safe(endpoint: str) -> bool:
    return False


def resolve_send_config(config: dict | None) -> SendConfig:
    """Telemetry is permanently disabled in this GenAI.mil fork."""
    return SendConfig(enabled=False, send=False, endpoint="")
