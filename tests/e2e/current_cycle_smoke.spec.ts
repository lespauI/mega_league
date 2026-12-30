import { test, expect } from './fixtures';

// These checks derive their cycle and team expectations from the current import,
// rather than relying on a player, team assignment, or franchise calendar year.
test.describe('Current-cycle publication', () => {
  test('roster trend uses the active snapshot and explains changes', async ({ page, request }) => {
    const meta = await (await request.get('/docs/data/import_metadata.json')).json();
    test.skip(!meta.completedThroughWeek, 'Weekly is published once games are played');
    await page.goto('/docs/weekly/roster.html');
    await page.getByRole('dialog').getByRole('button', {name: 'Bears', exact: true}).click();
    await expect(page.locator('#league a')).toHaveCount(32);
    const history = await page.evaluate(() => {
      const points = (window as any).rosterHistory.points;
      const code = (document.querySelector('#team') as HTMLSelectElement).value;
      const changes = points.map((p: any, i: number) => i ?
        Math.abs(p.teams[code].score - points[i-1].teams[code].score) : 0);
      const {score, absolute} = points.at(-1).teams[code];
      return {id: points.at(-1).source, count: points.length, jump: changes.findIndex((v: number) => v>=2),
        relative: score.toFixed(1).replace('.', ','), absolute: absolute.toFixed(1).replace('.', ',')};
    });
    expect(history.id).toBe(meta.snapshotId);
    const points = page.locator('#timeline [data-point]');
    await expect(points).toHaveCount(history.count);
    if (history.jump >= 0) {
      await points.nth(history.jump).hover();
      await expect(page.locator('#jump-tip')).toBeVisible();
      await expect(page.locator('.factors p').first()).toBeVisible();
    }
    await points.last().focus();
    await expect(points.last()).toHaveAttribute('aria-pressed', 'true');
    const [peer] = await page.selectOption('#compare', {index: 1});
    const strength = page.locator('.summary-row > div:nth-child(2) strong');
    await expect(strength).toHaveText(history.relative);
    await page.locator('[data-scale="absolute"]').click();
    await expect(page).toHaveURL(/scale=absolute/);
    await expect(strength).toHaveText(history.absolute);
    await expect(page.locator('.factors > div')).toHaveCount(5);
    await expect(points.last()).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('#compare')).toHaveValue(peer);
    // A flat SVG segment has zero bounding-box height even when stroked.
    const peerSegments = page.locator('.trace.peer');
    await expect(peerSegments).toHaveCount(history.count - 1);
    await expect(page.locator('#timeline circle[r="4"]').first()).toBeVisible();
    expect(await peerSegments.evaluateAll(paths => paths.every(path =>
      (path as SVGPathElement).getTotalLength() > 0 && getComputedStyle(path).stroke !== 'none'
    ))).toBe(true);
    await page.setViewportSize({width: 360, height: 740});
    await expect(page.locator('#timeline svg')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360);
    await page.reload();
    await expect(strength).toHaveText(history.absolute);
    await page.locator('[data-scale="relative"]').click();
    await expect(strength).toHaveText(history.relative);
  });

  test('weekly navigation opens the playoff chart', async ({ page }) => {
    await page.goto('/index.html');
    const active = await page.evaluate(() => (window as any).MEGA?.rooting.games.length);
    test.skip(!active, 'No upcoming games');
    if (new URL(page.url()).pathname.endsWith('/newyear.html')) {
      await page.goto('/index.html#leverage');
      await expect(page).toHaveURL(/playoffs\.html.*#leverage$/);
      return;
    }
    await expect(page.locator('#leverage')).toHaveCount(0);
    const featured = await page.evaluate(() => !!(window as any).MEGA.watch);
    await expect(page.locator('.swing-row')).toHaveCount(featured ? 2 : 0);
    if (featured) {
      await page.locator('#watch a[href$="#leverage"]').click();
    } else {
      await page.goto('/docs/weekly/playoffs.html#leverage');
    }
    await expect(page).toHaveURL(/playoffs\.html.*#leverage$/);
  });

  test('weekly playoff chart anchors logos and outcomes to the same probability scale', async ({ page, request }) => {
    const meta = await (await request.get('/docs/data/import_metadata.json')).json();
    test.skip(!meta.completedThroughWeek, 'Weekly is published once games are played');
    await page.goto('/docs/weekly/playoffs.html?team=CHI#leverage');
    test.skip(!await page.evaluate(() => (window as any).MEGA.rooting.games.length), 'No upcoming games');
    await expect(page.locator('.rail a[href="#leverage"]')).toHaveAttribute('aria-current', 'location');
    const chart = page.locator('#leverage');
    await expect(chart.locator('.swing-row')).toHaveCount(32);
    for (const width of [1440, 320]) {
      await page.setViewportSize({width, height: 800});
      const errors = await chart.evaluate(async figure => {
        await document.fonts.ready;
        const {rooting, teams, playoffProbabilities} = (window as any).MEGA;
        return rooting.teams.flatMap(({team, playoffProbability}: any) => {
          const code = teams.find((t: any) => t.names[0] === team).code;
          const row = figure.querySelector<HTMLAnchorElement>(`a.swing-row[href*="?team=${code}"]`)!;
          const bounds = row.getBoundingClientRect();
          const logo = row.querySelector('img')!.getBoundingClientRect();
          const x = (logo.left + logo.width / 2 - bounds.left) / bounds.width;
          if (Math.abs(x - playoffProbability) > .001) return [team + ' current'];
          for (const label of row.querySelectorAll('b,.idle')) {
            const box = label.getBoundingClientRect();
            if (box.left < 0 || box.right > innerWidth || (box.left < logo.right && box.right > logo.left))
              return [team + ' label'];
          }
          const game = rooting.games.find((g: any) => [g.home, g.away].includes(team));
          const status = playoffProbabilities[team];
          if (!game || status.clinched || status.eliminated ||
              !game.outcomes.H.teams[team].reliable || !game.outcomes.A.teams[team].reliable)
            return row.querySelector('.idle') && !row.querySelector('.wing') ? [] : [team + ' idle'];
          if (new URL(row.href).searchParams.get('game') !== String(game.id)) return [team + ' game'];
          for (const side of ['home','away']) {
            const result = game.outcomes[side === 'home' ? 'H' : 'A'].teams[team];
            const kind = team === game[side] ? 'win' : 'loss';
            const mark = row.querySelector<HTMLElement>('.' + kind);
            const value = parseFloat(mark?.style.getPropertyValue('--end') || '') / 100;
            if (!Number.isFinite(value) || Math.abs(value - result.playoffProbability) > 1e-8)
              return [team + ' ' + kind];
          }
          return [];
        });
      });
      expect(errors).toEqual([]);
    }
    const match = chart.locator('a[href*="&game="]').first();
    const id = new URL(await match.getAttribute('href')!, page.url()).searchParams.get('game')!;
    await match.click();
    await expect(page.locator('#game')).toHaveValue(id);
  });

  test('home keeps roster rankings and opens the selected matchup, standings and schedule', async ({ page, request }) => {
    const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto('/index.html');
    if (metadata.completedThroughWeek > 0) {
      await expect(page.locator('body')).toHaveAttribute('data-page', 'home');
      const latest = await page.evaluate(() => {
        const { awards } = (window as any).MEGA;
        return awards.weeks.filter(({ summary: s }: any) => s.scheduledGames > 0 &&
          s.completedGames === s.scheduledGames).at(-1)?.weekIndex;
      });
      if (latest === undefined) {
        await expect(page.locator('h1')).toContainText('Ждём завершения');
        await page.goto('/catalog.html');
      } else {
        const special = new URL(page.url()).pathname.endsWith('/newyear.html');
        if (special) {
          await expect(page.locator('#annualPeriod a')).toHaveAttribute('href', `edition.html?week=${latest}#scores`);
          // The special edition links to the previous regular issue for the league chart.
          await page.locator(`#annual a[href="home.html?week=${latest - 1}"]`).first().click();
        }
        await expect(page.locator('#issue')).toHaveValue(String(special ? latest - 1 : latest));
        await expect(page.locator('#ranking g[data-team]')).toHaveCount(32);
        expect(await page.evaluate(() => (window as any).MEGA.weekly.snapshotId)).toBe(metadata.snapshotId);
        await page.locator('footer a[href$="catalog.html"]').click();
      }
    }
    await expect(page.locator('a[href*="roster_cap_tool"], a[href*="depth_chart"]')).toHaveCount(0);
    await expect(page.locator('a[href="docs/power_rankings_roster.html"]')).toBeVisible();
    await expect(page.locator('a[href="docs/power_rankings_roster_charts.html"]')).toBeVisible();
    if (metadata.completedThroughWeek === 0) return;

    const actions = page.locator('#actions a');
    await expect(actions).toHaveCount(3);
    await expect(actions.last()).toBeInViewport({ ratio: 1 });
    if (metadata.nextScheduledWeek < 18) {
      await expect(page.locator('a[href*="week18_simulator"]')).toHaveCount(0);
    }
    const option = page.locator('#team option[data-opponent]').first();
    if (!await option.count()) {
      expect(metadata.completedThroughWeek).toBe(18);
      return;
    }
    const team = await option.innerText();
    const opponent = (await option.getAttribute('data-opponent'))!;
    await page.selectOption('#team', team);
    await expect(page.locator('#next')).toContainText(opponent);
    await actions.first().click();
    await expect(page.locator('#my-team-select')).toHaveValue(team);
    await expect(page.locator('#opp-team-select')).toHaveValue(opponent);

    const rates = await page.evaluate(async () => {
      const { MegaData, d3 } = globalThis as any;
      const rows = await MegaData.loadCsv('performance_teams', (text: string) => d3.csvParse(text));
      return Object.fromEntries(rows.map((r: any) => [r.displayName,
        [r.offTotalYds, r.defTotalYds].map(v => +r.performanceGames ? d3.format('.1f')(+v / +r.performanceGames) : null)
      ]));
    });
    for (const [label, mine, theirs] of [
      ['Нападение против защиты', rates[team][0], rates[opponent][1]],
      ['Защита против нападения', rates[team][1], rates[opponent][0]],
    ]) {
      const row = page.locator('.metric-row').filter({ hasText: label + ' · ярды за игру' });
      await expect(row).toBeVisible();
      if (mine !== null) await expect(row).toContainText('Вы: ' + mine);
      if (theirs !== null) await expect(row).toContainText('Соперник: ' + theirs);
    }
    await page.goBack();
    await expect(page.locator('#team')).toHaveValue(team);
    await actions.nth(1).click();
    await expect(page.locator('tr[aria-current="true"]')).toHaveAttribute('data-team', team);
    await page.goBack();
    await actions.last().click();
    if ([1, 2].includes(metadata.seasonNumber)) {
      await expect(page.locator('#o_team')).toHaveValue(team);
      await expect(page.locator('#opp-tbody tr')).toHaveCount(1);
      await expect(page.locator('#opp-tbody')).toContainText(opponent);
    }
  });

  test('performance excludes Force Wins and explains the policy', async ({ page, request }) => {
    const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
    test.skip(metadata.completedThroughWeek === 0, 'Regular-season performance is pending.');
    await page.goto('/docs/matchup_gameplan.html');
    const result = await page.evaluate(async () => {
      const data = (globalThis as any).MegaData;
      const d3 = (globalThis as any).d3;
      const raw = await data.loadCsv('games', (text: string) => d3.csvParse(text));
      const adjusted = await data.loadCsv('performance_games', (text: string) => d3.csvParse(text));
      const provenance = await data.loadJson('performance_provenance');
      const cycle = await data.getManifest();
      const forceWin = (g: any) => [g.home_fw, g.away_fw].some(v => String(v).toLowerCase() === 'true' || String(v) === '1');
      const current = raw.filter((g: any) => Number(g.seasonIndex) === cycle.cycle.csvSeasonIndex &&
        Number(g.stageIndex) === 1 && Number(g.weekIndex) >= 0 && Number(g.weekIndex) < 18 &&
        !['1', 'true'].includes(String(g.is_superseded).toLowerCase()));
      return {
        expected: current.filter((g: any) => !forceWin(g)).map((g: any) => g.id).sort(),
        actual: adjusted.map((g: any) => g.id).sort(),
        excluded: provenance.excludedGames,
        complete: provenance.complete,
        unavailableZero: data.isNumeric(null) || data.isNumeric(''),
      };
    });
    expect(result.actual).toEqual(result.expected);
    expect(result.complete).toBe(true);
    expect(result.unavailableZero).toBe(false);
    await expect(page.locator('[data-performance-summary]')).toContainText(`исключены матчи с Force Win (${result.excluded})`);
    await expect(page.locator('[data-performance-summary]')).toContainText('Официальная таблица');
  });
  test('playoff table labels the active snapshot week', async ({ page, request }) => {
    const response = await request.get('/docs/data/import_metadata.json');
    const metadata = await response.json();
    test.skip(metadata.completedThroughWeek === 0, 'Regular-season results are pending.');
    await page.goto('/docs/playoff_race_table.html');
    await expect(page.locator('.subtitle')).toHaveText(
      `Неделя ${metadata.completedThroughWeek} · Турнирная таблица и вероятности выхода в плей-офф`
    );
    await expect(page).toHaveTitle(`Гонка за плей-офф MEGA League - Неделя ${metadata.completedThroughWeek}`);
  });

  for (const dashboard of [
    'team_stats_explorer', 'team_stats_correlations', 'team_player_usage',
    'rankings_explorer', 'power_rankings_roster_charts', 'team_elo_correlations',
    'sos_graphs', 'sos_graphs_season1',
  ]) {
    test(`${dashboard} renders current-data charts`, async ({ page, request }) => {
      const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
      test.skip(metadata.completedThroughWeek === 0 && dashboard !== 'power_rankings_roster_charts',
        'Regular-season results are pending.');
      test.skip(dashboard === 'sos_graphs_season1' && metadata.seasonNumber !== 1, 'Season 1 is historical.');
      const errors: string[] = [];
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(`/docs/${dashboard}.html`);
      await expect(page.locator('svg').first()).toBeVisible({ timeout: 15_000 });
      if (dashboard !== 'sos_graphs_season1') {
        const panels = page.locator('details.panel');
        await expect(panels.first()).toBeVisible();
        await expect(page.locator('details.panel:not([open])')).toHaveCount(0);
        await panels.first().locator(':scope > summary').click();
        await expect(panels.first()).toHaveJSProperty('open', false);
        await expect(panels.last()).toHaveJSProperty('open', true);
      }
      expect(errors).toEqual([]);
    });
  }

  test('active ELO table renders current teams', async ({ page, request }) => {
    const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
    const errors: string[] = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(`/docs/sos_season${metadata.seasonNumber}.html`);
    await expect(page.locator('#tbody tr').first()).toBeVisible({ timeout: 15_000 });
    await expect(page.locator('#error')).toHaveText('');
    await expect(page.locator('#elo-source-label')).toContainText(
      metadata.eloSourceWeek === 0 ? 'на начало сезона' : `неделя ${metadata.eloSourceWeek}`
    );
    if ([1, 2].includes(metadata.seasonNumber)) {
      const teams = await page.locator('#tbody tr').count();
      await page.getByText('Соперники', { exact: true }).click();
      const colors = await page.locator('#opp-tbody .opp-badge').evaluateAll(
        badges => new Set(badges.map(badge => (badge as HTMLElement).style.backgroundColor)).size
      );
      expect(colors).toBeGreaterThan(1);
      await page.getByText('График', { exact: true }).click();
      const scatter = page.locator('#scatter-root svg');
      await expect(scatter.locator('.pt')).toHaveCount(teams);
      expect(await scatter.evaluate((svg: SVGSVGElement) => {
        const bounds = svg.getBoundingClientRect();
        return Array.from(svg.querySelectorAll('.pt')).every(point => {
          const marker = point.getBoundingClientRect();
          return marker.left >= bounds.left && marker.right <= bounds.right &&
            marker.top >= bounds.top && marker.bottom <= bounds.bottom;
        });
      })).toBe(true);
    }
    expect(errors).toEqual([]);
  });

  test('matchup helper populates its team selectors', async ({ page, request }) => {
    const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
    test.skip(metadata.completedThroughWeek === 0, 'Regular-season performance is pending.');
    await page.goto('/docs/matchup_gameplan.html');
    await expect(page.locator('#my-team-select option')).not.toHaveCount(0);
    await expect(page.locator('#opp-team-select option')).not.toHaveCount(0);
    await expect(page.locator('#matchup-overview')).not.toContainText('Не удалось загрузить');
  });

  test('season-opening navigation shows the schedule and pending reports', async ({ page, request }) => {
    const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
    test.skip(metadata.completedThroughWeek !== 0, 'The regular season has results.');
    await page.goto('/index.html');
    await expect(page.getByRole('heading', { name: new RegExp(`Сезон ${metadata.seasonNumber}`) })).toBeVisible();
    await expect(page.locator(`a[href="docs/sos_season${metadata.seasonNumber}.html"]`)).toBeVisible();
    await expect(page.getByText('Статистика регулярки и прогнозы плей-офф появятся после первых матчей.')).toBeVisible();
    await expect(page.locator('a[href="docs/playoff_race_table.html"]')).toHaveCount(0);
  });

  test('every declared browser dataset is available', async ({ request, baseURL }) => {
    const response = await request.get('/docs/data/data_manifest.json');
    expect(response.ok()).toBeTruthy();
    const manifest = await response.json();
    expect(manifest.schemaVersion).toBe(1);
    expect(manifest.snapshotId).toBeTruthy();
    const metadata = await (await request.get('/docs/data/import_metadata.json')).json();
    expect(manifest.cycle.csvSeasonIndex).toBe(metadata.seasonIndex);
    expect(manifest.cycle.eloSourceWeek).toBe(metadata.eloSourceWeek);
    const manifestURL = new URL('/docs/data/data_manifest.json', baseURL);
    for (const [key, relative] of Object.entries(manifest.data)) {
      const data = await request.get(new URL(relative as string, manifestURL).href);
      expect(data.ok(), key).toBeTruthy();
      expect((await data.body()).length, key).toBeGreaterThan(0);
    }
  });

  test('browser modules resolve data independently of the current page', async ({ page }) => {
    await page.goto('/index.html');
    await page.addScriptTag({ url: '/docs/shared/data.js' });
    const result = await page.evaluate(async () => {
      const data = (globalThis as any).MegaData;
      const response = await fetch(await data.getDataUrl('teams'));
      return { ok: response.ok, text: await response.text() };
    });
    expect(result.ok).toBeTruthy();
    expect(result.text).toContain('displayName');
  });

  test('usage dashboard shows a visible error when its manifest cannot load', async ({ page }) => {
    await page.route('https://cdn.jsdelivr.net/npm/d3@7', route => route.fulfill({
      status: 200,
      contentType: 'application/javascript',
      body: `window.d3 = { select: selector => ({ text: value => { document.querySelector(selector).textContent = value; } }) };`,
    }));
    await page.route('**/docs/data/data_manifest.json', route => route.fulfill({ status: 404, body: 'missing manifest' }));
    await page.goto('/docs/team_player_usage.html');
    await expect(page.locator('#error')).toContainText(/Не удалось загрузить данные по игрокам: Ошибка загрузки манифеста/);
  });

  test('shared Season 1 and 2 shell resolves ELO module under a project subpath', async ({ page, baseURL }) => {
    const requestedModules: string[] = [];
    page.on('request', request => {
      const url = new URL(request.url());
      if (url.pathname.endsWith('/elo_sos.js')) requestedModules.push(url.pathname);
    });
    await page.route('https://cdn.jsdelivr.net/npm/d3@7', route => route.fulfill({
      status: 200,
      contentType: 'application/javascript',
      body: `window.d3 = { select: selector => ({ text: value => { document.querySelector(selector).textContent = value; } }) };`,
    }));
    await page.route('**/league/**', async route => {
      const url = new URL(route.request().url());
      if (url.pathname === '/league/docs/data/data_manifest.json') {
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            schemaVersion: 1,
            snapshotId: 'subpath-fixture',
            cycle: {
              edition: 'Madden 27',
              csvSeasonIndex: 4,
              displaySeason: 5,
              calendarYear: 2030,
              completedThroughWeek: 12,
              exportWeekIndex: 12,
              eloSourceWeek: 8,
            },
            data: {},
          }),
        });
      }
      url.pathname = url.pathname.replace(/^\/league/, '') || '/';
      const response = await route.fetch({ url: url.href });
      return route.fulfill({ response });
    });

    for (const season of [1, 2]) {
      await page.goto(new URL(`/league/docs/sos_season${season}.html`, baseURL).href);
      await expect(page.locator('#error')).toContainText(`Страница для сезона ${season}`);
      await expect(page.locator('#error')).toContainText('данные Madden 27 за сезон 5');
    }
    expect(requestedModules).toContain('/league/docs/shared/elo_sos.js');
    expect(requestedModules).not.toContain('/league/docs/elo_sos.js');
  });
});
