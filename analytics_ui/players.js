(() => {
  const {main,get,run,poster,tile,bar,row,textNum,link} = Magazine;
  const {club,esc,num,delta,select,logo} = MegaUI;
  const {players,draft}=MEGA;
  const labels={mvp:'MVP',opoy:'Атака',dpoy:'Защита',oroy:'Новичок атаки',droy:'Новичок защиты'};
  const info=p=>MegaUI.teamLink(p.team)+' · '+esc(p.position)+' · игр '+p.sampleGames+'<br>'+(p.stats?Discover.stats(p):'Спецкоманды');
  function draw(team) {
    const race=get('race')?.value || 'mvp', list=players.races[race];
    const score=p=>race==='mvp'?p.mvpIndex:race.startsWith('o')?p.offenseIndex:p.defenseIndex;
    const top=list[0], max=top?score(top):0;
    const round=get('round')?.value || (team?'club':'1');
    const picks=draft.rows.filter(p=>round==='club'?p.draftedTeam===club(team).code:p.round===Number(round));
    const scale=Math.max(...draft.rounds.map(r=>Math.abs(r.averageOvrChange)));
    const featured=top?`<div class="cover">${poster(top,labels[race]+' · лидер',num(score(top),1),'Индекс за сезон',
      '<p>'+Discover.stats(top)+'</p>')}
      <aside><div><h2>Ближайшие соперники</h2>${list.slice(1,3).map(p=>tile(p,num(score(p)),info(p))).join('')}</div>
      <div><h2>Разрыв</h2><h3>${list.length>1?num(score(top)-score(list[1])):'—'}</h3><p>Между первым и вторым местом по индексу.</p></div></aside></div>`:'<p>Пока недостаточно игр для рейтинга.</p>';
    main.innerHTML=`<section id="race-table"><div class="actions">
      ${select('race','Гонка наград',Object.entries(labels),race)}<a href="#club">Игроки ${team||'лиги'} ↓</a><a href="${MegaUI.route('rookies',team)}">Новички на поле →</a></div>
      ${featured}<div class="sheet"><h3>Гонка за награду · ${labels[race]}</h3>
      ${list.map((p,i)=>row((i+1)+'. '+logo(p.team)+' '+MegaUI.playerLink(p.id,p.team,p.name),info(p),bar(score(p),max,club(p.team).primary),num(score(p)))).join('')}</div>
      <div class="note">${race==='mvp'?'70% — сумма оценок за матчи, делённая на максимум сыгранных игр среди клубов. 30% — среднее за игру игрока. В каждом матче до 45 баллов дают фэнтези-очки, 25 — редкость результата, 20 — ключевые действия, 10 — контекст.':'Индекс 100 соответствует медиане на позиции.'} ${link('players','Формула и все рейтинги')}</div></section>
      <section id="club"><div class="intro"><h2 id="scope"></h2><input id="query" type="search" aria-label="Поиск по лиге" placeholder="Поиск по лиге"></div>
      <p>Лидеры ${team?'клуба':'лиги'} по индексу MVP. Поиск по имени охватывает все команды.</p><div id="matches"></div></section>
      <section id="draft"><h2>Драфт ${draft.period.year} · рост OVR</h2>
      <p>Рейтинг вырос у ${draft.summary.positiveOvrChange} из ${draft.summary.linkedPlayers} игроков. В среднем ${delta(draft.summary.averageOvrChange,2)} OVR.</p>
      <div class="sheet">${draft.rounds.map(r=>row('Раунд '+r.round,'Игроков · '+r.sampleSize,bar(Math.abs(r.averageOvrChange),scale,r.averageOvrChange<0?'var(--red)':'var(--blue)'),delta(r.averageOvrChange,2))).join('')}</div>
      <div class="actions"><h3>От пика до текущей оценки</h3>${select('round','Выбор драфта',[...(team?[['club','Пики '+team]]:[]),...draft.rounds.map(r=>[r.round,'Раунд '+r.round])],round)}</div>
      ${picks.map(p=>`<div class="line"><span>№ ${p.overallPick}　${Magazine.profiles.has(p.rosterId)?MegaUI.playerLink(p.rosterId,p.currentTeam,p.name):p.playerId?`<a href="${MegaUI.rookieURL(team,p.playerId)}">${esc(p.name)}</a>`:esc(p.name)}<small>${esc(p.draftedTeam)} · ${esc(p.draftedPosition)} · OVR ${textNum(p.draftedOvr)} → ${textNum(p.currentOvr)}</small></span><strong class="${MegaUI.tone(p.ovrChange)}">${delta(p.ovrChange,0)}</strong></div>`).join('') || '<p>В этом драфте у клуба не было пиков.</p>'}
      <div class="note">Клуб на момент выбора. Изменение OVR не измеряет вклад в результат. <a href="report.html?detail=draft${team?'&team='+club(team).code:''}${MegaUI.context()}">Переоценка драфта →</a></div></section>`;
    for(const id of ['race','round'])get(id).dataset.pageControl='';
    const params=new URLSearchParams(location.search);
    get('query').value=params.get('find')||'';
    function search() {
      const term=get('query').value.trim().toLowerCase();
      const address=new URL(location.href);
      if(term)address.searchParams.set('find',get('query').value);
      else address.searchParams.delete('find');
      history.replaceState(null,'',address);
      get('scope').innerHTML=term||!team?'Поиск по лиге':logo(team)+' '+MegaUI.teamLink(team);
      const found=[...Magazine.profiles.values()].filter(p=>term?p.name.toLowerCase().includes(term):!team||p.team===team)
        .sort((a,b)=>(b.mvpIndex??-Infinity)-(a.mvpIndex??-Infinity));
      const render=p=>`<div class="line"><span>${club(p.team)?logo(p.team):''} <a class="profile-link" href="${MegaUI.playerURL(p.id,p.team)}${team?'&from='+club(team).code:''}&find=${encodeURIComponent(get('query').value)}">${esc(p.name)} ↗</a><small>${info(p)}</small></span><strong>${Number.isFinite(p.mvpIndex)?'Индекс MVP · '+num(p.mvpIndex):'Без индекса'}</strong></div>`;
      const matches=get('matches');
      matches.innerHTML=found.slice(0,10).map(render).join('')||'<p>Совпадений нет.</p>';
      if(found.length>10){
        const more=document.createElement('button');
        more.className='action';
        more.textContent='Показать всех · '+found.length;
        more.onclick=()=>{more.remove();matches.insertAdjacentHTML('beforeend',found.slice(10).map(render).join(''))};
        matches.append(more);
      }
    }
    get('query').oninput=search;
    search();
  }
  run(draw);
})();
