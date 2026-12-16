# Hermes Agent — GenAI.mil Fork (V1)

This fork trims Hermes Agent down to a clean, self-contained **Desktop App + CLI** backed exclusively by **GenAI.mil** (`https://api.genai.mil/v1`) for USAF Windows VDI and Linux Oracle Cloud hosts.

## What Was Kept
- **Desktop App (`apps/desktop`)**: Full layout, sidebar, Chats, Agents, Library, Routines (cron), Inbox, Notifications, Integrated Terminal, and **Kanban** (enabled by default).
- **Core Agent Harness (`agent/`, `hermes_cli/`, `tui_gateway/`, `gateway/`, `cron/`, `skills/`)**: Persistent memory, agent loop & harness, sub-agents/delegation, context compression, file/terminal/MCP/kanban/skill tools, and CLI.
- **Account & Plan (Settings → Account & Plan)**: Rebuilt for **GenAI.mil** — displays endpoint & DoD CA bundle status, live per-key local quota meters (1m TPM / 1m RPM / 24h 5M daily allowance), multi-key switcher (`~/.genai-mil.md` + env), add-key form, and one-click connectivity test.

## What Was Removed / Permanently Disabled
- **Telemetry & Analytics**: All `shared_metrics` senders/RPCs/consent banners, OTLP exporters, `diagnostics.share_nous`, `models.dev`, and Desktop metrics collectors are permanently disabled.
- **Auto-Updaters**: CLI `hermes update`, plugin auto-updaters, Electron `autoUpdater`, and update notices are hard-disabled so upstream `NousResearch/hermes-agent` updates never overwrite this fork.
- **CUA / Computer Use Drivers**: Removed `plugins/computer_use/`, `tools/computer_use/`, `tools/computer_use_tool.py`, and Desktop CUA settings panel.
- **Hermes Market & External Catalogs**: Removed `plugin-catalog/`, `optional-skills/`, VS Code Marketplace theme fetcher, lazy catalog auto-installs, and Market navigation entries.
- **External Providers & OAuth Sign-Ins**: Removed 38 external commercial model providers (retaining `genai-mil` as default + `custom`), Nous Portal billing/sign-in, and OAuth banners.
- **Non-Core Subsystems**: Removed standalone `web/`, `website/`, `contributors/`, `evals/`, `nix/`, external messaging gateways (`plugins/platforms/`), browser automation (`browser/`, `tools/browser_*`), image/video generation, TTS/voice tools, achievements, and disk-cleanup plugins.

## Quick Setup (Windows USAF VDI & Linux Oracle Cloud)

### 1. Configure Your GenAI.mil API Key(s)
Put one or more keys in `~/.genai-mil.md` (single 2-line format or multiple named pairs):
```markdown
My Key
sk-your-genai-mil-key...

Backup Key
sk-second-key...
```
Or set environment variables:
- `GENAI_API_KEY` (or `GENAI_API_KEYS="Key1=sk-...,Key2=sk-..."`)
- `GENAI_BASE_URL` (optional; default `https://api.genai.mil/v1`)
- `GENAI_CA_BUNDLE` or `SSL_CERT_FILE` (path to DoD Root CA `.pem` bundle on USAF VDI)

### 2. Run Backend / CLI
```bash
# Linux / Git Bash
python3 -m hermes_cli.main --help
```

### 3. Run / Build Desktop App
```bash
# Install workspace deps & launch Electron Desktop in dev mode
pnpm install --filter hermes...
pnpm --filter hermes dev

# Build production Desktop bundle
pnpm --filter hermes build
```
