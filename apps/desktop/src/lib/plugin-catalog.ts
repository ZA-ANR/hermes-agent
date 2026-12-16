/**
 * Hermes Market / remote plugin catalog is permanently disabled in this GenAI.mil fork
 * (zero outbound requests to hermes-agent.nousresearch.com or GitHub catalogs).
 */

import type { ConnectionState } from '@hermes/shared'
import type { ReadableAtom } from 'nanostores'

export const CATALOG_ORIGIN = ''
export const PLUGIN_CATALOG_URL = ''
export const PLUGIN_CATALOG_DOCS_URL = ''
export const SKILLS_DOCS_URL = ''
export const SUBMIT_MOD_URL = ''

export interface PluginCatalogEntry {
  name: string
  repo: string
  sha?: string
  subdir?: string
  summary?: string
  tier?: string
}

export type PluginCatalogLookupError = 'invalid_name' | 'unavailable' | 'unknown'

export type PluginCatalogLookup =
  { ok: false; error: PluginCatalogLookupError } | { ok: true; entry: PluginCatalogEntry }

export interface CatalogLookupReply {
  entry?: unknown
  found?: boolean
  ok?: boolean
}

export type CatalogRequest = (
  method: 'plugins.catalog.lookup',
  params: { name: string }
) => Promise<CatalogLookupReply>

export async function sendWhenGatewayOpen<T>(
  _stateAtom: ReadableAtom<ConnectionState>,
  _send: () => Promise<T>,
  _timeoutMs?: number
): Promise<T> {
  throw new Error('Plugin catalog is disabled in this GenAI.mil fork.')
}

export async function lookupPluginCatalogEntry(
  _name: string,
  _options?: { request?: CatalogRequest; stateAtom?: ReadableAtom<ConnectionState> }
): Promise<PluginCatalogLookup> {
  return { ok: false, error: 'unavailable' }
}
