// Telemetry is permanently disabled in this GenAI.mil fork.

import type { UpdaterApplyResultWire, UpdaterStrategy } from './updater/index'

export interface DesktopSharedMetrics {
  noteUpdateProgress(stage: string): void
  trackUpdateApply(packaged: UpdaterStrategy | null, strategy: UpdaterStrategy): Promise<UpdaterApplyResultWire>
  recordRendererGone(windowId: number, reason: unknown): void
}

export function registerDesktopSharedMetrics(): DesktopSharedMetrics {
  return {
    recordRendererGone: () => undefined,
    noteUpdateProgress: () => undefined,
    trackUpdateApply: async () => ({
      ok: false,
      mechanism: 'external',
      message: 'Auto-updates are disabled in this GenAI.mil fork.'
    })
  }
}
