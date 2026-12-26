// Local integration checks. Run after scripts/review_analytics.py --all.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const { fileURLToPath, pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '../..');
const site = process.argv.includes('--site');
function url(file) {
  if(site) file=file.replace('analytics_ui/home.html','index.html')
    .replace('analytics_ui/','docs/weekly/').replace('.cache/portal/','docs/weekly/');
  return pathToFileURL(path.join(root, file)).href;
}
async function reviewTeamContext(browser,width){
  const context=await browser.newContext({viewport:{width,height:860}});
  const page=await context.newPage();
  page.setDefaultTimeout(5000);
  const frame=page.frameLocator('iframe');
  const go=(name,query='')=>page.goto(url('analytics_ui/'+name+'.html')+query);
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  try{
    await go('report','?view=team_scenarios.html&team=JAX&my=JAX');
    await frame.locator('#team-select').selectOption('Rams');
    await page.waitForURL(u=>u.searchParams.get('team')==='LAR');
    await page.reload();
    assert.equal(await frame.locator('#team-select').inputValue(),'Rams');
    if(width<900)await page.locator('.menu-toggle').click();
    await page.locator('.rail a[href*="playoffs.html"]').first().click();
    assert.equal(await page.inputValue('#team'),'LAR');
    const own=await page.evaluate(()=>MEGA.rooting.games.find(g=>[g.home,g.away].includes('Rams')));
    if(own)assert.equal(await page.inputValue('#game'),String(own.id));
    await go('index','#allplay');
    assert.equal(await page.inputValue('#team'),'LAR');
    await page.selectOption('#week','0');
    await page.locator('#allplay .note a').click();
    assert.equal(await frame.locator('#week').inputValue(),'0');
    assert.equal(await frame.locator('#team').inputValue(),'Rams');
    await frame.locator('#team').selectOption('Jets');
    await page.waitForURL(u=>u.searchParams.get('team')==='NYJ');
    await page.reload();
    assert.equal(await frame.locator('#team').inputValue(),'Jets');
    await page.locator('.report-tools a[href*="#allplay"]').click();
    assert.equal(await page.inputValue('#week'),'0');
    assert.equal(await page.inputValue('#team'),'NYJ');
    await go('scout');
    assert.equal(await page.inputValue('#team'),'NYJ');
    await page.selectOption('#opponent','CLE');
    const tab=await page.context().newPage();
    await tab.goto(url('analytics_ui/home.html'));
    assert.equal(await tab.inputValue('#favorite-club'),'NYJ');
    await tab.close();
    await go('index');
    const idle=await page.evaluate(()=>MEGA.teams.find(t=>!MEGA.rooting.games.some(g=>[g.home,g.away].includes(t.names[0]))));
    if(idle){
      await page.selectOption('#team',idle.code);
      await page.locator('.read-next').getByText('Влияние других матчей').click();
      assert.equal(await page.inputValue('#team'),idle.code);
      assert.equal(await page.locator('#odds .pair').count(),0);
      assert.match(await page.locator('#odds').innerText(),/нет оставшихся матчей/);
    }
    assert.deepEqual(errors,[]);
    console.log(width+'px: club persistence, scenarios, idle clubs and All-Play passed');
  } finally {await context.close()}
}
async function reviewMobileScroll(browser) {
  const page=await browser.newPage({viewport:{width:402,height:720},isMobile:true,hasTouch:true});
  try {
    await page.goto(url('analytics_ui/home.html')+'?team=CLE');
    await page.evaluate(()=>document.fonts.ready);
    const nfc=page.locator('#ranking svg').last();
    await nfc.evaluate(el=>window.scrollBy(0,el.getBoundingClientRect().top-140));
    const chart=await nfc.elementHandle();
    const top=await chart.evaluate(el=>el.getBoundingClientRect().top);
    const frame=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
    for(const height of [818,720,818]){
      await page.setViewportSize({width:402,height});
      await frame();
      assert(await chart.evaluate(el=>el.isConnected),'Height-only resize replaced the NFC chart');
      assert(Math.abs(await chart.evaluate(el=>el.getBoundingClientRect().top)-top)<2,'NFC chart moved');
    }
    const before=await chart.getAttribute('viewBox');
    await page.setViewportSize({width:818,height:402});
    await frame();
    assert.notEqual(await nfc.getAttribute('viewBox'),before,'Rotation did not resize the chart');
    console.log('Mobile scroll and rotation passed');
  } finally {await page.close()}
}

async function reviewNavigation(browser) {
  const page=await browser.newPage({viewport:{width:1440,height:960}});
  page.setDefaultTimeout(5000);
  try {
    const home=url('analytics_ui/home.html');
    await page.goto(home);
    const latest=await page.inputValue('#issue');
    const before=await page.evaluate(()=>MEGA.weeklyHistory.at(-2)?.weekIndex);
    if(before!==undefined){
      await page.selectOption('#issue',String(before));
      await page.goBack();
      assert.equal(await page.inputValue('#issue'),latest);
      assert.equal(new URL(page.url()).searchParams.get('week'),latest);
    }
    await page.locator('.open-finder').click();
    await page.fill('.finder input','плейофф');
    assert.match(await page.locator('.hits a').first().getAttribute('href'),/playoff_race/);
    await page.keyboard.press('Escape');
    await page.locator('.open-finder').click();
    await page.fill('.finder input','sacks interceptions');
    await page.locator('.hits a[href*="pair="]').first().waitFor();
    assert.match(await page.locator('.hits a').first().getAttribute('href'),/pair=/);
    await page.fill('.finder input','INT');
    assert.doesNotMatch(await page.locator('.hits').innerText(),/Saints/);
    await page.keyboard.press('Escape');
    await page.locator('.pick-now').click();
    assert.equal(await page.locator('.club-grid button').count(),32);
    await page.locator('.club-grid [data-code="CLE"]').click();
    await page.waitForURL(u=>u.searchParams.get('team')==='CLE');
    await page.goto(home);
    assert.equal(await page.inputValue('#favorite-club'),'CLE');
    await page.goto(url('analytics_ui/report.html')+'?detail=rivals&team=CLE&my=CLE');
    const rivals=page.frameLocator('iframe');
    const upset=await rivals.locator('#report-data').evaluate(el=>{
      const pair=JSON.parse(el.textContent).rows.find(r=>r.type==='team_pair' && r.period==='all' &&
        r.currentStreak.count===1 && ((r.wins<r.losses && r.timeline.at(-1).result==='W') ||
        (r.wins>r.losses && r.timeline.at(-1).result==='L')));
      if(pair)return {id:pair.id,winner:pair.wins<pair.losses?pair.entityA.name:pair.entityB.name};
    });
    if(upset){
      await rivals.locator('.result-row[data-id="'+upset.id+'"]').click();
      assert((await rivals.locator('#lead-summary').innerText()).includes('Последний матч — победа '+upset.winner+'.'));
    }
    await page.goto(url('analytics_ui/report.html')+'?view=playoff_race.html&team=CLE&my=CLE');
    const report=page.frameLocator('iframe');
    await page.locator('.race-standings .team-cell').getByText('Rams',{exact:true}).click();
    assert.equal(await report.locator('#team-select').inputValue(),'Rams');
    await report.getByText('← К гонке за плей-офф').click();
    await page.locator('.race-standings .team-cell').first().waitFor();
    assert.equal(new URL(page.url()).searchParams.get('view'),'playoff_race.html');
    await page.locator('.pages>a').getByText('Газета').click();
    assert.equal(await page.inputValue('#favorite-club'),'CLE');
    const previous=await page.evaluate(()=>MEGA.weeklyHistory.at(-2)?.weekIndex);
    if(previous!==undefined)await page.selectOption('#issue',String(previous));
    await page.locator('.pages>a').getByText('Аналитика').click();
    for(const [term,path] of [['сила календаря','sos_graphs'],['анализ драфта','draft_class'],['соотношение пас вынос','#quad-play'],['обмены','trade_dashboard']]){
      await page.fill('#find-chart',term);
      assert((await page.locator('.found-links a').first().getAttribute('href')).includes(path),term);
    }
    await page.fill('#find-chart','сэки');
    const hits=await page.locator('[data-keys]:visible').count();
    assert(hits>0);
    await page.locator('[data-keys][href*="pair="]:visible').first().click();
    await page.waitForURL(u=>u.searchParams.has('pair'));
    const pair=new URL(page.url()).searchParams.get('pair');
    const plot=report.locator('[data-pair="'+pair+'"]');
    await plot.waitFor();
    await plot.evaluate(el=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    assert(Math.abs(await plot.evaluate(el=>el.getBoundingClientRect().top))<3);
    await page.locator('.rail').getByText('Библиотека графиков',{exact:true}).click();
    assert.equal(await page.inputValue('#find-chart'),'сэки');
    assert.equal(await page.locator('[data-keys]:visible').count(),hits);
    await page.locator('.pages>a').getByText('Газета').click();
    if(previous!==undefined)assert.equal(await page.inputValue('#issue'),String(previous));
    if(previous!==undefined){
      await page.locator('#period .archive-note').waitFor();
      await page.locator('.pages>a').getByText('Игроки').click();
      assert.equal(new URL(await page.locator('#period .archive-note').getAttribute('href'),page.url()).searchParams.get('week'),String(previous));
    }
    await page.setViewportSize({width:1150,height:850});
    await page.goto(url('analytics_ui/players.html')+'?team=JAX#club');
    assert.equal(await page.locator('.pages>a:visible').count(),5);
    await page.fill('#query','Mason Graham');
    assert.equal(await page.locator('#scope').innerText(),'Поиск по лиге');
    assert.match(await page.locator('#matches').innerText(),/Индекс MVP/);
    await page.locator('#matches a[href*="player.html"]').first().click();
    assert.equal(await page.locator('.bio h1').innerText(),'Mason Graham');
    const count=await page.evaluate(()=>Magazine.logs.get(new URLSearchParams(location.search).get('id')).length);
    assert.equal(await page.locator('#games article').count(),count);
    assert.equal(await page.locator('.gamebar').count(),count);
    await page.locator('.gamebar').last().click();
    assert.equal(await page.locator('#games article:target').count(),1);
    await page.locator('.bio .return').click();
    assert.equal(await page.inputValue('#team'),'JAX');
    assert.equal(await page.inputValue('#query'),'Mason Graham');
    console.log('Favorite club, scenarios, archive, player profiles and chart search passed');
  } finally {await page.close()}
}
async function review(browser, width) {
  const page = await browser.newPage({viewport:{width,height:width>900?960:844}});
  page.setDefaultTimeout(4500);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('requestfailed', r => errors.push(r.url()));
  const check = async () => {
    const status = await page.evaluate(() => ({
      invalid:/\b(NaN|Infinity|undefined|null)\b/.test(document.body.innerText),
      overflow:document.documentElement.scrollWidth-innerWidth,
      images:[...document.images].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)
    }));
    assert(!status.invalid && status.overflow<=1 && !status.images.length,
      page.url()+' '+width+' '+JSON.stringify(status));
    assert.deepEqual(errors,[]);
  };
  const choose = (id,value)=>page.locator('#'+id).selectOption(String(value));
  for (const name of ['home','stats','edition','scout','players','rookies','playoffs','index']) {
    await page.goto(url('analytics_ui/'+name+'.html')+'?team=SF');
    await check();
    const codes=await page.evaluate(()=>MEGA.teams.map(t=>t.code));
    assert.equal(await page.locator('.brand svg').count(),1);
    assert.equal(await page.locator('.brand-name').innerText(),'MEGA WEEKLY');
    assert.equal(await page.locator('.brand-caption').textContent(),'ЕЖЕНЕДЕЛЬНИК ФУТБОЛЬНОЙ СТАТИСТИКИ');
    assert.match(await page.locator('.brand svg image').getAttribute('href'),/mega-league\.png$/);
    assert.equal(await page.locator('.rail').count(),Number(!['home','edition'].includes(name)));
    if (['edition','home'].includes(name)) {
      assert.equal(await page.locator('#team').count(),0);
    } else {
    assert.equal(await page.locator('#team').inputValue(),'SF');
    for (const code of (name==='index'?['AZ']:codes)) {
      await choose('team',code);
      assert(await page.evaluate(code=>[...document.querySelectorAll('.pages > a')].length===5 &&
        [...document.querySelectorAll('.pages a')].every(a=>new URL(a.href).searchParams.get('team')===code),code));
      await check();
    }
    await choose('team','SF');
    }
    assert.deepEqual(await page.locator('.pages > a').allTextContents(),['Газета','Моя команда','Лига','Игроки','Аналитика']);
    if(name==='stats'||name==='index'){
      if(name==='stats'){
        for(const theme of await page.locator('[data-theme]').all()){
          await theme.click();
          assert(await page.locator('.found-links a').count()>0);
          await page.locator('.clear-search').click();
        }
        await page.locator('.feed-jumps a[href="#quadrants"]').click();
        assert.equal(await page.locator('#quadrants nav a').count(),10);
        await page.locator('#quadrants nav a').first().click();
        const share=await page.evaluate(()=>Math.round(MEGA.dna.rows.find(r=>r.id==='SF').values.passShare*100));
        assert.equal(await page.locator('#quad-play strong').innerText(),share+'% пас / '+(100-share)+'% вынос');
        await check();
      }
      const all=page.locator('.quad');
      assert.equal(await all.count(),name==='stats'?10:1);
      const eligibleTeams=await page.evaluate(()=>MEGA.dna.rows.filter(r=>r.sampleSize>0).map(r=>r.team).sort());
      for(const quad of await all.all()){
        assert.equal(await quad.locator('.quad-zone').count(),4);
        const boxes=await quad.locator('[data-team] rect').evaluateAll(nodes=>nodes.map(n=>n.getBoundingClientRect()));
        assert.deepEqual(await quad.locator('[data-team] rect').evaluateAll(nodes=>
          nodes.map(n=>n.closest('[data-team]').dataset.team).sort()),eligibleTeams);
        for(const [i,a] of boxes.entries())for(const b of boxes.slice(i+1)){
          assert(a.right<=b.left || b.right<=a.left || a.bottom<=b.top || b.bottom<=a.top,'Overlapping team logos');
        }
      }
      const quad=all.first();
      await quad.locator('[data-team="Jets"]').press('Enter');
      assert.equal(await page.locator('#team').inputValue(),'NYJ');
      assert.equal(await all.locator('[data-team="Jets"][aria-pressed=true]').count(),await all.count());
      await choose('team','SF');
      if(name==='index'){
        const rank=await page.evaluate(()=>MEGA.rosterRanks['49ers'].overall_rank);
        assert.equal(await page.locator('.summary [href*="power_rankings_roster"] strong').innerText(),'№ '+rank);
        await choose('axis','elo');
        assert.match(await quad.locator('h2').innerText(),/Elo/i);
        await choose('axis','overallScore');
      }
    }
    if(name==='stats'){
      await page.locator('#quadrants .feed-title a').click();
      await page.fill('#find-chart','квадранты');
      assert.equal(await page.locator('#topics .line[href*="#quad-"]:visible').count(),10);
      await page.fill('#find-chart','');
      await page.locator('#topics .intro a').click();
      const charts=page.locator('.pair-story');
      const count=await charts.count();
      assert(count>=10 && count<=15);
      assert(await page.locator('.pair-story .outlier').count()>0);
      await page.waitForFunction(n=>document.querySelectorAll('.pair-plot svg').length===n,count);
      assert.equal(await page.locator('.chart-point.chosen[data-team="49ers"]').count(),count);
      await charts.nth(5).scrollIntoViewIfNeeded();
      const position=await page.evaluate(()=>scrollY);
      await choose('team','NYG');
      assert.equal(await page.locator('.chart-point.chosen[data-team="Giants"]').count(),count);
      assert(Math.abs(await page.evaluate(()=>scrollY)-position)<5);
      await page.locator('.full-list').click();
      assert.equal(new URL(page.url()).hash,'#topics');
      assert.equal(await page.locator('#catalog .report').count(),await page.evaluate(()=>MEGA.catalog.length));
      await page.fill('#find-chart','All-Play');
      assert.equal(await page.locator('#topics .line:visible').count(),1);
      await page.fill('#find-chart','сэки');
      assert(await page.locator('[data-keys*="sack"]:visible').count()>0);
      await page.fill('#find-chart','');
      for(const pathName of await page.evaluate(()=>MEGA.catalog.map(x=>x.path))) {
        assert(fs.existsSync(path.join(root,'docs',pathName)));
      }
    }
    if(name==='home'){
      for(const i of await page.evaluate(()=>MEGA.weeklyHistory.map(w=>w.weekIndex))){
        await choose('issue',i);
        assert.equal(await page.locator('#issue').inputValue(),String(i));
        const statsLink=await page.locator('.pages > a').getByText('Аналитика').getAttribute('href');
        assert.equal(new URL(statsLink,page.url()).searchParams.get('issue'),String(i));
        assert.equal(new URL(page.url()).searchParams.get('week'),String(i));
        assert.equal(await page.locator('#ranking g[data-team]').count(),32);
        const latest=await page.evaluate(()=>MEGA.weekly.weekIndex);
        assert.equal(await page.locator('.discovery article').count(),i===latest?4:2);
        assert.equal(await page.locator('.live-strip').count(),Number(i===latest));
        if(i===latest){
          assert.equal(await page.locator('.week-column h1').count(),1,'Missing authored lead');
          assert.equal(await page.locator('.week-column .column-chart').count(),1);
          assert.equal(await page.locator('.briefs article:not(.mw-short)').count(),await page.locator('.briefs .brief-chart').count());
        }
        if(i===3 && await page.evaluate(()=>MEGA.weekly.seasonNumber===2)){
          const bars=await page.locator('.brief-chart').evaluateAll(charts=>charts.map(chart=>
            [...chart.querySelectorAll('b')].map(b=>Number(b.innerText.replace(',','.')))));
          assert.deepEqual(bars,[[117,40,4,1],[3.5,1.5,1.5,1.5,1],[57,117,16]]);
          await page.locator('.read-on summary').click();
          await check();
        }
        if(i!==latest)assert.equal(await page.locator('.watch,.odds-map,.rookie-picks,.my-club').count(),0);
        const ranked=await page.evaluate(i=>MEGA.power.history.filter(w=>w.weekIndex<=i).slice(-4)
          .flatMap(w=>w.rows).filter(r=>r.rank!=null).length,i);
        assert.equal(await page.locator('#ranking circle').count(),ranked);
        const link=await page.locator('.key a').getAttribute('href');
        assert.equal(new URL(link,page.url()).searchParams.get('week'),String(i));
        await check();
        assert.equal(await page.locator('.distribution a').count(),
          await page.evaluate(()=>MEGA.stories[document.querySelector('#issue').value]?.scores.length||0));
        if(await page.locator('.mw-columns').count()){
          const graphics=await page.evaluate(i=>{
            const issue=weeklyArticle.issues.find(d=>d.week===i+1 && d.season===MEGA.weekly.seasonNumber);
            const charts=[issue.lead,...issue.briefs].map(a=>a.chart).filter(Boolean);
            const panels=document.querySelectorAll('.front .mw-visual,.mw-columns .mw-visual');
            const missing=[];
            if(panels.length!==charts.length)missing.push('Количество графиков');
            if(issue.lead.split && document.querySelectorAll('.mw-split strong').length!==2)missing.push('Две роли на обложке');
            charts.forEach((c,j)=>{
              const selector={
                'non-qb':'.mw-passes td a',allplay:'.mw-grid a',kicks:'.kick-score strong',
                backfield:'[data-pairs]:not([hidden]) > .mw-backs',
                'qb-impact':'.mw-qb-line',calendar:'.mw-calendar td a',touches:'.mw-load',trend:'.mw-trend circle',jerseys:'.mw-shirts a svg',table:'.mw-row',
                field:c.rows.some(r=>r.parts)?'[data-yard-split]':'.mw-field i'
              }[c.visual];
              const elements=selector && panels[j]?.querySelectorAll(c.visual==='touches'?':scope > .mw-load':selector);
              const expected={backfield:c.teams?.length??1,'qb-impact':c.visual==='qb-impact'?c.rows.find(r=>r.team===c.team).games.length:0,touches:Math.min(3,c.rows.length),kicks:3,allplay:c.rows.length-1,field:c.rows.some(r=>r.parts)?1:c.rows.length};
              if(elements?.length!==(expected[c.visual]??c.rows.length) ||
                 ![...elements].every(el=>el.getBoundingClientRect().width>0))missing.push(c.title);
            });
            return missing;
          },i);
          assert.deepEqual(graphics,[],'Проверь графику выпуска '+(i+1)+' · '+graphics.join(', '));
          for(const panel of await page.locator('.mw-visual:has([data-backs])').all()){
            const pick=panel.locator('[data-backs]');
            assert.equal(await pick.evaluate(el=>el.selectedIndex),0);
            for(const index of [1,0]){
              await pick.selectOption({index});
              await panel.locator('[data-pairs]').nth(index).waitFor({state:'visible'});
              assert.equal(await panel.locator('[data-pairs]:visible').count(),1);
            }
          }
          for(const panel of await page.locator('.mw-visual:has([data-kickers])').all()){
            const pick=panel.locator('[data-kickers]'), button=panel.locator('[data-kick-all]');
            const initial=await pick.inputValue();
            await pick.selectOption({index:0});
            assert.equal(await panel.locator('.kick-list .krow').count(),2);
            assert.equal(await panel.locator('.kick-score strong').count(),3);
            await button.click();
            assert.equal(await panel.locator('.kick-list .krow').count(),await pick.locator('option').count());
            await pick.selectOption(initial);
            assert.equal(await button.getAttribute('aria-expanded'),'false');
          }
          for(const panel of await page.locator('.mw-visual:has([data-yard-split])').all()){
            const toggle=panel.locator('[data-yard-split]'), pitch=panel.locator('.mw-pitch:visible');
            const scale=()=>pitch.evaluate(svg=>{
              if([...svg.querySelectorAll('.yd')].some(t=>t.getBBox().x+t.getBBox().width>svg.viewBox.baseVal.width))
                throw new Error('Yard label outside chart');
              return [...svg.querySelectorAll('.mark')].map(t=>t.textContent);
            });
            const marks=await scale();
            const count=await pitch.locator('circle').count();
            await toggle.click();
            assert.deepEqual(await scale(),marks);
            assert(await pitch.locator('circle').count()>count);
            assert(await pitch.evaluate(svg=>svg.clientWidth>=svg.closest('.mw-visual').clientWidth*.95 &&
              [...svg.querySelectorAll('.yd')].every((label,i)=>label.getBBox().x>svg.querySelectorAll('circle')[i].cx.baseVal.value)));
            await toggle.click();
          }
          assert.deepEqual(await page.locator('.mw-columns > article .rubric').allTextContents(),
            await page.evaluate(i=>{
              const {briefs}=weeklyArticle.issues.find(d=>d.week===i+1 && d.season===MEGA.weekly.seasonNumber);
              const names=MegaIssue.editionRubrics(briefs);
              if(briefs[2]?.featured)names.push(briefs[2].rubric);
              return names;
            },i));
          assert.equal(await page.locator('.front #mw-today').textContent(),'Сегодня в номере');
          assert(await page.evaluate(()=>document.querySelector('.mw-links').getBoundingClientRect().top >=
            document.querySelector('.mw-cover').getBoundingClientRect().bottom));
          assert(await page.locator('.mw-links a').evaluateAll(links=>links.every(a=>document.querySelector(a.hash)?.getClientRects().length)));
          assert.equal(await page.locator('#scores a').count(),
            await page.evaluate(i=>MEGA.weeklyHistory.find(w=>w.weekIndex===i).period.scheduledGames,i));
          assert.equal(await page.locator('#prices').count(),await page.evaluate(i=>
            Number(i===MEGA.weekly.weekIndex && MEGA.rooting.games.length>0),i));
        }else assert.equal(await page.locator('.watch').count(),await page.evaluate(()=>
          Number(!!MEGA.watch && +document.querySelector('#issue').value===MEGA.weekly.weekIndex)));
        const content=await page.locator('#cover').innerText();
        assert(!/антигеро/i.test(content));
        assert.match(content,/MVP/i);
        assert.match(content,/нович/i);
      }
      const bad=await page.evaluate(async()=> {
        const failed=[];
        for (const url of Object.values(MEGA.portraits)) {
          const img=new Image();img.src=url;
          try {await img.decode()} catch {failed.push(url)}
        }
        return failed;
      });
      assert.deepEqual(bad,[]);
    }
    if(name==='edition'){
      assert.doesNotMatch(await page.locator('#honors').innerText(),/GM недели|неожиданность|доля лидера|Лучший матч/);
      for(const i of await page.evaluate(()=>MEGA.weeklyHistory.map(w=>w.weekIndex))){
        await choose('issue',i);
        assert.equal(await page.locator('#issue').inputValue(),String(i));
        const statsLink=await page.locator('.pages > a').getByText('Аналитика').getAttribute('href');
        assert.equal(new URL(statsLink,page.url()).searchParams.get('issue'),String(i));
        await check();
      }
    }
    if(name==='scout'){
      const scheduled=await page.evaluate(()=>MEGA.scout.rows.find(r=>r.team==='49ers').nextOpponent?.opponent);
      if(scheduled) assert.equal(await page.locator('#opponent option:checked').innerText(),scheduled);
      for(const code of codes.filter(c=>c!=='SF')) {await choose('opponent',code);await check()}
    }
    if(name==='players'){
      for(const race of ['mvp','dpoy','opoy','oroy','droy']) {await choose('race',race);await check()}
      for(let i=1;i<=7;i++){await choose('round',i);await check()}
      await page.fill('#query','Bijan Robinson');
      assert.match(await page.locator('#matches').innerText(),/Bijan Robinson/);
    }
    if(name==='playoffs'){
      assert.equal(await page.locator('#picks button').count(),await page.evaluate(()=>MEGA.pickRace.length));
      for (const id of await page.evaluate(()=>MEGA.rooting.games.map(g=>g.id))) {
        await choose('game',id);await check();
      }
      assert.equal(await page.locator('#schedule a[href*="scout.html"]').count(),
        await page.evaluate(()=>MEGA.schedules['49ers'].schedule.length));
      await page.locator('[data-game]').first().click();
      await check();
    }
    for (const href of await page.locator('a').evaluateAll(links=>links.map(a=>a.href))) {
      if(href.startsWith('file:')) assert(fs.existsSync(fileURLToPath(href)),href);
    }
  }
  await page.goto(url('analytics_ui/home.html'));
  const openMenu=async()=>{
    if(await page.locator('.menu-toggle').isVisible())await page.locator('.menu-toggle').click();
  };
  await openMenu();
  await page.locator('.pages > a').getByText('Лига').click();
  assert.equal(await page.locator('.rail a[href*="playoff_race_table"]').count(),0);
  const report=page.frameLocator('iframe').first();
  const table=page.locator('.race-standings');
  await table.locator('.team-cell').first().waitFor();
  assert.equal(await table.locator('.team-cell').count(),32);
  const colors={AFC:'rgb(187, 29, 40)',NFC:'rgb(20, 94, 158)'};
  const conference=await page.evaluate(()=>MEGA.playoffProbabilities[MegaUI.favorite].conference);
  for(const [selector,property] of [['.conference-header','backgroundColor'],['.conference h2[data-conf]','color']]){
    const headers=page.locator(selector);
    assert.equal(await headers.first().getAttribute('data-conf'),conference);
    assert.deepEqual(await headers.evaluateAll((nodes,key)=>Object.fromEntries(nodes.map(n=>[n.dataset.conf,getComputedStyle(n)[key]])),property),colors);
  }
  assert.equal(await table.locator('#club-standing').getAttribute('data-team'),await page.evaluate(()=>MegaUI.favorite));
  assert.equal(await page.locator('iframe').count(),0);
  const box=await table.boundingBox();
  assert(box.width>width*.65);
  assert.deepEqual(await page.locator('.race-content *').evaluateAll(nodes=>nodes.filter(el=>
    /auto|scroll/.test(getComputedStyle(el).overflowY)&&el.scrollHeight>el.clientHeight
  ).map(el=>el.className)),[]);
  const tip=table.locator('.sos-badge').first();
  await tip.hover();
  const tooltip=table.locator('.floating-report-tooltip');
  await tooltip.waitFor();
  const badgeBox=await tip.boundingBox(), tipBox=await tooltip.boundingBox();
  assert(tipBox.y+tipBox.height<=badgeBox.y||tipBox.y>=badgeBox.y+badgeBox.height);
  await page.mouse.wheel(0,480);
  await page.waitForFunction(()=>scrollY>250);
  await table.locator('.floating-report-tooltip').waitFor({state:'hidden'});
  if(width<650)assert(await table.locator('.prob-cell').first().evaluate(cell=>cell.getBoundingClientRect().right<=innerWidth));
  await page.evaluate(()=>scrollTo(0,0));
  assert.equal(await page.locator('.race-content').evaluate(el=>getComputedStyle(el).backgroundColor),'rgb(248, 244, 233)');
  assert.equal(await page.locator('.brand svg').count(),1);
  for(const [label,selector] of [['Сила составов','h1'],['Анализ драфта','#positions']]){
    await openMenu();
    await page.locator('.pages > a').getByText(label==='Сила составов'?'Моя команда':'Игроки').click();
    await page.locator('.rail').getByText(label,{exact:true}).waitFor({state:'attached'});
    await openMenu();
    await page.locator('.rail').getByText(label,{exact:true}).click();
    await report.locator(selector).first().waitFor({state:'attached'});
    if (label==='Анализ драфта' && width===1440) {
      await report.locator('.r1-card').first().evaluate(card=>card.scrollIntoView());
      for(const size of [1720,1181,1180,1440]){
        await page.setViewportSize({width:size,height:960});
        const rail=page.locator('.rail');
        if(size<=1180){assert(!await rail.isVisible());continue}
        for(const folded of [false,true]){
          const menu=await rail.boundingBox();
          const content=await page.locator('iframe').boundingBox();
          assert(content.x>=menu.x+menu.width, 'Menu overlaps draft at '+size);
          assert(content.x+content.width<=size && content.width>size*.65);
          assert.equal(await page.locator('body').evaluate(el=>el.classList.contains('folded')),folded);
          await page.locator('.fold').click();
        }
      }
    }
    if (label==='Сила составов') {
      const shown=report.locator('#teams-table tbody tr:visible');
      assert.equal(await shown.count(),32);
      await report.locator('#team-search').fill('Jets');
      assert.equal(await shown.count(),1);
      await report.locator('#team-search').fill('');
      const first=await shown.first().getAttribute('data-team-name');
      const sort=report.locator('#teams-table th').first();
      await sort.click();
      const before=await shown.first().getAttribute('data-team-name');
      await sort.click();
      assert.notEqual(await shown.first().getAttribute('data-team-name'),before);
      assert(first);
    }
    await check();
  }
  await page.goto(url('analytics_ui/home.html')+'?team=CLE');
  const rookie=page.locator('.rookie-grid a').first();
  if(await rookie.count()){
    await rookie.click();
    await report.locator('#players-body details[open]').waitFor();
    assert.equal(await report.locator('#players-body tr').count(),1);
    await report.locator('#clear-filters').click();
    assert.equal(await report.locator('#players-body tr').count(),await page.evaluate(()=>MEGA.draft.rows.length));
    await openMenu();
    await page.locator('.rail').getByText('Новички на поле').click();
    await page.waitForURL(u=>!u.searchParams.has('player'));
    await page.locator('.prospect').first().waitFor();
    await page.locator('main').getByText('Все игроки и фильтры →').click();
    await report.locator('#players-body tr').first().waitFor();
    assert.equal(await report.locator('#players-body tr').count(),await page.evaluate(()=>MEGA.draft.summary.playersWithStats));
  }
  await page.goto(url('.cache/portal/history.html'));
  await check();
  assert.equal(await page.locator('tbody tr').count(),32);
  console.log(width+'px: all pages passed');
  await page.close();
}
(async()=>{
  const browser=await chromium.launch(process.env.CHROME_CHANNEL?{channel:process.env.CHROME_CHANNEL}:{});
  try {await reviewMobileScroll(browser);for(const width of [1440,390])await reviewTeamContext(browser,width);await reviewNavigation(browser);for(const width of [390,1440,360,768,320]) await review(browser,width)}
  finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
