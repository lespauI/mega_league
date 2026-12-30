window.Magazine = (() => {
  const {teams,power,portraits,portraitSources} = MEGA;
  const {esc,club,logo,src,select,route,pages,num,pct} = MegaUI;
  const page = document.body.dataset.page;
  const main = document.querySelector('main');
  const get = id => document.getElementById(id);
  const codeName = code => teams.find(t => t.code===code)?.names[0];
  const options = teams.map(t=>[t.code,t.names[0]]);
  const url = new URL(location.href);
  let name = (['home','edition'].includes(page)&&MegaUI.homeClub) || codeName(url.searchParams.get('team')) || MegaUI.favorite || null;
  function awaitingIssue(){
    renderHead();
    get('period').textContent='Сезон '+power.period.seasonNumber;
    main.innerHTML='<h1>Ждём завершения первой недели</h1><p>Выпуск выйдет после последнего матча. Уже можно посмотреть <a href="stats.html">статистику лиги</a>.</p>';
  }
  const profiles=new Map(), logs=new Map();
  if (['player','players','rookies'].includes(page)) {
    for(const p of MEGA.players.rows)profiles.set(p.id,p);
    for(const [week,report] of Object.entries(MEGA.performances||{})){
      for(const entry of report.appearances||[]){
        const id=entry.playerId;
        if(!logs.has(id))logs.set(id,[]);
        logs.get(id).push({...entry,week:+week,line:report.lines[entry.id]});
        // Specialists have game evidence but no MVP index.
        if(!profiles.get(id)?.stats)profiles.set(id,{id,name:entry.name,position:entry.position,
          team:entry.team,sampleGames:logs.get(id).length});
      }
    }
  }
  const textNum = value => Number.isFinite(value) ? value.toLocaleString('ru-RU',{maximumFractionDigits:2}) : '—';
  const face = (team,id) => {
    if (!team) return '';
    const photo = portraits?.[id];
    return photo ? `<span class="face" style="--club:${club(team).primary}">
      <img src="${esc(photo)}" alt="" data-portrait="${esc(id)}">${logo(team)}</span>` : logo(team);
  };
  const swingKey=`<div class="swing-key"><span class="loss">При поражении</span><span>Сейчас</span><span class="win">При победе</span>
      <div aria-hidden="true"><i class="wing left"></i><i class="wing right"></i><i class="badge"></i></div></div>`;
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

  const entry = (title,lead,controls='') => `<div class="intro"><div><h1>${title}</h1>
    <p>${lead}</p></div>${controls}</div>`;
  const link = (key,label) => `<a href="report.html?detail=${key}${name?'&team='+club(name).code:''}${MegaUI.context()}">${label} ↗</a>`;
  const plain = value => esc(value).replaceAll('; ','. ').replaceAll(': ',' — ');
  const bar = (value,max=100,color='var(--blue)') =>
    `<i class="meter"><i style="width:${max>0 && Number.isFinite(value)?Math.min(100,Math.abs(value)*100/max):0}%;background:${color}"></i></i>`;
  const row = (label,subtitle,meter,value) =>
    `<div class="stat"><div>${label}<small>${subtitle}</small></div>${meter}<strong>${value}</strong></div>`;
  const tile = (p,value,info) => `<div class="person">${face(p.team,p.playerId || p.id)}
    <div>${MegaUI.playerLink(p.id,p.team,p.name)}<small>${info}</small></div><strong>${value}</strong></div>`;
  const result = (home,away,a,b) => `<div class="match">${logo(home)} <span>${home}</span>
    <strong>${a} – ${b}</strong><span>${away}</span> ${logo(away)}</div>`;

  // Every line comes from the same game as the nomination, including traded players.
  function boxLines(week,p) {
    const s = MEGA.performances[week].lines[p.id];
    const lines = [];
    const add = (...items) => {
      const parts = items.filter(Boolean);
      if (parts.length) lines.push(parts.join(' · '));
    };
    const stat = (key,label,zero=false) => Number.isFinite(s[key]) && (zero || s[key]!==0)
      ? textNum(s[key])+' '+label : '';
    if (s.passAtt || s.passYds || s.passInts || s.passTDs) {
      add(s.passAtt && Number.isFinite(s.passComp) && 'Пас '+s.passComp+'/'+s.passAtt,
          stat('passYds','ярд.',true));
      add(stat('passTDs','TD',true),stat('passInts','INT',true),stat('passSacks','SACK'));
    }
    if (s.rushAtt || s.rushYds || s.rushTDs) {
      add('Вынос',stat('rushAtt','ATT'),stat('rushYds','ярд.',true),stat('rushTDs','TD'));
    }
    if (s.recCatches || s.recYds || s.recTDs || s.recDrops) {
      add('Приём',stat('recCatches','REC',true),stat('recYds','ярд.',true),stat('recTDs','TD'),stat('recDrops','DROP'));
    }
    add(stat('rushFum','FUM'));
    add(stat('defTotalTackles','TKL'),stat('defSacks','SACK'),stat('defInts','INT'));
    add(stat('defIntReturnYds','ярд. возврата'),stat('defTDs','TD'),stat('defForcedFum','FF'),stat('defFumRec','FR'),
        stat('defDeflections','PD'),stat('defSafeties','SAF'));
    if(s.fGAtt || s.xPAtt)add(s.fGAtt && 'FG '+s.fGMade+'/'+s.fGAtt,s.xPAtt && 'XP '+s.xPMade+'/'+s.xPAtt);
    if(s.kickoffAtt)add(stat('kickoffAtt','Kickoff'),stat('kickoffTBs','TB',true));
    if(s.puntAtt)add(stat('puntAtt','Punt'),stat('puntNetYds','Net YDS',true),stat('puntsIn20','In 20',true));
    if(!lines.length && Object.keys(s).length)lines.push('В протоколе нет ненулевых показателей');
    return lines.length ? lines : ['Нет подробной статистики в протоколе'];
  }
  function performance(week,p,stats) {
    const opponent = p.game.homeTeam===p.team ? p.game.awayTeam : p.game.homeTeam;
    return `<article class="performance"><div class="who">${face(p.team,p.playerId)}
      <div><b>${MegaUI.playerLink(p.playerId,p.team,p.name,week)}</b><small>${esc(p.position)} · ${MegaUI.teamLink(p.team)} против ${MegaUI.teamLink(opponent)}</small></div></div>
      <div class="boxline">${stats || boxLines(week,p).map(s=>`<div>${esc(s)}</div>`).join('')}</div></article>`;
  }
  const newspaper = page==='home'||page==='edition';
  function renderHead() {
    document.querySelector('header').innerHTML = `<a class="brand" href="${route('home',name)}">${MegaUI.wordmark}</a>
      ${pages(page,page==='player'?codeName(url.searchParams.get('from'))||MegaUI.favorite:name)}${newspaper||page==='player'?'':`<label class="picker">${name?logo(name):''} ${select('team','Сменить сохранённую команду',name?options:[['','Команда'],...options],club(name)?.code||'')}</label>`}`;
  }

  function run(draw) {
    if(!name && ['scout','roster','playoffs'].includes(page)){
      renderHead();
      get('team').onchange=e=>{MegaUI.selectClub(e.target.value);location.reload()};
      return MegaUI.requireClub();
    }
    const p = power.period;
    function paint() {
      const current = [...main.querySelectorAll('section')].reverse()
        .find(s=>s.id && s.getBoundingClientRect().top<=document.querySelector('header').offsetHeight+30);
      const old = current?.getBoundingClientRect().top;
      const forecast = page==='playoffs' ? MEGA.rooting : page==='scout' ? MEGA.scout : null;
      if (forecast?.weekIndex > power.weekIndex) {
        get('period').innerHTML = `<span>Сезон ${p.seasonNumber}　/　Прогноз на неделю ${forecast.weekIndex+1}</span>
          <span>Неделя ${power.weekIndex+1} · сыграно ${p.capturedGames} из ${p.scheduledGames}</span>`;
      } else if (page!=='home' && page!=='edition') {
        get('period').innerHTML = `<span>Сезон ${p.seasonNumber}　/　Неделя ${power.weekIndex+1}</span>
          <span>Сыграно ${p.capturedGames} из ${p.scheduledGames}${p.partial?' · Итоги предварительные':''}</span>`;
      }
      main.querySelector('.read-next')?.remove();
      draw(name);
      const latest=MEGA.weekly?.weekIndex;
      const origin=Number(new URLSearchParams(location.search).get(newspaper?'week':'issue')??latest);
      if(origin<latest && get('period')){
        const label=power.period.partial?'неделя '+(power.weekIndex+1)+' в процессе':'после недели '+(power.weekIndex+1);
        get('period').insertAdjacentHTML('beforeend',newspaper?
          `<small class="archive-note">Архив · неделя ${origin+1}. Разделы меню и профили показывают текущий сезон · ${label}.</small>`:
          MegaUI.archiveLabel(name));
      }
      main.insertAdjacentHTML('beforeend',MegaUI.recommendations(page,name));
      const fallback = [...document.querySelectorAll('[data-portrait]')].some(el=>portraitSources?.[el.dataset.portrait]==='Madden 26');
      document.querySelector('footer').innerHTML =
        (fallback ? '<small class="credit">Портреты EA Sports. Часть взята из Madden 26 по совпадению ID. Соответствие лиц не подтверждено.</small>' : '') +
        '<a href="'+route('stats',name)+'#topics">Библиотека графиков →</a><a href="' + MegaUI.portal + 'history.html">История снимков ↗</a><a href="#top">Наверх ↑</a>';
      if (newspaper) document.querySelector('footer').innerHTML =
        '<a href="'+route('stats',name)+'#topics">Библиотека графиков →</a><a href="'+MegaUI.reportURL('playoff_race.html',name)+'">Шансы на плей-офф →</a><a href="#top">Наверх ↑</a>';
      else if (!MEGA.history) document.querySelector('footer a[href$="history.html"]').remove();
      if (MEGA.published) document.querySelector('footer').insertAdjacentHTML('beforeend',
        '<a href="../../catalog.html">Все отчёты →</a>');
      if (current && get(current.id)) window.scrollBy(0,get(current.id).getBoundingClientRect().top-old);
    }
    function choose(code) {
      name=codeName(code);
      const address=new URL(location.href);
      address.searchParams.set('team',code);
      history.replaceState(null,'',address);
      renderHead();
      paint();
    }
    document.addEventListener('change',e=>{
      const {id,value}=e.target;
      if(newspaper && id==='issue'){
        const url=new URL(location.href);
        url.hash='';
        url.searchParams.set('week',value);
        history.pushState(null,'',url);
        paint();
        window.scrollTo(0,0);
      }else if (id==='team') choose(value);
      else if (e.target.dataset.pageControl!==undefined) paint();
      get(id)?.focus({preventScroll:true});
    });
    document.addEventListener('click',e=>{
      const button=e.target.closest('[data-club]');
      if (button) choose(button.dataset.club);
    });
    if(newspaper)window.addEventListener('popstate',()=>{
      const index=new URLSearchParams(location.search).get('week');
      if(index!==null && get('issue')?.value!==index && MEGA.weeklyHistory.some(w=>String(w.weekIndex)===index)){
        get('issue').value=index;
        paint();
      }
    });
    if(!newspaper)renderHead();
    paint();
    return paint;
  }

  function poster(p, title, score, caption, bottom) {
    const id = p.playerId || p.id;
    const photo = portraits?.[id];
    const split = p.name.split(' ');
    const scale = Math.min(1,8/Math.max(...split.map(s=>s.length)));
    return `<article class="feature" style="--size:${scale}">
      <div class="art"><img alt="" ${photo ? 'data-portrait="'+esc(id)+'"' : 'class="crest"'} src="${esc(photo||src(p.team))}"></div>
      <div><div class="ribbon">${title}</div><h1><a href="${MegaUI.playerURL(id,p.team)}">${split.map(esc).join('<br>')}</a></h1>
      <p>${esc(club(p.team).names[1])} · ${esc(p.position)}</p></div>
      <div><strong>${score}</strong><p>${caption}</p></div>${bottom}</article>`;
  }
  return {swingKey,swingRow,awaitingIssue,profiles,logs,renderHead,boxLines,performance,face,entry,main,get,options,codeName,textNum,link,bar,row,tile,result,run,poster,plain};
})();
