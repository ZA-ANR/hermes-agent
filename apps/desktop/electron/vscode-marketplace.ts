/**
 * VS Code Marketplace theme fetcher — permanently disabled in this GenAI.mil fork
 * (no external marketplace network calls).
 */

export interface MarketplaceSearchItem {
  displayName: string
  extensionId: string
  installs: number
  publisher: string
  shortDescription: string
  version: string
}

export interface MarketplaceExtractedTheme {
  label: string
  raw: string
  uiTheme?: string
}

export interface MarketplaceFetchResult {
  displayName: string
  extensionId: string
  publisher: string
  themes: MarketplaceExtractedTheme[]
  version: string
}

async function searchMarketplaceThemes(_query: string, _limit = 20): Promise<MarketplaceSearchItem[]> {
  return []
}

async function fetchMarketplaceThemes(_extensionId: string): Promise<MarketplaceFetchResult> {
  throw new Error('VS Code Marketplace theme downloads are disabled in this GenAI.mil fork.')
}

function readCentralDirectory(): [] {
  return []
}

function extractThemes(): MarketplaceExtractedTheme[] {
  return []
}

const __testing = { extractThemes, readCentralDirectory }

export { __testing, extractThemes, fetchMarketplaceThemes, readCentralDirectory, searchMarketplaceThemes }
