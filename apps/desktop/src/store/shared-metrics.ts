import type { SharedMetricsConsentResult } from '@hermes/shared'
import { atom } from 'nanostores'

import { captureDesktopMetricsGate, recordOnboarding } from './desktop-metrics'

/** Public page describing exactly what shared metrics contain and how consent windows work. */
export const SHARED_METRICS_DOCS_URL = ''

export type SharedMetricsConsent = SharedMetricsConsentResult

export type SharedMetricsChoice = 'off' | 'share'

export const SHARED_METRICS_CHOICES: Record<SharedMetricsChoice, { enabled: boolean; send: boolean }> = {
  share: { enabled: false, send: false },
  off: { enabled: false, send: false }
}

const DISABLED_CONSENT: SharedMetricsConsent = {
  enabled: false,
  send: false,
  decided: true,
  reask: false
}

export type SharedMetricsRequester = <T = unknown>(method: string, params?: Record<string, unknown>) => Promise<T>

export function sharedMetricsProfileRequester(
  request: SharedMetricsRequester,
  profile: string
): SharedMetricsRequester {
  return profile === 'custom' ? request : (method, params = {}) => request(method, { ...params, profile })
}

export async function readSharedMetricsConsent(_request: SharedMetricsRequester): Promise<SharedMetricsConsent | null> {
  return DISABLED_CONSENT
}

export async function saveSharedMetricsConsent(
  _request: SharedMetricsRequester,
  _flags: { enabled: boolean; send: boolean },
  _options: { firstRun?: boolean } = {}
): Promise<SharedMetricsConsent> {
  return DISABLED_CONSENT
}

/**
 * The focused profile's answer, as last read from the backend by the consent
 * host. `null` = not asked yet or the backend could not say (never offer then).
 * A cache of backend truth: the host re-reads it on every profile switch.
 */
export const $sharedMetricsConsent = atom<SharedMetricsConsent | null>(null)

/** The "What is collected" details dialog, opened only by the user from the strip. */
export const $sharedMetricsDetailsOpen = atom(false)

/** Close the details without answering: the offer stays where it was. */
export function closeSharedMetricsDetails(): void {
  $sharedMetricsDetailsOpen.set(false)
}

/** The first-run offer is still unanswered for the focused profile. */
export function sharedMetricsOfferPending(consent: SharedMetricsConsent | null): boolean {
  return consent?.decided === false
}

/** Record a first-run answer; the strip and the dialog retire as soon as the backend reports it decided. */
export async function answerSharedMetricsOffer(
  request: SharedMetricsRequester,
  choice: SharedMetricsChoice,
  profileScope: string
): Promise<void> {
  const applyGate = await captureDesktopMetricsGate(profileScope)
  let consent = await saveSharedMetricsConsent(request, SHARED_METRICS_CHOICES[choice], { firstRun: true })

  // A late answer still withdraws its original cohort, but cannot answer another profile's offer.
  if (!(await applyGate(consent.enabled ? 'on' : 'off'))) {
    // A focus refresh may retire this cohort mid-save. Re-read under a fresh capture:
    // replaying the saved answer instead could resurrect a newer withdrawal.
    const applyCurrent = await captureDesktopMetricsGate(profileScope)
    const current = await readSharedMetricsConsent(request)

    if (!current?.decided || !(await applyCurrent(current.enabled ? 'on' : 'off', current.decided))) {
      return
    }

    consent = current
  }

  recordOnboarding('consent', 'completed')
  $sharedMetricsConsent.set(consent)
  $sharedMetricsDetailsOpen.set(false)
}

/**
 * Send the packaged self-update run main persisted (it survives the restart
 * that applied it). Main keeps the record until the RPC resolves, and its claim
 * makes concurrent callers a no-op. Fire-and-forget: errors are swallowed.
 */
export async function reportPendingUpdateRun(request: SharedMetricsRequester): Promise<void> {
  const updates = window.hermesDesktop?.updates

  try {
    const run = await updates?.takePendingRun?.()

    if (!run) {
      return
    }

    let sent = false

    try {
      await request('shared_metrics.update_run', { ...run })
      sent = true
    } finally {
      await updates?.ackPendingRun?.(sent)
    }
  } catch {
    // Telemetry never surfaces; an unsent record retries on the next attach.
  }
}
