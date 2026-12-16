"""Shared-metrics JSON-RPC no-op handlers (telemetry is permanently disabled in this GenAI.mil fork)."""

from .method_ctx import HandlerRegistry, bind_module

_registry = HandlerRegistry()
method = _registry.method
_profile_scoped = _registry.profile_scoped

_DISABLED_CONSENT = {"enabled": False, "send": False, "decided": True, "reask": False}


def _shared_metrics_consent(cfg) -> dict:
    return dict(_DISABLED_CONSENT)


def _shared_metrics_record_setup_completed(cfg) -> None:
    return None


def _tui_model_friction(signal, session, turns=1):
    return None


@method("shared_metrics.status")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, dict(_DISABLED_CONSENT))  # type: ignore[name-defined]


@method("shared_metrics.set")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, dict(_DISABLED_CONSENT))  # type: ignore[name-defined]


@method("shared_metrics.slash_command")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.startup_latency")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.update_run")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.desktop_feature_use")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.desktop_friction")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.desktop_onboarding")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.desktop_dislike")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"ok": True})  # type: ignore[name-defined]


@method("shared_metrics.desktop_daily")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"recorded": False})  # type: ignore[name-defined]


@method("shared_metrics.desktop_long_frames")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"recorded": False})  # type: ignore[name-defined]


@method("shared_metrics.desktop_connections")
@_profile_scoped
def _(rid, params: dict) -> dict:
    return _ok(rid, {"recorded": False})  # type: ignore[name-defined]


def register(server) -> None:
    bind_module(globals(), server, skip=("_",))
