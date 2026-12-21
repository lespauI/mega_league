(() => {
  const {main,run}=Magazine;
  const {esc,route,logo}=MegaUI;
  const topics=[
    ['Команды','index',[['power','Power Rankings'],['gm','Результат и состав'],['luck','Удача'],['allplay','All-Play'],['form','Форма'],['dna','Стиль игры']]],
    ['Соперники','scout',[['matchup','Сравнение команд'],['series','Личные встречи'],['leaders','Лидеры команд']]],
    ['Игроки и драфт','players',[['race-table','Гонка за MVP'],['club','Игроки клуба'],['draft','Прогресс новичков']]]
  ];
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
    if(pairs){
      Correlations.selectTeam(pairs,team);
      for(const a of main.querySelectorAll('#topics a,#catalog a')){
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
      <div class="board plot-index" data-kind="plot"><div class="sheet"><h3>По показателям</h3>${library.join('')}</div></div></section>`;
    if(location.hash==='#catalog')location.replace('#topics');
    if (window.d3 && window.weeklyFiles) Correlations.show(document.getElementById('feed'),team);
    else document.getElementById('feed').textContent='Графики не загрузились. Ниже доступен каталог отчётов.';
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
