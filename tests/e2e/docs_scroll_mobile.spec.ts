import { test, expect } from './fixtures';

test.describe('Графики и таблицы на разных экранах', () => {
  test.use({ hasTouch: true });

  test('Оси графика статистики читаются на телефоне и компьютере', async ({ page }) => {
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
      await expect(chart.locator('.chart-x-name')).toHaveText('X · Процент побед в учтённых играх');
      expect(await chart.locator('.chart-axis-x text').first().evaluate(tick => getComputedStyle(tick).fontSize)).toBe('12px');
    }

    await page.setViewportSize({ width: 390, height: 900 });
    await expect.poll(() => chart.locator('.chart-area').evaluate(area => area.querySelector('svg')?.clientWidth === area.clientWidth)).toBe(true);
    const firstTeam = plot.getByRole('button').first();
    await firstTeam.focus();
    await expect(page.getByRole('tooltip')).toContainText('Учтено игр');
    await page.keyboard.press('Escape');
    await expect(page.getByRole('tooltip')).toBeHidden();
    await plot.getByRole('button').last().tap();
    await expect(page.getByRole('tooltip')).toContainText('Учтено игр');
  });

  test('Графики различают пропуски и нули и указывают источник выносов на 20+ ярдов', async ({ page }) => {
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
    const panel = page.locator('.panel').filter({ hasText: 'Точность field goal с 50+ ярдов' });
    await expect(panel).toHaveJSProperty('open', true);
    await expect(panel).toContainText('Команд на графике: 2 из 4');
    await expect(panel).toContainText('По оси Y все значения одинаковы');
    await expect(panel.locator('.correlation-badge, .chart-fit')).toHaveCount(0);
    await expect(panel.locator('.chart-point')).toHaveCount(2);
    await expect(panel.locator('.chart-point[data-trend]')).toHaveCount(0);
    await expect(panel.locator('.chart-point rect').first()).toHaveCSS('fill', 'rgb(244, 247, 251)');
    await panel.getByText('Нет данных (команд: 2)').click();
    await expect(panel.getByText('No Attempt — Точность field goal с 50+ ярдов: Нет попыток field goal с 50+ ярдов (0 попыток).')).toBeVisible();
    await expect(panel.getByRole('button', { name: /One Miss.*0% \(0 из 1\)/ })).toBeVisible();

    const rushes = page.locator('.panel').filter({ hasText: 'Выносы на 20+ ярдов за игру' });
    await expect(rushes).toHaveJSProperty('open', true);
    await expect(rushes.getByRole('button', { name: /No Attempt.*Выносы на 20\+ ярдов за игру: 1,25/ })).toBeVisible();
    await rushes.getByText('Как считаются показатели').click();
    await expect(rushes.getByText(/выносы · Учтённые игры. Источник — счётчик выносов на 20\+ ярдов/)).toBeVisible();
  });

  test('Лидер по приёмам отображается с позицией, долей приёмов и местом в лиге', async ({ page }) => {
    await page.route('**/output/team_player_usage.csv', route => route.fulfill({
      contentType: 'text/csv',
      body: [
        'team,conference,team_games,total_catches,rushing_attempts,wr1_name,wr1_position,wr1_catches,wr1_share',
        '49ers,NFC,4,57,64,George Kittle,TE,16,28.07017544',
        'Other,AFC,4,25,60,Example Receiver,WR,10,40',
      ].join('\n'),
    }));
    await page.goto('/docs/team_player_usage.html');
    await page.getByText('Лидеры команд по приёмам').click();
    const row = page.getByRole('row').filter({ hasText: '49ers' });
    await expect(row).toContainText('TE George Kittle · 16 из 57 приёмов');
    await expect(row).toContainText('28,07%');
    await expect(row).toContainText('№2 из 2');
    await page.getByLabel('Конференция').selectOption('NFC');
    await expect(row).toContainText('№2 из 2');
  });

  test('Таблица плей-офф видна на телефоне', async ({ page }) => {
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


test('Цвет показывает преимущество по смыслу Y, включая обратные шкалы и SoS', async ({ page, request }) => {
  const { seasonNumber, completedThroughWeek } = await (await request.get('/docs/data/import_metadata.json')).json();
  test.skip(!completedThroughWeek, 'Пока нет результатов регулярного сезона.');
  const cases: [string, string, string, boolean?][] = [
    ['rankings_explorer', 'ptsAgainstPg', 'blue'],
    ['rankings_explorer', 'winPct', 'blue'],
    ['team_stats_explorer', 'pass_ints_per_game', 'red'],
    ['team_stats_explorer', 'def_ints_per_game', 'blue'],
    ['team_stats_explorer', 'pass_rush_ratio', 'neutral'],
    ['team_elo_correlations', 'elo_rank', 'red'],
    ['sos_graphs', 'ranked_sos_avg', 'red'],
    ['sos_graphs', 'past_ranked_sos_avg', 'red'],
    ['sos_graphs', 'total_ranked_sos', 'red'],
    ['sos_graphs', 'remaining_sos', 'red'],
  ];
  if ([1, 2].includes(seasonNumber)) cases.push([`sos_season${seasonNumber}`, 'avg_opp_elo', 'red', true]);
  let current = '';
  for (const [dashboard, metric, above, schedule] of cases) {
    if (dashboard !== current) {
      await page.goto('/docs/' + dashboard + '.html');
      current = dashboard;
      if (schedule) await page.getByText('График', {exact: true}).click();
    }
    const plot = page.locator(schedule ? '#scatter-root' : '[data-y="' + metric + '"]').first();
    if (!schedule) {
      // A filtered or completed schedule can have too few distinct values for a fit.
      const panel = page.locator('.panel').filter({ has: page.locator(`[data-y="${metric}"]`) }).first();
      await expect(page.locator('.panel').first()).toBeVisible();
      if (!await panel.count() && metric === 'remaining_sos') continue;
      await expect(plot.locator('svg')).toBeVisible();
      if (!await plot.locator('.chart-fit').count()) {
        await expect(plot.locator('[data-trend]')).toHaveCount(0);
        continue;
      }
    }
    await expect(plot.locator('.chart-fit')).toBeVisible();
    const points = await plot.evaluate(root => {
      const line = root.querySelector('.chart-fit')!;
      const [x1, x2, y1, y2] = ['x1', 'x2', 'y1', 'y2'].map(key => Number(line.getAttribute(key)));
      return Array.from(root.querySelectorAll<SVGGElement>('.chart-point, .pt'), point => {
        const { e: x, f: y } = point.transform.baseVal.getItem(0).matrix;
        const delta = y - (y1 + (y2 - y1) * (x - x1) / (x2 - x1));
        return { delta, fill: getComputedStyle(point.querySelector('rect')!).fill };
      });
    });
    const colors = {blue: 'rgb(219, 234, 254)', red: 'rgb(254, 226, 226)', neutral: 'rgb(244, 247, 251)'};
    expect(points.length, metric).toBeGreaterThan(1);
    for (const {delta, fill} of points) {
      if (Math.abs(delta) < 0.001) continue;
      const blue = (delta < 0) === (above === 'blue');
      expect(fill, metric).toBe(above === 'neutral' ? colors.neutral : blue ? colors.blue : colors.red);
    }
  }
});
