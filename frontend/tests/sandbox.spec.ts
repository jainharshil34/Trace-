import { test, expect, type Page } from '@playwright/test'

async function completed(page: Page) {
  const created = await page.request.post('/api/autonomy/cases', { data: { order_id: 'ORD-1042', objective: 'I ordered keyboard, mouse and headphones but received only keyboard and mouse. Where are my missing headphones?', demonstration: true, max_steps: 40 } })
  expect(created.ok()).toBe(true)
  const result = await page.request.post(`/api/autonomy/cases/${(await created.json()).case_id}/run`)
  expect(result.ok()).toBe(true)
  const state = await result.json()
  expect(state.status).toBe('completed')
  return state
}

test('ORD-1042 sandbox withdraws mapping, preserves independent evidence and restores the original', async ({ page }) => {
  const state = await completed(page)
  const path = `/api/autonomy/cases/${state.case_id}/sandbox`
  const baseline = await (await page.request.get(path)).json()
  const reputation = await (await page.request.get('/api/professional/dashboard')).json()
  const mapping = baseline.evidence.find((r: { kind: string; data: { parcel_id: string } }) => r.kind === 'manifest' && r.data.parcel_id.endsWith('P2'))
  await page.goto(`/investigations/${state.case_id}/sandbox`)
  await expect(page.getByRole('heading', { name: 'What would change this answer?', exact: true })).toBeVisible()
  const left = page.getByRole('region', { name: 'Original investigation', exact: true })
  const right = page.getByRole('region', { name: 'Sandbox investigation', exact: true })
  await expect(left).toBeVisible()
  await expect(right).toBeVisible()
  await page.getByRole('checkbox', { name: `Select ${mapping.label}`, exact: true }).check()
  const changed = page.waitForResponse(r => r.url().endsWith(path) && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Withdraw selected (1)', exact: true }).click()
  const comparison = await (await changed).json()
  const mapped = 'ITEM_PARCEL_MAPPED|ORD-1042:SKU-3@ORD-1042-P2'
  expect(comparison.sandbox.facts[mapped].state).toBe('UNKNOWN')
  await expect(left.getByRole('region', { name: 'Selected conclusion evidence paths' })).toContainText('SUPPORTED')
  await expect(right.getByRole('region', { name: 'Selected conclusion evidence paths' })).toContainText('UNKNOWN')
  await expect(right).toContainText('No sufficient supporting set remains')
  await expect(page.getByRole('region', { name: 'Live counterfactual impact' }).locator('.withdrawn > strong')).toHaveText(String(comparison.impact.conclusions_withdrawn.length))
  await expect(page.locator('.sandbox-next-action')).toContainText(comparison.proposed_next_question.agent_name)
  await expect(page.locator('.sandbox-next-action')).toContainText('get_packing_manifest')
  expect(await right.locator('.proof-affected').count()).toBeGreaterThan(0)
  await expect(left.locator('.proof-affected')).toHaveCount(0)
  await page.getByLabel('Conclusion to explore').selectOption('DELIVERY_RECORDED|ORD-1042-P1')
  await expect(right.getByRole('region', { name: 'Selected conclusion evidence paths' })).toContainText('SUPPORTED')
  const label = comparison.evidence.find((r: { kind: string; data: { parcel_id: string; event: string } }) => r.kind === 'event' && r.data.parcel_id.endsWith('P2') && r.data.event === 'label_created')
  await expect(page.locator('[data-evidence-id]').filter({ hasText: label.label })).toContainText('RETAINED')
  await page.getByLabel('Conclusion to explore').selectOption(mapped)
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({ path: '../.tooling/sandbox-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await expect.poll(() => page.locator('.counterfactual-graph').evaluateAll(graphs => graphs.every(graph => {
    const box = graph.getBoundingClientRect()
    return [...graph.querySelectorAll('.react-flow__node')].every(node => {
      const rect = node.getBoundingClientRect()
      return rect.left >= box.left - 1 && rect.right <= box.right + 1 && rect.top >= box.top - 1 && rect.bottom <= box.bottom + 1
    })
  }))).toBe(true)
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({ path: '../.tooling/sandbox-mobile.png', fullPage: true })
  const restoredResponse = page.waitForResponse(r => r.url().endsWith(path) && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Restore original investigation', exact: true }).click()
  const restored = await (await restoredResponse).json()
  expect(restored.impact.conclusions_withdrawn).toEqual([])
  expect(restored.impact.affected_nodes).toEqual([])
  await expect(right.getByRole('region', { name: 'Selected conclusion evidence paths' })).toContainText('SUPPORTED')
  await expect(page.getByRole('button', { name: 'Restore original investigation', exact: true })).toBeDisabled()
  expect(await (await page.request.get(`/api/autonomy/cases/${state.case_id}`)).json()).toEqual(state)
  const after = await (await page.request.get('/api/professional/dashboard')).json()
  for (const field of ['capabilities', 'history', 'relationships']) expect(after[field]).toEqual(reputation[field])
  await page.reload()
  await expect(page.getByRole('status').filter({ hasText: '0 original observations withdrawn' })).toBeVisible()
})

test('two independent possession paths preserve then withdraw a conclusion using real UI evidence', async ({ page }) => {
  const state = await completed(page)
  const path = `/api/autonomy/cases/${state.case_id}/sandbox`
  const baseline = await (await page.request.get(path)).json()
  const key = 'CARRIER_POSSESSION_CONFIRMED|ORD-1042-P1'
  expect(baseline.original.facts[key].minimal_sufficient_sets).toHaveLength(2)
  await page.goto(`/investigations/${state.case_id}/sandbox`)
  await page.getByLabel('Conclusion to explore').selectOption(key)
  const inspector = page.getByRole('region', { name: 'Sandbox investigation', exact: true }).getByRole('region', { name: 'Selected conclusion evidence paths' })
  await expect(inspector.locator(':scope > ol > li')).toHaveCount(2)
  for (const [index, event] of ['accepted', 'in_transit'].entries()) {
    const source = baseline.evidence.find((r: { kind: string; data: { parcel_id: string; event: string } }) => r.kind === 'event' && r.data.parcel_id.endsWith('P1') && r.data.event === event)
    const response = page.waitForResponse(r => r.url().endsWith(path) && r.request().method() === 'POST')
    await page.getByRole('button', { name: `Withdraw ${source.label}`, exact: true }).click()
    const result = await (await response).json()
    expect(result.sandbox.facts[key].state).toBe(index === 0 ? 'SUPPORTED' : 'UNKNOWN')
    expect(result.evaluation.matches_full_reevaluation).toBe(true)
    await expect(inspector).toContainText(index === 0 ? 'SUPPORTED' : 'UNKNOWN')
  }
  await expect(inspector).toContainText('No sufficient supporting set remains')
  await page.getByText('Recalculation verification · incremental matches full reevaluation', { exact: true }).click()
  await expect(page.locator('.sandbox-validation')).toContainText('not a speed benchmark')
})

test('completed case picker opens a saved investigation and invalid cases show an explicit error', async ({ page }) => {
  const state = await completed(page)
  await page.goto('/sandbox')
  await expect(page.getByRole('heading', { name: 'Every answer has dependencies.' })).toBeVisible()
  await page.getByLabel('Completed investigation', { exact: true }).selectOption(state.case_id)
  await expect(page.getByRole('region', { name: 'Original investigation', exact: true })).toBeVisible()
  await expect(page).toHaveURL(`/investigations/${state.case_id}/sandbox`)
  await page.goto('/investigations/not-a-case/sandbox')
  await expect(page.getByRole('alert')).toContainText('Investigation not found')
})
