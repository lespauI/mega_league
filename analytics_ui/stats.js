(() => {
  const {main,run}=Magazine;
  const {esc,route,logo}=MegaUI;
  const topics=[
    ['Команды','index',[['power','Power Rankings'],['gm','Победы и состав'],['luck','Удача'],['allplay','All-Play'],['form','Форма'],['dna','Стиль игры']]],
    ['Соперники','scout',[['matchup','Сравнение команд'],['series','Личные встречи'],['leaders','Лидеры команд']]],
    ['Игроки и драфт','players',[['race-table','Гонка за MVP'],['club','Поиск игроков'],['draft','Рост OVR']]]
  ];
  const {charts,themes,themeKeys}=MegaUI;
  // Match each defensive line to the opposing offense, including traded players.
  function totals(rows){
    const teams=new Map(rows.map(r=>[r.team,{games:new Set(),passAtt:0,passYds:0,rushAtt:0,rushYds:0,taken:0,lost:0}]));
    for(const {lines,appearances} of Object.values(MEGA.performances)){
      for(const {id,team,game} of appearances){
        const own=teams.get(team), opp=teams.get(team===game.homeTeam?game.awayTeam:game.homeTeam);
        const line=lines[id];
        if(!own||!opp||!line)continue;
        own.games.add(game.id);
        for(const k of ['passAtt','passYds','rushAtt','rushYds'])opp[k]+=line[k]??0;
        const takeaways=(line.defInts??0)+(line.defFumRec??0);
        own.taken+=takeaways;
        opp.lost+=takeaways;
      }
    }
    return rows.filter(r=>r.performance_games>0).map(r=>{
      const t=teams.get(r.team), games=r.performance_games;
      const complete=t.games.size===games;
      return {...r,allowedPass:complete&&t.passAtt?t.passYds/t.passAtt:null,
        allowedRush:complete&&t.rushAtt?t.rushYds/t.rushAtt:null,
        lost:complete?t.lost/games:null,taken:complete?t.taken/games:null,
        winsPct:Number.isFinite(r.winPct)?100*r.winPct:null,
        schedule:r.past_ranked_sos_avg>0?100*r.past_ranked_sos_avg:null};
    });
  }
  const league=window.d3&&window.weeklyFiles?Correlations.leagueRows():[];
  const data=totals(league);
  const number=v=>MegaUI.num(v,1);
  function card(c,width,team){
    if(c.id==='roster')return MegaCharts.quadrant(width,team);
    const points=data.filter(r=>Number.isFinite(r[c.x])&&Number.isFinite(r[c.y]))
      .map(r=>({team:r.team,x:r[c.x],y:r[c.y],pass:r.pass_att,rush:r.rush_att}));
    if(!points.length)return `<h2>${c.title}</h2><p>Недостаточно данных.</p>`;
    const fit=c.direction&&MegaMetrics.linearFit(points,c.direction);
    const wins=c.y==='winsPct';
    const predict=fit?.predict?(v=>Math.min(wins?100:Infinity,Math.max(0,fit.predict(v)))):null;
    if(predict)for(const p of points){
      const outcome=Math.abs(p.y-predict(p.x))<1e-9?null:fit.outcome(p.x,p.y);
      p.favor=outcome==='favorable'?1:outcome==='unfavorable'?-1:0;
    }
    const [xLabel,yLabel]=c.labels;
    const axis=k=>{
      const [min,max]=d3.extent(points,p=>p[k]);
      const pad=(max-min)*.05||1;
      return d3.scaleLinear().domain([min-pad,max+pad]).nice(width<650?5:9);
    };
    const plot=MegaCharts.scatter(width,points,team,{
      xLabel,yLabel,zones:c.zones,predict:fit?.predict,xScale:axis('x'),
      yScale:c.y==='winsPct'?d3.scaleLinear().domain([0,100]):axis('y'),
      desc:r=>`${xLabel} · ${number(r.x)} · ${yLabel} · ${number(r.y)}`
    });
    const r=points.find(p=>p.team===team);
    const share=r&&Number.isFinite(r.pass)&&Number.isFinite(r.rush)&&r.pass+r.rush>0?Math.round(100*r.pass/(r.pass+r.rush)):null;
    return `<div class="quad"><h2>${c.title}</h2><p>${c.note}</p>
      <div class="quad-key">${predict?'<span>Лучше тренда</span><span>Хуже тренда</span><span>Тренд лиги</span>':''}
        <span class="quad-mean">Средние по лиге</span></div>
      ${plot}<div class="quad-result"><b>${team?logo(team)+' '+esc(team):'Выберите логотип команды'}</b>
        ${r?`<span>${xLabel} <b>${number(r.x)}</b></span><span>${yLabel} <b>${number(r.y)}</b></span>
          ${c.id==='play'&&share!==null?`<strong>${share}% пас / ${100-share}% вынос</strong>`:''}
          ${predict?`<span>По тренду <b>${number(predict(r.x))}${wins?'%':''}</b></span>`:''}`:team?'Недостаточно данных':''}
      </div></div>`;
  }
  const quad=document.createElement('section');
  quad.id='quadrants';
  quad.innerHTML=`<div class="feed-title"><div><b>СТАТИСТИКА · НЕДЕЛЯ ${MEGA.power.weekIndex+1}</b>
    <h1>Квадранты</h1></div><a href="#topics">Библиотека графиков →</a></div>
    <p class="feed-intro">Пунктир делит лигу по средним значениям. Выберите логотип, чтобы увидеть цифры клуба на всех графиках. Тонкие линии ведут к точным позициям команд.</p>
    <nav aria-label="Графики по темам">${charts.map((c,i)=>`<a href="#quad-${c.id}"><b>${String(i+1).padStart(2,'0')}</b> ${c.title}</a>`).join('')}</nav>
    ${charts.map((c,i)=>`<article id="quad-${c.id}"><a href="#quadrants">${i+1} / ${charts.length}　Квадранты ↑</a><div class="quad-body"></div></article>`).join('')}`;
  function drawQuadrant(team){
    const width=main.clientWidth;
    const related={
      schedule:['sos_graphs.html','Сравнить прошедший и оставшийся календарь'],
      roster:['power_rankings_roster.html','Сравнить силу составов по позициям'],
      margin:['playoff_race.html','Таблица и шансы на плей-офф'],
      play:['index#dna','Стиль игры и похожие команды'],
      points:['rankings_explorer.html','Рейтинги нападения и защиты'],
      pressure:['team_stats_correlations.html','Сравнить показатели защиты'],
      turnovers:['team_stats_explorer.html','Все показатели команд'],
      offense:['#quad-yards','Как ярды превращаются в очки'],
      defense:['#quad-pressure','Сэки и перехваты'],
      yards:['#quad-points','Набранные и пропущенные очки']
    };
    quad.querySelectorAll('.quad-body').forEach((body,i)=>{
      const c=charts[i], [id,label]=related[c.id];
      const href=id.startsWith('#')?id:id.endsWith('.html')?MegaUI.reportURL(id,team):route('index',team)+'#dna';
      body.innerHTML=card(c,width,team)+`<a class="quad-next" href="${href}">${label} →</a>`;
    });
    quad.dataset.width=width;
    quad.dataset.selected=team||'';
  }
  new ResizeObserver(()=>requestAnimationFrame(()=>{
    if(quad.isConnected && quad.dataset.width!==String(main.clientWidth))drawQuadrant(quad.dataset.selected);
  })).observe(main);
  quad.addEventListener('keydown',e=>{
    if(['Enter',' '].includes(e.key) && e.target.matches('[data-club]')){
      e.preventDefault();
      e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}));
    }
  });
  let entries, selectScoreTeam;
  function draw(team) {
    const pairs=main.querySelector('#pairs');
    if(quad.isConnected){
      selectScoreTeam(team);
      const focused=document.activeElement.closest('#quadrants article');
      drawQuadrant(team);
      if(focused)focused.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
      if(pairs)Correlations.selectTeam(pairs,team);
      entries=MegaUI.searchIndex();
      for(const a of main.querySelectorAll('#topics .board a')){
        if(a.getAttribute('href').startsWith('#'))continue;
        const href=new URL(a.href);
        href.searchParams.set('team',MegaUI.club(team).code);
        a.href=href;
      }
      if(main.querySelector('#topics.searching'))document.getElementById('find-chart').oninput();
      main.querySelector('#topics .note').innerHTML=`${logo(team)} Выбранный клуб · ${team}<a href="${route('index',team)}">Профиль команды →</a>`;
      return;
    }
    const groups = new Map();
    for(const item of MEGA.catalog) {
      if(item.path==='playoff_race_table.html')continue;
      const title=item.section==='Game day'?'Матчи и таблица':item.section;
      if(!groups.has(title)) groups.set(title,[]);
      groups.get(title).push(item);
    }
    function original(item) {
      const draft=item.path.startsWith('draft_class_');
      const labels={'sos_graphs.html':'Сила расписания','trade_dashboard.html':'Трейды и FA',
        'playoff_race.html':'Таблица и плей-офф','matchup_gameplan.html':'Следующий соперник'};
      const label=draft?'Анализ драфта':labels[item.path]||item.title;
      const description=item.path==='playoff_race.html'?'Playoff Race · шансы команд и места в дивизионах':item.description;
      const rookies=draft?`<a class="report" href="${route('rookies',team)}" data-keys="rookies"><b>Новички на поле →</b><small>Игровая статистика и средние по позиции</small></a>`:'';
      return rookies+`<a class="report" data-keys="${themeKeys(item.path)} ${esc(item.title+' '+(MegaUI.aliases[item.path]||''))}" ${item.path==='power_rankings_roster.html'?'id="rosters"':''} href="${MegaUI.reportURL(item.path,team)}"><b>${esc(label)} →</b><small>${esc(description)}</small></a>`;
    }
    const library=MegaUI.pairs(team).map(e=>`<a class="line" data-keys="${esc(e.keys)}" href="${esc(e.href)}">${esc(e.label)} ↗</a>`);
    main.innerHTML=`<section id="feed"></section><section id="topics"><div class="intro"><h2>Аналитика</h2><a href="#feed">К корреляциям ↓</a></div>
      <div class="actions"><input id="find-chart" type="search" aria-label="Найти график" placeholder="Найти график или отчёт…" autocomplete="off"><select aria-label="Тип материала" id="kind"><option value="">Все материалы</option><option value="plot">Графики</option><option value="section">Разделы</option><option value="report">Отчёты</option></select><span id="found" aria-live="polite"></span></div>
      <div class="board" data-kind="section">${topics.filter(([,id])=>id==='index'||(id==='scout'?MEGA.scout&&MEGA.rivals:MEGA.players&&MEGA.draft)).map(([title,id,items])=>
        `<div class="sheet"><h3>${title}</h3>${items.map(([anchor,label])=>`<a class="line" data-keys="${MegaUI.aliases[id+'#'+anchor]||''}" href="${route(id,team)}#${anchor}">${label}<span>→</span></a>`).join('')}</div>`).join('')}</div>
      <div class="note">${team?`${logo(team)} Выбранный клуб · ${team}<a href="${route('index',team)}">Профиль команды →</a>`:'<button data-pick-club>Выбрать команду →</button>'}</div>
      <div class="board" id="catalog" data-kind="report">${[...groups].map(([title,items])=>`<div class="sheet"><h3>${esc(title)}</h3>${items.map(original).join('')}</div>`).join('')}</div>
      <div class="board plot-index" data-kind="plot"><div class="sheet"><h3>Квадранты</h3>${charts.map(c=>`<a class="line" href="#quad-${c.id}" data-keys="${themeKeys(c.id,c.x,c.y)} ${c.labels.join(' ')} ${MegaUI.aliases['stats#quad-'+c.id]||''} квадранты">${c.title} ↑</a>`).join('')}</div>
        <div class="sheet"><h3>По показателям</h3>${library.join('')}</div></div></section>`;
    if(location.hash==='#catalog')location.replace('#topics');
    if (window.d3 && window.weeklyFiles) Correlations.show(document.getElementById('feed'),team,league);
    else document.getElementById('feed').textContent='Графики не загрузились. Ниже доступен каталог отчётов.';
    const feed=document.getElementById('feed');
    feed.querySelector('.feed-jumps')?.insertAdjacentHTML('afterbegin','<a href="#quadrants">Квадранты ↓</a><a href="#scorigami">Scorigami ↓</a>');
    const directory=document.getElementById('topics');
    const scoreSection=document.createElement('section');
    scoreSection.id='scorigami';
    feed.before(quad,scoreSection,directory);
    const meetings=(MEGA.rivals?.rows || []).filter(r=>r.type==='team_pair' && r.period==='all').flatMap(r=>r.timeline);
    selectScoreTeam=mountScorigami(scoreSection,meetings,logo,team,scorigami26);
    directory.insertAdjacentHTML('beforeend',`<div class="theme-index">${themes.map(([label,id,question],i)=>
      `<div><a href="#quad-${id}"><b>0${i+1}</b><div><h3>${label} ↗</h3><span>${question}</span></div></a><button type="button" data-theme="${label}">Вся тема →</button></div>`).join('')}</div>
      <div class="theme-links"><a href="#quadrants">Все 10 квадрантов →</a><a href="#scorigami">Scorigami →</a><a href="#topics">Все графики и отчёты →</a></div>`);
    drawQuadrant(team);
    const input=document.getElementById('find-chart');
    const kind=document.getElementById('kind');
    const {normalize}=MegaUI;
    const clear=document.createElement('button');
    clear.textContent='Сбросить';
    clear.className='clear-search';
    directory.querySelector('.actions').append(clear);
    function search(value){
      kind.value='';
      input.value=value;
      input.oninput();
      directory.scrollIntoView();
      input.focus({preventScroll:true});
    }
    clear.onclick=()=>search('');
    entries=MegaUI.searchIndex();
    for(const button of directory.querySelectorAll('[data-theme]')){
      button.setAttribute('aria-label','Все материалы по теме «'+button.dataset.theme+'»');
      button.onclick=()=>search(button.dataset.theme);
      const term=normalize(button.dataset.theme);
      const total=MegaUI.matches(entries,term).length;
      button.textContent='Все по теме · '+total+' →';
    }
    const results=document.createElement('div');
    results.className='found-links';
    directory.querySelector('.actions').after(results);
    const state=new URLSearchParams(location.search);
    input.value=state.get('q')||'';
    kind.value=state.get('kind')||'';
    if(kind.selectedIndex===-1)kind.value='';
    input.oninput=kind.onchange=()=>{
      const address=new URL(location.href);
      const sync=u=>{
        for(const [key,value] of [['q',input.value.trim()],['kind',kind.value]]){
          if(value)u.searchParams.set(key,value);
          else u.searchParams.delete(key);
        }
      };
      sync(address);
      history.replaceState(null,'',address);
      for(const a of main.querySelectorAll('#topics a[href*="report.html"]')){
        const u=new URL(a.href);
        sync(u);
        a.href=u.href;
      }
      const query=normalize(input.value);
      const searching=!!(query||kind.value);
      directory.classList.toggle('searching',searching);
      clear.hidden=!searching;
      const matches=searching?MegaUI.matches(entries,query,kind.value):[];
      results.innerHTML=MegaUI.resultLinks(matches,input.value.trim());
      const count=matches.length;
      document.getElementById('found').textContent=searching?(count?'Найдено · '+count:'Ничего не найдено'):'';

    };
    directory.querySelector('.intro a').addEventListener('click',()=>{input.value=kind.value='';input.oninput()});
    input.oninput();
  }
  run(draw);
})();
