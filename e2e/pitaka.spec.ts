import { test, expect } from '@playwright/test'

// the pitaka.lk reader (web-pitaka, server -flavor pitaka on the fixture db): projects pitaka-desktop and pitaka-phone,
// baseURL .../main/
const text = '[data-testid="text-tab"]'
const setMode = async (page: import('@playwright/test').Page, mode: string) => {
  await page.evaluate(m => localStorage.setItem('pitaka.lk-settings-1', JSON.stringify({ readingMode: m })), mode)
  await page.reload()
  await page.locator(`${text} .entry`).first().waitFor()
}

test('home page: the name and where to start', async ({ page }) => {
  await page.goto('./')
  await expect(page.getByTestId('welcome')).toContainText('සරල සිංහල ත්‍රිපිටකය')
  await expect(page.getByTestId('forum-link')).toHaveAttribute('href', 'https://ask.tipitaka.lk/') // another site: a new window
  await expect(page.getByTestId('forum-link')).toHaveAttribute('target', '_blank')
  await page.getByTestId('start-links').getByText('ධම්මපදය').click()
  await expect(page).toHaveURL(/\/main\/kn-dhp$/)
  await expect(page.locator(`${text} [data-lang="sinh"]`).first()).toBeVisible()
})

test('Sinhala is the default reading mode, the pāḷi only where there is no translation', async ({ page }) => {
  await page.goto('dn-1-1')
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'sinh')
  await expect(page.locator(`${text} [data-lang="sinh"]`).filter({ hasText: 'භාග්‍යවතුන්' }).first()).toBeVisible()
  // every pāḷi entry shown in the Sinhala mode is an untranslated one
  const pali = await page.locator(`${text} [data-lang="pali"]`).count()
  expect(await page.locator(`${text} .untranslated[data-lang="pali"]`).count()).toBe(pali)
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', 'https://pitaka.lk/main/dn-1-1')
})

test('the reading modes', async ({ page, isMobile }) => {
  await page.goto('dn-1-1')
  await setMode(page, 'pali')
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'pali')
  await expect(page.locator(`${text} [data-lang="sinh"]`)).toHaveCount(0)
  await setMode(page, 'interleaved')
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'interleaved')
  await expect(page.locator(`${text} .entry-sinh-under`).first()).toBeVisible()
  await expect(page.locator(`${text} .entry-pali-under`).first()).toBeVisible()
  // side by side on wide screens; a phone shows it interleaved
  await setMode(page, 'side')
  await expect(page.locator(text)).toHaveAttribute('data-mode', isMobile ? 'interleaved' : 'side')
  await expect(page.locator(`${text} .pair-2`)).toHaveCount(isMobile ? 0 : await page.locator(`${text} [data-eind]`).count())
})

test('the mode picker and its setting', async ({ page, isMobile }) => {
  await page.goto('dn-1-1')
  await page.locator(`${text} .entry`).first().waitFor()
  if (isMobile) await page.getByTestId('panel-toggle').click()
  const picker = page.getByTestId(isMobile ? 'panel-mode' : 'app-bar').getByTestId('reading-mode')
  await picker.getByTestId('mode-interleaved').click()
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'interleaved')
  expect(JSON.parse(await page.evaluate(() => localStorage.getItem('pitaka.lk-settings-1') || '{}')).readingMode).toBe('interleaved')
  expect(await page.evaluate(() => localStorage.getItem('tipitaka.lk-settings-2'))).toBeNull()
})

test('links carry their language as on tipitaka.lk: a /pali link shows the pāḷi until a mode is picked', async ({ page, isMobile }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard',
    { value: { writeText: async (t: string) => { (window as unknown as { copied: string }).copied = t } } }))
  await page.goto('dn-1-1/pali')
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'pali')
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', 'https://pitaka.lk/main/dn-1-1')
  expect(await page.evaluate(() => localStorage.getItem('pitaka.lk-settings-1'))).toBeNull() // the setting stays
  // a paragraph's link: from the side it was taken from
  const cell = page.locator(`${text} [data-lang="pali"]`).filter({ has: page.getByTestId('entry-options') }).first()
  await cell.hover()
  await cell.getByTestId('entry-options').click()
  await page.getByText('link එකක් ලබාගන්න').click()
  await expect.poll(() => page.evaluate(() => (window as unknown as { copied?: string }).copied))
    .toMatch(/^https:\/\/pitaka\.lk\/main\/dn-1-1\/\d+-\d+\/pali$/)
  if (isMobile) await page.getByTestId('panel-toggle').click()
  const picker = page.getByTestId(isMobile ? 'panel-mode' : 'app-bar').getByTestId('reading-mode')
  await expect(picker.getByTestId('mode-pali')).toHaveAttribute('aria-pressed', 'true')
  await picker.getByTestId('mode-sinh').click()
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'sinh')
  await page.goto('dn-1-1/0-3/sinh')
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'sinh')
})

test('a part without translation: the pāḷi with a note, no mode picker', async ({ page }) => {
  await page.goto('vp-prj')
  await expect(page.getByTestId('translation-coming')).toBeVisible()
  await expect(page.locator(text)).toHaveAttribute('data-mode', 'pali')
  await expect(page.getByTestId('reading-mode')).toHaveCount(0)
})

test('a pāḷi word opens the dictionary, without an aṭṭhakathā tab', async ({ page }) => {
  await page.goto('dn-1-1')
  await setMode(page, 'pali')
  await page.locator(`${text} [data-lang="pali"] .w`).nth(5).click()
  await expect(page.getByTestId('inline-dict')).toBeVisible()
  await expect(page.getByTestId('dict-tab-setting')).toBeVisible()
  await expect(page.getByTestId('dict-tab-atta')).toHaveCount(0)
})

test('no footnotes, scans or columns', async ({ page }) => {
  await page.goto('dn-1')
  await page.locator(`${text} .entry`).first().waitFor()
  await setMode(page, 'side')
  await expect(page.locator('.fn-pointer')).toHaveCount(0)
  await expect(page.getByTestId('page-number')).toHaveCount(0)
  await expect(page.getByTestId('scan-toggle')).toHaveCount(0)
  await expect(page.getByTestId('tabs-bar')).toHaveCount(0)
})

test('next / previous sutta: one sutta at a time, its url under /main', async ({ page, isMobile }) => {
  test.skip(isMobile, 'the app bar has the prev / next buttons on wide screens')
  await page.goto('dn-1')
  await page.locator(`${text} .entry`).first().waitFor()
  await page.getByTestId('next-sutta').click()
  await expect(page).toHaveURL(/\/main\/dn-1-1$/)
  await page.getByTestId('prev-sutta').click()
  await expect(page).toHaveURL(/\/main\/dn-1$/)
  await expect(page.locator(text)).toHaveCount(1)
})

test('the stars of the old Sarala Tipitaka site and app (main-bookmarks: its node ids) become stars here, once', async ({ page }) => {
  await page.goto('./')
  // 15100 = dn-1-1; 15110 = dn-1-2 is not in the fixture; 99999999 was never an id
  await page.evaluate(() => { localStorage.removeItem('pitaka.lk-old-bookmarks-migrated'); localStorage.setItem('main-bookmarks', '[15100,15110,99999999,15100]') })
  await page.goto('bookmarks')
  const items = page.getByTestId('bookmark-item')
  await expect(items).toHaveCount(1)
  await expect(items.first().getByTestId('tipitaka-link')).toBeVisible()
  expect(await page.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('pitaka.lk-bookmarks-1')!)))).toEqual(['dn-1-1::sinh'])
  // a star taken off does not come back
  await items.first().getByTestId('bookmark').click()
  await expect(items).toHaveCount(0)
  await page.reload()
  await expect(page.getByTestId('bookmarks-message')).toBeVisible()
  await expect(items).toHaveCount(0)
})
