// Auto-update channels are permanently disabled in this GenAI.mil fork.

import type { ReactElement } from 'react'

export const CANARY_DOWNLOADS_URL = ''
export const CANARY_DOCS_URL = ''
export const STABLE_DOWNLOADS_URL = ''

interface UpdateChannelRowProps {
  target?: 'client' | 'backend'
  title?: string
}

export function UpdateChannelRow(_props: UpdateChannelRowProps = {}): ReactElement | null {
  return null
}
