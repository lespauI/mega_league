import { test, expect } from '@playwright/test';

test.describe('Team Scenarios Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/docs/team_scenarios.html');
  });

  test('page loads with header and team selector', async ({ page }) => {
    await expect(page.locator('.header h1')).toContainText('Сценарии выхода в плей-офф NFL');
    await expect(page.locator('#team-select')).toBeVisible();
    
    const options = await page.locator('#team-select option').allTextContents();
    expect(options.length).toBe(33);
  });

  test('selecting a team displays all sections correctly', async ({ page }) => {
    const teams = await page.locator('#team-select option').evaluateAll(options =>
      options.map(option => (option as HTMLOptionElement).value).filter(Boolean));

    for (const teamName of teams.slice(0, 3)) {
      await test.step(`Verify ${teamName}`, async () => {
        await page.locator('#team-select').selectOption(teamName);

        await expect(page.locator('#team-header')).not.toHaveClass(/hidden/);
        await expect(page.locator('#team-header .team-info h2')).toHaveText(teamName);
        await expect(page.locator('#team-header .subtitle')).toBeVisible();

        await expect(page.locator('#stats-grid')).not.toHaveClass(/hidden/);
        const statCards = page.locator('#stats-grid .stat-card');
        await expect(statCards).toHaveCount(4);

        const labels = await page.locator('#stats-grid .stat-label').allTextContents();
        expect(labels).toContain('Текущий баланс');
        expect(labels).toContain('Шанс выхода в плей-офф');
        expect(labels).toContain('Победа в дивизионе');
        expect(labels).toContain('Bye в первом раунде');

        const statValues = page.locator('#stats-grid .stat-value');
        await expect(statValues).toHaveCount(4);
        for (let i = 0; i < 4; i++) {
          const text = await statValues.nth(i).textContent();
          expect(text?.trim().length).toBeGreaterThan(0);
        }

        await expect(page.locator('#charts-section')).not.toHaveClass(/hidden/);
        await expect(page.locator('#recordChart')).toBeVisible();
        await expect(page.locator('#probChart')).toBeVisible();

        await expect(page.locator('#team-content')).not.toHaveClass(/hidden/);
        await expect(page.locator('#content-placeholder')).toHaveClass(/hidden/);

        await expect(page.locator('.games-table')).toBeVisible();
        const gameRows = page.locator('.games-table tbody tr');
        const gameCount = await gameRows.count();
        expect(gameCount).toBeGreaterThan(0);

        await expect(page.locator('.outcomes-table')).toBeVisible();
        const outcomeRows = page.locator('.outcomes-table tbody tr');
        const outcomeCount = await outcomeRows.count();
        expect(outcomeCount).toBeGreaterThan(0);

        await expect(page.locator('#team-content')).toContainText('Наиболее вероятный исход');
      });
    }
  });

  test('probability labels match the simulation for every team', async ({ page, request }) => {
    const probabilities = await (await request.get('/output/playoff_probabilities.json')).json();
    const label = (n: number) => {
      if (n > 0 && n < 1) return '<1%';
      if (n > 99 && n < 100) return '>99%';
      return n.toFixed(1) + '%';
    };
    expect(Object.keys(probabilities)).toHaveLength(32);
    for (const team of Object.keys(probabilities)) {
      const { playoff_probability: playoff, division_win_probability: division, bye_probability: bye }
        = probabilities[team].simulation_probabilities;
      expect(bye).toBeGreaterThanOrEqual(0);
      expect(bye).toBeLessThanOrEqual(division);
      expect(division).toBeLessThanOrEqual(playoff);
      expect(playoff).toBeLessThanOrEqual(100);
      await page.locator('#team-select').selectOption(team);
      await expect(page.locator('#stats-grid .stat-card:not(:first-child) .stat-value'))
        .toHaveText([playoff, division, bye].map(label));
    }
  });

  test('games table shows valid win/loss probabilities', async ({ page }) => {
    const teams = await page.locator('#team-select option').evaluateAll(options =>
      options.map(option => (option as HTMLOptionElement).value).filter(Boolean));

    for (const teamName of teams.slice(0, 3)) {
      await test.step(`Check game probs for ${teamName}`, async () => {
        await page.locator('#team-select').selectOption(teamName);

        const rows = page.locator('.games-table tbody tr');
        const count = await rows.count();
        expect(count).toBeGreaterThan(0);

        for (let i = 0; i < Math.min(count, 3); i++) {
          const row = rows.nth(i);
          const cells = row.locator('td');
          
          const weekText = await cells.nth(0).textContent();
          expect(weekText).toMatch(/Неделя \d+/);

          const winText = await cells.nth(2).textContent();
          const lossText = await cells.nth(3).textContent();

          const winProb = parseFloat(winText?.replace('%', '') || '0');
          const lossProb = parseFloat(lossText?.replace('%', '') || '0');

          expect(winProb).toBeGreaterThanOrEqual(0);
          expect(winProb).toBeLessThanOrEqual(100);
          expect(lossProb).toBeGreaterThanOrEqual(0);
          expect(lossProb).toBeLessThanOrEqual(100);
        }
      });
    }
  });

  test('resetting selection hides content', async ({ page }) => {
    await page.locator('#team-select').selectOption('Chiefs');
    await expect(page.locator('#team-header')).not.toHaveClass(/hidden/);

    await page.locator('#team-select').selectOption('');
    await expect(page.locator('#team-header')).toHaveClass(/hidden/);
    await expect(page.locator('#stats-grid')).toHaveClass(/hidden/);
    await expect(page.locator('#charts-section')).toHaveClass(/hidden/);
    await expect(page.locator('#team-content')).toHaveClass(/hidden/);
    await expect(page.locator('#content-placeholder')).not.toHaveClass(/hidden/);
  });
});
