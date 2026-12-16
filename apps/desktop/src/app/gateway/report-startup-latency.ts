// Startup latency telemetry is permanently disabled in this GenAI.mil fork.

type GatewayRequest = (
  method: 'shared_metrics.startup_latency',
  params: { elapsed_ms: number; launch_id: string; surface: 'desktop_attach' }
) => Promise<unknown>

export async function reportStartupLatency(
  _desktop: Pick<Window['hermesDesktop'], 'claimStartupLatency'> | undefined,
  _request: GatewayRequest
): Promise<void> {
  return undefined
}
