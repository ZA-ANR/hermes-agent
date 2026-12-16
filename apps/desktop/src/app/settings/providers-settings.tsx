import { BillingSettings } from './billing'
import { CustomEndpointsSettings } from './custom-endpoints-settings'

export const PROVIDER_VIEWS = ['accounts', 'keys', 'custom-endpoints', 'local'] as const
export type ProviderView = (typeof PROVIDER_VIEWS)[number]

interface ProvidersSettingsProps {
  embedded?: boolean
  onClose?: () => void
  onConfigSaved?: () => void
  onMainModelChanged?: (model: string) => void
  onViewChange?: (view: ProviderView) => void
  showViewSwitcher?: boolean
  view?: ProviderView
}

/**
 * Streamlined Providers settings for the GenAI.mil fork:
 * OAuth sign-ins and external commercial providers are removed;
 * all key management routes through GenAI.mil (plus optional custom OpenAI-compatible endpoints).
 */
export function ProvidersSettings({ view = 'accounts' }: ProvidersSettingsProps) {
  if (view === 'custom-endpoints') {
    return <CustomEndpointsSettings />
  }

  return <BillingSettings />
}
