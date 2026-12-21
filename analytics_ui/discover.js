window.Discover=(()=>{
  const {num,pct,logo,route,club,esc}=MegaUI;
  function stats(p){
    const s=p.stats, items=[];
    if(s.passTotalAtt) items.push(`${s.passTotalComp}/${s.passTotalAtt} · ${s.passTotalYds} YDS · ${s.passTotalTDs} TD · ${s.passTotalInts} INT`);
    if(s.rushTotalAtt) items.push(`Вынос · ${s.rushTotalAtt} ATT · ${s.rushTotalYds} YDS · ${s.rushTotalTDs} TD`);
    if(s.recTotalCatches) items.push(`Приём · ${s.recTotalCatches} REC · ${s.recTotalYds} YDS · ${s.recTotalTDs} TD`);
    const defense=['Tackles','Sacks','Ints','ForcedFum','FumRec','TDs'].map((key,i)=>{
      const v=s['defTotal'+key];
      return v?String(v).replace('.',',')+' '+['TKL','SACK','INT','FF','FR','TD'][i]:'';
    }).filter(Boolean);
    if(defense.length) items.push(defense.join(' · '));
    return items.join('<br>');
  }
  function race(){
    const leaders=MEGA.players.races.mvp.slice(0,5);
    if(!leaders.length) return '';
    return `<article><b class="rubric">Игроки · сезон ${MEGA.players.seasonNumber}</b>
      <h2>Гонка за MVP</h2>
      ${leaders.map(p=>`<a class="spark" href="${MegaUI.playerURL(p.id,p.team)}">
        <span>${logo(p.team)} ${esc(p.name)} · ${esc(p.position)} · игр ${p.sampleGames}</span><strong>${num(p.mvpIndex)}</strong>
        <i style="width:${100*p.mvpIndex/leaders[0].mvpIndex}%"></i></a>`).join('')}
      <a class="more" href="${route('players',leaders[0].team)}#race-table">Статистика кандидатов →</a></article>`;
  }
  function scout(g){
    const sides=[g.home,g.away].map(team=>MEGA.scout.rows.find(r=>r.team===team));
    const link=route('scout',g.home)+'&opponent='+club(g.away).code+'#matchup';
    return `<article><b class="rubric">Соперники · неделя ${g.weekIndex+1}</b><h2>Чья атака сильнее?</h2>
      <div class="duel"><b>${logo(g.home)} ${g.home}</b><b>${g.away} ${logo(g.away)}</b></div>
      ${[['pointsFor','Очки'],['offPassYds','Ярды пасом'],['offRushYds','Ярды выносом']].map(([key,title])=>{
        const [a,b]=sides.map(r=>r.metrics[key]?.perGame);
        if(![a,b].every(Number.isFinite))return '';
        return `<a class="duel" href="${link}"><strong>${num(a)}</strong>${title} за матч<strong>${num(b)}</strong>
          <i style="--part:${a+b?100*a/(a+b):50}%"></i></a>`;
      }).join('')}<a class="more" href="${link}">Сравнить команды →</a></article>`;
  }
  function rosters(team){
    const leaders=MEGA.gm.rows.filter(r=>Number.isFinite(r.overallScore))
      .sort((a,b)=>b.overallScore-a.overallScore).slice(0,4);
    if(!leaders.length) return '';
    return `<article><b class="rubric">Составы · топ-4</b><h2>Сила состава</h2>
      ${leaders.map(r=>`<a class="spark" href="${route('index',r.team)}#gm">
        <span>${logo(r.team)} ${r.team}</span><strong>${num(r.overallScore)}</strong>
        <i style="width:${100*r.overallScore/leaders[0].overallScore}%"></i></a>`).join('')}
      <a class="more" href="${MegaUI.reportURL('power_rankings_roster.html',team)}">Рейтинг всех составов →</a></article>`;
  }
  function scores(issue,team) {
    const rows=issue.rows.filter(r=>r.kind==='result' && !r.forceWin)
      .sort((a,b)=>a.values.margin-b.values.margin).slice(0,4);
    if(!rows.length) return '';
    const url=route('edition',team)+'&week='+issue.weekIndex+'#scores';
    return `<article><b class="rubric">Итоги · неделя ${issue.weekIndex+1}</b><h2>Минимальный разрыв</h2>
      ${rows.map(r=>{
        const [h,a]=r.title.split(' — '), {homeScore:x,awayScore:y}=r.values;
        return `<a class="duel" href="${url}"><span>${logo(h)} ${club(h).code}</span>
          <strong>${x} – ${y}</strong><span>${club(a).code} ${logo(a)}</span>
          <i style="--part:${x+y?100*x/(x+y):50}%"></i></a>`;
      }).join('')}<a class="more" href="${url}">Все результаты и рекорды →</a></article>`;
  }
  function previews(index,team){
    const results=scores(MEGA.weeklyHistory.find(w=>w.weekIndex===index),team);
    if(index!==MEGA.weekly.weekIndex)return `<section class="discovery">${results}
      <article><b class="rubric">Архив · неделя ${index+1}</b><h2>Продолжить чтение</h2>
      <a class="more" href="${route('edition',team)}&week=${index}#honors">Герои и рекорды →</a><br>
      <a class="more" href="${route('home',team)}&week=${MEGA.weekly.weekIndex}">Последний выпуск →</a></article></section>`;
    const game=MEGA.rooting.games.find(g=>g.id===MEGA.watch?.id);
    return `<section id="explore"><div class="intro"><h2>Лига в цифрах</h2>
      <a href="${route('stats',team)}#topics">Библиотека графиков →</a></div>
      <div class="discovery">${race()}${game?scout(game):''}${results}${rosters(team)}</div></section>`;
  }
  return {stats,previews};
})();
