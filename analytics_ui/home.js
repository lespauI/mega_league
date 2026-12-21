(() => {
  const {main,get,run} = Magazine;
  const {esc,logo,route,select,club,pct,num} = MegaUI;
  const editions = MEGA.weeklyHistory;
  if (!editions.length) return Magazine.awaitingIssue();
  // The root edition uses a base URL for the other newspaper pages.
  if (document.querySelector('base')) document.addEventListener('click', event => {
    const anchor=event.target.closest('a[href^="#"]');
    if(anchor){
      event.preventDefault();
      location.hash=anchor.hash;
    }
  });
  let issue = editions.find(w=>String(w.weekIndex)===new URLSearchParams(location.search).get('week')) || editions.at(-1);
  const plural = new Intl.PluralRules('ru');
  const pointsWord = n => ({one:'очко',few:'очка',many:'очков'})[plural.select(n)];
  function headline(s) {
    const {team,opponent,points,against}=s;
    const gap=points-against;
    switch(s.kind) {
      case 'shutout': return ['Ноль очков у '+opponent,team+' оставили соперника без очков. Итоговый счёт — '+points+':0.'];
      case 'close': return ['В '+s.narrow+' матчах разница не превысила трёх очков','Одна из самых плотных концовок по счёту — '+team+' против '+opponent+'.'];
      case 'edge': return [team+' выиграли с разницей в '+gap+' '+pointsWord(gap),'Встреча с '+opponent+' вошла в число самых близких матчей тура.'];
      case 'record': return ['Рекорд сезона от '+team,
        'В матче с '+opponent+' команда превзошла прежний максимум лиги ('+s.previous+') на '+(points-s.previous)+' '+pointsWord(points-s.previous)+'.'];
      case 'unlucky': return [points+' '+pointsWord(points)+' и поражение '+team,
        team+' опередили по очкам '+s.wins+' из '+s.sample+' соперников. И всё же '+opponent+' набрали на '+(against-points)+' '+pointsWord(against-points)+' больше.'];
      case 'margin': return [team+' выиграли с разницей в '+gap+' '+pointsWord(gap),
        'В игре против '+opponent+' зафиксирована самая крупная разница в счёте на этой неделе.'];
      default: return [team+' и '+opponent+' набрали на двоих '+(points+against),
        'Это самая результативная встреча недели.'];
    }
  }
  function artwork(s,awards,feature=false) {
    const player=awards.flatMap(a=>a.winners).find(p=>p.team===s.team && p.playerId &&
      [p.game.homeTeam,p.game.awayTeam].includes(s.opponent) && MEGA.portraits[p.playerId]);
    const art=player?`<img class="cutout" alt="" data-portrait="${esc(player.playerId)}" src="${esc(MEGA.portraits[player.playerId])}">`:'';
    const line=player && MEGA.performances[issue.weekIndex]?.lines[player.id];
    const touchdowns=feature && line && (line.rushTDs||0)+(line.recTDs||0);
    const caption=player?esc(player.name)+'　/　'+esc(player.position):esc(club(s.team).names[1]);
    return `<div class="artwork ${player?'portrait'+(MEGA.portraitSources[player.playerId]==='Madden 26'?' generated':''):'emblem'}" aria-hidden="true">
      <div class="print-score">${touchdowns?` ${touchdowns}<small>TD</small>`:({shutout:0,close:s.narrow,margin:s.points-s.against,edge:s.points-s.against,total:s.points+s.against,unlucky:s.wins})[s.kind]??s.points}</div>${logo(s.team)}${art}
      ${touchdowns?`<div class="td-split">${line.rushTDs||0} на выносе<br>${line.recTDs||0} на приёме</div>`:''}
      <span class="byline">${caption}</span></div>`;
  }
  function chart(s) {
    const top=s.scores[0][1]||1;
    return `<figure><figcaption><h2>Очки за матч</h2><span>Команд в туре — ${s.scores.length} · неделя ${issue.weekIndex+1}</span></figcaption>
      <div class="plot-window"><div class="distribution ${s.scores.length>20?"dense":""}" style="--count:${s.scores.length}">${s.scores.map(([team,value])=>
        `<a href="${route('index',team)}&week=${issue.weekIndex}#allplay" title="${team} · ${value}" aria-label="${team} · ${value}"
          class="${team===s.team?'lead':team===s.opponent?'rival':''}">
          <div style="height:${value*100/top}%"><b>${value}</b></div>${logo(team)}</a>`).join('')}</div></div>
      <div class="key"><b>${logo(s.team)} ${s.team}</b><b>${logo(s.opponent)} ${s.opponent}</b>
      <a href="${route('index',s.team)}&week=${issue.weekIndex}#allplay">All-Play →</a></div></figure>`;
  }
  function rookiePicks(index,team){
    const draft=MEGA.draft;
    if(!draft || index!==MEGA.weekly.weekIndex || !issue.period.complete)return '';
    const metrics={pass_yards_per_game:'Ярды пасом',rec_yards_per_game:'Ярды на приёме',
      rush_yards_per_game:'Ярды выносом',tackles_per_game:'Захваты',def_sacks_per_game:'Сэки'};
    const late=draft.summary.lateFindThreshold.roundFrom;
    const picks=draft.rows.flatMap(p=>{
      if(p.linkStatus!=='linked'||p.round<late||!club(p.currentTeam))return [];
      const stat=p.impactMetrics.find(m=>metrics[m.metric] && m.favorable && m.denominator>=3 && m.positionAverage>0);
      return stat?[{p,stat}]:[];
    }).sort((a,b)=>b.p.overallPick-a.p.overallPick).slice(0,2);
    return `<section class="rookie-picks" id="rookies"><div class="intro"><h2>Новички на поле</h2>
      <a href="${MegaUI.route('rookies',team)}">Все новички →</a></div>
      <p>У ${draft.summary.playersWithStats} из ${draft.summary.linkedPlayers} игроков драфта есть статистика за сезон.${picks.length?` Среди выбранных с ${late}-го раунда ищем тех, кто за три игры или больше превзошёл среднее на своей позиции.`:''}</p>
      <div class="rookie-grid">${picks.map(({p,stat:m})=>`<a href="${MegaUI.rookieURL(team,p.playerId)}">
        <small>Пик № ${p.overallPick} · ${p.currentPosition} · ${p.currentTeam}</small>
        <h3>${logo(p.currentTeam)} ${esc(p.name)} ↗</h3>
        <small>${metrics[m.metric]} за матч · игр ${m.denominator}</small>
        ${[[p.name,m.value],['Среднее · '+p.currentPosition,m.positionAverage]].map(([label,v])=>
          `<div><span>${esc(label)}</span><i style="width:${100*v/m.value}%"></i><strong>${num(v)}</strong></div>`).join('')}
      </a>`).join('')}</div></section>`;
  }
  function oddsMap(team) {
    const picked=new URLSearchParams(location.search).has('team');
    return `<div class="odds-map">${['AFC','NFC'].map(conf=>`<div>
      <h3 data-conf="${conf}">${conf}</h3>
      ${['East','North','South','West'].map(region=>{
        const clubs=MEGA.rooting.teams.filter(r=>r.division===conf+' '+region)
          .sort((a,b)=>b.playoffProbability-a.playoffProbability);
        return `<div class="odds-row"><b>${region}</b>${clubs.map(({team:name,playoffProbability:p})=>{
          const band=p===1?'100':p>=.9?'90-99':p>=.75?'75-89':p>=.5?'50-74':
            p>=.25?'25-49':p>=.1?'10-24':p>0?'1-9':'0';
          const value=p>0&&p<.01?'&lt;1%':p>.99&&p<1?'&gt;99%':pct(p,0);
          return `<a href="${route('playoffs',name)}#conference" title="${name} · ${pct(p)}"
            aria-label="${name} · ${pct(p)}" class="prob-${band} ${picked&&name===team?'picked':''}">${logo(name)}${value}</a>`;
        }).join('')}</div>`;
      }).join('')}
    </div>`).join('')}</div><small class="method">Шансы на плей-офф по дивизионам. Чем темнее синий, тем выше вероятность. Выберите команду, чтобы посмотреть расклад в конференции.</small>`;
  }
  function chance(p) {
    if(p>0 && p<.001)return '<0,1%';
    if(p<1 && p>.999)return '>99,9%';
    return pct(p).replace(',0%', '%');
  }

  function swingRow({team,playoffProbability:current}) {
    const {games,weekIndex}=MEGA.rooting;
    const game=games.find(g=>g.home===team || g.away===team);
    const home=game?.home===team;
    const win=game?.outcomes[home?'H':'A'].teams[team];
    const loss=game?.outcomes[home?'A':'H'].teams[team];
    const opponent=game && (home?game.away:game.home);
    const detail=team+' · '+chance(current)+(opponent?' · против '+opponent:'');
    let description,marks;
    const status=MEGA.playoffProbabilities[team];
    // A unanimous sample alone does not establish mathematical certainty.
    const decided=status.clinched===true?'В плей-офф':status.eliminated===true?'Выбыли':null;
    if(!decided && loss?.reliable && win?.reliable){
      description='при поражении '+chance(loss.playoffProbability)+', при победе '+chance(win.playoffProbability);
      // The estimates can coincide or reverse. Keep each label with its own outcome.
      const ends=[['loss',loss.playoffProbability],['win',win.playoffProbability]].sort((a,b)=>a[1]-b[1]);
      marks=ends.map(([kind,p],i)=>`<i class="wing ${i?'right':'left'} ${kind}" style="--end:${p*100}%">
        <b>${esc(chance(p))}</b></i>`).join('');
    }else{
      const played=MEGA.allplay.rows.some(r=>r.weekIndex===weekIndex && r.team===team && (r.forceWin || r.teamScore!=null));
      description=decided || (game?'Мало симуляций':played?'Матч сыгран':'Нет игры');
      marks=`<span class="idle ${current>.5?'left':'right'}">${esc(chance(current))} · ${description}</span>`;
    }
    const url=route('playoffs',team)+(game?'&game='+game.id:'')+'#odds';
    return `<a href="${url}" class="swing-row" aria-label="${esc(detail+' · '+description)}"
      style="--now:${current*100}%;--club:${club(team).primary}">
      ${marks}${logo(team)}<span class="swing-tip">${esc(detail)}</span></a>`;
  }

  function watch() {
    const {teams,games,weekIndex,seasonNumber,simulation}=MEGA.rooting;
    if(!games.length || issue.weekIndex!==MEGA.weekly.weekIndex)return '';
    const g=games.find(x=>x.id===MEGA.watch?.id);
    const key=`<div class="swing-key"><span class="loss">При поражении</span><span>Сейчас</span><span class="win">При победе</span>
      <div aria-hidden="true"><i class="wing left"></i><i class="wing right"></i><i class="badge"></i></div></div>`;
    const featured=g?`<section class="watch" id="watch"><div><b class="rubric">Неделя ${g.weekIndex+1} · главный матч среди оставшихся</b>
      <h2>${MegaUI.teamLink(g.home)} — ${MegaUI.teamLink(g.away)}</h2>
      <p>Разница между победой и поражением для ${g.home} составляет ${num(MEGA.watch.changes[0]*100)}&nbsp;п.&nbsp;п., для ${g.away} — ${num(MEGA.watch.changes[1]*100)}&nbsp;п.&nbsp;п. Ни один другой матч до конца тура не повлияет на шансы обеих команд выйти в плей-офф так сильно.</p>
      <a class="more" href="${route('playoffs',g.home)}&game=${g.id}#odds">Цена матча →</a><a class="more" href="#leverage">Все команды ↓</a></div>
      <div class="swing">${key}<div class="swing-field">
        ${[g.home,g.away].map(name=>swingRow(teams.find(t=>t.team===name))).join('')}
      </div></div></section>`:'';
    return featured+`<figure class="swing" id="leverage">
      <figcaption><div><b class="rubric">MEGA · Сезон ${seasonNumber} · Неделя ${weekIndex+1}</b>
        <h2>Шансы на плей-офф при поражении и победе</h2></div>${key}</figcaption>
      ${['AFC','NFC'].map(conf=>`<div class="swing-group">
        <h3 data-conf="${conf}">${conf}</h3>
        <div class="swing-axis" aria-hidden="true">${[0,25,50,75,100].map(p=>`<span style="left:${p}%">${p}%</span>`).join('')}</div>
        <div class="swing-field">${teams.filter(t=>t.conference===conf)
          .sort((a,b)=>b.playoffProbability-a.playoffProbability).map(swingRow).join('')}</div></div>`).join('')}
      <small>Логотип показывает текущий шанс на плей-офф. Чем длиннее линия, тем сильнее влияет исход матча. Расчёт по ${Magazine.textNum(simulation.sampleSize)} симуляциям.</small>
    </figure>`;
  }
  function numbers(awards,edition) {
    const labels={sacks:'Сэки',turnovers:'Потери', 'best-game':'Разница в счёте'};
    return `<aside class="issue-numbers"><b class="rubric">Цифры недели</b>
      ${Object.entries(labels).map(([id,label])=>{
        const row=awards.find(a=>a.id===id), winner=row?.winners[0];
        if(!winner)return '';
        const image=MEGA.portraits[winner.playerId];
        const stamps=winner.team?logo(winner.team):winner.name.split(' — ').filter(n=>club(n)).map(logo).join('');
        return `<a href="${winner.playerId?MegaUI.playerURL(winner.playerId,winner.team,issue.weekIndex):winner.team?route('index',winner.team):edition+'#scores'}"><small>${label}</small><strong>${row.statistic.value.toLocaleString('ru-RU')}</strong>
          <span>${esc(winner.name)}</span><i class="stamp">${image?`<img class="mini-photo" src="${esc(image)}" alt="">`:''}${stamps}</i></a>`;
      }).join('')}<a class="more" href="${edition}#honors">Все рекорды →</a></aside>`;
  }
  // A capture at 0 games of the following week can still be the final
  // standings of this week. Verify all records against the official results.
  function finalSnapshot(index){
    if(!MegaCharts.fullWeek(index))return;
    const versions=MEGA.history?.versions||[];
    const weeks=editions.filter(w=>w.weekIndex<=index);
    if(weeks.length!==index+1 || !weeks.every(w=>MegaCharts.fullWeek(w.weekIndex)))return;
    const records=new Map(MEGA.teams.map(t=>[t.names[0],{wins:0,losses:0,ties:0}]));
    for(const w of weeks){
      const games=w.rows.filter(r=>r.kind==='result');
      if(games.length!==w.period.scheduledGames)return;
      for(const game of games){
        const [h,a]=game.title.split(' — ').map(n=>records.get(n));
        if(!h||!a)return;
        const {homeScore:x,awayScore:y}=game.values;
        h[x>y?'wins':x<y?'losses':'ties']++;
        a[y>x?'wins':y<x?'losses':'ties']++;
      }
    }
    return [...versions].reverse().find(v=>{
      const c=v.weekCompleteness;
      if(!c||v.edition!==issue.edition||v.seasonIndex!==issue.seasonIndex||v.stageIndex!==issue.period.stageIndex)return false;
      const final=v.weekIndex===index && c.complete && c.scheduledGames===weeks.at(-1).period.scheduledGames && c.completedGames===c.scheduledGames;
      const opening=v.weekIndex===index+1 && c.completedGames===0;
      return (final||opening) && new Set(v.rows.map(r=>r.team)).size===records.size &&
        v.rows.every(r=>records.has(r.team)&&Object.entries(records.get(r.team)).every(([k,n])=>r.record?.[k]===n));
    });
  }
  function shifts(index){
    const now=finalSnapshot(index),before=finalSnapshot(index-1);
    if(!now||!before)return '';
    const changes=now.rows.flatMap(r=>{
      const a=before.rows.find(x=>x.team===r.team)?.forecast?.playoffProbability;
      const b=r.forecast?.playoffProbability;
      return Number.isFinite(a)&&Number.isFinite(b)?[{name:r.team,a,b,d:b-a}]:[];
    }).sort((a,b)=>a.d-b.d);
    if(changes.length!==MEGA.teams.length)return '';
    return `<div class="my-club"><b>После недель ${index} и ${index+1}</b>
      ${[changes.at(-1),changes[0]].filter(x=>x.d).map(x=>`<a href="${MegaUI.reportURL('playoff_race.html',x.name)}">${logo(x.name)} ${x.name} · ${num(x.a)}% → ${num(x.b)}% (${MegaUI.delta(x.d,1)} п. п.)</a>`).join('')}</div>`;
  }
  function personal(team,index){
    if(index!==MEGA.weekly.weekIndex)return '';
    const picker=`<label class="favorite">Моя команда ${select('favorite-club','Моя команда',[['','Выбрать клуб'],...Magazine.options],MegaUI.homeClub?club(team).code:'')}</label>`;
    if(!MegaUI.homeClub)return `<div class="my-club">${picker}<small>Выберите клуб, чтобы видеть его рейтинг, шансы на плей-офф и следующего соперника.</small></div>`;
    const r=MEGA.power.rows.find(x=>x.team===team);
    const odds=MEGA.rooting.teams.find(x=>x.team===team);
    const next=MEGA.scout.rows.find(r=>r.team===team)?.nextOpponent;
    if(!r||!odds)return '';
    return `<div class="my-club">${picker}<a href="${route('index',team)}">${logo(team)} Профиль</a>
      <a href="${route('index',team)}#power">Power Ranking · #${r.rank} ${MegaCharts.fullWeek(MEGA.power.weekIndex)&&MegaCharts.fullWeek(MEGA.power.weekIndex-1)&&r.rankMovement?(r.rankMovement>0?'↑':'↓')+Math.abs(r.rankMovement):''}</a>
      <a href="${MegaUI.reportURL('playoff_race.html',team)}">Плей-офф · ${pct(odds.playoffProbability)}</a>
      ${next?`<a href="${route('scout',team)}">Дальше · ${logo(next.opponent)} ${next.opponent} →</a>`:''}</div>`;
  }
  function draw(team) {
    issue=editions.find(w=>w.weekIndex===Number(get('issue')?.value))||issue;
    const index=issue.weekIndex, period=issue.period, s=MEGA.stories[index];
    const url=new URL(location.href);
    url.searchParams.set('week',index);
    history.replaceState(null,'',url);
    Magazine.renderHead();
    const awards=MEGA.awards.weeks.find(w=>w.weekIndex===index)?.rows||[];
    const edition=route('edition',team)+'&week='+index;
    get('period').innerHTML=`<b>Сезон ${issue.seasonNumber}　 /　 Выпуск № ${String(index+1).padStart(2,'0')}</b>
      <span>Итоги · ${period.completedGames} из ${period.scheduledGames} матчей</span>`+
      select('issue','Выпуск',editions.map(w=>[w.weekIndex,'Неделя '+(w.weekIndex+1)]),index);
    get('issue').dataset.pageControl='';
    const [title,lead]=s?headline(s):['Ждём первых результатов','Для сравнения нужны матчи с игровыми протоколами.'];
    const {lead:story,briefs}=weeklyArticle(index,team,s?artwork(s,awards,true):'');

    document.querySelector('.brand').href='#top';
    document.querySelector('.pages a[aria-current]').href='#top';
    const category={shutout:'Защита',close:'Интрига',edge:'Победа',record:'Цифра',unlucky:'Невезение',margin:'Разгром',total:'Результативность'};
    const fallback=`<section class="headline"><article>
      <div class="rubric">${s?category[s.kind]:'Обзор'} недели</div>
      <h1>${s?.kind==='record'?`<em>${s.points} ${pointsWord(s.points)}</em><br>${esc(s.team)} бьют<br> рекорд сезона`:esc(title)}</h1>
      <p>${esc(lead)}</p>
      ${s?`<a class="final-score" href="${edition}#scores" aria-label="Все результаты недели">
        ${logo(s.team)} ${s.team} <strong>${s.points} – ${s.against}</strong> ${s.opponent} ${logo(s.opponent)} <span>↗</span></a>`:''}</article>
      ${s?artwork(s,awards):''}</section>
    `;
    main.innerHTML=`${story?`<div class="front" id="story">${story}${numbers(awards,edition)}</div>`:fallback+numbers(awards,edition)}
      ${index===MEGA.weekly.weekIndex?'<a class="more" href="#live">Сейчас в лиге · моя команда и шансы на плей-офф ↓</a>':''}
      ${briefs||''}
      <section id="cover"><div class="intro"><h2>Герои недели</h2><a href="${edition}">Рекорды и результаты →</a></div>
        ${weeklyHeroes(index)}</section>
      <section id="power"><div class="intro"><h2>Power Rankings</h2><a href="${route('index',team)}#power">Текущий рейтинг →</a></div>
        <small class="method">Неделя ${index+1} · Места внутри AFC и NFC. Справа — изменение за неделю. Средняя разница очков даёт ${MEGA.power.weights.margin}% рейтинга, стартовый ELO — ${MEGA.power.weights.elo}%. В каждом матче учитываем до 28 очков разницы. У клуба без менеджера вклад ELO нейтральный. Force Win исключены.</small>
        <div id="ranking"></div></section>
      ${s?`<div id="distribution"><b class="rubric">График недели</b>${chart(s)}<p>${esc(lead)}</p><a class="more" href="${route('stats',team)}#topics">Библиотека графиков →</a></div>`:''}
      ${index===MEGA.weekly.weekIndex?`<div class="live-strip" id="live"><b>Сейчас в лиге · неделя ${MEGA.power.weekIndex+1}</b>
        <span>Сыграно ${MEGA.power.period.capturedGames} из ${MEGA.power.period.scheduledGames} матчей</span></div>
        ${personal(team,index)}
        <div class="intro race-entry"><h2>Гонка за плей-офф</h2><a href="${MegaUI.reportURL('playoff_race.html',team)}">Playoff Race →</a></div>
        ${shifts(index)}${oddsMap(team)}${watch()}${rookiePicks(index,team)}`:''}
      ${index<17?`<a class="calendar-link" href="${edition}#next">${index===MEGA.weekly.weekIndex?'Предстоящие матчи':'Матчи'} · неделя ${index+2} →</a>`:''}
      ${Discover.previews(index,team)}
      `;
    renderRanks();
  }
  function renderRanks() {
    const container=get('ranking');
    // Mobile browser controls resize the viewport during a swipe. Keep the
    // existing SVGs in place unless this issue's chart width actually changed.
    const width=container.clientWidth;
    if(container.dataset.chartWidth===String(width))return;
    container.innerHTML=MegaCharts.conferences(MEGA.power,issue.weekIndex,width).charts;
    container.dataset.chartWidth=width;
  }
  function openTeam(event) {
    const target=event.target.closest('#ranking [data-team]');
    if (!target || (event.type==='keydown' && !['Enter',' '].includes(event.key))) return;
    event.preventDefault();
    location.href=route('index',target.dataset.team)+'#power';
  }
  main.addEventListener('click',openTeam);
  main.addEventListener('keydown',openTeam);
  run(draw);
  // WebKit can settle the page gutters after the first synchronous render.
  new ResizeObserver(()=>requestAnimationFrame(renderRanks)).observe(main);
})();
