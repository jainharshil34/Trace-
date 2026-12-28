import { test, expect } from '@playwright/test'

test('lab streams isolated reports and preserves cancelled runs', async ({ page }) => {
  test.setTimeout(150000)
  await page.goto('/simulations')
  const button = (name: string) => page.getByRole('button',{name,exact:true})
  for (const title of ['01 · Impersonation','02 · Fake reviews','03 · Bad work']) {
    await button(title).click()
    await button('Reset').click()
    await expect(page.getByText('Participant profiles')).toBeVisible({timeout:30000})
    if (title.startsWith('01')) {
      await button('Step').click()
      await expect(page.getByText(/paused · 1/)).toBeVisible({timeout:10000})
      await button('Cancel').click()
      await expect(page.getByText(/cancelled · 1/)).toBeVisible()
      await button('Reset').click()
    }
    await button('Run').click()
    await expect(page.getByText('Requested defensive behaviour observed.',{exact:true})).toBeVisible({timeout:35000})
    await page.getByText(/Verification result committed/).click()
    await expect(page.locator('details[open] pre').first()).toBeVisible()
  }
  await page.setViewportSize({width:390,height:844})
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
})
