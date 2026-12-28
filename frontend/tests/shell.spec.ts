import { test, expect } from '@playwright/test'

test('all ten routes render and the real backend connects', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto('/overview')
  await expect(page.getByRole('link', { name: 'Backend Connected', exact: true })).toBeVisible()
  await expect(page.locator('.system-health')).toContainText('SQLite database')
  expect((await page.request.get('/api/ready')).status()).toBe(200)
  for (const [path, title] of [
    ['/overview', 'Local workspace'], ['/network', 'Agent Network'],
    ['/agents', 'Agent directory'], ['/investigations', 'Investigations'],
    ['/evidence', 'Evidence Graph'], ['/trust', 'Trust & reputation'],
    ['/simulations', 'Simulations'], ['/settings', 'Workspace settings'],
    ['/history', 'Collaboration History'], ['/docs', 'Documentation'],
  ]) {
    await page.goto(path)
    await expect(page.getByRole('heading', { name: title, exact: true, level: 1 })).toBeVisible()
  }
  expect(errors).toEqual([])
})

test('keyboard palette searches and navigates with Enter', async ({ page }) => {
  await page.goto('/overview')
  await page.keyboard.press('Control+k')
  await expect(page.getByRole('dialog', { name: 'Search workspace', exact: true })).toBeVisible()
  await page.getByRole('combobox').fill('Agent Directory')
  await page.getByRole('combobox').press('Enter')
  await expect(page).toHaveURL(/\/agents$/)
  await expect(page.getByRole('dialog', { name: 'Search workspace', exact: true })).not.toBeVisible()
})

test('sidebar collapse and light theme persist across reloads', async ({ page }) => {
  await page.goto('/overview')
  await page.getByRole('button', { name: 'Collapse sidebar' }).click()
  await expect(page.getByRole('button', { name: 'Expand sidebar' })).toBeVisible()
  await page.getByRole('button', { name: 'Switch to light theme' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
  await expect(page.getByRole('button', { name: 'Expand sidebar' })).toBeVisible()
  await page.getByRole('link', { name: 'Agent Network', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Agent Network', exact: true })).toBeVisible()
})

test('new investigation saves an explicit local draft without changing backend data', async ({ page }) => {
  const before = await (await page.request.get('/api/overview')).json()
  await page.goto('/overview')
  await page.getByRole('button', { name: 'New investigation', exact: true }).click()
  const dialog = page.getByRole('dialog', { name: 'New investigation', exact: true })
  await expect(dialog.getByRole('button', { name: 'Save local draft' })).toBeDisabled()
  await dialog.getByLabel('Investigation objective').fill('Review the synthetic missing-item discrepancy')
  await expect(dialog.getByRole('button', { name: 'Choose order', exact: true })).toBeEnabled()
  await dialog.getByRole('button', { name: 'Save local draft' }).click()
  await expect(page.getByText('Draft saved on this device. No investigation was submitted.')).toBeVisible()
  await page.getByRole('button', { name: 'New investigation', exact: true }).click()
  await expect(dialog.getByLabel('Investigation objective')).toHaveValue('Review the synthetic missing-item discrepancy')
  await dialog.getByRole('button', {name:'Choose order'}).click()
  await expect(page.getByLabel('Customer complaint')).toHaveValue('Review the synthetic missing-item discrepancy')
  expect(await (await page.request.get('/api/overview')).json()).toEqual(before)
})

test('unavailable metrics are never inferred from unrelated API counts', async ({ page }) => {
  await page.route('**/api/overview', route => route.fulfill({ json: { agents: 3, investigations: 3, evidence: 8, contributions: 42, simulations: 0 } }))
  await page.route('**/api/investigations', route => route.fulfill({ json: { items: [
    { id: 'fixture-a', objective: 'Synthetic draft', status: 'draft' },
    { id: 'fixture-b', objective: 'Synthetic closed case', status: 'resolved' },
    { id: 'fixture-c', objective: 'Synthetic open case', status: 'open' },
  ], total: 3, capability: 'read_only_foundation' } }))
  await page.goto('/overview')
  await expect(page.locator('.metric').filter({ hasText: 'Registered agents' }).locator('strong')).toHaveText('3')
  await expect(page.locator('.metric').filter({ hasText: 'Active collaborations' }).locator('strong')).toHaveText('—')
  await expect(page.locator('.metric').filter({ hasText: 'Verified contributions' }).locator('strong')).toHaveText('—')
  await expect(page.locator('.metric').filter({ hasText: 'Unresolved investigations' }).locator('strong')).toHaveText('2')
  await page.getByRole('button', { name: 'About active collaborations' }).focus()
  await expect(page.getByRole('tooltip')).toContainText('does not expose collaboration telemetry')
})

test('partial investigation data does not produce a complete unresolved count', async ({ page }) => {
  await page.route('**/api/investigations', route => route.fulfill({ json: { items: [{ id: 'fixture-a', objective: 'Synthetic case', status: 'draft' }], total: 200, capability: 'read_only_foundation' } }))
  await page.goto('/overview')
  await expect(page.locator('.metric').filter({ hasText: 'Unresolved investigations' }).locator('strong')).toHaveText('—')
  await expect(page.getByText('Partial data · unavailable')).toBeVisible()
})

test('API-backed record search opens source details', async ({ page }) => {
  const source = await (await page.request.get('/api/registry/agents/trace:agent:orderly')).json()
  await page.route('**/api/registry/agents/fixture-agent', route => route.fulfill({ json: { ...source, id: 'fixture-agent', display_name: 'Synthetic Atlas', name: 'Synthetic Atlas', organization: { ...source.organization, name: 'Fictional owner' } } }))
  await page.route('**/api/agents', route => route.fulfill({ json: { items: [{ id: 'fixture-agent', name: 'Synthetic Atlas', owner: 'Fictional owner', status: 'unverified' }], total: 1, capability: 'read_only_foundation' } }))
  await page.goto('/overview')
  await page.keyboard.press('Control+k')
  await page.getByRole('combobox').fill('Synthetic Atlas')
  await expect(page.getByRole('option').filter({ hasText: 'Synthetic Atlas' })).toBeVisible()
  await page.getByRole('combobox').press('Enter')
  await expect(page).toHaveURL(/\/agents\?record=fixture-agent$/)
  await expect(page.getByRole('dialog', { name: 'Agent profile · Synthetic Atlas' })).toContainText('Fictional owner')
})

test('slow records show skeleton loading before honest empty state', async ({ page }) => {
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route(/\/api\/registry\/agents\?/, async route => { await gate; await route.fulfill({ json: { items: [], total: 0, offset: 0, limit: 12 } }) })
  await page.goto('/agents')
  await expect(page.getByText('Loading workspace records')).toBeAttached()
  release()
  await expect(page.getByText('Your directory is a clean slate')).toBeVisible()
})

test('mobile overview and all main pages contain overflow within their tables', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  for (const path of ['/overview', '/network', '/agents', '/investigations', '/evidence', '/trust', '/history', '/simulations', '/settings', '/docs']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  }
})

test('settings diagnostic labels the actual execution mode', async ({ page }) => {
  test.setTimeout(220_000)
  await page.goto('/settings')
  const responsePromise = page.waitForResponse(response => response.url().endsWith('/api/assist/plan') && response.request().method() === 'POST', { timeout: 200_000 })
  await page.getByRole('button', { name: 'Suggest capabilities' }).click()
  const response = await responsePromise
  expect(response.ok()).toBe(true)
  const plan = await response.json()
  expect(['deterministic', 'ollama']).toContain(plan.mode)
  expect(plan.executed).toBe(false)
  await expect(page.getByText(plan.mode === 'deterministic' ? 'Deterministic fallback' : 'Local model output · unverified', { exact: true })).toBeVisible()
  for (const capability of plan.capabilities) {
    await expect(page.getByText(capability.replaceAll('_', ' '), { exact: true })).toBeVisible()
  }
  await expect(page.getByText(plan.reason, { exact: true })).toBeVisible()
  if (plan.fallback_reason) await expect(page.getByText(/No actions were executed/)).toBeVisible()
})

test('mobile navigation opens, routes and closes without overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/overview')
  await page.getByRole('button', { name: 'Open navigation' }).click()
  await page.getByRole('link', { name: 'Investigations', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Investigations', exact: true })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Open navigation' })).toHaveAttribute('aria-expanded', 'false')
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
})

test('backend failure has an honest error state and retry', async ({ page }) => {
  await page.route(/\/api\/registry\/agents\?/, route => route.fulfill({ status: 503, body: '{}' }))
  await page.goto('/agents')
  await expect(page.getByRole('alert')).toContainText('Workspace unavailable')
  await expect(page.getByRole('button', { name: 'Retry' })).toBeVisible()
  await expect(page.getByText('Your directory is a clean slate')).not.toBeVisible()
})
