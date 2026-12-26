(() => {
  if (!window.MEGA) return;
  const {power, gm, luck, allplay, form, dna, teams} = MEGA;
  const {club, logo, num, delta, pct, tone, clubRecord, select, intro, facts, versus} = MegaUI;
  const chapters = {power:'Сила', results:'Матчи', gm:'GM', luck:'Удача', allplay:'All-Play', form:'Форма', dna:'Стиль'};
  const el = id => document.getElementById(id);
  const title = document.querySelector('.mast');
  const current = power.period;
  const byCode = code => teams.find(t => t.code === code)?.names[0];
  const row = (report, name = team) => report.rows.find(r => r.team === name);
  const options = teams.map(t => [t.code,t.names[0]]);
  const weeks = allplay.weeks.filter(w => w.completedGames > 0);
  const luckDelta = n => delta(n, n && Math.abs(n)<.005 ? 3 : 2);
  const width = () => el('power').clientWidth;
  let team = byCode(new URLSearchParams(location.search).get('team')) || MegaUI.favorite;
  if(!team){
    title.querySelector('.brand').innerHTML=MegaUI.wordmark;
    el('primary').innerHTML=MegaUI.pages('index',null);
    el('team').closest('.picker').remove();
    return MegaUI.requireClub();
  }
  el('power').insertAdjacentHTML('afterend','<section id="results"></section>');
  let axis = 'overallScore', week = weeks.find(w=>String(w.weekIndex)===new URLSearchParams(location.search).get('week'))?.weekIndex ?? weeks.at(-1)?.weekIndex;
  let opponent, peer;
  const note=(section,text,label)=>MegaUI.note(section,text,label,
    '&team='+club(team).code+(section==='allplay'?'&week='+week:''));

  el('team').setAttribute('aria-label','Сменить сохранённую команду');
  el('team').innerHTML = '<optgroup label="Сменить мою команду">' + options.map(([key,name]) => `<option value="${key}">${name}</option>`).join('') + '</optgroup>';
  const weekLabel = 'Неделя ' + (power.weekIndex+1);
  el('period').innerHTML = `<span>Сезон ${current.seasonNumber}　/　${weekLabel}</span>
    <span>Сыграно ${current.capturedGames} из ${current.scheduledGames}${current.partial ? ' · Итоги предварительные' : ''}</span>`;
  el('period').insertAdjacentHTML('beforeend',MegaUI.archiveLabel(team));
  el('source').textContent = current.edition + ' · NeonSportz · Без Force Win · ' + power.snapshotId;
  document.title = `Команды · ${weekLabel} · MEGA`;

  if (!MEGA.history) document.querySelector('footer a[href$="history.html"]').remove();

  function profile() {
    title.querySelector('.brand').innerHTML=MegaUI.wordmark;
    title.querySelector('.brand').href = MEGA.weeklyHistory ? MegaUI.route('home',team) : '../.cache/preview/index.html';
    el('primary').innerHTML = MegaUI.pages('index',team);
    el('badge').innerHTML = logo(team);
    el('team').value = club(team).code;
    const r = row(power), g = row(gm), l = row(luck);
    const games = allplay.rows.filter(a => a.team===team && Number.isFinite(a.allPlayWinPct));
    const count = games.reduce((n,a) => n+a.allPlaySampleSize,0);
    const wins = games.reduce((n,a) => n+a.allPlayW+a.allPlayT/2,0);
    const odds=MEGA.rooting.teams.find(x=>x.team===team);
    const next=row(MEGA.scout)?.nextOpponent;
    const rank=MEGA.rosterRanks?.[team]?.overall_rank;
    const metrics=[
      [MegaUI.reportURL('playoff_race.html',team),'Плей-офф',pct(odds?.playoffProbability),'Таблица и шансы'],
      ['#power','Сила игры',r.rank?'№ '+r.rank:'Вне рейтинга','Power Ranking · лига'],
      [MegaUI.reportURL('power_rankings_roster.html',team),'Сила состава',rank?'№ '+rank:'—','Оценка '+num(g.overallScore)],
      [MegaUI.route('scout',team),'Следующий матч',next?logo(next.opponent)+next.opponent:'Сравнить',next?'Неделя '+(next.weekIndex+1):'Выбрать соперника']
    ];
    const details=[
      ['form','Очки за игру',num(r.pointsFor/r.games)],
      ['dna','Доля паса',pct(row(dna).values.passShare)],
      ['gm','Победы сверх тренда состава',delta(g.scoreTrend.differencePp)+' п. п.'],
      ['luck','Отклонение от ожидаемых побед',luckDelta(l.luckIndex)],
      ['allplay','All-Play',pct(wins/count)]
    ];
    el('profile').innerHTML=`<div class="identity">${logo(team)}
      <div><h1>${team}</h1><b>${row(dna).division}　/　${clubRecord(odds,r)}</b><a class="score-link" href="#results">Матчи и результаты ↓</a></div></div>
      <div class="summary">${metrics.map(([url,label,value,caption])=>
        `<a href="${url}">${label} ↗<strong>${value}</strong><small>${caption}</small></a>`).join('')}</div>
      <div class="club-details">${details.map(([key,label,value])=>`<a href="#${key}">${label} <b>${value}</b></a>`).join('')}</div>`;
  }

  function resultsSection(){
    const played=allplay.rows.filter(r=>r.team===team&&Number.isFinite(r.teamScore)&&Number.isFinite(r.opponentScore))
      .sort((a,b)=>b.weekIndex-a.weekIndex);
    el('results').innerHTML=`<div class="intro"><h2>Матчи и результаты</h2><a href="${MegaUI.route('playoffs',team)}#schedule">Календарь и ELO соперников →</a></div>
      <p>Счёт ${team} указан первым. Матч откроется в NeonSportz.</p>
      <div class="club-games">${played.map(r=>`<a href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(r.gameId)}" target="_blank" rel="noopener">
        <small>Неделя ${r.weekIndex+1}</small><span>${logo(r.opponent)} ${r.opponent}</span>
        <b class="${tone(r.teamScore-r.opponentScore)}">${r.teamScore}–${r.opponentScore} ${r.forceWin?'FW':''} ↗</b></a>`).join('')||'<p>Сыгранных матчей пока нет.</p>'}</div>`;
  }
  function powerSection() {
    const {current, charts} = MegaCharts.conferences(power, power.weekIndex, width(), team);
    const a = row(power), selected = current.find(r=>r.team===team);
    const headline = `Сила игры · ${team} ${a.rank?'№ '+a.rank+' в лиге':'вне рейтинга'}`;
    el('power').innerHTML = intro(headline, selected.rank ? `Power Ranking по результатам матчей · № ${selected.rank} в ${a.conference}. ${a.games?'Справа — изменение места за неделю в конференции.':'Все матчи — Force Win. До первой игры без форса рейтинг на 0,01 ниже минимума лиги.'}` :
      `Пока нет матчей без Force Win. Исключено из рейтинга — ${a.excludedForceWinGames}. В турнирной таблице эти результаты учтены.`)
      + charts
      + facts([['Рейтинг '+team,num(a.score,2)],['По ELO','№ '+a.eloRank],
        ['Победы соперников',pct(a.opponentWinPct)],['Разница очков за игру',delta(a.pointDiffPerGame)],
        ['Разница ярдов за игру',delta(a.yardageDiffPerGame)],['Форма · очки',delta(a.formPointDiffPerGame)]])
      + note('power','75% — средняя разница очков с лимитом ±28 за матч, 25% — стартовый ELO. Для свободного клуба ELO нейтральный. Очки и ярды — средняя разница за матч. Форма — последние три игры.','Веса и все места');
  }

  function gmSection() {
    const isElo = axis === 'elo';
    const trend = isElo ? 'eloTrend' : 'scoreTrend';
    const r = row(gm), t = r[trend];
    const labels = {offense:'Очки', defense:'Пропущено', passing:'Ярды за пас', rushing:'Ярды за вынос'};
    el('gm').innerHTML = `<div class="quad-controls">${select('axis','Ориентир GM',[['overallScore','Сила состава'],['elo','Стартовый Elo']],axis)}</div>`
      + MegaCharts.quadrant(width(),team,axis)
      + `<div class="unit">Разница в пересчёте на победы <b>${delta(t.winsEquivalent,2)}</b></div>`
      + `<div class="unit"><b>К среднему в группе состава № ${r.tier.number}</b>` +
        Object.entries(r.efficiency).map(([key,m]) =>
          `<span>${labels[key]} <b class="${tone(m.higherIsBetter ? m.difference : -m.difference)}">${delta(m.difference,2)}</b></span>`
        ).join('') + '</div>'
      + note('gm','Сравниваем команды. На результат влияют календарь и число сыгранных матчей, а не только решения GM.');
  }

  function luckSection() {
    const r = row(luck);
    const rows = [...luck.rows].sort((a,b) => (b.luckIndex ?? -Infinity)-(a.luckIndex ?? -Infinity));
    const max = Math.max(.01,...rows.map(a => Math.abs(a.luckIndex)));
    const bars = rows.map(a => {
      const n = a.luckIndex;
      return `<button data-team="${a.team}" aria-pressed="${a===r}" class="bar">
        <span>${logo(a.team)} ${a.team}</span>
        <i><span class="${tone(n)}" style="width:${50*Math.abs(n)/max}%;${n<0?'right':'left'}:50%"></span></i>
        <b class="${tone(n)}">${luckDelta(n)}</b></button>`;
    });
    el('luck').innerHTML = intro('У кого больше побед, чем ожидалось?',
      `${team} · Эквивалент побед — ${num(r.actualWinEquivalents)} при ожидании ${num(r.expectedWinCount,2)}. Разница <b class="${tone(r.luckIndex)}">${luckDelta(r.luckIndex)}</b>.`)
      + `<div class="bars">${bars.join('')}</div>`
      + facts([[team+' · Игры в пределах 3 очков',r.closeGamesWithin3],['В пределах 8, включая 3',r.closeGamesWithin8],
        ['Победы с перевесом в потерях',r.winsWithNegativeTurnoverDiff],['Поражения с перевесом в ярдах',r.lossesWithYardageAdvantage]])
      + note('luck','Ожидание зависит от набранных и пропущенных очков. Разница сама по себе не доказывает везение.','Разбор матчей');
  }

  function allplaySection() {
    const rows = allplay.rows.filter(r => r.weekIndex===week && Number.isFinite(r.teamScore) && !r.forceWin)
      .sort((a,b) => b.teamScore-a.teamScore);
    const r = rows.find(a => a.team===team);
    const meta = weeks.find(w => w.weekIndex === week);
    const lead = r ? `${team} против ${r.opponent} · ${r.teamScore}–${r.opponentScore}. По очкам против всей лиги — ${r.allPlayW}–${r.allPlayL}–${r.allPlayT}.`
      : `У ${team} нет учтённого результата на этой неделе.`;
    el('allplay').innerHTML = intro('Если бы каждый сыграл с каждым', lead,
      select('week','Неделя All-Play',weeks.map(w=>[w.weekIndex,'Неделя '+(w.weekIndex+1)+(w.status==='partial'?' · неполная':'')]),week))
      + `<div class="legend"><b>Очки · ${rows.length/2} из ${meta?.scheduledGames || 0} матчей${meta?.completedGames>rows.length/2?" без учёта FW":""}</b>
         ${r ? `<b class="up">■ Меньше, чем у ${team}</b><b class="down">■ Больше</b>` : ''}</div>`
      + `<div class="scores">${rows.map(a => {
        const color = r ? tone(r.teamScore-a.teamScore) : '';
        return `<button data-team="${a.team}" aria-pressed="${a===r}" class="score ${color}">
          <b>${a.teamScore}</b><i style="--share:${a.teamScore/Math.max(1,rows[0].teamScore)}"></i>${logo(a.team)}
          <span>${club(a.team).code}</span></button>`;
      }).join('')}</div>`
      + (r ? facts([['Победы',r.allPlayW],['Поражения',r.allPlayL],['Ничьи',r.allPlayT],['All-Play',pct(r.allPlayWinPct)],
        ['Факт',pct(r.realWinPct)],['All-Play минус факт',delta(r.deviationWinPct*100)+' п. п.',tone(r.deviationWinPct)]]) : '')
      + note('allplay','Сравниваем только набранные очки. Защиту соперников не учитываем. Ничья даёт полпобеды.','Матрица и сценарии');
  }

  function formSection() {
    const r = row(form), left = r.current;
    const next = MEGA.scout?.rows.find(r=>r.team===team)?.nextOpponent;
    const available = options.filter(([key]) => byCode(key)!==team);
    if (r.previous) available.unshift(['prev','Ранее']);
    if (!available.some(([key]) => key===opponent)) {
      opponent = available.find(([,name])=>name===next?.opponent)?.[0]
        ?? (r.previous ? 'prev' : club(row(dna).neighbors[0]?.team)?.code || available[0][0]);
    }
    const previous = opponent === 'prev', other = previous ? team : byCode(opponent);
    const right = previous ? r.previous : row(form,other).current;
    const metrics = [
      ['pointsFor','Набрано очков',1],['pointsAgainst','Пропущено очков',-1],
      ['yardsFor','Ярды атаки',1],['yardsAgainst','Пропущено ярдов',-1],
      ['opponentWinPct','Победы соперников',0]
    ].map(([key,label,direction]) => ({
      label,direction,a:left.values[key],b:right.values[key],
      max:key==='opponentWinPct'?1:Math.max(right.values[key],...form.rows.map(f=>f.current.values[key])),
      format:key==='opponentWinPct'?pct:num
    }));
    const games = left.games.map(g =>
      `<button data-team="${g.opponent}" class="game"><span>Неделя ${g.weekIndex+1} · ${g.venue==='away'?'В гостях':'Дома'}</span>
        <span>${logo(g.opponent)} ${g.opponent}</span><strong class="${tone(g.pointsFor-g.pointsAgainst)}">${g.pointsFor}–${g.pointsAgainst}</strong></button>`);
    const match = (name, period, caption) => ({
      name, caption:`${previous ? caption+' · ' : ''}Баланс потерь ${delta(period.values.turnoverDiff)}`
    });
    const lead = next && other===next.opponent
      ? `Следующий матч · неделя ${next.weekIndex+1} · ${team} против ${other}`
      : r.previous ? 'Сравнение двух отрезков доступно в списке соперников.' :
      'До сравнения с предыдущими тремя матчами осталось сыграть ещё '+r.gamesUntilComparison+'.';
    el('form').innerHTML = intro('Форма за последние три игры',lead,select('opponent','Сравнить форму с',available,opponent))
      + versus(match(team,left,'Сейчас'),match(other,right,previous?'Ранее':'Сейчас'),metrics)
      + `<div class="games">${games.join('')}</div>`
      + note('form','Среднее за игру. • Лучшее значение в паре. ↓ Меньше — лучше. Доля побед соперников на момент встречи.','Все отрезки');
  }

  function dnaSection() {
    const r = row(dna);
    if (!r.neighbors.some(n => n.id===peer)) peer = r.neighbors[0]?.id;
    const other = row(dna, r.neighbors.find(n => n.id===peer)?.team);
    const metrics = dna.method.metrics.map(({key,label}) => {
      const percent = key.includes('Share') || key==='interceptionRate';
      const max = Math.max(...dna.rows.map(m => m.values[key]));
      const value = m => percent ? pct(m.values[key]) : num(m.values[key], key==='receptionHHI'?3:2);
      const mark = m => `<div><span class="track"><i style="background:${club(m.team).primary};width:${max ? 100*m.values[key]/max : 0}%"></i></span>
        <b>${value(m)}</b></div>`;
      return `<div class="style-row"><span>${label} <small>№ ${r.ranks[key] ?? '—'}</small></span>${mark(r)}${peer?mark(other):''}</div>`;
    });
    const name = r.neighbors[0]?.team;
    const lead = name ? `Ближе всего по стилю — ${name}. Верхняя полоса — ${team}, нижняя — ${other.team}.`
      : 'Пока недостаточно общих показателей для сравнения команд.';
    el('dna').innerHTML = intro('На кого похожи '+team+'?',lead)
      + `<div class="peers"><b>${logo(team)} ${team}</b><span>Похожие команды</span>` +
        r.neighbors.map(n=>`<button data-peer="${n.id}" aria-pressed="${n.id===peer}">
          ${logo(n.team)} ${n.team} · ${num(n.distance,2)}</button>`).join('') + '</div>'
      + metrics.join('')
      + note('dna','Полосы показывают долю от максимума в лиге. Место по величине показателя. Чем меньше расстояние, тем ближе стиль.','Архетипы и методика');
  }

  const render = {power:powerSection, results:resultsSection, gm:gmSection, luck:luckSection, allplay:allplaySection, form:formSection, dna:dnaSection};
  const activeSection = () => Object.keys(chapters).reverse().find(id =>
    el(id).getBoundingClientRect().top <= title.offsetHeight + 20);
  function highlight() {
    const current = activeSection()||'top';
    for (const link of document.querySelectorAll('.rail a[data-here=true]')) {
      if (link.hash === '#'+current) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    }
  }

  function draw() {
    profile();
    document.querySelector('.read-next')?.remove();
    document.querySelector('main').insertAdjacentHTML('beforeend',MegaUI.recommendations('index',team));
    Object.values(render).forEach(fn=>fn());
    highlight();
  }

  // Keep the current chapter in place when earlier charts change their height.
  function choose(name) {
    const section = activeSection();
    const y = section && el(section).getBoundingClientRect().top;
    team = name;
    peer = opponent = undefined;
    const url = new URL(location.href);
    url.searchParams.set('team',club(team).code);
    history.replaceState(null,'',url);
    draw();
    if (section) window.scrollBy(0,el(section).getBoundingClientRect().top-y);
  }
  document.addEventListener('change', ({target}) => {
    const {id,value} = target;
    if (id==='team') return choose(byCode(value));
    if (id==='axis') { axis = value; gmSection(); }
    if (id==='week') {
      week = +value;
      const url=new URL(location.href);
      url.searchParams.set('week',week);
      history.replaceState(null,'',url);
      allplaySection();
    }
    if (id==='opponent') { opponent = value; formSection(); }
    el(id)?.focus({preventScroll:true});
  });
  document.addEventListener('click', ({target}) => {
    const button = target.closest('[data-team],[data-peer]');
    if (!button) return;
    const {team:name,peer:key} = button.dataset;
    const section = button.closest('section');
    if (key) { peer = key; dnaSection(); }
    else choose(name);
    section.querySelector(key ? '[data-peer][aria-pressed=true]' : `[data-team="${name}"]`)?.focus({preventScroll:true});
  });
  document.addEventListener('keydown', e => {
    if (['Enter',' '].includes(e.key) && e.target.matches('g[data-team]')) {
      e.preventDefault();
      e.target.dispatchEvent(new MouseEvent('click', {bubbles:true}));
    }
  });
  let renderedWidth = width();
  window.addEventListener('resize', () => {
    if (renderedWidth === width()) return;
    renderedWidth = width();
    powerSection();
    gmSection();
  });
  window.addEventListener('scroll',highlight,{passive:true});
  draw();
})();
