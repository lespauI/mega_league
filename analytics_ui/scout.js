(() => {
  const {main,get,options,codeName,run,entry,link,result,textNum} = Magazine;
  const {club,esc,select,versus,num,record,logo} = MegaUI;
  const rows=MEGA.scout.rows;
  const lookup=n=>rows.find(r=>r.team===n);
  const measures=[
    ['pointsFor','Набрано очков',1],['pointsAgainst','Пропущено очков',-1],
    ['offPassYds','Ярды пасом',1],['offRushYds','Ярды выносом',1],
    ['defPassYds','Пропущено пасом',-1],['defRushYds','Пропущено выносом',-1],
    ['offTotalYds','Всего ярдов атаки',1],['defTotalYds','Пропущено ярдов',-1]
  ];
  const url = new URL(location.href);
  let current, opponent = codeName(url.searchParams.get('opponent'));
  const crest=r=>({name:r.team,title:club(r.team).names[1],caption:record(r.record)+' · игр '+r.sampleSize});
  const leaders=r=>`<div class="sheet"><h3>${logo(r.team)} ${MegaUI.teamLink(r.team)}</h3>
    ${Object.values(r.keyPlayers).filter(Boolean).map(p=>`<div class="line"><span>${MegaUI.playerLink(p.id,r.team,p.name)} · ${esc(p.position)}<small>${esc(p.label)} · ${esc(p.unit)}</small></span><strong>${textNum(p.total)}</strong></div>`).join('')}
    <p>Баланс потерь за игру　<b>${num(r.metrics.tODiff.perGame)}</b></p></div>`;
  function draw(team) {
    const a=lookup(team);
    if(current===team) opponent=codeName(get('opponent')?.value);
    else if(current) opponent=null;
    current=team;
    if(!opponent || opponent===team) opponent=a.nextOpponent?.opponent || rows.find(r=>r.team!==team).team;
    const b=lookup(opponent);
    const address=new URL(location.href);
    address.searchParams.set('opponent',club(opponent).code);
    history.replaceState(null,'',address);
    const metrics=measures.map(([key,label,direction])=>({
      label,direction,a:a.metrics[key].perGame,b:b.metrics[key].perGame,
      max:Math.max(...rows.map(r=>r.metrics[key].perGame))
    }));
    const filter=select('opponent','Соперник',options.filter(([c])=>c!==club(team).code),club(opponent).code);
    const pair=MEGA.rivals.rows.find(r=>r.period==='all' && r.type==='team_pair' &&
      [r.entityA.name,r.entityB.name].includes(team) && [r.entityA.name,r.entityB.name].includes(opponent));
    const reverse=pair?.entityA.name!==team;
    const lead=a.nextOpponent?.opponent===opponent?'Следующая встреча · неделя '+(a.nextOpponent.weekIndex+1):'Сравнение по выбранной паре';
    main.innerHTML=`<section id="matchup">${entry(team+' против '+opponent,lead,filter)}
      ${versus(crest(a),crest(b),metrics)}
      <div class="note">Средние за игру. Точка отмечает лучший результат в паре. ↓ Меньше — лучше. ${link('scout','Сильные стороны и риски')}</div></section>
      <section id="series"><h2>Личные встречи</h2>
      ${pair?`<p>Победы за доступные сезоны · ничьих ${pair.ties}</p>
        <div class="series">${result(team,opponent,reverse?pair.losses:pair.wins,reverse?pair.wins:pair.losses)}</div>
        <div class="board">${[...pair.timeline].reverse().map(g=>`<div class="sheet"><small>Сезон ${g.seasonNumber} · неделя ${g.weekNumber}</small>${result(g.homeTeam,g.awayTeam,g.homeScore,g.awayScore)}</div>`).join('')}</div>`:
        '<p>В доступной истории нет завершённых матчей этой пары.</p>'}
      <div class="note">История франшиз, включая предыдущий сезон. ${link('rivals','Серии и встречи GM')}</div></section>
      <section id="leaders"><h2>Лидеры сезона</h2><div class="cols">${leaders(a)}${leaders(b)}</div></section>`;
    get('opponent').dataset.pageControl='';
  }
  run(draw);
})();
