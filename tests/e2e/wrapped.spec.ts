import { test, expect } from './fixtures';

test('Wrapped starts at the team picker and returns there after a story', async ({ page }) => {
  await page.goto('/wrapped/');
  await expect(page).toHaveTitle('MEGA Wrapped 2026');
  await expect(page.locator('#clubs button')).toHaveCount(32);
  await expect(page.locator('#picker a')).toHaveCount(0);
  await page.getByRole('button', {name: 'Giants', exact: true}).click();
  await expect(page.locator('#tracks button')).toHaveCount(12);
  await expect(page.locator('#post')).toHaveAttribute('aria-label', /24–4.*26:36.*Плей-офф.*3–1/);
  await page.getByRole('button', {name: 'Итоги', exact: true}).click();
  const [poster] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', {name: 'Сохранить PNG'}).click(),
  ]);
  expect(poster.suggestedFilename()).toBe('MEGA-2026-Giants-12.png');
  await page.keyboard.press('Escape');
  await expect(page.locator('#picker #sound')).toBeVisible();
  await expect(page.locator('#music')).toHaveJSProperty('paused', true);
});
