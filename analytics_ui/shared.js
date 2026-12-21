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
  let homeClub=favorite || byCode(params.get('team'));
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
    const name=returning&&homeClub?homeClub:team;
    const week=returning&&!newspaper&&sourceIssue!==null&&MEGA.weeklyHistory?.some(w=>String(w.weekIndex)===sourceIssue)?'&week='+sourceIssue:'';
    const library=page==='stats'?['q','kind'].filter(key=>params.has(key))
      .map(key=>'&'+key+'='+encodeURIComponent(params.get(key))).join(''):'';
    return page+'.html?team='+club(name).code+(returning?week:context())+library;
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
  const playerURL=(id,team,week)=>route('player',team)+'&id='+encodeURIComponent(id)+
    (Number.isInteger(week)?'#week-'+week:'');
  const playerLink=(id,team,label,week)=>id && club(team)?
    `<a class="profile-link" href="${playerURL(id,team,week)}">${esc(label)}</a>`:esc(label);
  const teamLink=(name,label=name)=>club(name)?
    `<a class="profile-link" href="${route('index',name)}">${esc(label)}</a>`:esc(label);
  const pages = (current, team, report="") => {
    const catalog=MEGA.catalog || [];
    const draft=catalog.find(x=>/^draft_class_/.test(x.path))?.path;
    const groups=[
      ['Газета', [['home','Выпуск недели'],['edition','Результаты и рекорды']]],
      ['Команды', [
        ['index','Обзор команды'],['index#power','Power Rankings'],['power_rankings_roster.html','Сила составов'],
        ['roster','Динамика состава'],['power_rankings_roster_charts.html','Графики составов'],['index#gm','Работа GM'],['index#luck','Удача'],
        ['index#allplay','All-Play'],['index#form','Форма команд'],['index#dna','Стиль игры'],
        ['scout','Соперник'],['scout#series','Личные встречи'],['scout#leaders','Лидеры сезона']]],
      ['Игроки', [['players','Гонка за MVP'],['rookies','Новички на поле'],['players#club','Поиск игроков'],['players#draft','Рост OVR'],
        [draft,'Анализ драфта'],['team_player_usage.html','Использование игроков'],['trade_dashboard.html','Трейды']]],
      ['Сезон', [['playoff_race.html','Playoff Race'],
        ['team_scenarios.html','Сценарии команд'],['playoffs','Цена матча'],
        [MEGA.rooting?.games.length && 'playoffs#leverage','Шансы на плей-офф'],['playoffs#rooting','За кого болеть'],
        ['playoffs#conference','Гонка в конференции'],['playoffs#schedule','Календарь'],
        ['sos_graphs.html','Сила расписания'],['playoffs#picks','Гонка за первый пик']]],
      ['Статистика', [['stats','Связи в цифрах'],['stats#quadrants','Квадранты'],['stats#topics','Библиотека графиков'],
        ['team_stats_explorer.html','Статистика команд'],['rankings_explorer.html','Рейтинги'],['team_elo_correlations.html','Корреляции ELO']]]
    ].map(([label,links])=>[label,links.filter(([id])=>id && (!id.endsWith('.html') || catalog.some(x=>x.path===id)))]);
    const key=report || (current==='player'?'players':current);
    const active=groups.find(([,items])=>items.some(([id])=>id===key))||groups.at(-1);
    const url=id=>{
      if(id.endsWith('.html')) return reportURL(id,team);
      const [page,hash]=id.split('#');
      return (page===current?'':route(page,team))+'#'+(hash||'top');
    };
    const tabs=groups.map(group=>`<a href="${url(group[1][0][0])}" ${group===active?'aria-current="page"':''}>${group[0]}</a>`).join('');
    const items=current==='player'?[['player','Профиль игрока'],...active[1]]:active[1];
    const side=active===groups[0]?'':`<div class="rail">
      <button class="fold" aria-expanded="${!document.body.classList.contains('folded')}" aria-label="${document.body.classList.contains('folded')?'Развернуть':'Свернуть'} меню">‹</button>
      <b>${active[0]}</b>
      ${items.map(([id,label])=>`<a href="${url(id)}" data-here="${id.split('#')[0]===(current==='player'?current:key)}">${label}</a>`).join('')}
      </div>`;
    requestAnimationFrame(markSection);
    return `<button class="menu-toggle" aria-expanded="false" aria-controls="league-nav" aria-label="Меню">☰</button>
      <nav id="league-nav" class="pages" aria-label="Разделы MEGA">${tabs}${side}</nav>`;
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
  const rookieURL=(team,player='')=>'report.html?detail=draft&focus=rookies&team='+club(team).code+context()+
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
  return {portal, wordmark, archiveLabel, playerURL, playerLink, teamLink, recommendations, selectClub, priceLabel, get homeClub(){return homeClub}, get favorite(){return favorite}, context, rookieURL, reportURL, route, pages, club, clubs, esc, src, logo, num, delta, pct, tone, record, select, intro, note, facts, versus};
})();
