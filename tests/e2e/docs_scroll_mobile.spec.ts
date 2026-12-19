import { test, expect } from './fixtures';

test.describe('Chart and table layouts', () => {
  test.use({ hasTouch: true });

  test('team statistics chart fits mobile and desktop widths with readable axes', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 900 });
    await page.goto('/docs/team_stats_explorer.html');
    const chart = page.locator('.chart-wrap').first();
    const plot = chart.locator('svg');
    await expect(plot).toBeVisible();

    for (const width of [360, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      await expect.poll(() => chart.locator('.chart-area').evaluate(area => area.querySelector('svg')?.clientWidth === area.clientWidth)).toBe(true);
      await expect.poll(() => chart.evaluate(wrap => wrap.scrollWidth <= wrap.clientWidth)).toBe(true);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      await expect(chart.locator('.chart-x-name')).toHaveText('X · Performance Win %');
      expect(await chart.locator('.chart-axis-x text').first().evaluate(tick => getComputedStyle(tick).fontSize)).toBe('12px');
    }

    await page.setViewportSize({ width: 390, height: 900 });
    await expect.poll(() => chart.locator('.chart-area').evaluate(area => area.querySelector('svg')?.clientWidth === area.clientWidth)).toBe(true);
    const firstTeam = plot.getByRole('button').first();
    await firstTeam.focus();
    await expect(page.getByRole('tooltip')).toContainText('Eligible games');
    await page.keyboard.press('Escape');
    await expect(page.getByRole('tooltip')).toBeHidden();
    await plot.getByRole('button').last().tap();
    await expect(page.getByRole('tooltip')).toContainText('Eligible games');
  });

  test('chart definitions distinguish missing attempts and identify the long-rush counter', async ({ page }) => {
    await page.route('**/output/team_aggregated_stats.csv', route => route.fulfill({
      contentType: 'text/csv',
      body: [
        'team,conference,performance_games,win_pct,fg_50plus_pct,fg_50plus_att,fg_50plus_made,explosive_plays_per_game,rush_20plus',
        'No Attempt,AFC,4,0.25,0,0,0,1.25,5',
        'One Miss,AFC,4,0.5,0,1,0,0,0',
        'Two Misses,NFC,4,0.75,0,2,0',
        'Missing Rate,NFC,4,1,,2,1',
      ].join('\n'),
    }));
    await page.goto('/docs/team_stats_explorer.html');
    const panel = page.locator('.panel').filter({ hasText: 'Performance Win % vs 50+ Yard Field Goal Rate' });
    await expect(panel).toHaveJSProperty('open', true);
    await expect(panel).toContainText('2 of 4 teams');
    await expect(panel).toContainText('The Y axis is constant');
    await expect(panel.locator('.correlation-badge, .chart-fit')).toHaveCount(0);
    await expect(panel.locator('.chart-point')).toHaveCount(2);
    await panel.getByText('Unavailable values (2 teams)').click();
    await expect(panel.getByText('No Attempt — 50+ Yard Field Goal Rate: No 50+ yard field goal attempts (0 attempts).')).toBeVisible();
    await expect(panel.getByRole('button', { name: /One Miss.*0% \(0 of 1\)/ })).toBeVisible();

    const rushes = page.locator('.panel').filter({ hasText: 'Performance Win % vs 20+ Yard Rushes per Game' });
    await expect(rushes).toHaveJSProperty('open', true);
    await expect(rushes.getByRole('button', { name: /No Attempt.*20\+ Yard Rushes per Game: 1.25/ })).toBeVisible();
    await rushes.getByText('Metric definitions').click();
    await expect(rushes.getByText(/rushes · Eligible games. Uses the 20\+ yard rush counter/)).toBeVisible();
  });

  test('usage shows the position, catch count, and league share rank for a qualified leader', async ({ page }) => {
    await page.route('**/output/team_player_usage.csv', route => route.fulfill({
      contentType: 'text/csv',
      body: [
        'team,conference,team_games,total_catches,rushing_attempts,wr1_name,wr1_position,wr1_catches,wr1_share',
        '49ers,NFC,4,57,64,George Kittle,TE,16,28.07017544',
        'Other,AFC,4,25,60,Example Receiver,WR,10,40',
      ].join('\n'),
    }));
    await page.goto('/docs/team_player_usage.html');
    await page.getByText('Catch leaders by team').click();
    const row = page.getByRole('row').filter({ hasText: '49ers' });
    await expect(row).toContainText('TE George Kittle · 16 of 57 catches');
    await expect(row).toContainText('28.07%');
    await expect(row).toContainText('#2 of 2');
    await page.getByLabel('Conference').selectOption('NFC');
    await expect(row).toContainText('#2 of 2');
  });

  test('playoff_race_table standings table is visible on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 430, height: 900 });
    await page.goto('/docs/playoff_race_table.html');

    const table = page
      .locator('.conference-section')
      .first()
      .locator('table')
      .first();
    await expect(table).toBeVisible();

    const { scrollWidth, clientWidth } = await table.evaluate((el) => ({
      scrollWidth: (el as HTMLElement).scrollWidth,
      clientWidth: (el as HTMLElement).clientWidth || (el as HTMLElement).offsetWidth,
    }));

    expect(scrollWidth).toBeGreaterThanOrEqual(clientWidth);
  });
});

