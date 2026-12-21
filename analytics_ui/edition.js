(() => {
  const {main, get, poster, result, performance, boxLines, textNum, link, run, plain} = Magazine;
  const {esc, logo, select, club, route} = MegaUI;
  const editions = MEGA.weeklyHistory;
  if (!editions.length) return Magazine.awaitingIssue();
  let issue = editions.find(w=>String(w.weekIndex)===new URLSearchParams(location.search).get('week')) || editions.at(-1);
  function nominations(awards) {
    const titles={upset:'Победа андердога',turnovers:'Потери мяча','sacks-allowed':'QB под давлением',punts:'Панты'};
    return awards.filter(a=>titles[a.id]&&a.winners.length).map(a=>{
      const lines=a.winners.map(p=>{
        const g=p.game, home=g.homeTeam===p.team;
        const rival=home?g.awayTeam:g.homeTeam;
        const score=home?`${g.homeScore}:${g.awayScore}`:`${g.awayScore}:${g.homeScore}`;
        const caption={
          upset:`Шанс на победу по стартовому Elo — ${Math.round(p.pregameWinProbabilityPct)}%`,
          turnovers:`Потери в матче — ${p.value}`,
          'sacks-allowed':`Пропущенные сэки — ${textNum(p.value)}`,
          punts:`Панты за игру — ${p.value}`
        }[a.id];
        return `<p>${logo(p.team)} ${MegaUI.teamLink(p.team)} <b>${score}</b> ${MegaUI.teamLink(rival)}<br>${caption}</p>`;
      });
      return `<div class="sheet award"><h3>${titles[a.id]}</h3>${lines.join('')}</div>`;
    }).join('');
  }
  function draw(team) {
    issue = editions.find(w=>w.weekIndex===Number(get('issue')?.value)) || issue;
    const url=new URL(location.href);
    url.searchParams.set('week',issue.weekIndex);
    history.replaceState(null,'',url);
    Magazine.renderHead();
    document.querySelector('.pages a[href*="home.html"]').href=route('home',team)+'&week='+issue.weekIndex;
    document.querySelector('.brand').href=route('home',team)+'&week='+issue.weekIndex;
    const following=editions.find(w=>w.weekIndex===issue.weekIndex+1);
    const next=following?following.rows.filter(r=>r.kind==='result'):issue.weekIndex===MEGA.weekly.weekIndex?issue.rows.filter(r=>r.kind==='next'):[];
    const week = MEGA.awards.weeks.find(w=>w.weekIndex===issue.weekIndex);
    const awards = week?.rows || [];
    const {offense,defense}=MEGA.performances[issue.weekIndex].heroes;
    const p=offense.mvp[0], g=p?.game;
    const side=[
      {title:'MVP защиты',winners:defense.mvp},
      {title:'Новичок нападения',winners:offense.rookie},
      {title:'Новичок защиты',winners:defense.rookie}
    ].filter(a=>a.winners.length);
    const highlights = [{title:'MVP нападения',winners:offense.mvp}, ...side]
      .flatMap(a=>a.winners.map(x=>a.title+' · '+x.name+' — '+boxLines(issue.weekIndex,x).join(' / ')));
    const by = kind=>issue.rows.filter(x=>x.kind===kind);
    const scores = by('result').map(r=>{
      const [h,a]=r.title.split(' — '), v=r.values;
      return `${h} ${v.homeScore}–${v.awayScore} ${a}${r.forceWin?' (Force Win)':''}`;
    });
    const copyText = [`MEGA · Неделя ${issue.weekIndex+1}`,...scores,'',...highlights].join('\n');
    const period = issue.period;
    get('period').innerHTML = `<span>Сезон ${issue.seasonNumber} · Сыграно ${period.completedGames} из ${period.scheduledGames}</span>
      <span>Выпуск за неделю ${issue.weekIndex+1}</span>` +
      select('issue','Выпуск',editions.map(w=>[w.weekIndex,'Неделя '+(w.weekIndex+1)]),issue.weekIndex);
    get('issue').dataset.pageControl='';
    const labels = {passYds:'Ярды пасом',rushYds:'Ярды на выносе',recYds:'Ярды на приёме',defSacks:'Сэки',defInts:'Перехваты'};
    const records = by('hero').map(hero=>{
      const key=hero.id.split(':')[1], value=hero.values[key];
      const best=by('record').find(r=>r.id==='player-record:'+key)?.values.seasonBest;
      const names=hero.summary.split(':')[0];
      const winners=MEGA.performances[issue.weekIndex].appearances.filter(p=>
        MEGA.performances[issue.weekIndex].lines[p.id][key]===value && names.includes(p.name+' ('+p.team+')'));
      const linked=winners.map(p=>MegaUI.playerLink(p.playerId,p.team,p.name,issue.weekIndex)+' ('+MegaUI.teamLink(p.team)+')');
      const mark=best===value ? '<small class="best">Лучший результат сезона</small>' :
        Number.isFinite(best)?`<small>Рекорд сезона — ${textNum(best)}</small>`:'';
      return `<article>${esc(labels[key]||hero.title)}<strong>${textNum(value)}</strong>${linked.length===names.split(', ').length?linked.join(', '):esc(names)}${mark}</article>`;
    });
    for(const r of by('record').filter(r=>r.id.startsWith('record:'))){
      const {weekBest,previousValue}=r.values;
      if(!Number.isFinite(previousValue)||weekBest<previousValue) continue;
      const metric={'record:points':'homeScore','record:margin':'margin','record:combined':'totalPoints'}[r.id];
      const games=by('result').filter(g=>!g.forceWin && (metric==='homeScore'?Math.max(g.values.homeScore,g.values.awayScore):g.values[metric])===weekBest);
      const names=games.map(g=>r.id==='record:combined'?g.title:g.title.split(' — ')[Number(g.values.homeScore<g.values.awayScore)]);
      records.push(`<article>${esc(r.title)}<strong>${textNum(weekBest)}</strong>${esc(names.join(', '))}
        <small class="best">${weekBest===previousValue?'Повторение рекорда':`Новый рекорд · прежний — ${textNum(previousValue)}`} за два сезона</small></article>`);
    }
    const story = r=>`<div class="sheet"><h3>${esc(r.title)}</h3><p>${plain(r.summary)}</p></div>`;
    main.innerHTML = (p ? `<section class="cover" id="cover">
      ${poster(p,'MVP нападения',`<span class="hero-lines">${boxLines(issue.weekIndex,p).map(esc).join('<br>')}</span>`,'' ,g?result(g.homeTeam,g.awayTeam,g.homeScore,g.awayScore):'')}
      <aside>${side.map(a=>`<div><h2>${esc(a.title)}</h2>${a.winners.map(x=>performance(issue.weekIndex,x)).join('')}</div>`).join('')}</aside></section>` : '') +
      `<section id="scores"><div class="intro"><h2>Результаты недели</h2><button class="action" id="copy">Скопировать сводку</button></div>
      <p>Нажмите на счёт, чтобы открыть статистику матча в NeonSportz ↗</p>
      <div class="score-grid">${by('result').map((r,i)=>{
        const [h,a]=r.title.split(' — '), v=r.values;
        if(!club(h)||!club(a)) return story(r);
        return `<div><a href="${route('index',h)}">${logo(h)}${club(h).code}</a>
          <a href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(r.source.gameId)}" target="_blank" rel="noopener" aria-label="${esc(scores[i])} · NeonSportz">
          <b>${v.homeScore} – ${v.awayScore}${r.forceWin?' FW':''}</b></a><a href="${route('index',a)}">${club(a).code}${logo(a)}</a></div>`;
      }).join('')}</div>
      <details><summary>Текст для чата</summary><pre>${esc(copyText)}</pre></details>
      <div class="board">${by('fact').map(story).join('')}</div></section>
      <section id="honors"><h2>Герои и рекорды</h2><div class="week-records">${records.join('')}</div>
      <h2>Ещё в этом туре</h2><div class="board">${nominations(awards)}</div>
      <div class="note"><details><summary>Как выбираем MVP</summary>Фэнтези-очки дают до 45 баллов, редкость результата на позиции — до 25, ключевые действия — до 20. Ещё до 10 баллов дают результат матча, сила соперника по стартовому ELO и близкий счёт. После MVP выбираем новичка и по одному игроку каждой группы позиций без повторов.</details><a href="${route('home',team)}&week=${issue.weekIndex}#cover">Герои выпуска →</a></div></section>
      <section id="next"><h2>${following?'К результатам':next.length?`Предстоящие матчи (${next.length})`:'Расписание'}${next.length?` · неделя ${issue.weekIndex+2}`:''}</h2><div class="board">${next.map(r=>{
        const [h,a]=r.title.split(' — ');
        if(following)return `<a class="line" href="${route('edition',team)}&week=${following.weekIndex}#scores">${logo(h)} ${h} — ${a} ${logo(a)}</a>`;
        return club(h)&&club(a)?`<a class="line" href="${route('scout',h)}&opponent=${club(a).code}">${logo(h)} ${h} — ${a} ${logo(a)}</a>`:esc(r.title);
      }).join('')||'Нет следующих матчей'}</div></section>`;
    get('copy').onclick=async e=>{
      try { await navigator.clipboard.writeText(copyText); e.target.textContent='Скопировано'; }
      catch { main.querySelector('details').open=true; e.target.textContent='Выделите текст ниже'; }
    };
  }
  run(draw);
})();
