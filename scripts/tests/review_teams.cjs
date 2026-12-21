// Local, unpublished integration preview. Run after scripts/review_analytics.py.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

const entry = pathToFileURL(path.resolve(__dirname, '../../analytics_ui/index.html'));
const sections = ['power', 'gm', 'luck', 'allplay', 'form', 'dna'];

async function check(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: width < 600 ? 844 : 960 } });
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('requestfailed', req => errors.push(req.url()));
  await page.goto(entry.href + '?team=NYG#power');
  const select = page.locator('#team');
  const codes = await page.evaluate(() => window.MEGA.teams.map(t => t.code));
  assert.equal(new Set(codes).size, 32);
  for (const key of sections) {
    await page.locator('#' + key).first().waitFor({ state: 'visible' });
  }
  for (const code of codes) {
    await select.selectOption(code);
    assert.equal(new URL(page.url()).searchParams.get('team'), code);
    const defects = await page.evaluate(async () => {
      const bad = [];
      const selected = document.querySelector('#team option:checked').textContent;
      const next = window.MEGA.scout?.rows.find(r=>r.team===selected)?.nextOpponent;
      if (next && document.querySelector('#opponent option:checked').textContent!==next.opponent)
        bad.push('Expected next opponent '+next.opponent);
      if (document.documentElement.scrollWidth > innerWidth + 1) bad.push('page overflow');
      if (/\b(undefined|NaN|Infinity)\b/.test(document.body.innerText)) bad.push('invalid value');
      for (const img of document.images) {
        if (img.complete && !img.naturalWidth) bad.push(img.src);
      }
      return bad;
    });
    assert.deepEqual(defects, [], code + ' ' + defects.join(', '));
  }
  await page.reload();
  assert.equal(await select.inputValue(), codes.at(-1));
  for (const key of sections) {
    if(await page.locator('.menu-toggle').isVisible())await page.locator('.menu-toggle').click();
    await page.locator('.rail a[href="#' + key + '"]').click();
    await page.waitForFunction(id => {
      const top = document.getElementById(id).getBoundingClientRect().top;
      return top >= document.querySelector('header').getBoundingClientRect().bottom - 2 && top < innerHeight / 2;
    }, key);
  }
  assert.deepEqual(await page.locator('.conferences svg').evaluateAll(charts =>
    charts.map(c=>c.querySelectorAll('g[data-team]').length)),[16,16]);
  for (const chart of await page.locator('.conferences svg').all()) {
    const ranks = await chart.locator('g[data-team]').evaluateAll(groups =>
      groups.map(g=>g.getAttribute('aria-label').split('по неделям ')[1].split(' → ').map(Number)));
    for (let week=0; week<ranks[0].length; week++) {
      assert.deepEqual(ranks.map(r=>r[week]).sort((a,b)=>a-b), Array.from({length:16},(_,i)=>i+1));
    }
  }
  for (const id of ['axis', 'week', 'opponent']) {
    const field = page.locator('#' + id);
    const next = await field.evaluate(s => s.options[(s.selectedIndex + 1) % s.length].value);
    await field.selectOption(next);
    assert.equal(await field.inputValue(), next);
  }
  await page.locator('#dna [data-peer]').last().click();
  assert.equal(await page.locator('#dna [data-peer]').last().getAttribute('aria-pressed'), 'true');
  await page.locator('#gm g[data-team="Jets"]').press('Enter');
  assert.equal(await select.inputValue(), 'NYJ');
  assert.deepEqual(errors, []);
  await page.close();
  console.log(width + 'px: 32 teams, 6 sections');
}

(async () => {
  const browser = await chromium.launch(process.env.CHROME_CHANNEL ? { channel: process.env.CHROME_CHANNEL } : {});
  try {
    for (const width of [1440, 390, 360]) await check(browser, width);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
