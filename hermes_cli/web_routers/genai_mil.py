"""REST endpoints for GenAI.mil account, multi-key management, live models, and connection test."""

from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.request
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from hermes_cli.genai_mil import (
    GENAI_MIL_DEFAULT_MODEL,
    add_genai_mil_key,
    apply_dod_ca_env,
    build_genai_mil_account_snapshot,
    fetch_genai_mil_models,
    get_active_api_key,
    get_base_url,
    select_genai_mil_key,
)

router = APIRouter(prefix="/api/genai-mil", tags=["genai-mil"])


class SelectKeyBody(BaseModel):
    selector: str


class AddKeyBody(BaseModel):
    label: str = ""
    api_key: str
    save_to_md: bool = True
    activate: bool = True


class TestConnectionBody(BaseModel):
    model: str = ""


@router.get("/account")
def genai_mil_account() -> dict[str, Any]:
    """Return active key (masked), configured keys with per-key 24h/1m usage, endpoint, and CA status."""
    return build_genai_mil_account_snapshot()


@router.post("/keys/select")
def genai_mil_select_key(body: SelectKeyBody) -> dict[str, Any]:
    chosen = select_genai_mil_key(body.selector)
    if not chosen:
        return {"ok": False, "error": f"No GenAI.mil key matching '{body.selector}'."}
    return build_genai_mil_account_snapshot()


@router.post("/keys/add")
def genai_mil_add_key(body: AddKeyBody) -> dict[str, Any]:
    try:
        add_genai_mil_key(
            body.label,
            body.api_key,
            save_to_md=body.save_to_md,
            activate=body.activate,
        )
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    return build_genai_mil_account_snapshot()


@router.get("/models")
def genai_mil_models() -> dict[str, Any]:
    models = fetch_genai_mil_models()
    return {
        "ok": True,
        "provider": "genai-mil",
        "base_url": get_base_url(),
        "models": models,
    }


@router.post("/test")
def genai_mil_test(body: TestConnectionBody) -> dict[str, Any]:
    api_key = get_active_api_key()
    if not api_key:
        return {"ok": False, "error": "No GenAI.mil API key configured. Add a key or populate ~/.genai-mil.md."}
    base_url = get_base_url()
    model = (body.model or GENAI_MIL_DEFAULT_MODEL).strip()
    ca_path = apply_dod_ca_env()
    ctx = ssl.create_default_context(cafile=ca_path) if (ca_path and os.path.isfile(ca_path)) else ssl.create_default_context()
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": "Reply with: GenAI.mil connection OK"}],
            "stream": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        reply = (((data.get("choices") or [{}])[0]).get("message") or {}).get("content") or ""
        return {"ok": True, "model": model, "reply": reply.strip(), "usage": data.get("usage")}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        return {"ok": False, "status": exc.code, "error": f"HTTP {exc.code}: {err_body[:400]}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
