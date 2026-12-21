(() => {
  const {main,run,face}=Magazine;
  const {club,logo,num,esc,delta,rookieURL,route}=MegaUI;
  const {draft,players,teams}=MEGA;
  const picks=new Map(draft.rows.filter(p=>p.linkStatus==='linked'&&p.rosterId).map(p=>[String(p.rosterId),p]));
  const names=new Map(teams.map(t=>[t.code,t.names[0]]));
  const perGame={
    'Pass yards':'Ярды пасом','Rush yards':'Ярды на выносе','Rec yards':'Ярды на приёме',
    'Receptions':'Приёмы','Tackles':'Захваты','Sacks':'Сэки','Pass deflections':'Сбитые передачи',
    'Pass TD':'Пасовые TD','Rush TD':'TD на выносе','Rec TD':'TD на приёме','Defensive TD':'TD защиты',
    'Forced fumbles':'Вынужденные фамблы','Fumble recoveries':'Подборы фамблов','Broken tackles':'Сорванные захваты',
    'FG made':'Забитые FG','Punts inside 20':'Панты внутрь 20 ярдов'
  };
  function draw(team){
    const details=p=>Magazine.profiles.has(p.rosterId)?MegaUI.playerURL(p.rosterId,p.currentTeam):rookieURL(team,p.playerId);
    function race(key,title){
      const contenders=players.races[key].filter(p=>picks.has(String(p.id))).slice(0,3);
      return `<article><h2>${title}</h2>${contenders.map((p,i)=>{
        const pick=picks.get(String(p.id));
        return `<a class="prospect" href="${details(pick)}">
          ${face(p.team,p.id)}
          <div><small>№ ${i+1} · ${p.position} · ${esc(p.team)} · пик ${pick.overallPick}</small>
          <h3>${esc(p.name)} ↗</h3>${Discover.stats(p)}</div></a>`;
      }).join('')||'<p>Недостаточно данных для гонки.</p>'}</article>`;
    }
    const late=draft.summary.lateFindThreshold.roundFrom;
    const finds=draft.rows.filter(p=>p.round>=late && p.linkStatus==='linked' && p.impactPositive>0)
      .sort((a,b)=>b.overallPick-a.overallPick).flatMap(p=>{
        const metric=p.impactMetrics.find(m=>m.favorable && m.denominator>=3 && m.metric.endsWith('_per_game') && m.direction==='higher');
        if(!metric)return [];
        const label=metric.label.replace(' / game','');
        return [`<a class="prospect" href="${details(p)}">${logo(p.currentTeam)}<div>
          <small>Пик № ${p.overallPick} · ${p.currentPosition} · игр ${metric.denominator}</small>
          <h3>${esc(p.name)} ↗</h3>${esc(perGame[label]||label)} за матч · <b>${num(metric.value)}</b>
          <small>Среднее по позиции · ${num(metric.positionAverage)}</small></div></a>`];
      }).slice(0,4);
    const code=club(team)?.code;
    const classes=draft.teams.filter(c=>c.rank<=5||c.team===code);
    const roster=draft.rows.filter(p=>p.draftedTeam===code&&p.linkStatus==='linked');
    main.innerHTML=`<section><div class="intro"><h1>Новички на поле</h1><a href="${rookieURL(team)}">Все игроки и фильтры →</a></div>
      <p>Лидеры гонок OROY и DROY среди игроков драфта ${draft.period.year}. Выберите игрока, чтобы сравнить его со средним на позиции.</p>
      <div class="prospects">${race('oroy','Новичок атаки')}${race('droy','Новичок защиты')}</div></section>
      <section class="prospects"><article><h2>Поздние находки</h2><p>С ${late}-го раунда · минимум три игры. Сначала самые поздние пики с результатом выше среднего.</p>
      ${finds.join('')||'<p>Пока нет игроков с достаточной выборкой.</p>'}</article>
      <article><h2>Классы драфта</h2><p>Топ-5 и выбранный клуб. Суммарный прирост OVR сверх ожиданий для позиции и номера пика.</p>
      ${classes.map(c=>`<button class="class-row" data-club="${esc(c.team)}" aria-pressed="${c.team===code}">${c.rank}. ${logo(names.get(c.team))} ${names.get(c.team)}<strong>${delta(c.aboveExpected)}</strong></button>`).join('')}
      <a class="next-link" href="${rookieURL(team)}&section=teams">Все классы и альтернативный первый раунд →</a></article></section>
      <section><div class="intro"><h2>${team?logo(team)+' Пики '+team:'Пики команды'}</h2><a href="${route('players',team)}#draft">Рост OVR →</a></div>
      ${roster.map(p=>`<a class="line" href="${details(p)}">№ ${p.overallPick} · ${esc(p.name)} · ${p.draftedPosition}<small>${p.statRows?'Открыть профиль →':'Нет игровой статистики'}</small></a>`).join('')||(team?'<p>Нет связанных пиков клуба.</p>':'<button data-pick-club>Выберите клуб →</button>')}</section>`;
  }
  run(draw);
})();
