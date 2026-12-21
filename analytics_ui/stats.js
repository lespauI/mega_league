(() => {
  const {main,run}=Magazine;
  const {esc,route,logo}=MegaUI;
  const topics=[
    ['Команды','index',[['power','Power Rankings'],['gm','Результат и состав'],['luck','Удача'],['allplay','All-Play'],['form','Форма'],['dna','Стиль игры']]],
    ['Соперники','scout',[['matchup','Сравнение команд'],['series','Личные встречи'],['leaders','Лидеры команд']]],
    ['Игроки и драфт','players',[['race-table','Гонка за MVP'],['club','Игроки клуба'],['draft','Прогресс новичков']]]
  ];
  const charts=[
    {id:'play',title:'Пас или вынос?',x:'pass_att_per_game',y:'rush_att_per_game',labels:['Пасы','Выносы'],
      note:'Попытки за матч. Доли считаем по сумме попыток паса и выноса, без сэков.',
      zones:['Ground & Pound','Высокий темп','Низкий темп','Air Raid']},
    {id:'offense',title:'Эффективность нападения',x:'pass_yds_per_att',y:'rush_yds_per_att',labels:['Ярды за пас','Ярды за вынос'],
      note:'Сколько ярдов приносит одна попытка паса или выноса.',
      zones:['На земле','Двойная угроза','Тяжёлые ярды','По воздуху']},
    {id:'defense',title:'Эффективность защиты',x:'allowedPass',y:'allowedRush',labels:['Ярды за пас','Ярды за вынос'],
      note:'Сколько ярдов набирает соперник за попытку. Лучшая защита внизу слева.',
      zones:['Бьют выносом','Проходной двор','Глухая стена','Бьют пасом']},
    {id:'points',title:'Кто тащит команду?',x:'ptsForPg',y:'ptsAgainstPg',labels:['Набрано','Пропущено'],direction:-1,
      note:'Очки за матч. Чем правее и ниже, тем лучше.',
      zones:['Ждём драфт','Перестрелка','Защита тащит','Претенденты']},
    {id:'yards',title:'Пустые ярды',x:'offTotalYdsPg',y:'ptsForPg',labels:['Ярды','Очки'],direction:1,
      note:'Ярды нападения и все очки команды за матч, включая защиту и спецкоманды.',
      zones:['Короткое поле?','Не остановить','Ищут ритм','Пустые ярды']},
    {id:'pressure',title:'Давление на QB',x:'def_sacks_per_game',y:'def_ints_per_game',labels:['Сэки','Перехваты'],
      note:'Сэки и перехваты защиты в среднем за матч.',
      zones:['Читают QB','Кошмар QB','QB спокоен','Охота на QB']},
    {id:'turnovers',title:'Turnover battle',x:'lost',y:'taken',labels:['Потери','Отборы'],
      note:'Отборы за матч — INT и подобранные защитой фамблы. Потери — отборы соперников.',
      zones:['Забрали мяч','Обмен дарами','Берегут мяч','Дарят мяч']},
    {id:'margin',title:'Мастерство или везение?',x:'netPtsPg',y:'winsPct',labels:['Разница очков','Победы, %'],direction:1,
      note:'Средняя разница очков за матч и процент побед. Отклонение от тренда само по себе не доказывает везение.',
      zones:['Выгрызают','Доминируют','Не идёт игра','Не дожимают']},
    {id:'schedule',title:'Календарь решает?',x:'schedule',y:'winsPct',labels:['Сила соперников','Победы, %'],direction:1,
      note:'Средняя сила уже сыгранных соперников по рейтингам лиги, по шкале до 100. Правее — сложнее.',
      zones:['Берут своё','Сквозь огонь','Шанс упущен','Тяжёлый путь']},
    {id:'roster',title:'Кто тащит состав, а кого тащит состав?',labels:['Сила состава','Процент побед GM']}
  ];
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
      ${plot}<div class="quad-result"><b>${logo(team)} ${esc(team)}</b>
        ${r?`<span>${xLabel} <b>${number(r.x)}</b></span><span>${yLabel} <b>${number(r.y)}</b></span>
          ${c.id==='play'&&share!==null?`<strong>${share}% пас / ${100-share}% вынос</strong>`:''}
          ${predict?`<span>По тренду <b>${number(predict(r.x))}${wins?'%':''}</b></span>`:''}`:'Недостаточно данных'}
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
    quad.querySelectorAll('.quad-body').forEach((body,i)=>body.innerHTML=card(charts[i],width,team));
    quad.dataset.width=width;
    quad.dataset.selected=team;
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
  function draw(team) {
    const groups = new Map();
    for(const item of MEGA.catalog) {
      if(item.path==='playoff_race_table.html')continue;
      const title=item.section==='Game day'?'Матчи и таблица':item.section;
      if(!groups.has(title)) groups.set(title,[]);
      groups.get(title).push(item);
    }
    function original(item) {

      if(item.path.startsWith('draft_class_'))return `<a class="report" href="${MegaUI.route('rookies',team)}"><b>Новички на поле →</b><small>Игровая статистика и средние по позиции</small></a><a class="report" href="${MegaUI.reportURL(item.path,team)}"><b>${esc(item.title)} →</b><small>${esc(item.description)}</small></a>`;
      if(item.path==='playoff_race.html')return `<a class="report" href="${MegaUI.reportURL(item.path,team)}"><b>Playoff Race →</b><small>Таблица и шансы на плей-офф</small></a>`;
      return `<a class="report"  ${item.path==='power_rankings_roster.html'?'id="rosters"':''} href="${MegaUI.reportURL(item.path,team)}"><b>${esc(item.title)} →</b><small>${esc(item.description)}</small></a>`;
    }
    const metrics=window.MegaMetrics?.definitions||{};
    const seen=new Set();
    const library=MEGA.catalog.flatMap(item=>(item.pairs||[]).flatMap(([x,y])=>{
      const key=[x,y].sort().join('|');
      if(seen.has(key)||!metrics[x]||!metrics[y])return [];
      seen.add(key);
      const label=metrics[x].label+' × '+metrics[y].label;
      return [`<a class="line" data-keys="${x} ${y}" href="${MegaUI.reportURL(item.path,team)}&pair=${x}-${y}">${esc(label)} ↗</a>`];
    }));
    const pairs=main.querySelector('#pairs');
    if(quad.isConnected){
      const focused=document.activeElement.closest('#quadrants article');
      drawQuadrant(team);
      if(focused)focused.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
      if(pairs)Correlations.selectTeam(pairs,team);
      for(const a of main.querySelectorAll('#topics a,#catalog a')){
        if(a.getAttribute('href').startsWith('#'))continue;
        const href=new URL(a.href);
        if(href.searchParams.has('team'))href.searchParams.set('team',MegaUI.club(team).code);
        a.href=href;
      }
      main.querySelector('#topics .note').innerHTML=`${logo(team)} Выбранный клуб · ${team}<a href="${route('index',team)}">Профиль команды →</a>`;
      return;
    }
    main.innerHTML=`<section id="feed"></section><section id="topics"><div class="intro"><h2>Библиотека графиков</h2><a href="#feed">К подборке ↑</a></div>
      <div class="actions"><input id="find-chart" type="search" aria-label="Найти график" placeholder="Сэки, вынос, All-Play…" autocomplete="off"><select aria-label="Тип материала" id="kind"><option value="">Все материалы</option><option value="plot">Графики</option><option value="section">Разделы</option><option value="report">Отчёты</option></select><span id="found" aria-live="polite"></span></div>
      <div class="board" data-kind="section">${topics.filter(([,id])=>id==='index'||(id==='scout'?MEGA.scout&&MEGA.rivals:MEGA.players&&MEGA.draft)).map(([title,id,items])=>
        `<div class="sheet"><h3>${title}</h3>${items.map(([anchor,label])=>`<a class="line" href="${route(id,team)}#${anchor}">${label}<span>→</span></a>`).join('')}</div>`).join('')}</div>
      <div class="note">${logo(team)} Выбранный клуб · ${team}<a href="${route('index',team)}">Профиль команды →</a></div>
      <div class="board" id="catalog" data-kind="report">${[...groups].map(([title,items])=>`<div class="sheet"><h3>${esc(title)}</h3>${items.map(original).join('')}</div>`).join('')}</div>
      <div class="board plot-index" data-kind="plot"><div class="sheet"><h3>Квадранты</h3>${charts.map(c=>`<a class="line" href="#quad-${c.id}" data-keys="${c.labels.join(' ')} ${c.note||''}">${c.title} ↑</a>`).join('')}</div>
        <div class="sheet"><h3>По показателям</h3>${library.join('')}</div></div></section>`;
    if(location.hash==='#catalog')location.replace('#topics');
    if (window.d3 && window.weeklyFiles) Correlations.show(document.getElementById('feed'),team,league);
    else document.getElementById('feed').textContent='Графики не загрузились. Ниже доступен каталог отчётов.';
    const feed=document.getElementById('feed');
    feed.querySelector('.feed-jumps')?.insertAdjacentHTML('afterbegin','<a href="#quadrants">Квадранты ↓</a>');
    feed.before(quad);
    drawQuadrant(team);
    const input=document.getElementById('find-chart');
    const kind=document.getElementById('kind');
    const normalize=s=>s.toLowerCase().replaceAll('ё','е')
      .replace(/с[эе]к[а-я]*|sacks?/g,'sack').replace(/перехват[а-я]*|\bints?\b/g,'int')
      .replace(/вынос[а-я]*|rush(ing)?/g,'rush').replace(/пас[а-я]*|pass(ing)?/g,'pass')
      .replace(/[^а-яa-z0-9]+/g,' ').trim();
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
      let count=0;
      for(const group of main.querySelectorAll('#topics .board .sheet')){
        let visible=0;
        for(const a of group.querySelectorAll('a')){
          const text=normalize(group.querySelector('h3').textContent+' '+a.textContent+' '+(a.dataset.keys||''));
          const match=(!kind.value||group.closest('.board').dataset.kind===kind.value)&&query.split(' ').every(word=>text.includes(word));
          a.style.display=match?'':'none';
          if(match)visible++;
        }
        group.hidden=!visible;
        count+=visible;
      }
      for(const board of main.querySelectorAll('#topics .board'))board.hidden=!board.querySelector('.sheet:not([hidden])');
      document.getElementById('found').textContent=query||kind.value?(count?'Найдено · '+count:'Ничего не найдено'):'';
    };
    input.oninput();
  }
  run(draw);
})();
