(() => {
  const {main,get,run,entry,row,bar,textNum,link} = Magazine;
  const {club,logo,num,pct,delta,select,facts,tone} = MegaUI;
  const {rooting:r,playoffProbabilities:standings}=MEGA;
  // Match Playoff Race: use observed frequencies before display caps.
  function estimate(team,key='playoff_probability'){
    const p=team.simulation_probabilities?.[key] ?? team[key];
    if(p>0 && p<0.1)return '&lt;0,1%';
    if(p<100 && p>99.9)return '&gt;99,9%';
    return num(p)+'%';
  }
  let previous;
  function leagueOdds() {
    const {teams,weekIndex,seasonNumber,simulation}=r;
    return `<figure class="swing" id="leverage">
      <figcaption><div><b class="rubric">MEGA · Сезон ${seasonNumber} · Неделя ${weekIndex+1}</b>
        <h2>Шансы на плей-офф при поражении и победе</h2></div>${Magazine.swingKey}</figcaption>
      ${['AFC','NFC'].map(conf=>`<div class="swing-group">
        <h3 data-conf="${conf}">${conf}</h3>
        <div class="swing-axis" aria-hidden="true">${[0,25,50,75,100].map(p=>`<span style="left:${p}%">${p}%</span>`).join('')}</div>
        <div class="swing-field">${teams.filter(t=>t.conference===conf)
          .sort((a,b)=>b.playoffProbability-a.playoffProbability).map(Magazine.swingRow).join('')}</div></div>`).join('')}
      <small>Логотип показывает текущий шанс на плей-офф. Чем длиннее линия, тем сильнее влияет исход матча. Расчёт по ${textNum(simulation.sampleSize)} симуляциям.</small>
    </figure>`;
  }

  function draw(team) {
    const t=r.teams.find(x=>x.team===team), s=standings[team];
    const games=r.games.map(g=>{
      const outcomes=['H','A','T'].map(k=>g.outcomes[k]?.teams[team]);
      const [h,a]=outcomes;
      return {...g,outcomes,own:[g.home,g.away].includes(team),
        swing:h?.reliable&&a?.reliable?Math.abs(h.playoffProbability-a.playoffProbability):null};
    }).sort((a,b)=>Number(b.own)-Number(a.own)||(b.swing??-1)-(a.swing??-1));
    const requested=previous===team ? get('game')?.value : !previous && new URLSearchParams(location.search).get('game');
    const ownGame=games.find(g=>g.own);
    const chosen=games.find(g=>String(g.id)===requested)||ownGame;
    const choices=games.map(g=>[g.id,g.home+' — '+g.away]);
    if(!ownGame)choices.unshift(['','Выберите матч']);
    const next=MEGA.scout.rows.find(row=>row.team===team)?.nextOpponent;
    previous=team;
    function impact(g){
      const labels=['Победа '+g.home,'Победа '+g.away,'Ничья'];
      return g.outcomes.map((o,i)=>{
        if(!o?.reliable) return row(labels[i],'Мало симуляций · '+(o?.sampleSize??0),'','—');
        const change=o.deltaVsBaseline*100;
        return row(labels[i],textNum(o.sampleSize)+' симуляций · '+delta(change)+' п. п.',
          bar(o.playoffProbability,1,change<0?'#ca6358':'var(--blue)'),pct(o.playoffProbability));
      }).join('');
    }
    const race=Object.entries(standings).filter(([,v])=>v.conference===s.conference)
      .sort((a,b)=>b[1].playoff_probability-a[1].playoff_probability);
    const schedule=MEGA.schedules[team].schedule;
    const scores=new Map(MEGA.allplay.rows.filter(g=>g.team===team&&Number.isFinite(g.teamScore)&&Number.isFinite(g.opponentScore))
      .map(g=>[g.weekIndex,' · '+g.teamScore+'–'+g.opponentScore+(g.forceWin?' FW':'')]));
    // SoS excludes force wins, but they still occupy a week on the calendar.
    const occupied=new Set(schedule.map(g=>g.weekIndex));
    for(const g of MEGA.allplay.rows)if(g.team===team && g.forceWin)occupied.add(g.weekIndex);
    const bye=occupied.size===17?Array.from({length:18},(_,i)=>i).find(i=>!occupied.has(i)):undefined;
    const maxElo=Math.max(...schedule.map(g=>g.oppElo));
    const scenarios=t.recordScenarios.filter(x=>x.reliable).sort((a,b)=>b.sampleSize-a.sampleSize).slice(0,6);
    main.innerHTML=`<div class="jump"><a href="#odds">Цена матча</a>${games.length?'<a href="#leverage">Шансы на плей-офф</a>':''}<a href="#rooting">За кого болеть</a><a href="#conference">Сценарии</a><a href="#schedule">Календарь</a><a href="#picks">Первый пик</a></div><section id="odds">
      ${entry(logo(team)+' '+team+' · '+estimate(s), 'Шансы на плей-офф · '+s.division+' · '+s.W+'–'+s.L)}
      ${facts([['Победа в дивизионе',estimate(s,'division_win_probability')],['Выход сразу в дивизионный раунд',estimate(s,'bye_probability')],['Осталось игр',s.remaining_games],['Оставшийся SoS',num(s.remaining_sos,3)]])}
      <div class="intro sheet"><div><h2>Цена матча</h2><p>Неделя ${r.weekIndex+1} · как исход меняет шансы ${MegaUI.teamLink(team)}</p></div>
      ${games.length?select('game','Игра',choices,chosen?.id??''):''}</div>
      ${ownGame?'':`<p>У ${team} на неделе ${r.weekIndex+1} ${bye===r.weekIndex?'bye':'нет оставшихся матчей'}. ${next?`<a href="${MegaUI.route('scout',team)}">Следующий соперник — ${next.opponent}, неделя ${next.weekIndex+1} →</a>`:''}</p>`}
      ${chosen?`<div class="pair"><div>${logo(chosen.home)}<h3>${chosen.home}</h3></div><strong>VS</strong><div>${logo(chosen.away)}<h3>${chosen.away}</h3></div></div>
      ${impact(chosen)}`:games.length?'Выберите игру, чтобы увидеть её влияние на шансы '+team+'.':'Нет матчей для расчёта'}
      <div class="note">База модели · ${pct(t.playoffProbability)} по ${textNum(t.sampleSize)} симуляциям. 0% означает, что исход не встретился в симуляциях. Порог для исхода · ${r.simulation.minimumReliableSamples}. ${link('rooting','Все расчёты и погрешность')}</div></section>
      ${games.length?leagueOdds():''}
      <section id="rooting"><h2>За кого болеть</h2><p>Игры других команд по разнице шансов ${team} при победах хозяев и гостей. Ничьи здесь не учтены.</p>
      ${games.filter(g=>!g.own&&g.swing!==null).slice(0,5).map(g=>{
        const [h,a]=g.outcomes, better=h.playoffProbability>a.playoffProbability?g.home:g.away;
        const clear=g.swing*100>h.margin95+a.margin95;
        return `<button class="line" data-game="${g.id}"><span>${logo(g.home)} ${g.home} — ${g.away} ${logo(g.away)}
          <small>${clear?'Выгоднее победа '+better:'Интервалы оценок пересекаются'}</small></span><strong>${num(g.swing*100)} п. п.</strong></button>`;
      }).join('')}</section>
      <section id="conference"><h2>Гонка в <span data-conf="${s.conference}">${s.conference}</span></h2><div class="cols"><div>
      ${race.map(([n,v])=>`<button class="line ${n===team?'selected':''}" data-club="${club(n).code}"><span>${logo(n)} ${n}</span>${bar(v.playoff_probability)}<b>${estimate(v)}</b></button>`).join('')}</div>
      <div><div class="sheet"><h3>Какой баланс нужен ${team}?</h3><p>Частые сценарии финиша и шансы пройти при каждом из них.</p>
      ${scenarios.map(x=>row(x.record,'Симуляций · '+textNum(x.sampleSize),bar(x.playoffProbability,1),pct(x.playoffProbability))).join('')||'Недостаточно симуляций'}</div></div></div>
      <div class="note"><a href="${MegaUI.reportURL("playoff_race.html",team)}">Playoff Race ↗</a><a href="${MegaUI.reportURL("team_scenarios.html",team)}">Сценарии ↗</a><a href="#schedule">Сила календаря ↓</a></div></section>
      <section id="schedule"><h2>Календарь ${MegaUI.teamLink(team)}</h2><p>Стартовый ELO соперников · счёт ${team} указан первым${bye===undefined?'':' · Bye на неделе '+(bye+1)}</p>
      <div class="cols">${schedule.map(g=>`<div class="sheet"><a href="${MegaUI.route('scout',team)}&opponent=${club(g.opponent).code}">
        ${row(logo(g.opponent)+g.opponent,'Неделя '+(g.weekIndex+1)+' · '+(g.homeAway==='home'?'дома':'в гостях')+(scores.get(g.weekIndex)||''),
          bar(g.oppElo,maxElo,club(g.opponent).primary),num(g.oppElo))}</a></div>`).join('')}</div>
      <div class="note">Выберите соперника для сравнения команд. ${location.protocol.startsWith('http')?
        '<a href="'+MegaUI.reportURL('sos_season'+r.seasonNumber+'.html',team)+'">Графики SoS ↗</a>':''}</div></section>`;
    main.insertAdjacentHTML('beforeend',`<section id="picks"><h2>Гонка за первый пик</h2>
      <p>Прогноз по текущему балансу. При равной доле побед выше команда с более сложным оставшимся календарём. Ничьи не входят в долю побед.</p>
      <div class="cols">${[0,8].map(start=>`<div>${MEGA.pickRace.slice(start,start+8).map(x=>
        `<button class="line ${team===x.team?'selected':''}" data-club="${club(x.team).code}"><span>${x.rank}. ${logo(x.team)} ${x.team}</span><b>${x.record}</b><small>SoS ${num(x.sos,3)}</small></button>`).join('')}</div>`).join('')}</div>
      <div class="note">Оценка порядка выбора до обменов пиками. Окончательный порядок определяется правилами лиги.</div></section>`);
    if(get('game'))get('game').dataset.pageControl='';
    main.querySelectorAll('[data-game]').forEach(button=>button.onclick=()=>{
      get('game').value=button.dataset.game;
      get('game').dispatchEvent(new Event('change',{bubbles:true}));
      get('game').scrollIntoView({block:'center'});
    });
  }
  run(draw);
})();
