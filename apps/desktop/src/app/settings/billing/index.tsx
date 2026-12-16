import { useCallback, useEffect, useState } from 'react'

import { hermesApi } from '@/api/client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Progress } from '@/components/ui/progress'
import { CreditCard } from '@/lib/icons'
import { cn } from '@/lib/utils'

import { ListRow, SettingsContent, SettingsSection } from '../primitives'
import { SettingsCard, SettingsGroup, SettingsOverview } from '../settings-card'

export const BILLING_VIEWS = ['overview', 'plans'] as const
export type BillingSubView = (typeof BILLING_VIEWS)[number]

interface GenAIMilKeyEntry {
  active: boolean
  daily_limit: number
  key_id: string
  label: string
  masked: string
  pct_1m: number
  pct_24h: number
  rpm_1m: number
  rpm_limit: number
  source: string
  tpm_1m: number
  tpm_limit: number
  used_24h: number
}

interface GenAIMilAccountResponse {
  active_key: { key_id: string; label: string; masked: string; source: string } | null
  aux_model: string
  base_url: string
  ca_bundle: string
  configured: boolean
  default_model: string
  error?: string
  key_md_path: string
  keys: GenAIMilKeyEntry[]
  ok: boolean
  provider: string
  quota: {
    daily_limit: number
    pct_1m: number
    pct_24h: number
    rpm_1m: number
    rpm_limit: number
    tpm_1m: number
    tpm_limit: number
    used_24h: number
  }
}

interface GenAIMilTestResponse {
  error?: string
  model?: string
  ok: boolean
  reply?: string
}

function fmtTokens(n: number): string {
  if (n >= 1_000_000) {
    return `${(n / 1_000_000).toFixed(2)}M`
  }
  if (n >= 1_000) {
    return `${(n / 1_000).toFixed(1)}k`
  }
  return String(n)
}

/**
 * GenAI.mil Account, Multi-Key & Quota Panel (replaces Nous Portal Billing & Subscriptions).
 */
export function BillingSettings() {
  const [data, setData] = useState<GenAIMilAccountResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [busyKey, setBusyKey] = useState<string | null>(null)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState<{ ok: boolean; text: string } | null>(null)

  const [newLabel, setNewLabel] = useState('')
  const [newKey, setNewKey] = useState('')
  const [saveToMd, setSaveToMd] = useState(true)
  const [saving, setSaving] = useState(false)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await hermesApi<GenAIMilAccountResponse>({ method: 'GET', path: '/api/genai-mil/account' })
      setData(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load GenAI.mil account status.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const handleSelectKey = async (keyId: string) => {
    setBusyKey(keyId)
    setError(null)
    try {
      const res = await hermesApi<GenAIMilAccountResponse>({
        body: { selector: keyId },
        method: 'POST',
        path: '/api/genai-mil/keys/select'
      })
      if (res.ok) {
        setData(res)
        setTestResult(null)
      } else {
        setError(res.error ?? 'Could not switch key.')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to switch API key.')
    } finally {
      setBusyKey(null)
    }
  }

  const handleAddKey = async () => {
    const trimmed = newKey.trim()
    if (!trimmed) {
      return
    }
    setSaving(true)
    setError(null)
    try {
      const res = await hermesApi<GenAIMilAccountResponse>({
        body: { activate: true, api_key: trimmed, label: newLabel.trim(), save_to_md: saveToMd },
        method: 'POST',
        path: '/api/genai-mil/keys/add'
      })
      if (res.ok) {
        setData(res)
        setNewLabel('')
        setNewKey('')
        setTestResult(null)
      } else {
        setError(res.error ?? 'Could not add key.')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add API key.')
    } finally {
      setSaving(false)
    }
  }

  const handleTest = async () => {
    setTesting(true)
    setTestResult(null)
    try {
      const res = await hermesApi<GenAIMilTestResponse>({
        body: { model: data?.default_model ?? '' },
        method: 'POST',
        path: '/api/genai-mil/test'
      })
      if (res.ok) {
        setTestResult({ ok: true, text: `Connected (${res.model ?? 'genai-mil'}): ${res.reply || 'OK'}` })
      } else {
        setTestResult({ ok: false, text: res.error ?? 'Connection test failed.' })
      }
    } catch (err) {
      setTestResult({ ok: false, text: err instanceof Error ? err.message : 'Connection test failed.' })
    } finally {
      setTesting(false)
    }
  }

  return (
    <SettingsContent>
      <SettingsOverview>
        <SettingsSection icon={CreditCard} title="GenAI.mil Account & Quotas">
          <p className="mb-4 text-xs text-(--ui-text-secondary)">
            Backed exclusively by GenAI.mil. Keys are loaded from GENAI_API_KEY and ~/.genai-mil.md. All telemetry and
            upstream auto-updates are disabled.
          </p>
          {error && (
            <div className="mb-4 rounded-xl bg-(--ui-red)/10 p-3 text-sm text-(--ui-red)">{error}</div>
          )}
          {testResult && (
            <div
              className={cn(
                'mb-4 rounded-xl p-3 text-sm',
                testResult.ok ? 'bg-(--ui-green)/10 text-(--ui-green)' : 'bg-(--ui-red)/10 text-(--ui-red)'
              )}
            >
              {testResult.text}
            </div>
          )}

          <SettingsGroup title="Connection">
            <SettingsCard>
              <ListRow
                action={
                  <span className="font-mono text-xs text-(--ui-text-secondary)">
                    {loading ? 'Loading…' : (data?.base_url ?? 'https://api.genai.mil/v1')}
                  </span>
                }
                title="Inference Endpoint"
              />
              <ListRow
                action={
                  <span className="font-mono text-xs text-(--ui-text-secondary)">
                    {data?.active_key ? `${data.active_key.label} (${data.active_key.masked})` : 'Not configured'}
                  </span>
                }
                title="Active API Key"
              />
              <ListRow
                action={
                  <span className="font-mono text-xs text-(--ui-text-secondary)">
                    {data?.default_model ?? 'gemini-3.8-flash-withtools'}
                  </span>
                }
                title="Default Model"
              />
              <ListRow
                action={
                  <span className="font-mono text-xs text-(--ui-text-secondary)">
                    {data?.ca_bundle || 'System default trust store'}
                  </span>
                }
                description="Set GENAI_CA_BUNDLE or SSL_CERT_FILE for DoD Root CA bundles."
                title="TLS / DoD CA Bundle"
              />
              <ListRow
                action={
                  <div className="flex items-center gap-2">
                    <Button disabled={loading} onClick={() => void refresh()} size="sm" variant="secondary">
                      Refresh
                    </Button>
                    <Button disabled={testing || !data?.configured} onClick={() => void handleTest()} size="sm">
                      {testing ? 'Testing…' : 'Test Connection'}
                    </Button>
                  </div>
                }
                title="Connectivity Check"
              />
            </SettingsCard>
          </SettingsGroup>

          {data && (
            <SettingsGroup title="Active Key Usage (Local Ledger)">
              <SettingsCard>
                <div className="space-y-4 p-4">
                  <div>
                    <div className="mb-1.5 flex items-center justify-between text-xs">
                      <span className="font-medium">24-Hour Daily Allowance</span>
                      <span className="tabular-nums text-(--ui-text-secondary)">
                        {fmtTokens(data.quota.used_24h)} / {fmtTokens(data.quota.daily_limit)} ({data.quota.pct_24h}%)
                      </span>
                    </div>
                    <Progress value={data.quota.pct_24h} />
                  </div>
                  <div>
                    <div className="mb-1.5 flex items-center justify-between text-xs">
                      <span className="font-medium">1-Minute Burst (TPM)</span>
                      <span className="tabular-nums text-(--ui-text-secondary)">
                        {fmtTokens(data.quota.tpm_1m)} / {fmtTokens(data.quota.tpm_limit)} ({data.quota.pct_1m}%)
                      </span>
                    </div>
                    <Progress value={data.quota.pct_1m} />
                  </div>
                  <div className="flex items-center justify-between text-xs text-(--ui-text-secondary)">
                    <span>1-Minute Requests (RPM)</span>
                    <span className="tabular-nums">
                      {data.quota.rpm_1m} / {data.quota.rpm_limit} req/min
                    </span>
                  </div>
                </div>
              </SettingsCard>
            </SettingsGroup>
          )}

          <SettingsGroup title={`Configured API Keys (${data?.keys.length ?? 0})`}>
            <SettingsCard>
              {data && data.keys.length > 0 ? (
                data.keys.map(k => (
                  <ListRow
                    action={
                      k.active ? (
                        <span className="rounded-md bg-(--ui-green)/15 px-2 py-0.5 text-xs font-medium text-(--ui-green)">
                          Active
                        </span>
                      ) : (
                        <Button
                          disabled={busyKey === k.key_id}
                          onClick={() => void handleSelectKey(k.key_id)}
                          size="sm"
                          variant="secondary"
                        >
                          {busyKey === k.key_id ? 'Switching…' : 'Use Key'}
                        </Button>
                      )
                    }
                    description={`${k.masked} · 24h: ${fmtTokens(k.used_24h)} / ${fmtTokens(k.daily_limit)} (${k.pct_24h}%) · ${k.source}`}
                    key={k.key_id}
                    title={k.label}
                  />
                ))
              ) : (
                <div className="p-4 text-sm text-(--ui-text-tertiary)">
                  No GenAI.mil keys found yet. Add a key below or populate {data?.key_md_path ?? '~/.genai-mil.md'}.
                </div>
              )}
            </SettingsCard>
          </SettingsGroup>

          <SettingsGroup title="Add GenAI.mil API Key">
            <SettingsCard>
              <div className="space-y-3 p-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <Input
                    onChange={e => setNewLabel(e.target.value)}
                    placeholder="Label (e.g. Personal, Team Pool 2)"
                    value={newLabel}
                  />
                  <Input
                    onChange={e => setNewKey(e.target.value)}
                    placeholder="Paste GenAI.mil API key"
                    type="password"
                    value={newKey}
                  />
                </div>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <label className="flex items-center gap-2 text-xs text-(--ui-text-secondary)">
                    <input
                      checked={saveToMd}
                      onChange={e => setSaveToMd(e.target.checked)}
                      type="checkbox"
                    />
                    Save to {data?.key_md_path ?? '~/.genai-mil.md'} (0600 permissions)
                  </label>
                  <Button disabled={saving || !newKey.trim()} onClick={() => void handleAddKey()} size="sm">
                    {saving ? 'Saving…' : 'Add & Activate Key'}
                  </Button>
                </div>
              </div>
            </SettingsCard>
          </SettingsGroup>
        </SettingsSection>
      </SettingsOverview>
    </SettingsContent>
  )
}
