// Reviewed issues store their text and chart values with the issue. Only live panels
// below the newspaper read the current schedule and postseason simulations.
function editionRubrics(briefs=[]){
  const names=['Мадден меня ебёт','А что, так можно было?'];
  if(briefs[2]?.rubric==='Переобуваемся')names.push('Переобуваемся');
  return names;
}
if(typeof module!=='undefined')module.exports=editionRubrics;
else window.MegaIssue = (() => {
  const {esc,logo,route,club}=MegaUI;
  const heading=(a,tag)=>`<b class="rubric">${esc(a.rubric)}</b><${tag}>${esc(a.title)}</${tag}>`;
  const paragraphs=lines=>lines.map(p=>`<p>${esc(p)}</p>`).join('');
  const link=a=>`<a class="more" href="${esc(a.href)}">${esc(a.linkLabel)} →</a>`;
  function cover({coverTeams,coverCaption,coverStat,split}){
    const part=s=>`<div><b>${esc(s.label)}</b><strong>${esc(s.value)}</strong><small>${esc(s.caption)}</small></div>`;
    const body=split?part(split[0])+logo(coverTeams[0])+part(split[1]):
      `<div>${coverTeams.map(logo).join('')}<strong>${esc(coverStat)}</strong></div>`;
    return `<div class="mw-cover ${split?'mw-split':''}" style="--club:${club(coverTeams[0]).primary}">${body}<b>${esc(coverCaption)}</b></div>`;
  }
  function chart(c,index,team){
    const rows=c.rows||[];
    const n=v=>v.toLocaleString('ru-RU',{maximumFractionDigits:2});
    const label=r=>(r.team?logo(r.team):'')+esc(r.label);
    let content;
    if(c.visual==='non-qb'){
      const passers=[...new Set(rows.map(r=>r.id))];
      const weeks=Array.from({length:index+1},(_,i)=>i+1);
      content=`<div class="mw-passes"><table><thead><tr><th>Игрок</th>${weeks.map(w=>`<th>${w}</th>`).join('')}</tr></thead>
        <tbody>${passers.map(id=>{
          const games=rows.filter(r=>r.id===id),p=games.at(-1);
          return `<tr><th><a href="${MegaUI.playerURL(id,p.team,index)}">${logo(p.team)}${esc(p.label)}</a></th>${weeks.map(w=>{
            const r=games.find(g=>g.week===w);
            return `<td>${r?`<a href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(r.gameId)}">${'●'.repeat(r.complete)}${'×'.repeat(r.attempts-r.complete)}<small>${r.value} ярд.</small></a>`:'—'}</td>`;
          }).join('')}</tr>`;
        }).join('')}</tbody></table></div>`;
    }else if(c.visual==='allplay'){
      const opponents=rows.filter(r=>r.team!==c.team).sort((a,b)=>a.value-b.value);
      const points=rows.find(r=>r.team===c.team).value;
      const wins=opponents.filter(r=>r.value<points).length;
      content=`<div class="mw-grid">${opponents.map(r=>`<a href="${route('index',r.team)}&week=${index}#allplay"
        title="${esc(r.team)} · ${r.value}" aria-label="${esc(r.team)} · ${r.value}" class="${r.value>points?'over':r.value===points?'tie':''}">${logo(r.team)}${r.value}</a>`).join('')}</div>
        <b>${esc(c.team)} · ${points} очк. · Ниже — ${wins} из ${opponents.length} соперников</b>`;
    }else if(c.visual==='kicks'){
      const marks=(made,attempts)=>`<span aria-label="${made} из ${attempts}" title="${made} из ${attempts}">${attempts?'●'.repeat(made)+'<em>'+'×'.repeat(attempts-made)+'</em>':'—'}</span>`;
      const games=rows.filter(r=>r.team<r.opponent);
      const selected=games.find(r=>[r.team,r.opponent].includes(c.team))||games[0];
      const row=r=>`<div class="mw-kick"><b>${logo(r.team)}${esc(r.team)}</b>${marks(r.fg,r.fa)}${marks(r.xp,r.xa)}<strong>${r.value}</strong></div>`;
      content=`<select aria-label="Матч недели для сравнения кикеров" data-kickers>${games.map((r,i)=>`<option value="${i}" ${r===selected?'selected':''}>${esc(r.team)} — ${esc(r.opponent)}</option>`).join('')}<option value="all">Все матчи</option></select>
        <div class="mw-kick"><b>Клуб</b><span>FG · 3</span><span>XP · 1</span><b>Итог</b></div>${games.map((r,i)=>{
          const o=rows.find(x=>x.team===r.opponent);
          return `<div data-pair-index="${i}" ${r===selected?'':'hidden'}>${row(r)}${row(o)}
            <p>Счёт ${r.score}:${o.score} · Без FG и XP — ${r.score-r.value}:${o.score-o.value}</p></div>`;
        }).join('')}`;
    }else if(c.visual==='jerseys'){
      content=`<div class="mw-shirts">${rows.map(r=>`<span><b style="background:${club(r.team).primary}">${r.value}</b>${label(r)}</span>`).join('')}</div>`;
    }else if(c.visual==='field'){
      const split=rows.flatMap(r=>r.parts||[r]);
      const values=[...rows,...split].map(r=>r.value), min=Math.min(...values,0), max=Math.max(...values,100);
      const draw=items=>`<div class="mw-field">${items.map(r=>`<p>${label(r)}<span class="mw-yard" style="left:${100*(r.value-min)/(max-min)}%"><b>${n(r.value)}</b></span></p>`).join('')}</div>`;
      content=draw(rows);
      if(split.length>rows.length)content+=`<div hidden>${draw(split)}</div><button data-yard-split aria-expanded="false">Показать игроков отдельно ↓</button>`;
    }else if(c.visual==='trend'){
      const values=rows.map(r=>r.value);
      const min=Math.min(0,...values), range=Math.max(0,...values)-min||1;
      const x=i=>50+380*i/(rows.length-1), y=v=>145-110*(v-min)/range;
      content=`<svg viewBox="0 0 480 210" role="img" aria-label="${esc(rows.map(r=>r.label+' '+n(r.value)).join(', '))}">
        <path d="M22 145H458" stroke="var(--rule)"/><polyline points="${rows.map((r,i)=>x(i)+','+y(r.value)).join(' ')}" fill="none" stroke="var(--blue)" stroke-width="4"/>
        ${rows.map((r,i)=>`<g text-anchor="middle"><circle cx="${x(i)}" cy="${y(r.value)}" r="7" fill="${i===rows.length-1?'var(--red)':'var(--blue)'}"/>
          <text x="${x(i)}" y="${y(r.value)-13}" font-size="21" font-weight="bold">${n(r.value)}</text>
          ${r.team?`<image href="${MegaUI.src(r.team)}" x="${x(i)-18}" y="151" width="36" height="32"/>`:''}
          <text x="${x(i)}" y="201" font-size="15">${esc(r.label)}</text></g>`).join('')}</svg>`;
    }else{
      content=rows.map(r=>`<div class="mw-row"><span>${label(r)}</span><b>${n(r.value)}</b></div>`).join('');
    }
    return `<h3>${esc(c.title)}</h3><small>${esc(c.period)} · ${esc(c.unit)}</small>${content}<p>${esc(c.note)}</p>`;
  }
  function contents(stories,withPrices){
    const sections=[['cover','Герои недели'],['power','Power Rankings']];
    if(withPrices)sections.push(['prices','Цена победы']);
    sections.push(['scores','Результаты']);
    const href=id=>esc(location.href.split('#')[0]+'#'+id);
    return `<nav class="mw-links" aria-labelledby="mw-today">
      <b class="mw-label" id="mw-today">Сегодня в номере</b>
      <div class="mw-stories">${stories.map((b,i)=>{
        const team=b.teaserTeam||b.chart.team;
        return `<a href="${href('column-'+i)}">
          ${team?logo(team):`<span class="mw-folio">0${i+1}</span>`}
          <strong>${esc(b.teaser||b.title)}</strong></a>`;
      }).join('')}</div>
      <div class="mw-index"><b class="mw-label">В цифрах</b>${sections.map(([id,t])=>`<a href="${href(id)}">${t}</a>`).join('')}</div>
    </nav>`;
  }
  function render(issue,team){
    const {lead:a,briefs,numbers,week}=issue;
    const index=week-1;
    const rubrics=editionRubrics(briefs);
    const stories=briefs.slice(0,rubrics.length);
    const withPrices=index===MEGA.weekly.weekIndex && MEGA.rooting.games.length>0;
    const lead=`<article class="week-column"><div class="lead-story">${heading(a,'h1')}${paragraphs(a.paragraphs.slice(0,2))}
      ${a.paragraphs.length>2?`<details class="read-on"><summary>${esc(a.more||'Читать дальше')}</summary>${paragraphs(a.paragraphs.slice(2))}${link(a)}</details>`:link(a)}</div>
      ${cover(a)}${contents(stories,withPrices)}<div class="column-chart mw-visual">${chart(a.chart,index,team)}</div></article>`;
    const figures=`<aside class="mw-numbers"><b class="rubric">Цифры недели</b>${numbers.map(r=>`<div>${logo(r.team)}<strong>${esc(r.value)}</strong><span>${esc(r.caption)}</span></div>`).join('')}</aside>`;
    const section=(b,i)=>`<article id="column-${i}"><div>${heading(b,'h2')}
      ${b.quote?`<a class="mw-quote" href="home.html?week=${b.previousWeek-1}#story">Выпуск № ${b.previousWeek} ↗<br>«${esc(b.quote)}»</a>`:''}
      ${paragraphs(b.paragraphs)}${b.verdict?`<p class="mw-verdict">${esc(b.verdict)}</p>`:''}${link(b)}</div>
      <div class="brief-chart mw-visual">${chart(b.chart,index,team)}</div></article>`;
    const extras=briefs.slice(rubrics.length);
    const extra=extras.map((b,i)=>b.chart?section(b,rubrics.length+i):
      `<article class="mw-short"><div>${heading(b,'h2')}${paragraphs(b.paragraphs)}${link(b)}</div></article>`).join('');
    return {lead,figures,briefs:`<section class="briefs mw-columns">${stories.map(section).join('')}${extra?`<section class="mw-wire"><h2>Коротко о неделе</h2>${extra}</section>`:''}</section>`};
  }
  document.addEventListener('click',({target})=>{
    if(!target.matches('[data-yard-split]'))return;
    const expanded=target.getAttribute('aria-expanded')!=='true';
    const split=target.previousElementSibling;
    split.hidden=!expanded;
    split.previousElementSibling.hidden=expanded;
    target.setAttribute('aria-expanded',String(expanded));
    target.textContent=expanded?'Свернуть разбивку ↑':'Показать игроков отдельно ↓';
  });
  document.addEventListener('change',({target})=>{
    if(!target.matches('[data-kickers]'))return;
    for(const node of target.closest('.mw-visual').querySelectorAll('[data-pair-index]'))
      node.hidden=target.value!=='all'&&node.dataset.pairIndex!==target.value;
  });
  function prices(){
    const games=MEGA.rooting.games;
    if(!games.length)return '';
    const week=Math.min(...games.map(g=>g.weekIndex));
    const chance=r=>!r?.reliable?'—':r.playoffProbability>0 && r.playoffProbability<.001?'&lt;0,1%':MegaUI.pct(r.playoffProbability);
    const row=(g,name,win,loss)=>`<span>${logo(name)}${esc(name)}</span><b>${chance(g.outcomes[win].teams[name])}</b><b>${chance(g.outcomes[loss].teams[name])}</b>`;
    return `<section id="prices"><h2>Цена победы · неделя ${week+1}</h2>
      <p>Шанс выйти в плей-офф при победе и при поражении. Прочерк означает, что для оценки мало симуляций.</p>
      <div class="mw-results">${games.filter(g=>g.weekIndex===week).map(g=>`<a class="mw-price" href="${route('playoffs',g.home)}&game=${g.id}#odds">
        <small>Матч ↗</small><small>Победа</small><small>Поражение</small>
        ${row(g,g.home,'H','A')}${row(g,g.away,'A','H')}</a>`).join('')}</div></section>`;
  }
  function results(index){
    const games=new Map();
    for(const g of MEGA.allplay.rows){
      if(g.weekIndex===index&&g.gameId&&Number.isFinite(g.teamScore)&&Number.isFinite(g.opponentScore))
        games.set(g.gameId,g);
    }
    return `<section id="scores"><h2>Результаты · неделя ${index+1}</h2><div class="mw-results">${[...games.values()].map(g=>`<a href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(g.gameId)}"><span>${logo(g.team)}${esc(g.team)}</span><strong>${g.teamScore}–${g.opponentScore}${g.forceWin?' FW':''}</strong><span>${esc(g.opponent)}${logo(g.opponent)}</span></a>`).join('')}</div></section>`;
  }
  return {render,contents,editionRubrics,prices,results};
})();
