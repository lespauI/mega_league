(() => {
  const {profiles,logs,main,run,face,textNum,boxLines,codeName}=Magazine;
  const {esc,logo,route,select,teamLink}=MegaUI;
  const params=new URLSearchParams(location.search);
  const player=profiles.get(params.get('id'));
  const stats={
    defSacks:'Сэки',defTotalTackles:'Захваты',defInts:'Перехваты',defDeflections:'Сбитые пасы',
    defForcedFum:'Вынужденные фамблы',defTDs:'TD защиты',passYds:'Ярды пасом',passTDs:'Пасовые TD',
    passComp:'Точные пасы',rushYds:'Ярды выносом',rushTDs:'TD на выносе',rushAtt:'Попытки выноса',
    recYds:'Ярды на приёме',recCatches:'Приёмы',recTDs:'TD на приёме',
    fGMade:'Реализованные FG',xPMade:'Реализованные XP',puntNetYds:'Чистые ярды на пантах',
    puntsIn20:'Панты в 20',kickoffTBs:'Тачбеки'
  };
  const labels={offense:'нападения',defense:'защиты'};
  function honors(id,week){
    if(!MEGA.weeklyHistory.some(w=>w.weekIndex===week))return [];
    const titles=[];
    for(const [side,groups] of Object.entries(MEGA.performances[week].heroes)){
      for(const [key,title] of [['mvp','MVP'],['rookie','Новичок недели'],['others','Среди лучших']]){
        if(groups[key].some(p=>p.playerId===id))titles.push(title+' · '+labels[side]);
      }
    }
    const awards=MEGA.awards.weeks.find(w=>w.weekIndex===week);
    for(const a of awards?.rows||[]){
      if(['sacks','leader-dependence'].includes(a.id)&&a.winners.some(w=>w.playerId===id))titles.push(a.title);
    }
    return titles;
  }
  function draw(team){
    const back=route('players',codeName(params.get('from'))||MegaUI.favorite)+'&find='+encodeURIComponent(params.get('find')||'')+'#club';
    if(!player){main.innerHTML=`<h1>Игрок не найден</h1><a href="${back}">К поиску →</a>`;return}
    const p=player, games=logs.get(p.id)||[];
    document.title=p.name+' · MEGA WEEKLY';
    const keys=Object.keys(stats).filter(k=>games.some(g=>Number.isFinite(g.line[k])));
    const primary={QB:'passYds',HB:'rushYds',FB:'rushYds',WR:'recYds',TE:'recYds',K:'fGMade',P:'puntNetYds'}[p.position];
    const first=[primary,...keys].find(k=>games.some(g=>g.line[k]>0))||keys[0];
    const awards=games.flatMap(g=>honors(p.id,g.week).map(title=>
      `<a href="${route('edition',team)}&week=${g.week}#honors">Неделя ${g.week+1} · ${esc(title)} →</a>`));
    const draft=MEGA.draft?.rows.find(r=>r.rosterId===p.id);
    main.innerHTML=`<section class="bio" style="--club:${MegaUI.club(p.team).primary}">
      ${face(p.team,p.id)}
      <div><a class="return" href="${back}">← Поиск игроков</a>
        <h1>${esc(p.name)}</h1>
        <b>${teamLink(p.team)} · ${esc(p.position)}${p.rookie?' · Новичок':''}${Number.isFinite(p.ovr)?' · OVR '+p.ovr:''}</b>
        <p>${p.stats?Discover.stats(p):'Спецкоманды'}</p>
        <small>Матчей со статистикой · ${games.length}${Number.isFinite(p.mvpIndex)?'　Индекс MVP · '+MegaUI.num(p.mvpIndex):''}</small>
      </div></section>
      ${awards.length?`<div class="honors"><b>Награды недели</b>${awards.join('')}</div>`:''}
      ${keys.length?`<section class="trend"><div class="intro"><h2>По неделям</h2>
      ${select('measure','Показатель',keys.map(k=>[k,stats[k]]),first)}</div><div id="series"></div></section>`:''}
      <section id="games"><h2>Матчи сезона</h2><p>Только игры с записью в протоколе. Force Win исключены.</p>
      ${[...games].reverse().map(g=>{
        const home=g.game.homeTeam===g.team;
        const opp=home?g.game.awayTeam:g.game.homeTeam;
        const [a,b]=home?[g.game.homeScore,g.game.awayScore]:[g.game.awayScore,g.game.homeScore];
        return `<article id="week-${g.week}"><div><small>Неделя ${g.week+1} · ${home?'дома':'в гостях'}</small>
          <div class="fixture">${teamLink(g.team)} <strong class="${a>b?'up':a<b?'down':''}">${a}–${b}</strong> ${logo(opp)} ${teamLink(opp)}</div></div>
          <div>${boxLines(g.week,g).map(esc).join('<br>')}</div>
          <a class="return" href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(g.game.id)}" target="_blank" rel="noopener">NeonSportz ↗</a></article>`;
      }).join('')||'<p>Нет доступных игровых протоколов.</p>'}
      </section><div class="read-next"><a href="${route('index',p.team)}">Профиль ${p.team} →</a>
      ${draft?`<a href="${MegaUI.rookieURL(team,draft.playerId)}">Разбор пика № ${draft.overallPick} →</a>`:''}
      <a href="${route('players',MegaUI.favorite)}">Гонка за MVP →</a></div>`;
    if(!keys.length)return;
    const measure=document.getElementById('measure');
    const positionGames=[...logs.values()].flat().filter(g=>g.playerId!==p.id&&g.position===p.position);
    measure.onchange=()=>{
      const k=measure.value, valid=games.filter(g=>Number.isFinite(g.line[k]));
      const peers=positionGames.filter(g=>Number.isFinite(g.line[k]));
      const mean=rows=>rows.reduce((s,g)=>s+g.line[k],0)/rows.length;
      const best=Math.max(...valid.map(g=>g.line[k]));
      const low=Math.min(0,...valid.map(g=>g.line[k])),high=Math.max(0,best),range=high-low||1;
      document.getElementById('series').innerHTML=`<div class="averages">
        <div><small>За матч · игр ${valid.length}</small><strong>${textNum(mean(valid))}</strong></div>
        <div><small>Другие ${esc(p.position)} · за матч</small><strong>${peers.length?textNum(mean(peers)):'—'}</strong></div>
        <div><small>Лучший результат</small><strong>${textNum(best)}</strong><small>Нед. ${valid.filter(g=>g.line[k]===best).map(g=>g.week+1).join(', ')}</small></div></div>
        ${games.map(g=>{
          const v=g.line[k],opp=g.game.homeTeam===g.team?g.game.awayTeam:g.game.homeTeam;
          return `<a class="gamebar" href="#week-${g.week}"><span>${g.week+1} · ${logo(opp)} ${opp}</span>
            <i>${Number.isFinite(v)?`<i style="margin-left:${100*(Math.min(0,v)-low)/range}%;width:${100*Math.abs(v)/range}%;background:var(--${v<0?'red':'blue'})"></i>`:''}</i><strong>${textNum(v)}</strong></a>`;
        }).join('')}
        <small>Для сравнения взяты записи других игроков на позиции ${esc(p.position)} с этим показателем (${peers.length}). Прочерк означает отсутствие данных.</small>`;
    };
    measure.onchange();
  }
  run(draw);
})();
