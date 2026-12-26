// Curated questions, one per statistical idea. Rank them on the current snapshot.
window.Correlations = (() => {
  const {esc,src,logo,num,reportURL} = MegaUI;
  const {value,linearFit,format,definitions} = MegaMetrics;
  const catalog = [
    ['Результаты','rankings_explorer','netPtsPg','winPct','Насколько разница очков отражает баланс побед?'],
    ['Результаты','rankings_explorer','tODiff','winPct','Как связаны победы и баланс потерь?'],
    ['Результаты','rankings_explorer','ptsForPg','ptsAgainstPg','Много забивают и мало пропускают?'],
    ['Результаты','sos_graphs','past_ranked_sos_avg','winPct','Кто побеждает при сложном календаре?'],
    ['Результаты','team_elo_correlations','elo','win_pct','Как стартовый Elo связан с победами?'],
    ['Нападение','rankings_explorer','offTotalYdsPg','ptsForPg','Кто превращает ярды в очки?'],
    ['Нападение','rankings_explorer','ptsPer100Yds','winPct','Чаще ли побеждают команды, набирающие больше очков на 100 ярдов?'],
    ['Нападение','team_stats_explorer','qb_rating','win_pct','Как часто выигрывают команды с высоким Passer Rating?'],
    ['Нападение','team_stats_explorer','td_per_play','win_pct','Чаще заносишь TD — чаще побеждаешь?'],
    ['Нападение','team_stats_explorer','pass_yds_per_att','win_pct','Как связаны ярды за попытку паса и победы?'],
    ['Нападение','team_stats_correlations','pass_yds_per_att','pass_td_pct','Чаще ли пасуют на TD команды с большим числом ярдов за попытку?'],
    ['Нападение','team_stats_correlations','rush_att_per_game','pass_ints_per_game','Кто чаще выносит и реже бросает INT?'],
    ['Нападение','team_stats_correlations','sack_rate','pass_comp_pct','Как меняется точность паса под давлением?'],
    ['Нападение','team_stats_correlations','yds_per_play','explosive_plays_per_game','Как связаны большие розыгрыши и средний набор ярдов?'],
    ['Нападение','team_stats_correlations','pass_att_per_game','punts_per_game','Больше паса — меньше пантов?'],
    ['Защита','rankings_explorer','defTotalYdsPg','ptsAgainstPg','Сколько очков стоят пропущенные ярды?'],
    ['Защита','team_stats_correlations','def_forced_fum','def_fum_rec','Чаще выбивают мяч — чаще подбирают?'],
    ['Защита','team_stats_correlations','def_deflections','def_ints','Сбитые пасы и перехваты идут вместе?'],
    ['Защита','team_stats_explorer','def_sacks_per_game','win_pct','Чаще ли побеждают лидеры по сэкам?'],
    ['Защита','team_stats_correlations','def_sacks_per_game','def_ints_per_game','Как связаны сэки и перехваты?'],
    ['Составы','power_rankings_roster_charts','def_pass_rush_score','def_run_score','Кто силён и в пас-раше, и против выноса?'],
    ['Составы','power_rankings_roster_charts','off_pass_score','off_run_score','Насколько сбалансированы составы в нападении?'],
    ['Составы','power_rankings_roster_charts','offense_score','defense_score','Кто собрал сильный состав по обе стороны мяча?']
  ];
  function leagueRows(){
    const files=window.weeklyFiles;
    const manifest=JSON.parse(files['data_manifest.json']);
    const csv=key=>d3.csvParse(files[manifest.data[key]],d3.autoType);
    const lookup=(key,name='team')=>new Map(csv(key).map(r=>[r[name],r]));
    const stats=lookup('team_stats'), rosters=lookup('roster_rankings','team_name');
    const sos=lookup('rankings_sos'), elo=lookup('elo','Team');
    return csv('rankings_stats').map(r=>{
      const team=r.team, squad=rosters.get(team);
      const scores=(...keys)=>keys.every(k=>Number.isFinite(squad?.[k]))?d3.mean(keys,k=>squad[k]):null;
      return {...r,...stats.get(team),...squad,team,logoUrl:src(team),elo:elo.get(team)?.ELO,
        past_ranked_sos_avg:sos.get(team)?.past_ranked_sos_avg,
        offense_score:scores('off_pass_score','off_run_score'),
        defense_score:scores('def_cover_score','def_pass_rush_score','def_run_score')};
    });
  }
  function prepare(rows){
    const candidates=[];
    for (const [topic,page,xKey,yKey,title] of catalog){
      if(!MEGA.catalog.some(p=>p.path===page+'.html')) continue;
      const points=rows.map(row=>({row,x:value(row,xKey),y:value(row,yKey)}))
        .filter(p=>p.x!==null&&p.y!==null);
      if(points.length<24) continue;
      const fit=linearFit(points,definitions[yKey].direction);
      if(!(fit.r2>=.25)) continue;
      const r=Math.sign(fit.predict(1)-fit.predict(0))*Math.sqrt(fit.r2);
      const outlier=d3.greatest(points,p=>Math.abs(p.y-fit.predict(p.x)));
      const scale=definitions[yKey].unit==='fraction'?1000:10;
      const expected=Math.round(fit.predict(outlier.x)*scale)/scale;
      candidates.push({topic,page,xKey,yKey,title,r,points,rows,outlier,expected});
    }
    candidates.sort((a,b)=>Math.abs(b.r)-Math.abs(a.r));
    const picks=[],counts=new Map();
    for(const c of candidates){
      const key=['win_pct','winPct'].includes(c.yKey)?'wins':c.yKey;
      if((counts.get(key)||0)>=(key==='wins'?5:1)) continue;
      counts.set(key,(counts.get(key)||0)+1);
      picks.push(c);
      if(picks.length===12)break;
    }
    // Keep each topic contiguous so that jump links lead to the whole section.
    const order=[...new Set(picks.map(c=>c.topic))];
    return picks.sort((a,b)=>order.indexOf(a.topic)-order.indexOf(b.topic));
  }
  let picks;
  function show(root,team,rows) {
    picks??=prepare(rows);
    if (!picks.length) {
      root.innerHTML='<h1>Статистика</h1><p>Пока нет пар с |r| от 0,50 и данными хотя бы 24 команд.</p><a href="#topics">Все графики ↓</a>';
      return;
    }
    root.innerHTML=`<div class="feed-title"><div><b>СТАТИСТИКА · НЕДЕЛЯ ${MEGA.power.weekIndex+1}</b>
      <h1>Связи в цифрах</h1></div><a href="#topics">Библиотека графиков ↓</a></div>
      <p class="feed-intro">${picks.length} графиков по данным лиги. Чем ближе r к +1 или −1, тем теснее связь. Минус означает, что показатели обычно меняются в разные стороны.</p>
      <details class="criteria"><summary>Как отбираем графики</summary>Берём пары с данными хотя бы 24 команд и коэффициентом корреляции Пирсона по модулю от 0,50. Из них выбираем до 12 графиков по силе связи. С процентом побед показываем до пяти сравнений, с каждым другим результатом — одно. Корреляция не доказывает причинную связь.</details>
      <div class="feed-jumps">${[...new Set(picks.map(c=>c.topic))].map(topic=>`<a href="#pair-${picks.findIndex(c=>c.topic===topic)}">${topic} ↓</a>`).join('')}
      </div><div id="pairs"></div>
      <a class="full-list" href="#topics">Библиотека графиков ↓</a>`;
    const list=root.querySelector('#pairs');
    for(const [i,c] of picks.entries()){
      const card=document.createElement('article');
      card.id='pair-'+i;
      card.className='pair-story';

      card.innerHTML=`<div class="pair-copy">
        <b>${String(i+1).padStart(2,'0')}　/　${c.topic}</b>
        <h2>${esc(c.title)}</h2>
        <div class="strength">r = ${c.r>0?'+':''}${num(c.r,2)} <small>Команд — ${c.points.length}</small></div>
        ${Number.isFinite(c.expected)&&format(c.yKey,c.outlier.y)!==format(c.yKey,c.expected)?
          `<p class="outlier"><b>${esc(c.outlier.row.team)}</b> дальше всех от линии тренда. ${esc(definitions[c.yKey].label)} — <b>${esc(format(c.yKey,c.outlier.y))}</b>, по тренду — ${esc(format(c.yKey,c.expected))}.</p>`:''}
        <div class="team-readout"></div>
        <a href="${reportURL(c.page+'.html',team)}">${esc(MEGA.catalog.find(p=>p.path===c.page+'.html').title)} →</a>
        </div><div class="pair-plot"></div>`;
      list.append(card);
      MegaCharts.drawScatter(d3.select(card.querySelector('.pair-plot')),c.rows,c);
    }
    const observer=new MutationObserver(()=>highlight(list));
    observer.observe(list,{childList:true,subtree:true});
    selectTeam(list,team);
  }
  function highlight(list){
    for(const mark of list.querySelectorAll('.chart-point')){
      const selected=mark.dataset.team===list.dataset.team;
      if(selected&&!mark.classList.contains('chosen'))mark.parentElement.append(mark);
      mark.classList.toggle('chosen',selected);
    }
  }
  function selectTeam(list,team){
    list.dataset.team=team;
    for(const [i,c] of picks.entries()){
      const card=list.children[i];
      const selected=c.points.find(p=>p.row.team===team);
      card.querySelector('.team-readout').innerHTML=!team?'Выберите клуб в шапке для сравнения':`${logo(team)} ${esc(team)}
        ${selected?[[c.xKey,selected.x],[c.yKey,selected.y]].map(([key,v])=>`<div><span>${esc(definitions[key].label)}</span><strong>${esc(format(key,v))}</strong></div>`).join(''):'<p>Нет данных для сравнения</p>'}`;
      card.querySelector('.pair-copy a').href=reportURL(c.page+'.html',team);
    }
    highlight(list);
  }
  return {show,selectTeam,leagueRows};
})();
