// Telemetry is permanently disabled in this GenAI.mil fork.

import type { StoredArtworkChoice } from '@/app/redesign/artwork'
import type { DesktopFeatureArea } from '@/store/desktop-metrics'
import type { InterfaceMode } from '@/store/interface-mode'

export interface DesktopAppearanceState {
  artwork: StoredArtworkChoice | null
  customSkin: boolean
  interfaceMode: InterfaceMode
  mode: string
  portal: boolean
}

export function appearanceStateAreas(_state: DesktopAppearanceState): DesktopFeatureArea[] {
  return []
}

export function sampleSidebarMessagingState(_now: number = Date.now()): void {
  return undefined
}

export function useDesktopMetrics(_params: {
  connected: boolean
  connectionKey?: string | null
  gatewayConnected?: boolean
  pathname: string
  profile: string
}): void {
  return undefined
}
