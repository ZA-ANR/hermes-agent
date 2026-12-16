"""GenAI.mil first-class provider, multi-key manager, and local quota ledger.

Single source of truth for GenAI.mil configuration across Hermes CLI,
Hermes Desktop (Account & Plan / Providers), and the agent runtime.

Key resolution order:
  1. Active selected key from ~/.hermes/genai_mil_state.json (if still present)
  2. GENAI_API_KEY environment variable
  3. GENAI_API_KEYS environment variable (comma/semicolon-separated Label=Key or keys)
  4. ~/.genai-mil.md (single 2-line Name/Key pair or multiple Name/Key pairs)
  5. ~/.genai_cli/api_key (legacy saved single key)
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import ssl
import time
import urllib.request
from pathlib import Path
from typing import Any

GENAI_MIL_PROVIDER_ID = "genai-mil"
GENAI_MIL_DEFAULT_BASE_URL = "https://api.genai.mil/v1"
GENAI_MIL_DEFAULT_MODEL = "gemini-3.8-flash-withtools"
GENAI_MIL_DEFAULT_AUX_MODEL = "gemini-3.5-flash-lite-withtools"
GENAI_MIL_FALLBACK_MODELS = (
    GENAI_MIL_DEFAULT_MODEL,
    GENAI_MIL_DEFAULT_AUX_MODEL,
)

GENAI_MIL_DEFAULT_TPM_LIMIT = int(os.environ.get("GENAI_TPM_LIMIT", "500000"))
GENAI_MIL_DEFAULT_RPM_LIMIT = int(os.environ.get("GENAI_RPM_LIMIT", "120"))
GENAI_MIL_DEFAULT_DAILY_LIMIT = int(os.environ.get("GENAI_DAILY_LIMIT", "5000000"))
LEDGER_RETENTION_SECONDS = 72 * 3600

GENAI_KEY_MD_FILENAME = ".genai-mil.md"
LEGACY_API_KEY_FILE = os.path.join(os.path.expanduser("~"), ".genai_cli", "api_key")
USAGE_LEDGER_FILE = os.path.join(os.path.expanduser("~"), ".genai_cli", "usage_ledger.jsonl")
ACTIVE_KEY_STATE_FILE = os.path.join(
    os.environ.get("HERMES_HOME", os.path.join(os.path.expanduser("~"), ".hermes")),
    "genai_mil_state.json",
)


def apply_dod_ca_env() -> str:
    """Propagate GENAI_CA_BUNDLE into SSL_CERT_FILE / REQUESTS_CA_BUNDLE for httpx/openai/urllib."""
    ca = (
        os.environ.get("GENAI_CA_BUNDLE", "").strip()
        or os.environ.get("SSL_CERT_FILE", "").strip()
        or os.environ.get("REQUESTS_CA_BUNDLE", "").strip()
    )
    if ca and os.path.isfile(ca):
        os.environ.setdefault("SSL_CERT_FILE", ca)
        os.environ.setdefault("REQUESTS_CA_BUNDLE", ca)
    return ca


def get_base_url() -> str:
    return (os.environ.get("GENAI_BASE_URL", "") or GENAI_MIL_DEFAULT_BASE_URL).strip().rstrip("/")


def api_key_fingerprint(api_key: str) -> str:
    if not api_key:
        return ""
    return hashlib.sha256(api_key.encode("utf-8", errors="ignore")).hexdigest()[:10]


def mask_api_key(api_key: str) -> str:
    if not api_key:
        return "(none)"
    if len(api_key) >= 12:
        return f"{api_key[:4]}...{api_key[-4:]}"
    if len(api_key) >= 6:
        return f"...{api_key[-4:]}"
    return "***"


def _collect_home_dirs() -> list[str]:
    candidates = [os.path.expanduser("~")]
    if os.name == "nt":
        for var in ("USERPROFILE", "HOME"):
            val = os.environ.get(var, "").strip()
            if val:
                candidates.append(val)
    seen: set[str] = set()
    homes: list[str] = []
    for c in candidates:
        if not c or not os.path.isdir(c):
            continue
        norm = os.path.normcase(os.path.realpath(c))
        if norm not in seen:
            seen.add(norm)
            homes.append(c)
    return homes


def _looks_like_api_key(val: str) -> bool:
    s = (val or "").strip().strip("`'\" ")
    if not s or " " in s or "\t" in s:
        return False
    return len(s) >= 12


def parse_genai_md_keys(text: str) -> list[tuple[str, str]]:
    """Parse one or more (label, api_key) entries from ~/.genai-mil.md."""
    entries: list[tuple[str, str]] = []
    pending_label: str | None = None
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#") or set(line) <= set("-_*="):
            continue

        if pending_label is None:
            m = re.match(r"^([^:=|]{1,60}?)\s*(?:[:|]\s+|\s+=\s+)(\S+)$", line)
            if m and _looks_like_api_key(m.group(2)):
                lbl = m.group(1).strip().lstrip("-*• ").strip() or f"Key {len(entries) + 1}"
                key = m.group(2).strip().strip("`'\" ")
                entries.append((lbl, key))
                continue

        cleaned = line.strip("`'\" ")
        if pending_label is None:
            pending_label = cleaned.lstrip("-*• ").strip() or f"Key {len(entries) + 1}"
        else:
            entries.append((pending_label, cleaned))
            pending_label = None
    return entries


def default_genai_md_path() -> str:
    for home_dir in _collect_home_dirs():
        md_path = os.path.join(home_dir, GENAI_KEY_MD_FILENAME)
        if os.path.isfile(md_path):
            return md_path
    return os.path.join(os.path.expanduser("~"), GENAI_KEY_MD_FILENAME)


def _read_state() -> dict[str, Any]:
    if not os.path.isfile(ACTIVE_KEY_STATE_FILE):
        return {}
    try:
        with open(ACTIVE_KEY_STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_state(data: dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(ACTIVE_KEY_STATE_FILE), exist_ok=True)
        with open(ACTIVE_KEY_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


def list_genai_mil_keys() -> list[dict[str, Any]]:
    """Return all deduplicated GenAI.mil key entries (with raw `key` internally)."""
    entries: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    def _add(label: str, key: str, source: str) -> None:
        k = (key or "").strip()
        if not k or k in seen_keys:
            return
        seen_keys.add(k)
        entries.append(
            {
                "label": (label or f"Key {len(entries) + 1}").strip(),
                "key": k,
                "key_id": api_key_fingerprint(k),
                "masked": mask_api_key(k),
                "source": source,
            }
        )

    env_key = os.environ.get("GENAI_API_KEY", "").strip()
    if env_key:
        _add("GENAI_API_KEY (env)", env_key, "env")

    env_multi = os.environ.get("GENAI_API_KEYS", "").strip()
    if env_multi:
        for idx, raw_item in enumerate(re.split(r"[,;\n]+", env_multi), 1):
            item = raw_item.strip()
            if not item:
                continue
            if "=" in item and not item.startswith("="):
                lbl, val = item.split("=", 1)
                _add(lbl.strip() or f"env-{idx}", val.strip(), "env")
            else:
                _add(f"env-{idx}", item, "env")

    for home_dir in _collect_home_dirs():
        md_path = os.path.join(home_dir, GENAI_KEY_MD_FILENAME)
        if not os.path.isfile(md_path):
            continue
        try:
            text = Path(md_path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lbl, key in parse_genai_md_keys(text):
            _add(lbl, key, md_path)

    if os.path.isfile(LEGACY_API_KEY_FILE):
        try:
            raw_saved = Path(LEGACY_API_KEY_FILE).read_text(encoding="utf-8", errors="replace").strip()
            for idx, ln in enumerate([l.strip() for l in raw_saved.splitlines() if l.strip()], 1):
                _add("saved (api_key)" if idx == 1 else f"saved-{idx}", ln, LEGACY_API_KEY_FILE)
        except OSError:
            pass

    return entries


def get_active_key_entry() -> dict[str, Any] | None:
    entries = list_genai_mil_keys()
    if not entries:
        return None
    saved_kid = str(_read_state().get("active_key_id") or "").strip()
    if saved_kid:
        for e in entries:
            if e["key_id"] == saved_kid:
                return e
    return entries[0]


def get_active_api_key() -> str:
    entry = get_active_key_entry()
    return entry["key"] if entry else ""


def select_genai_mil_key(selector: str) -> dict[str, Any] | None:
    """Select an active GenAI.mil key by key_id, label, or 1-based index and persist choice."""
    q = (selector or "").strip()
    entries = list_genai_mil_keys()
    if not entries or not q:
        return None
    chosen = None
    if q.isdigit():
        idx = int(q) - 1
        if 0 <= idx < len(entries):
            chosen = entries[idx]
    if chosen is None:
        ql = q.lower()
        for e in entries:
            if e["key_id"].lower() == ql or e["label"].lower() == ql:
                chosen = e
                break
    if chosen is None:
        ql = q.lower()
        matches = [e for e in entries if ql in e["label"].lower()]
        if len(matches) == 1:
            chosen = matches[0]
    if chosen is None:
        return None
    state = _read_state()
    state["active_key_id"] = chosen["key_id"]
    _write_state(state)
    os.environ["GENAI_API_KEY"] = chosen["key"]
    return chosen


def add_genai_mil_key(label: str, api_key: str, *, save_to_md: bool = True, activate: bool = True) -> dict[str, Any]:
    """Add a new GenAI.mil API key, optionally persisting it to ~/.genai-mil.md."""
    k = (api_key or "").strip()
    if not k:
        raise ValueError("API key cannot be empty")
    entries = list_genai_mil_keys()
    lbl = (label or f"Key {len(entries) + 1}").strip()

    md_path = default_genai_md_path()
    if save_to_md:
        existing = Path(md_path).read_text(encoding="utf-8", errors="replace") if os.path.isfile(md_path) else ""
        if k not in existing:
            sep = "" if not existing else ("\n" if existing.endswith("\n") else "\n\n")
            if existing and existing.endswith("\n") and not existing.endswith("\n\n"):
                sep = "\n"
            with open(md_path, "a", encoding="utf-8", newline="\n") as f:
                f.write(f"{sep}{lbl}\n{k}\n")
            if os.name != "nt":
                try:
                    os.chmod(md_path, 0o600)
                except OSError:
                    pass

    kid = api_key_fingerprint(k)
    if activate:
        state = _read_state()
        state["active_key_id"] = kid
        _write_state(state)
        os.environ["GENAI_API_KEY"] = k

    return {
        "label": lbl,
        "key_id": kid,
        "masked": mask_api_key(k),
        "source": md_path if save_to_md else "session",
        "active": activate,
    }


# ---------------------------------------------------------------------------
# Local Per-Key Token Ledger (~/.genai_cli/usage_ledger.jsonl, 72h retention)
# ---------------------------------------------------------------------------

def _read_ledger_events(window_seconds: float, key_id: str | None = None) -> list[dict[str, Any]]:
    if not os.path.isfile(USAGE_LEDGER_FILE):
        return []
    cutoff = time.time() - window_seconds
    events: list[dict[str, Any]] = []
    try:
        with open(USAGE_LEDGER_FILE, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if not s:
                    continue
                try:
                    rec = json.loads(s)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict) or float(rec.get("ts", 0)) <= cutoff:
                    continue
                if key_id and rec.get("kid") != key_id:
                    continue
                events.append(rec)
    except OSError:
        return []
    return events


def record_genai_mil_usage(
    prompt_tokens: int,
    completion_tokens: int,
    *,
    model: str = "",
    api_key: str = "",
) -> None:
    total = int(prompt_tokens or 0) + int(completion_tokens or 0)
    if total <= 0:
        return
    kid = api_key_fingerprint(api_key or get_active_api_key())
    rec = {
        "ts": round(time.time(), 3),
        "in": int(prompt_tokens or 0),
        "out": int(completion_tokens or 0),
        "total": total,
        "model": model or "",
        "kid": kid,
        "pid": os.getpid(),
    }
    try:
        os.makedirs(os.path.dirname(USAGE_LEDGER_FILE), exist_ok=True)
        with open(USAGE_LEDGER_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")
    except OSError:
        pass


def get_key_quota_stats(key_id: str) -> dict[str, Any]:
    ev_24h = _read_ledger_events(86400.0, key_id=key_id)
    ev_1m = [e for e in ev_24h if float(e.get("ts", 0)) > (time.time() - 60.0)]
    used_24h = sum(int(e.get("total", 0)) for e in ev_24h)
    used_1m = sum(int(e.get("total", 0)) for e in ev_1m)
    rpm_1m = len(ev_1m)
    return {
        "used_24h": used_24h,
        "daily_limit": GENAI_MIL_DEFAULT_DAILY_LIMIT,
        "pct_24h": round(min(100.0, (100.0 * used_24h / GENAI_MIL_DEFAULT_DAILY_LIMIT)), 1)
        if GENAI_MIL_DEFAULT_DAILY_LIMIT > 0
        else 0.0,
        "tpm_1m": used_1m,
        "tpm_limit": GENAI_MIL_DEFAULT_TPM_LIMIT,
        "pct_1m": round(min(100.0, (100.0 * used_1m / GENAI_MIL_DEFAULT_TPM_LIMIT)), 1)
        if GENAI_MIL_DEFAULT_TPM_LIMIT > 0
        else 0.0,
        "rpm_1m": rpm_1m,
        "rpm_limit": GENAI_MIL_DEFAULT_RPM_LIMIT,
    }


def build_genai_mil_account_snapshot() -> dict[str, Any]:
    """Safe, secret-free account + quota + multi-key snapshot for Desktop Account & Plan."""
    entries = list_genai_mil_keys()
    active = get_active_key_entry()
    active_kid = active["key_id"] if active else ""
    ca_path = apply_dod_ca_env()

    keys_view = []
    for e in entries:
        stats = get_key_quota_stats(e["key_id"])
        keys_view.append(
            {
                "label": e["label"],
                "key_id": e["key_id"],
                "masked": e["masked"],
                "source": e["source"],
                "active": e["key_id"] == active_kid,
                **stats,
            }
        )

    active_stats = get_key_quota_stats(active_kid) if active_kid else get_key_quota_stats("")
    return {
        "ok": True,
        "provider": GENAI_MIL_PROVIDER_ID,
        "base_url": get_base_url(),
        "default_model": GENAI_MIL_DEFAULT_MODEL,
        "aux_model": GENAI_MIL_DEFAULT_AUX_MODEL,
        "key_md_path": default_genai_md_path(),
        "ca_bundle": ca_path,
        "configured": bool(active),
        "active_key": {
            "label": active["label"],
            "key_id": active["key_id"],
            "masked": active["masked"],
            "source": active["source"],
        }
        if active
        else None,
        "quota": active_stats,
        "keys": keys_view,
    }


def fetch_genai_mil_models(
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    timeout: float = 8.0,
) -> list[str]:
    """Fetch live model IDs from GenAI.mil /v1/models (zero third-party calls)."""
    key = (api_key or get_active_api_key()).strip()
    url = ((base_url or get_base_url()).rstrip("/")) + "/models"
    if not key:
        return list(GENAI_MIL_FALLBACK_MODELS)
    ca_path = apply_dod_ca_env()
    ctx = ssl.create_default_context(cafile=ca_path) if (ca_path and os.path.isfile(ca_path)) else ssl.create_default_context()
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "hermes-genai-mil/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        ids = sorted({str(m.get("id")).strip() for m in payload.get("data", []) if isinstance(m, dict) and m.get("id")})
        return ids or list(GENAI_MIL_FALLBACK_MODELS)
    except Exception:
        return list(GENAI_MIL_FALLBACK_MODELS)
