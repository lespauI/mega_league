// Common editorial components. Plain scripts also work in local file previews.
window.MegaUI = (() => {
  const clubs = new Map(window.MEGA.teams.map(t => [t.names[0], t]));
  const club = name => clubs.get(name);
  const esc = value => String(value).replace(/[&<>"']/g, c =>
    ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]);
  const portal = MEGA.published ? './' : '../.cache/portal/';
  const src = name => portal+'teams/' + club(name).slug + '.png';
  const logo = name => `<img class="logo" src="${src(name)}" alt="">`;
  const num = (value, digits = 1) => Number.isFinite(value)
    ? value.toFixed(digits).replace('.', ',').replace('-', '−') : '—';
  const delta = (value, digits = 1) => {
    if (!Number.isFinite(value)) return '—';
    const rounded = +value.toFixed(digits);
    return (rounded > 0 ? '+' : '') + num(rounded, digits);
  };
  const pct = (value, digits = 1) => Number.isFinite(value) ? num(value * 100, digits) + '%' : '—';
  const tone = n => n > 0 ? 'up' : n < 0 ? 'down' : '';
  const clubRecord = (odds,r) => odds?.currentRecord?.replace(/^(\d+)-(\d+)-0$/,'$1-$2').replaceAll('-','–') ?? record(r);
  const record = r => [r.wins, r.losses, ...(r.ties ? [r.ties] : [])].join('–');
  const select = (id, label, options, value) =>
    `<select id="${id}" aria-label="${esc(label)}">${options.map(([key, text]) =>
      `<option value="${esc(key)}"${String(key) === String(value) ? ' selected' : ''}>${esc(text)}</option>`).join('')}</select>`;
  const intro = (title, lead, control = '') =>
    `<div class="intro"><div><h2>${title}</h2><p>${lead}</p></div>${control}</div>`;
  const note = (section, text, label = 'Подробный расчёт', query = '') =>
    `<div class="note"><span>${text}</span><a href="report.html?detail=${section}${query}${context()}">${label} ↗</a></div>`;
  const facts = items => `<dl class="facts">${items.map(([label, fact, color = '']) =>
    `<div><dt>${label}</dt><dd class="${color}">${fact}</dd></div>`).join('')}</dl>`;

  // Mirror the same zero-based scale on both sides. A dot marks the better value
  // only where direction is meaningful (e.g. fewer points conceded).
  function versus(left, right, metrics) {
    const crest = ({name, title, caption}) => `<div>${logo(name)}
      <div><h3>${esc(title || name)}</h3><span>${caption}</span></div></div>`;
    return `<div class="pair">${crest(left)}<strong>VS</strong>${crest(right)}</div>` +
      metrics.map(({label, a, b, max, direction = 0, format = num}) => {
        const edge = Number.isFinite(a) && Number.isFinite(b) ? direction * (a - b) : 0;
        const fill = (n, side) => `<i><span style="background:${club(side.name).primary};width:${
          max && Number.isFinite(n) ? Math.min(100, Math.abs(n) / max * 100) : 0}%"></span></i>`;
        return `<div class="compare">
          <b>${edge > 0 ? '• ' : ''}${format(a)}</b>${fill(a, left)}
          <span>${label}${direction < 0 ? ' ↓' : ''}</span>${fill(b, right)}
          <b>${format(b)}${edge < 0 ? ' •' : ''}</b></div>`;
      }).join('');
  }

  const params=new URLSearchParams(location.search);
  const byCode=code=>MEGA.teams.find(t=>t.code===code)?.names[0];
  const preference='mega.weekly.favorite.'+MEGA.power.period.edition;
  function savedClub(){
    try{return byCode(localStorage.getItem(preference))}catch{return undefined}
  }
  const newspaper=['home','edition'].includes(document.body.dataset.page);
  let favorite=savedClub() || byCode(params.get('my'));
  let homeClub=favorite || (newspaper?byCode(params.get('team')):undefined);
  // Persist explicit team picker changes, never an opponent, a chart click or a deep link.
  function rememberClub(code){
    if(code && !byCode(code))return;
    favorite=homeClub=byCode(code);
    try{
      if(code)localStorage.setItem(preference,code);
      else localStorage.removeItem(preference);
    }catch{}
  }
  function selectClub(code){
    rememberClub(code);
    const url=new URL(location.href);
    url.searchParams.delete('club');
    url.searchParams.delete('my');
    url.searchParams.delete('game');
    url.searchParams.set('team',code);
    history.replaceState(null,'',url);
  }
  const sourceIssue=params.get('issue');
  function context(){
    const issue=newspaper?new URLSearchParams(location.search).get('week'):sourceIssue;
    return (homeClub?'&my='+club(homeClub).code:'')+
      (issue!==null && MEGA.weeklyHistory?.some(w=>String(w.weekIndex)===issue)?'&issue='+issue:'');
  }
  function archiveLabel(team){
    if(sourceIssue===null||!MEGA.weeklyHistory?.some(w=>String(w.weekIndex)===sourceIssue)||
       Number(sourceIssue)>=MEGA.weekly.weekIndex)return '';
    const period=MEGA.power.period.partial?'за неполную неделю '+(MEGA.power.weekIndex+1):'после недели '+(MEGA.power.weekIndex+1);
    return `<a class="archive-note" href="${route('home',team)}">← Вернуться к выпуску за неделю ${Number(sourceIssue)+1} · здесь данные ${period}</a>`;
  }
  function route(page,team){
    const returning=page==='home'||page==='edition';
    const name=returning?homeClub:team;
    const week=returning&&!newspaper&&sourceIssue!==null&&MEGA.weeklyHistory?.some(w=>String(w.weekIndex)===sourceIssue)?'&week='+sourceIssue:'';
    const library=page==='stats'?['q','kind'].filter(key=>params.has(key))
      .map(key=>'&'+key+'='+encodeURIComponent(params.get(key))).join(''):'';
    const query=(name?'team='+club(name).code:'')+(returning?week:context())+library;
    return page+'.html?'+query.replace(/^&/,'');
  }
  document.addEventListener('change',e=>{
    const code=e.target.value;
    if(e.target.matches('.mast #team'))return selectClub(code);
    if(e.target.id!=='favorite-club')return;
    rememberClub(code);
    const url=new URL(location.href);
    url.searchParams.delete('my');
    if(code)url.searchParams.set('team',code);
    else url.searchParams.delete('team');
    location.replace(url.href);
  });
  function requireClub(){
    document.querySelector('main').innerHTML='<section><h1>Выберите команду</h1><p>Для сравнения нужны данные конкретного клуба.</p><button class="up" data-pick-club>Выбрать клуб →</button></section>';
    pickClub();
  }
  function pickClub(target){
    const box=document.createElement('dialog');
    box.className='finder club-chooser';
    box.setAttribute('aria-label','Выберите свою команду');
    box.innerHTML=`<form method="dialog"><h2>Моя команда</h2><button aria-label="Закрыть">×</button></form>
      <p>Выберите клуб. Мы запомним его на этом устройстве.</p>
      <div class="club-grid">${[...clubs.keys()].sort().map(name=>`<button data-code="${club(name).code}">${logo(name)}${esc(name)}</button>`).join('')}</div>`;
    box.onclick=e=>{
      const code=e.target.closest('[data-code]')?.dataset.code;
      if(code){
        rememberClub(code);
        const url=new URL(target||location.href,document.baseURI);
        url.searchParams.set('team',code);
        url.searchParams.set('my',code);
        box.close();
        if(target)location.assign(url);else location.replace(url);
      }else if(e.target===box)box.close();
    };
    box.onclose=()=>box.remove();
    document.body.append(box);
    box.showModal();
  }
  document.addEventListener('click',event=>{
    const button=event.target.closest('[data-pick-club]');
    if(!button)return;
    event.preventDefault();
    pickClub(button.href);
  });
  const playerURL=(id,team,week)=>route('player',team)+'&id='+encodeURIComponent(id)+
    (Number.isInteger(week)?'#week-'+week:'');
  const playerLink=(id,team,label,week)=>id && club(team)?
    `<a class="profile-link" href="${playerURL(id,team,week)}">${esc(label)}</a>`:esc(label);
  const teamLink=(name,label=name)=>club(name)?
    `<a class="profile-link" href="${route('index',name)}">${esc(label)}</a>`:esc(label);
  const aliases={
    'playoff_race.html':'таблица standings playoff race шансы',
    'sos_graphs.html':'сила календаря сложность расписания прошедший сыгранный оставшийся сравнить strength of schedule sos',
    'power_rankings_roster.html':'рейтинг составов ростер ovr',
    'trade_dashboard.html':'обмены переходы игроки нескольких команд',
    'league-power':'рейтинг силы павер рейтинг все команды',
    'index#power':'сила игры моей команды',
    'index#results':'счета результаты игр матчи команды',
    'players#club':'игроки поиск по имени',
    'players#draft':'прогресс новичков развитие',
    'rookies':'rookies статистика новичков результаты итоги',
    'index#gm':'работа GM к составу',
    'scout':'мой соперник следующий матч',
    'stats#quadrants':'сравнение команд',
    'stats#scorigami':'скоригами счёт счет результаты матчей уникальные счета',
    'stats#quad-play':'соотношение паса выноса доля паса баланс розыгрышей run pass',
    'stats#quad-pressure':'давление на квотербека',
    'stats#quad-points':'очки за матч',
    'stats#quad-turnovers':'потери отборы'
  };
  const normalize=s=>s.toLowerCase().replaceAll('ё','е')
    .replace(/плей[ -]?офф|playoffs?/g,'playoff').replace(/календар[а-я]*|расписани[а-я]*/g,'расписание')
    .replace(/состав[а-я]*|ростер[а-я]*/g,'состав').replace(/нович(ок|к[а-я]*)/g,'новичок')
    .replace(/с[эе]к[а-я]*|sacks?/g,'sack').replace(/перехват[а-я]*|\b(?:ints?|interceptions?)\b/g,'int')
    .replace(/вынос[а-я]*|rush(ing)?/g,'rush').replace(/пас(а|ы|ом|у|ов|овых|овая|овый|овые)?(?=[^а-я]|$)|pass(ing)?/g,'pass')
    .replace(/[^а-яa-z0-9]+/g,' ').trim();
  function relevance(query,title,keys=''){
    const label=normalize(title), extra=normalize(keys), text=label+' '+extra;
    const words=query.split(' ').filter(w=>w!=='и'&&w!=='или');
    if(!words.length)return query?0:1;
    if(!words.every(w=>text.split(' ').some(token=>token.startsWith(w))))return 0;
    return label===query||label.replace(/ и /g,' ')===words.join(' ')?6:label.startsWith(query)?5:label.includes(query)?4:
      words.every(w=>label.split(' ').some(token=>token.startsWith(w)))?3:extra.includes(query)?2:1;
  }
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
  const themes=[
    ['Пас и вынос','play','Как часто команды бегут и пасуют?',/pass|rush|rec_|qb_rating/i],
    ['Нападение','offense','Кто набирает больше ярдов за попытку?',/^(off|ptsFor|pass|rush|rec|qb|sack|drop|explosive|td_per|yds_per|total_off)/i],
    ['Защита','defense','Где соперники находят слабое место?',/^def|^ptsAgainst|^total_takeaways|^pressure|turnover/i],
    ['Эффективность','yards','Кто превращает ярды в очки?',/^(yards|margin|points|netPts|pyth|tODiff)|rate|ydsperpt|per100|per_play|per_att/i],
    ['Календарь','schedule','Кто побеждает сильных соперников?',/schedule|sos_|team_scenarios|playoff_race|scout/],
    ['Составы','roster','Кто играет лучше возможностей состава?',/roster|draft|rookies|#gm|trade_dashboard/]
  ];
  const themeKeys=(...keys)=>themes.filter(([,,,pattern])=>keys.some(k=>pattern.test(k))).map(([label])=>label).join(' ');
  const metricsURL=new URL('../docs/shared/metrics.js',document.currentScript.src);
  let metricsReady;
  function loadMetrics(){
    if(window.MegaMetrics)return Promise.resolve();
    return metricsReady??=new Promise(resolve=>{
      const script=document.createElement('script');
      script.src=metricsURL;
      script.onload=script.onerror=resolve;
      document.head.append(script);
    });
  }
  function pairs(team){
    const metrics=window.MegaMetrics?.definitions||{};
    const seen=new Set();
    return MEGA.catalog.flatMap(item=>(item.pairs||[]).flatMap(([x,y])=>{
      const key=[x,y].sort().join('|');
      if(seen.has(key)||!metrics[x]||!metrics[y])return [];
      seen.add(key);
      return [{label:metrics[x].label+' × '+metrics[y].label,kind:'plot',group:'Графики',
        keys:x+' '+y+' '+themeKeys(x,y),href:reportURL(item.path,team)+'&pair='+x+'-'+y}];
    }));
  }
  let destinations=[],activeTeam;
  function searchIndex(){
    const entries=[...destinations,...pairs(activeTeam)];
    for(const t of MEGA.teams)entries.push({label:t.names[0],keys:t.names.join(' ')+' '+t.code,group:'Команды',href:route('index',t.names[0]),team:t.names[0]});
    for(const p of MEGA.players?.rows||[])if(club(p.team))entries.push({label:p.name,keys:p.position,group:'Игроки',detail:p.team+' · '+p.position,team:p.team,href:playerURL(p.id,p.team)});
    if(MEGA.newYear)entries.push({label:'Новогодний выпуск №7',keys:'архив неделя 7 итоги года',group:'Выпуски',href:'newyear.html'});
    for(const w of MEGA.weeklyHistory||[])if(!MEGA.newYear || w.weekIndex!==6)entries.push({label:'Выпуск недели '+(w.weekIndex+1),keys:'архив неделя '+(w.weekIndex+1),group:'Выпуски',href:'home.html?week='+w.weekIndex+(homeClub?'&team='+club(homeClub).code:'')});
    return entries;
  }
  function matches(entries,q,kind=''){
    const found=[];
    for(const e of entries){
      if(kind&&e.kind!==kind)continue;
      const score=relevance(q,e.label,e.keys);
      if(score)found.push({...e,score});
    }
    return found.sort((a,b)=>b.score-a.score);
  }
  function resultLinks(items,query,limit=Infinity){
    const groups=new Map();
    for(const e of items){
      if(!groups.has(e.group))groups.set(e.group,[]);
      const links=groups.get(e.group);
      if(links.length>=limit)continue;
      const url=new URL(e.href,document.baseURI);
      if(query&&url.pathname.endsWith('/report.html'))url.searchParams.set('q',query);
      links.push(`<a class="line" data-keys="${esc(e.keys||'')}" href="${esc(url.href)}">${e.team?logo(e.team):''}${esc(e.label)}<small>${esc(e.detail||'')} →</small></a>`);
    }
    return [...groups].map(([group,links])=>`<b class="hit-group">${esc(group)}</b>${links.join('')}`).join('');
  }
  function openFinder(){
    const dialog=document.createElement('dialog');
    dialog.className='finder';
    dialog.setAttribute('aria-label','Поиск по MEGA WEEKLY');
    dialog.innerHTML=`<form method="dialog"><input type="search" aria-label="Поиск по сайту" placeholder="Команда, игрок, график…" autofocus><button aria-label="Закрыть">×</button></form><div class="hits"></div>`;
    document.body.append(dialog);
    const input=dialog.querySelector('input'),hits=dialog.querySelector('.hits');
    let entries=searchIndex();
    const render=()=>{
      const q=normalize(input.value);
      const items=q?matches(entries,q):destinations.filter(e=>['playoff_race.html','scout','stats#quad-play','rookies','power_rankings_roster.html','players#club'].includes(e.id)).map(e=>({...e,group:'Часто ищут'}));
      const url=new URL(route('stats',activeTeam)+'#topics',document.baseURI);
      url.searchParams.delete('kind');
      if(q)url.searchParams.set('q',input.value.trim());else url.searchParams.delete('q');
      hits.innerHTML=(items.length?resultLinks(items,input.value.trim(),q?4:6):'<p>Совпадений нет. Попробуйте другое название.</p>')+
        `<a class="lookup" href="${esc(url.href)}">${q&&items.length?'Все результаты · '+items.length:'Библиотека графиков'} →</a>`;
    };
    input.oninput=render;
    input.onkeydown=e=>{
      if(e.key==='Escape'){e.preventDefault();dialog.close()}
      if(e.key==='Enter'){e.preventDefault();hits.querySelector('a.line')?.click()}
    };
    dialog.onclick=e=>{if(e.target===dialog||e.target.closest('a'))dialog.close()};
    dialog.onclose=()=>dialog.remove();
    render();
    dialog.showModal();
    loadMetrics().then(()=>{if(dialog.open){entries=searchIndex();render()}});
  }
  document.addEventListener('click',e=>{if(e.target.closest('.open-finder'))openFinder()});
  const pages = (current, team, report="") => {
    const catalog=MEGA.catalog || [];
    const draft=catalog.find(x=>/^draft_class_/.test(x.path))?.path;
    const groups=[
      ['Газета', [['home','Выпуск недели'],['edition','Результаты и рекорды']]],
      ['Моя команда', [
        ['index','Обзор команды','Команда'],['index#results','Матчи и результаты'],['index#power','Power Ranking · игра'],['scout','Следующий соперник'],['index#form','Форма за 3 игры'],['scout#series','Личные встречи'],
        ['power_rankings_roster.html','Сила составов','Состав'],['roster','Динамика состава'],['power_rankings_roster_charts.html','Сравнение составов'],
        ['index#dna','Стиль игры','Результаты'],['index#gm','Победы и состав'],['index#luck','Удача'],['index#allplay','All-Play']]],
      ['Лига', [['playoff_race.html','Таблица и плей-офф','Плей-офф'],['team_scenarios.html','Сценарии выхода'],['playoffs','Цена матча'],
        [MEGA.rooting?.games.length && 'playoffs#leverage','Шансы на плей-офф'],['playoffs#rooting','За кого болеть'],
        ['playoffs#conference','Гонка в конференции'],['playoffs#schedule','Календарь','Сезон'],
        ['sos_graphs.html','Сила расписания'],['league-power','Power Rankings'],['scout#leaders','Лидеры сезона'],
        ['playoffs#picks','Гонка за первый пик'],['trade_dashboard.html','Трейды и FA']]],
      ['Игроки', [['players','Гонка за MVP','Игроки'],['players#club','Поиск игроков'],['team_player_usage.html','Роли игроков'],
        ['rookies','Новички на поле','Драфт'],['players#draft','Рост OVR'],[draft,'Анализ драфта']]],
      ['Аналитика', [['stats','Обзор графиков','Графики'],['stats#quadrants','Квадранты'],['stats#scorigami','Scorigami'],['stats#pairs','Корреляции'],['stats#topics','Библиотека графиков'],
        ['team_stats_explorer.html','Статистика команд','Отчёты'],['rankings_explorer.html','Рейтинги команд'],['team_elo_correlations.html','Сравнение с ELO']]]
    ].map(([label,links])=>[label,links.filter(([id])=>id && (!id.endsWith('.html') || catalog.some(x=>x.path===id)))]);
    const key=report || (current==='player'?'players':current);
    const active=groups.find(([,items])=>items.some(([id])=>id===key))||groups.at(-1);
    const url=id=>{
      if(id==='league-power')return 'report.html?detail=power'+(team?'&team='+club(team).code:'')+context();
      if(id.endsWith('.html')) return reportURL(id,team);
      const [page,hash]=id.split('#');
      return (page===current?'':route(page,team))+'#'+(hash||'top');
    };
    activeTeam=team;
    destinations=groups.flatMap(([group,items])=>items.map(([id,label])=>({id,label,group,kind:id.endsWith('.html')?'report':'section',keys:[aliases[id],themeKeys(id),catalog.find(c=>c.path===id)?.title].filter(Boolean).join(' '),href:url(id)}))).filter((e,i,list)=>list.findIndex(x=>x.id===e.id)===i);
    for(const item of catalog){
      if(item.path==='playoff_race_table.html'||destinations.some(e=>e.id===item.path))continue;
      destinations.push({id:item.path,label:item.title,group:'Отчёты',kind:'report',keys:themeKeys(item.path),href:reportURL(item.path,team)});
    }
    for(const c of charts){
      const id='stats#quad-'+c.id;
      destinations.push({id,label:c.title,group:'Квадранты',kind:'plot',
        keys:[aliases[id],themeKeys(c.id,c.x,c.y),...c.labels,'квадранты'].join(' '),href:url(id)});
    }
    const tabURL=id=>id==='index'?(homeClub?route('index',homeClub)+'#top':route('index',null)):url(id);
    const tabs=groups.map(group=>`<a href="${tabURL(group[1][0][0])}" ${group[1][0][0]==='index'&&!homeClub?'data-pick-club':''} ${group===active?'aria-current="page"':''}>${group[0]}</a>`).join('');
    const items=current==='player'?[['player','Профиль игрока'],...active[1]]:active[1];
    const side=active===groups[0]?'':`<div class="rail">
      <button class="fold" aria-expanded="${!document.body.classList.contains('folded')}" aria-label="${document.body.classList.contains('folded')?'Развернуть':'Свернуть'} меню">‹</button>
      ${items.map(([id,label,section])=>`${section?`<b>${section}</b>`:''}<a href="${url(id)}" data-here="${id.split('#')[0]===(current==='player'?current:key)}">${label}</a>`).join('')}
      </div>`;
    requestAnimationFrame(markSection);
    return `<button class="menu-toggle" aria-expanded="false" aria-controls="league-nav" aria-label="Меню">☰</button>
      <nav id="league-nav" class="pages" aria-label="Разделы MEGA">${tabs}${side}</nav><button class="open-finder" aria-label="Поиск по сайту" title="Поиск по сайту"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.4"><circle cx="10" cy="10" r="7"/><path d="M15 15L22 22"/></svg></button>`;
  };
  function markSection(){
    const links=[...document.querySelectorAll('.rail a[data-here=true]')];
    const current=links.find(a=>a.hash===(location.hash.startsWith('#quad-')?'#quadrants':location.hash))||links[0];
    for(const a of links){
      if(a===current)a.setAttribute('aria-current','location');
      else a.removeAttribute('aria-current');
    }
  }
  window.addEventListener('hashchange',markSection);
  const badge = new URL('mega-league.png', document.currentScript.src);
  // Custom slab lettering keeps the masthead independent of installed fonts.
  const e = 'M0 0H31V13H22V9H15V16H23V24H15V31H22V27H31V40H0V32H4V8H0Z';
  const wordmark = `<span class="brand-name">MEGA WEEKLY</span>
  <svg viewBox="0 0 460 114" aria-hidden="true" fill="#071f37">
    <g transform="translate(-13  -15) scale(.222)">
      <clipPath id="league-ball"><path d="M66 320C66 286 174 154 320 154S574 286 574 320 466 486 320 486 66 354 66 320Z"/></clipPath>
      <image href="${badge}" width="640" height="640" clip-path="url(#league-ball)"/>
    </g>
    <rect x="121" width="176" height="52"/>
    <g fill="#fffaf0" fill-rule="evenodd" transform="translate(128 6)">
      <path d="M0 0H17L24 15 31 0H48V8H44V32H48V40H28V32H33V17L25 33H22L15 17V32H19V40H0V32H4V8H0Z"/>
      <path transform="translate(51)" d="${e}"/>
      <path transform="translate(85)" d="M35 14H24Q23 8 18 8Q12 8 12 20T19 32Q24 32 24 26V24H18V17H36V40H28L27 36Q24 40 16 40Q0 40 0 20T17 0Q24 0 27 4L28 0H35Z"/>
      <path transform="translate(123)" d="M0 40V32H3L12 0H29L38 32H41V40H22V32H26L25 28H15L14 32H18V40ZM17 21H23L20 9Z"/>
    </g>
    <g fill="#ce1d28" transform="translate(121 56) scale(1 1.075)">
      <path d="M0 0H19V8H16L19 25 25 0H33L39 25 42 8H39V0H57V8H54L46 40H34L29 21 24 40H11L3 8H0Z"/>
      <path transform="translate(59)" d="${e}"/>
      <path transform="translate(93)" d="${e}"/>
      <path transform="translate(127)" d="M0 0H18V8H15V16L23 8H21V0H38V8H35L25 18 36 32H39V40H20V32H23L17 24 15 27V32H18V40H0V32H4V8H0Z"/>
      <path transform="translate(168)" d="M0 0H20V8H15V31H22V24H32V40H0V32H4V8H0Z"/>
      <path transform="translate(192)" d="M0 0H18V8H15L20 17 25 8H22V0H40V8H37L26 25V32H30V40H10V32H14V25L3 8H0Z"/>
    </g>
    <path d="M360 0V99" stroke="#071f37" stroke-width="2"/>
    <g transform="translate(368 0) scale(.92 .99)">
      <rect width="100" height="100" fill="#ce1d28"/>
      <path d="M10 8V89H93M17 81L90 14" stroke="#fffaf0" stroke-width="2.4" fill="none"/>
      <path d="M10 14h4M10 31h4M10 48h4M10 65h4M23 86v6M40 86v6M57 86v6M74 86v6M91 86v6" stroke="#fffaf0" stroke-width="1.5"/>
      <g fill="#fffaf0">${[[22,68],[25,79],[31,55],[36,65],[42,76],[40,48],[47,60],[50,45],[57,54],[55,36],[62,29],[69,43],[67,52],[72,21],[78,36],[82,24],[88,30],[76,12]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="2.35"/>`).join('')}</g>
    </g>
    <text class="brand-caption" x="121" y="113" textLength="339" lengthAdjust="spacingAndGlyphs"
      style="font:700 12px Arial,sans-serif;letter-spacing:1px">ЕЖЕНЕДЕЛЬНИК ФУТБОЛЬНОЙ СТАТИСТИКИ</text>
  </svg>`;
  function priceLabel(team){
    return MEGA.rooting?.games.some(g=>g.home===team||g.away===team)
      ? 'Цена следующего матча' : 'Влияние других матчей';
  }
  function recommendations(page,team){
    const links={
      index:[['scout','Разобрать соперника'],['playoffs#odds',priceLabel(team)]],
      roster:[['power_rankings_roster.html','Рейтинг составов'],['index#gm','Работа GM']],
      scout:[['index#form','Сравнить форму'],['playoffs#rooting','За кого болеть']],
      players:[['rookies','Новички на поле'],['index#gm','Состав и результат']],
      rookies:[['players','Гонка за MVP'],['players#draft','Рост OVR']],
      playoffs:[['playoff_race.html','Playoff Race'],['scout','Следующий соперник']],
      stats:[['index#allplay','Сравнить результаты'],['rookies','Новички на поле']]
    }[page];
    if(!links)return '';
    return `<div class="read-next"><b>Читайте дальше</b>${links.map(([id,text])=>{
      const [to,hash]=id.split('#');
      const href=to.endsWith('.html')?reportURL(to,team):route(to,team)+(hash?'#'+hash:'');
      return `<a href="${href}">${text} →</a>`;
    }).join('')}</div>`;
  }
  const rookieURL=(team,player='')=>'report.html?detail=draft&focus=rookies'+(team?'&team='+club(team).code:'')+context()+
    (player?'&player='+encodeURIComponent(player):'');
  const reportURL=(path,team)=>'report.html?view='+encodeURIComponent(path)+(team?'&team='+club(team).code:'')+context();
  const closeMenus=()=>document.querySelector('.menu-toggle')?.setAttribute('aria-expanded','false');
  document.addEventListener('click',e=>{
    if(e.target.closest('.fold')){
      const folded=document.body.classList.toggle('folded');
      const button=e.target.closest('.fold');
      button.setAttribute('aria-expanded',String(!folded));
      button.setAttribute('aria-label',folded?'Развернуть меню':'Свернуть меню');
      window.dispatchEvent(new Event('resize'));
    }
    const button=e.target.closest('.menu-toggle');
    if(button && button.getAttribute('aria-expanded')==='false')button.setAttribute('aria-expanded','true');
    else closeMenus();
  });
  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape')return;
    document.querySelector('.menu-toggle[aria-expanded=true]')?.focus();
    closeMenus();
  });
  window.addEventListener('blur',closeMenus);
  document.addEventListener('focusin',e=>{
    if(!e.target.closest('.pages,.menu-toggle'))closeMenus();
  });
  return {clubRecord,charts,themes,themeKeys,pairs,searchIndex,matches,resultLinks,requireClub,pickClub,normalize,relevance,aliases,portal, wordmark, archiveLabel, playerURL, playerLink, teamLink, recommendations, selectClub, priceLabel, get homeClub(){return homeClub}, get favorite(){return favorite}, context, rookieURL, reportURL, route, pages, club, clubs, esc, src, logo, num, delta, pct, tone, record, select, intro, note, facts, versus};
})();
