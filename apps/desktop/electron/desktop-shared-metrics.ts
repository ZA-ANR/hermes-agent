// Telemetry is permanently disabled in this GenAI.mil fork.

import { ipcMain } from 'electron'
import type { UpdaterApplyResultWire, UpdaterStrategy } from './updater/index'

export interface DesktopSharedMetrics {
  noteUpdateProgress(stage: string): void
  trackUpdateApply(packaged: UpdaterStrategy | null, strategy: UpdaterStrategy): Promise<UpdaterApplyResultWire>
  recordRendererGone(windowId: number, reason: unknown): void
}

export function registerDesktopSharedMetrics(): DesktopSharedMetrics {
  if (typeof ipcMain?.handle === 'function') {
    for (const channel of [
      'hermes:desktop-metrics:set-enabled',
      'hermes:desktop-metrics:crash:take',
      'hermes:desktop-metrics:crash:ack'
    ]) {
      ipcMain.removeHandler?.(channel)
    }
    ipcMain.handle('hermes:desktop-metrics:set-enabled', () => false)
    ipcMain.handle('hermes:desktop-metrics:crash:take', () => [])
    ipcMain.handle('hermes:desktop-metrics:crash:ack', () => undefined)
  }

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
