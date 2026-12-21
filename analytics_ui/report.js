(() => {
  const {wordmark,route,esc,pages,reportURL}=MegaUI;
  const params=new URLSearchParams(location.search);
  const details=MEGA.published?'details/':'../.cache/preview/';
  const docs=MEGA.published?'../':'../docs/';
  const detail=params.get('detail');
  const view=params.get('view');
  const name=view&&view!=='playoff_race_table.html'?view:'playoff_race.html';
  const page=MEGA.catalog.find(p=>p.path===name);
  let team=MEGA.teams.find(t=>t.code===params.get('team')||t.names[0]===params.get('club'))?.names[0]||MegaUI.favorite||null;
  const frame=document.querySelector('iframe');
  const tools=document.querySelector('.report-tools');
  const original=()=>{
    const root=!page.offline && location.protocol==='file:'?'https://lespaui.github.io/mega_league/docs/':docs;
    return root+name+(name==='team_scenarios.html'&&team?'?team='+encodeURIComponent(team):'');
  };
  function navigation(){
    const content=document.querySelector('.report-content');
    content.querySelector('.archive-note')?.remove();
    content.insertAdjacentHTML('afterbegin',MegaUI.archiveLabel(team));
    document.querySelector('.mast').innerHTML=`<a class="brand" href="${route('home',team)}">${wordmark}</a>${pages('report',team,detail==='draft'?'rookies':detail==='power'?'league-power':detail?'':name)}`;
    if(detail){
      const week=new URLSearchParams(location.search).get('week');
      const selected=MEGA.allplay.weeks.find(w=>String(w.weekIndex)===week && w.completedGames);
      const back=detail==='allplay'?`<a href="${route('index',team)}${selected?'&week='+selected.weekIndex:''}#allplay">← All-Play · ${team}</a>`:'';
      tools.innerHTML=(detail==='power'&&team?`<a href="${route('index',team)}#power">Сила игры · ${esc(team)} →</a>`:back)+`<a href="${route('stats',team)}#topics">Библиотека графиков →</a>`;
      return;
    }
    if(!page)return;
    const related=name.startsWith('playoff')||name.includes('scenarios')?
      [MegaUI.priceLabel(team),route('playoffs',team)+'#odds']:
      name.includes('roster')?['Состав и результат',route('index',team)+'#gm']:
      name.includes('draft')?['Новички на поле',MegaUI.route('rookies',team)]:
      ['Библиотека графиков',route('stats',team)+'#topics'];
    const rail=document.querySelector('.rail');
    if(![...rail.querySelectorAll('a')].some(a=>a.getAttribute('href')===related[1]||a.textContent===related[0])){
      rail.insertAdjacentHTML('beforeend',`<b>Дальше</b><a href="${related[1]}">${related[0]} →</a>`);
    }
    rail.insertAdjacentHTML('beforeend',`<a href="${esc(original())}" target="_blank" rel="noopener">Оригинал ↗</a>`);
  }
  navigation();
  window.addEventListener('message',event=>{
    if(event.source!==frame.contentWindow || event.origin!==window.origin || !event.data)return;
    const message=event.data;
    const scenario=!detail && name==='team_scenarios.html' && message.type==='weekly:scenario';
    const matrix=detail==='allplay' && message.type==='weekly:allplay';
    if(!scenario&&!matrix)return;
    const selected=MegaUI.club(message.team);
    if(matrix && MEGA.allplay.weeks.some(w=>String(w.weekIndex)===message.week)){
      const url=new URL(location.href);
      url.searchParams.set('week',message.week);
      if(!message.team)url.searchParams.set('filter','all');
      else url.searchParams.delete('filter');
      history.replaceState(null,'',url);
    }
    if(selected && (scenario||message.remember)){
      team=selected.names[0];
      MegaUI.selectClub(selected.code);
    }
    navigation();
  });
  if(detail && /^[a-z]+$/.test(detail) && MEGA[detail]?.feature===detail){
    if(detail==='draft'){
      document.title='Новички на поле · MEGA WEEKLY';
      frame.title='Переоценка драфта';
      const query=new URLSearchParams({focus:params.get('focus')==='rookies'?'rookies':'draft'});
      if(params.has('player'))query.set('player',params.get('player'));
      frame.src=details+'draft/index.html?'+query+(params.get('section')==='teams'?'#teams-title':'');
      document.querySelector('.rail a[data-here=true]').textContent='← Новички на поле';
      tools.remove();
      return;
    }
    document.title='Подробный отчёт · MEGA WEEKLY';
    frame.title='Подробный отчёт';
    const query=new URLSearchParams();
    if(detail==='allplay'){
      if(team&&params.get('filter')!=='all')query.set('team',team);
      if(params.has('week'))query.set('week',params.get('week'));
    }
    frame.src=details+detail+'/index.html'+(query.size?'?'+query:'');
    return;
  }
  if(!page){
    tools.innerHTML='<a href="stats.html">Отчёт недоступен. Все графики →</a>';
    frame.remove();
    return;
  }
  document.title=page.title+' · MEGA WEEKLY';
  frame.title=page.title;
  const ranks=MEGA.rosterRanks?.[team];
  if(name==='power_rankings_roster.html'&&ranks){
    tools.classList.add('roster-strip');
    tools.innerHTML=`<a href="${route('index',team)}">${MegaUI.logo(team)} ${esc(team)} · № ${ranks.overall_rank}</a>
      <span>Пас № ${ranks.off_pass_rank}</span><span>Вынос № ${ranks.off_run_rank}</span>
      <span>Прикрытие № ${ranks.def_cover_rank}</span><span>Пас-раш № ${ranks.def_pass_rush_rank}</span>
      <span>Против выноса № ${ranks.def_run_rank}</span>`;
  }else tools.remove();
  if(page.offline && name==='playoff_race.html'){
    document.body.classList.add('race');
    frame.remove();
    const main=document.querySelector('.report-content');
    main.classList.add('race-content');
    const script=document.createElement('script');
    script.src=MegaUI.portal+'reports/race.js';
    script.onerror=()=>{main.innerHTML=`<a href="${esc(original())}">Открыть Playoff Race →</a>`};
    script.onload=()=>{
      const {css,standings,analysis}=window.MegaRace;
      const style=document.createElement('style');
      style.textContent=css;
      document.head.append(style);
      main.innerHTML=`${MegaUI.archiveLabel(team)}<div class="race-standings">${standings}</div><div class="race-analysis">${analysis}</div>`;
      for(const row of main.querySelectorAll('tr[data-team]')){
        if(row.dataset.team===team)row.setAttribute('aria-current','true');
        row.querySelector('.team-cell').href=reportURL('team_scenarios.html',row.dataset.team);
      }
      const odds=MEGA.playoffProbabilities[team];
      if(odds){
        const section=main.querySelector('.conference-header[data-conf="'+odds.conference+'"]').closest('.conference-section');
        section.parentElement.prepend(section);
        const analysisBlock=main.querySelector('.conference h2[data-conf="'+odds.conference+'"]')?.closest('.conference');
        if(analysisBlock)analysisBlock.parentElement.prepend(analysisBlock);
        const selected=section.querySelector('tr[aria-current]');
        if(selected){
          selected.id='club-standing';
          // Keep the published order inside each division.
          const body=selected.parentElement;
          const division=[...body.rows].filter(row=>
            MEGA.playoffProbabilities[row.dataset.team]?.division===odds.division);
          body.prepend(...division);
          main.querySelector('.race-standings .header').insertAdjacentHTML('afterend',`<div class="my-standing">
            <a href="#club-standing">${MegaUI.logo(team)} ${esc(team)} · ${esc(odds.division)} ↓</a>
            <span>Плей-офф <b>${esc(selected.cells[4].innerText.trim())}</b></span>
            <span>Победа в дивизионе <b>${esc(selected.cells[5].innerText.trim())}</b></span>
            <a href="${reportURL('team_scenarios.html',team)}">Сценарии →</a></div>`);
        }
      }
      const tips=document.createElement('script');
      tips.src=docs+'shared/floating_tooltips.js';
      document.head.append(tips);
    };
    document.head.append(script);
    return;
  }
  const embedded=new URLSearchParams(MegaUI.context());
  if(team)embedded.set('team',team);
  if(params.has('pair'))embedded.set('pair',params.get('pair'));
  frame.src=page.offline?MegaUI.portal+'reports/'+name+'?'+embedded:original();
})();
