import assert from 'node:assert'

import { test } from 'vitest'

import {
  extractThemes,
  fetchMarketplaceThemes,
  readCentralDirectory,
  searchMarketplaceThemes
} from './vscode-marketplace'

test('VS Code Marketplace theme search is disabled in GenAI.mil fork', async () => {
  const results = await searchMarketplaceThemes('dracula')
  assert.deepStrictEqual(results, [])
})

test('VS Code Marketplace theme download throws disabled error', async () => {
  await assert.rejects(
    () => fetchMarketplaceThemes('dracula-theme.theme-dracula'),
    /disabled in this GenAI\.mil fork/i
  )
})

test('zip theme helpers return empty arrays when disabled', () => {
  assert.deepStrictEqual(readCentralDirectory(), [])
  assert.deepStrictEqual(extractThemes(), [])
})
