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
  const audioRoot=new URL('audio/',document.currentScript.src);
  // Match editorial text before escaping. Shared cities need a nickname.
  const teamNames={
    '49ers':'Сан-Франциско|Форти Найнерс|Найнерс',
    Bears:'Чикаго|Беарс|Бэрс',
    Bengals:'Цинциннати|Бенгалс|Бенгалз',
    Bills:'Баффало|Биллс',
    Broncos:'Денвер(?:а|у|е|ом)?|Бронкос',
    Browns:'Кливленд(?:а|у|е|ом)?|Браунс',
    Buccaneers:'Тамп(?:а|ы|у|е|ой)|Бакс|Бакканирс|Баканерс',
    Cardinals:'Аризон(?:а|ы|у|е|ой)|Кардиналс',
    Chargers:'Чарджерс',
    Chiefs:'Канзас-Сити|Чифс',
    Colts:'Индианаполис(?:а|у|е|ом)?|Кольтс',
    Commanders:'Вашингтон(?:а|у|е|ом)?|Коммандерс',
    Cowboys:'Даллас(?:а|у|е|ом)?|Каубойс|Ковбойс',
    Dolphins:'Майами|Долфинс',
    Eagles:'Филадельфи[яию]|Филадельфией|Иглз|Иглс',
    Falcons:'Атлант(?:а|ы|у|е|ой)|Фэлконс|Фалконс',
    Giants:'Джайентс|Джайантс',
    Jaguars:'Джексонвилл(?:а|у|е|ом)?|Джагуарс',
    Jets:'Джетс',
    Lions:'Детройт(?:а|у|е|ом)?|Лайонс',
    Packers:'Грин-Бе[йяюе]|Грин-Беем|Пэкерс|Пекерс',
    Panthers:'Каролин(?:а|ы|у|е|ой)|Пантерс',
    Patriots:'Новая Англия|Новой Англии|Новую Англию|Пэтриотс|Патриотс',
    Raiders:'Лас-Вегас(?:а|у|е|ом)?|Рэйдерс|Рейдерс',
    Rams:'Рэмс|Рамс',
    Ravens:'Балтимор(?:а|у|е|ом)?|Рэйвенс|Рейвенс',
    Saints:'Новый Орлеан|Нового Орлеана|Новому Орлеану|Новом Орлеане|Новым Орлеаном|Сэйнтс|Сейнтс',
    Seahawks:'Сиэтл(?:а|у|е|ом)?|Сихокс',
    Steelers:'Питтсбург(?:а|у|е|ом)?|Стилерс',
    Texans:'Хьюстон(?:а|у|е|ом)?|Тексанс',
    Titans:'Теннесси|Тайтенс|Тайтанс',
    Vikings:'Миннесот(?:а|ы|у|е|ой)|Вайкингс'
  };
  const names=Object.keys(teamNames);
  const pattern=names.map(t=>'('+t+'|'+teamNames[t]+')').join('|');
  const mention=new RegExp(String.raw`(?<![\p{L}\d-])(«?)(?:${pattern})(?![\p{L}\d-])`,'gu');
  function storyCopy(marked){
    const seen=new Set([marked]);
    return text=>{
      let html='',end=0;
      for(const match of text.matchAll(mention)){
        const team=names[match.slice(2).findIndex(Boolean)];
        if(!club(team))continue;
        html+=esc(text.slice(end,match.index));
        end=match.index+match[0].length;
        if(match[1] && text[end]==='»')end++;
        const label=esc(text.slice(match.index,end));
        html+=`<a class="mw-club" href="${esc(route('index',team))}">${label}${seen.has(team)?'':logo(team)}</a>`;
        seen.add(team);
      }
      return html+esc(text.slice(end));
    };
  }
  const link=a=>`<a class="more" href="${esc(a.href)}">${esc(a.linkLabel)} →</a>`;
  function cover({coverTeams,coverCaption,coverStat,split,chart}){
    if(chart.visual==='qb-impact' && coverTeams.length>1){
      return `<div class="mw-cover mw-defenses" style="--defenses:${coverTeams.length}"><b>${esc(coverCaption)}</b>${coverTeams.map(team=>{
        const i=chart.rows.findIndex(r=>r.team===team);
        return `<button data-defense="${i}" style="--club:${club(team).primary}" aria-label="Смотреть матчи ${esc(team)}">
          <small>№ ${chart.rows[i].rank??i+1}</small>${logo(team)}<span>${esc(team)}</span><strong>${MegaUI.num(chart.rows[i].value,1)}</strong></button>`;
      }).join('')}<small>Выберите команду, чтобы увидеть матчи ↓</small></div>`;
    }
    if(chart.visual==='qb-impact'){
      return `<div class="mw-cover mw-defense" style="--club:${club(chart.team).primary}">
        ${logo(chart.team)}<span>${esc(chart.team)} · Passer Rating</span>
        <strong>${esc(coverStat)}</strong><b>${esc(coverCaption)}</b></div>`;
    }
    if(!split && coverTeams.length===3){
      return `<div class="mw-cover mw-trio"><div>${coverTeams.map(t=>
        `<span style="--club:${club(t).primary}">${logo(t)}${esc(t)}</span>`).join('')}</div>
        <strong>${esc(coverStat)}</strong><b>${esc(coverCaption)}</b></div>`;
    }
    const part=s=>`<div><b>${esc(s.label)}</b><strong>${esc(s.value)}</strong><small>${esc(s.caption)}</small></div>`;
    const body=split?part(split[0])+logo(coverTeams[0])+part(split[1]):
      `<div>${coverTeams.map(logo).join('')}<strong>${esc(coverStat)}</strong></div>`;
    return `<div class="mw-cover ${split?'mw-split':''}" style="--club:${club(coverTeams[0]).primary}">${body}<b>${esc(coverCaption)}</b></div>`;
  }
  function yardField(rows,split){
    const max=Math.max(100,...split.map(r=>Math.ceil(r.value/10)*10));
    const min=Math.min(0,...split.map(r=>r.value));
    const height=rows.length*72+60, x=y=>45+(y-min)*490/(max-min);
    const lines=Array.from({length:max/10+1},(_,i)=>`<line x1="${x(i*10)}" y1="0" x2="${x(i*10)}" y2="${height}" stroke="#fff" opacity=".21"/><text class="mark" x="${x(i*10)}" y="23" text-anchor="middle" font-size="17">${i*10}</text>`).join('');
    const dots=rows.map(({label,value},i)=>{
      const cy=87+i*72, end=x(value), color=i===0?'#ffd35b':'#fcf9ed';
      return `<line x1="${x(0)}" y1="${cy}" x2="${end}" y2="${cy}" stroke="${color}" stroke-width="2" stroke-dasharray="6 5" opacity="${value<0?0:1}"/><circle cx="${end}" cy="${cy}" r="8" fill="${color}" stroke="#35214b" stroke-width="3"/><text class="yd" x="${end+14}" y="${cy+9}" text-anchor="start" style="fill:${color}">${value<0?'−'+Math.abs(value):value}</text><text x="${x(0)}" y="${cy-22}" text-anchor="start" font-size="22">${esc(label)}</text>`
    }).join('');
    return `<svg class="mw-pitch" viewBox="0 0 610 ${height}" role="img" aria-label="${rows.map(r=>esc(r.label)+' '+r.value).join(', ')}"><rect width="610" height="${height}" fill="${club(rows[0].team).primary}"/>${lines}<path d="M0 33H610 M0 ${height-16}H610" stroke="white" opacity=".45" stroke-width="6" stroke-dasharray="1 4"/>${dots}</svg>`;
  }
  function kickRows(rows,team,all){
    const pair=rows.find(r=>r.team===team),other=rows.find(r=>r.team===pair.opponent);
    const marks=(m,n)=>'<span class="shots" role="img" aria-label="'+m+' из '+n+'" title="'+m+' из '+n+'">'+(n?'<i></i>'.repeat(m)+'<i class="miss">×</i>'.repeat(n-m):'—')+'</span>';
    const list=(all?rows:[pair,other]).map(r=>'<div class="krow '+(r===pair?'sel':'')+'"><span>'+logo(r.team)+esc(r.team)+'</span>'+marks(r.fg,r.fa)+marks(r.xp,r.xa)+'<strong>'+r.value+'</strong></div>').join('');
    const score=(label,x,y)=>'<div><div class="kick-caption">'+label+'</div><strong>'+x+' : '+y+'</strong></div>';
    return list+'<div class="kick-score" aria-live="polite">'+(score(club(pair.team).code+' — '+club(other.team).code,pair.score,other.score)+score('Кикеры',pair.value,other.value)+score('Без FG и XP',pair.score-pair.value,other.score-other.value))+'</div>';
  }
  function qbPanel(row){
    const fmt=v=>MegaUI.num(v,1);
    const pos=v=>100*v/(475/3);
    return `<div class="mw-qb-score">${logo(row.team)} ${esc(row.team)} <b>${row.value>0?'+':''}${fmt(row.value)}</b></div>
      <div class="mw-qb-key"><span>С остальными</span><span>В матче</span></div>
      ${row.games.map(g=>`<a class="mw-qb-line" href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(g.gameId)}">
        ${logo(g.team)}<span>${esc(g.label)} <small>· нед. ${g.week}</small></span><b>${fmt(g.baseline)}</b><b>${fmt(g.value)}</b>
        <i style="--base:${pos(g.baseline)}%;--actual:${pos(g.value)}%"></i></a>`).join('')}`;
  }
  function chart(c,index,team){
    const rows=c.rows||[];
    const n=v=>v.toLocaleString('ru-RU',{maximumFractionDigits:2});
    const label=r=>(r.team?logo(r.team):'')+esc(r.label);
    let content;
    if(c.visual==='qb-impact'){
      content=`<label class="mw-qb-pick">Защита <select data-qb="${esc(JSON.stringify(rows))}">
        ${rows.map((r,i)=>`<option value="${i}" ${r.team===c.team?'selected':''}>${r.rank??i+1}. ${esc(r.team)}</option>`).join('')}
        </select></label><div class="mw-qb" aria-live="polite">${qbPanel(rows.find(r=>r.team===c.team))}</div>`;
    }else if(c.visual==='calendar'){
      const weeks=Array.from({length:index+1},(_,i)=>i+1);
      content=`<div class="mw-calendar"><table><thead><tr><th>Тур</th>${weeks.map(w=>`<th>${w}</th>`).join('')}</tr></thead>
        <tbody>${c.teams.map(t=>`<tr><th>${logo(t)}${esc(t)}</th>${weeks.map(w=>{
          const g=rows.find(r=>r.week===w && r.team===t);
          if(!g)return '<td>—</td>';
          const title=esc(t+' '+g.teamScore+':'+g.opponentScore+' '+g.opponent);
          return `<td><a title="${title}" aria-label="${title}" href="https://neonsportz.com/leagues/MEGA/games/${encodeURIComponent(g.gameId)}">
            ${logo(g.opponent)}<b class="${Math.abs(g.value)<=3?'tight':''}">${g.value>0?'+':''}${g.value}</b></a></td>`;
        }).join('')}</tr>`).join('')}</tbody></table></div>`;
    }else if(c.visual==='backfield'){
      const item=r=>`<div class="mw-backs">
        <h4>${logo(r.team)}${esc(r.team)}<small>${r.players.length===1?'Один HB':'Матчей вместе · '+r.shared}</small></h4>
        ${r.players.map(p=>`<a href="${MegaUI.playerURL(p.id,r.team,index)}">
          <span>${esc(p.label)}</span><b>${p.count}</b><b>${p.yards}</b><b>${n(Math.round(10*p.yards/p.count)/10)}</b></a>`).join('')}
        <div class="mw-split-line" aria-hidden="true">${r.players.map(p=>`<i style="width:${100*p.count/r.total}%"></i>`).join('')}</div>
      </div>`;
      const panel=list=>{
        const teams=c.teams||[c.team];
        const shown=teams.map(team=>list.find(r=>r.team===team)).filter(Boolean);
        const rest=list.filter(r=>!teams.includes(r.team));
        return shown.map(item).join('')+(rest.length?
          `<details class="mw-rest"><summary>Остальные команды · ${rest.length}</summary>${rest.map(item).join('')}</details>`:'');
      };
      const recent=c.recent.length>0;
      content=(recent?`<label class="mw-qb-pick">Период<select data-backs><option>С начала сезона</option><option>Недели ${index}–${index+1}</option></select></label>`:'')+
        `<div class="mw-back-key"><span>Раннинбек</span><span>Выносы</span><span>Ярды</span><span>Я/В</span></div>
        <div data-pairs>${panel(rows)}</div>${recent?`<div data-pairs hidden>${panel(c.recent)}</div>`:''}`;
    }else if(c.visual==='touches'){
      const item=r=>`<a class="mw-load" href="${MegaUI.playerURL(r.id,r.team,index)}">
        ${logo(r.team)}<span>${esc(r.label)}<small>${r.count} из ${r.total}</small></span>
        <i style="--pct:${r.value}%"></i><b>${n(Math.round(r.value*10)/10)}%</b></a>`;
      content=rows.slice(0,3).map(item).join('')+(rows.length>3?
        `<details class="mw-rest"><summary>Вся лига · ${rows.length}</summary>${rows.slice(3).map(item).join('')}</details>`:'');
    }else if(c.visual==='non-qb'){
      const passers=[...new Set(rows.map(r=>r.id))].sort((a,b)=>rows.filter(r=>r.id===b).length-rows.filter(r=>r.id===a).length);
      const weeks=Array.from({length:index+1},(_,i)=>i+1);
      content=`<div class="mw-passes"><table><thead><tr><th>Игрок</th>${weeks.map(w=>`<th>${w}</th>`).join('')}</tr></thead>
        <tbody>${passers.map(id=>{
          const games=rows.filter(r=>r.id===id),p=games.at(-1);
          return `<tr><th><a href="${MegaUI.playerURL(id,p.team,index)}">${logo(p.team)}<span>${esc(p.label)}<small>${esc(p.position)} · ${esc(p.team)}</small></span></a></th>${weeks.map(w=>{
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

      const options=rows.map(r=>r.team).sort().map(t=>`<option ${t===c.team?'selected':''}>${esc(t)}</option>`);
      content=`<label>Выбрать команду <select data-kickers="${esc(JSON.stringify(rows))}">${options.join('')}</select></label>
        <div class="krow kick-head"><span>Команда</span><span>FG · 3 очка</span><span>XP · 1 очко</span><span>Итог</span></div>
        <div class="kick-list">${kickRows(rows,c.team,false)}</div>
        <p><b style="color:var(--blue)">●</b> Забит　<em>×</em> Не забит　— Нет попыток<br>${esc(c.note)}</p>
        <button data-kick-all aria-expanded="false">Показать все команды (${rows.length}) ↓</button>`;
    }else if(c.visual==='jerseys'){
      const shirt=r=>{
        const player=MEGA.performances[index].appearances.find(p=>p.team===r.team && p.name===r.label);
        const {primary:fill,secondary:trim}=club(r.team);
        const last=r.label.replace(/ III$/,'').split(' ').at(-1);
        const shape=`<svg viewBox="0 0 72 69" aria-hidden="true"><path fill="${fill}" d="M25 4Q36 15 47 4L61 10 71 29 57 36 53 29V64H19V29L15 36 1 29 11 10Z"/><path fill="none" stroke="${trim}" stroke-width="3" d="M25 5Q36 18 47 5 M4 24L16 30 M68 24L56 30 M5 20L17 26 M67 20L55 26"/><text x="36" y="49" text-anchor="middle" fill="white" font-family="Oswald,Arial" font-weight="800" font-size="26">${r.value}</text></svg>${esc(last)}`;
        return player?`<a href="${MegaUI.playerURL(player.playerId,r.team,index)}" title="${esc(r.label)}" aria-label="${esc(r.label)} · № ${r.value}">${shape}</a>`:`<span>${shape}</span>`;
      };
      content=[...new Set(rows.map(r=>r.team))].map(team=>`<div class="mw-shirts">${logo(team)}${rows.filter(r=>r.team===team).sort((a,b)=>a.value-b.value).map(shirt).join('')}</div>`).join('');
    }else if(c.visual==='field'){
      const split=rows.flatMap(r=>r.parts||[r]);
      if(split.length>rows.length){
        const scale=rows.concat(split);
        content=`<div>${yardField(rows,scale)}</div><div hidden>${yardField(split,scale)}</div><button data-yard-split aria-expanded="false">Показать игроков отдельно ↓</button>`;
      }else{
        const max=Math.max(1,...rows.map(r=>r.value));
        content=`<div class="mw-field">${rows.map(r=>`<p>${label(r)} = <b>${n(r.value)}</b><i style="left:${100*r.value/max}%"></i></p>`).join('')}</div>`;
      }
    }else if(c.visual==='trend'){
      const values=rows.map(r=>r.value);
      const min=Math.min(0,...values), range=Math.max(0,...values)-min||1;
      const x=i=>52+381*i/(rows.length-1), y=v=>151-104*(v-min)/range;
      content=`<svg class="mw-trend" viewBox="0 0 485 235" role="img" aria-label="${esc(rows.map(r=>r.label+' '+n(r.value)).join(', '))}">
        ${[0,.5,1].map(f=>`<path d="M22 ${y(min+range*f)}H469" stroke="var(--rule)" stroke-dasharray="3 4"/>`).join("")}<polyline points="${rows.map((r,i)=>x(i)+','+y(r.value)).join(' ')}" fill="none" stroke="var(--blue)" stroke-width="4"/>
        ${rows.map((r,i)=>`<g text-anchor="middle"><circle cx="${x(i)}" cy="${y(r.value)}" r="7" stroke="var(--paper)" stroke-width="2" fill="${i===rows.length-1?'var(--red)':'var(--blue)'}"/>
          <text x="${x(i)}" y="${y(r.value)-13}" class="point" font-weight="bold">${n(r.value)}</text>
          ${r.team?`<image href="${MegaUI.src(r.team)}" x="${x(i)-22}" y="167" width="44" height="37"/>`:''}
          <text x="${x(i)}" y="223" font-size="15">${esc(r.label)}</text></g>`).join('')}</svg>`;
    }else if(c.visual==='table'){
      content=rows.map(r=>`<div class="mw-row"><span>${label(r)}</span><b>${n(r.value)}</b></div>`).join('');
    }else throw new Error('Неизвестный вид графика: '+c.visual);
    const title=`<h3>${c.visual==='field'&&rows.some(r=>r.parts)?logo(rows[0].team):''}${esc(c.title)}</h3>`;
    if(c.visual==='kicks')return title+content;
    if(['field','jerseys'].includes(c.visual))return title+content+`<p>${esc(c.note)}</p>`;
    return `${title}<small>${esc(c.period)} · ${esc(c.unit)}</small>${content}<p>${esc(c.note)}</p>`;
  }
  function contents(stories,withPrices){
    const sections=[['cover','Герои недели'],['scores','Результаты'],['power','Power Rankings']];
    if(withPrices)sections.push(['prices','Цена победы']);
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
    const stories=briefs.slice(0,briefs[2]?.featured?3:rubrics.length);
    const withPrices=(window.weeklyArticle.proof || index===MEGA.weekly?.weekIndex) && MEGA.rooting.games.length>0;
    const story=marked=>issue.teamMarks?storyCopy(marked):esc;
    const copies=new Map([a,...briefs].map(b=>[b,story()]));
    const heading=(b,tag)=>`<b class="rubric">${esc(b.rubric)}</b><${tag}>${copies.get(b)(b.title)}</${tag}>`;
    const paragraphs=(b,lines=b.paragraphs)=>lines.map(p=>`<p>${copies.get(b)(p)}</p>`).join('');
    const lead=`<article class="week-column"><div class="lead-story">${heading(a,'h1')}${paragraphs(a,a.paragraphs.slice(0,2))}
      ${a.paragraphs.length>2?`<details class="read-on"><summary>${esc(a.more||'Читать дальше')}</summary>${paragraphs(a,a.paragraphs.slice(2))}${link(a)}</details>`:link(a)}</div>
      ${a.twitchClip?`<div data-replay="${esc(a.twitchClip)}">${cover(a)}</div>`:cover(a)}${contents(stories,withPrices)}<div class="column-chart mw-visual">${chart(a.chart,index,team)}</div></article>`;
    const figures=`<aside class="mw-numbers"><b class="rubric">Цифры недели</b>${numbers.map(r=>`<div>${logo(r.team)}<strong>${esc(r.value)}</strong><span>${story(r.team)(r.caption)}</span></div>`).join('')}</aside>`;
    const section=(b,i)=>`<article id="column-${i}"><div>${heading(b,'h2')}
      ${b.quote?`<a class="mw-quote" href="home.html?week=${b.previousWeek-1}#story">Выпуск № ${b.previousWeek} ↗<br>«${esc(b.quote)}»</a>`:''}
      ${paragraphs(b)}${b.verdict?`<p class="mw-verdict">${copies.get(b)(b.verdict)}</p>`:''}${link(b)}</div>
      <div class="brief-chart mw-visual">${chart(b.chart,index,team)}</div></article>`;
    const extras=briefs.slice(stories.length);
    const extra=extras.map((b,i)=>b.chart?section(b,stories.length+i):
      `<article class="mw-short"><div>${heading(b,'h2')}${paragraphs(b)}${link(b)}</div></article>`).join('');
    const radio=issue.radio?`<details class="mw-radio">
      <summary><svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M3 16v-4a9 9 0 0 1 18 0v4"/><rect x="3" y="12" width="5" height="9" rx="2"/><rect x="16" y="12" width="5" height="9" rx="2"/>
      </svg>MEGA Radio · ${esc(issue.radio.duration)}</summary>
      <audio controls preload="none" aria-label="MEGA Radio · неделя ${week}" src="${esc(new URL(issue.radio.file,audioRoot).href)}"></audio>
    </details>`:'';
    return {lead,figures,briefs:`<section class="briefs mw-columns">${stories.map(section).join('')}${extra?`<section class="mw-wire"><h2>Коротко о неделе</h2>${extra}</section>`:''}${radio}</section>`};
  }
  document.addEventListener('toggle',({target})=>{
    if(target.matches('.mw-radio') && !target.open)target.querySelector('audio').pause();
    if(!target.matches('.read-on'))return;
    const panel=target.closest('.week-column')?.querySelector('[data-replay]');
    if(!panel)return;
    panel.querySelector('figure')?.remove();
    if(!target.open)return;
    const clip=encodeURIComponent(panel.dataset.replay);
    const replay=document.createElement('figure');
    replay.innerHTML=`<a href="https://www.twitch.tv/hvosst/clip/${clip}" target="_blank" rel="noopener">▶ Повтор розыгрыша на Twitch · hvosst ↗</a>`;
    panel.append(replay);
    if(location.hostname && replay.clientWidth>=400){
      const player=document.createElement('iframe');
      player.title='Повтор розыгрыша на Twitch';
      player.allowFullscreen=true;
      player.src=`https://clips.twitch.tv/embed?clip=${clip}&parent=${location.hostname}&autoplay=false`;
      replay.append(player);
    }
  },true);
  document.addEventListener('click',({target})=>{
    if(target.matches('[data-kick-all]'))return updateKicks(target,target.getAttribute('aria-expanded')!=='true');
    if(!target.matches('[data-yard-split]'))return;
    const expanded=target.getAttribute('aria-expanded')!=='true';
    const split=target.previousElementSibling;
    split.hidden=!expanded;
    split.previousElementSibling.hidden=expanded;
    target.setAttribute('aria-expanded',String(expanded));
    target.textContent=expanded?'Свернуть разбивку ↑':'Показать игроков отдельно ↓';
  });
  document.addEventListener('click',({target})=>{
    const button=target.closest('[data-defense]');
    if(!button)return;
    const select=button.closest('.week-column').querySelector('[data-qb]');
    select.value=button.dataset.defense;
    select.dispatchEvent(new Event('change',{bubbles:true}));
    select.focus({preventScroll:true});
    select.closest('.mw-visual').scrollIntoView({block:'center'});
  });
  function updateKicks(target,all){
    const panel=target.closest('.mw-visual'), select=panel.querySelector('[data-kickers]');
    const rows=JSON.parse(select.dataset.kickers), button=panel.querySelector('[data-kick-all]');
    panel.querySelector('.kick-list').innerHTML=kickRows(rows,select.value,all);
    button.textContent=all?'Вернуться к матчу ↑':`Показать все команды (${rows.length}) ↓`;
    button.setAttribute('aria-expanded',all);
  }
  document.addEventListener('change',({target})=>{
    if(target.matches('[data-backs]')){
      target.closest('.mw-visual').querySelectorAll('[data-pairs]').forEach((el,i)=>el.hidden=i!==target.selectedIndex);
    }
    if(target.matches('[data-qb]')){
      target.closest('.mw-visual').querySelector('.mw-qb').innerHTML=qbPanel(JSON.parse(target.dataset.qb)[target.value]);
    }
    if(target.matches('[data-kickers]'))updateKicks(target,false);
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
