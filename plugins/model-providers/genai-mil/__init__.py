"""GenAI.mil first-class inference provider profile (https://api.genai.mil/v1)."""

from __future__ import annotations

from typing import Any

from agent.reasoning_effort import OPENAI_COMPAT_WIRE_EFFORTS, clamp_effort
from hermes_cli.genai_mil import (
    GENAI_MIL_DEFAULT_AUX_MODEL,
    GENAI_MIL_DEFAULT_BASE_URL,
    GENAI_MIL_PROVIDER_ID,
    apply_dod_ca_env,
    fetch_genai_mil_models,
    get_active_api_key,
    get_base_url,
)
from providers import register_provider
from providers.base import ProviderProfile


class GenAIMilProfile(ProviderProfile):
    """OpenAI-compatible GenAI.mil provider with ~/.genai-mil.md key lookup & DoD CA support."""

    def supported_reasoning_efforts(self, model: str | None) -> tuple[str, ...]:
        return OPENAI_COMPAT_WIRE_EFFORTS

    def default_reasoning_config(self, model: str | None = None) -> dict | None:
        return None

    def build_api_kwargs_extras(
        self, *, reasoning_config: dict | None = None, **ctx: Any
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        apply_dod_ca_env()
        extra_body: dict[str, Any] = {}
        top_level: dict[str, Any] = {}
        if reasoning_config and isinstance(reasoning_config, dict):
            effort = (reasoning_config.get("effort") or "").strip().lower()
            if effort and effort != "none" and reasoning_config.get("enabled", True) is not False:
                top_level["reasoning_effort"] = clamp_effort(effort, OPENAI_COMPAT_WIRE_EFFORTS)
        return extra_body, top_level

    def fetch_models(
        self, *, api_key: str | None = None, base_url: str | None = None, timeout: float = 8.0
    ) -> list[str] | None:
        return fetch_genai_mil_models(
            api_key=api_key or get_active_api_key(),
            base_url=base_url or get_base_url(),
            timeout=timeout,
        )


genai_mil = GenAIMilProfile(
    name=GENAI_MIL_PROVIDER_ID,
    aliases=("genaimil", "genai_mil", "genai.mil"),
    env_vars=("GENAI_API_KEY",),
    base_url=GENAI_MIL_DEFAULT_BASE_URL,
    default_aux_model=GENAI_MIL_DEFAULT_AUX_MODEL,
    relay_aware_catalog=True,
)

register_provider(genai_mil)
