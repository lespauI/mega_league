(() => {
  const {main, run, options, codeName} = Magazine;
  const {logo, club, select, num, delta, tone, esc} = MegaUI;
  const {points, weights, edition} = window.rosterHistory;
  const labels = {off_pass:'Пас', off_run:'Вынос', def_coverage:'Прикрытие', pass_rush:'Пас-раш', run_defense:'Против выноса'};
  const traits = ['Normal','Star','Superstar','X-Factor'];
  const last = points.at(-1), first = points[0];
  const period = p => 'Сезон '+p.season+' · '+(p.week ?
    'Неделя '+p.week+(p.week===9?' · Середина регулярки':p.week===18 && p.games===p.played?' · Конец регулярки':'') :
    'Предсезонка после драфта');
  const date = p => p.date.split('-').reverse().join('.');
  let absolute = new URLSearchParams(location.search).get('scale')==='absolute';
  const scoreOf = row => absolute ? row.absolute : row.score;
  const rankOf = row => absolute ? row.absoluteRank : row.rank;
  const change = (a,b,code) => +(scoreOf(b.teams[code])-scoreOf(a.teams[code])).toFixed(1);
  const large = 2;
  let compare = '', sort = 'gain', selected, current, keepPoint;

  // Compare only the players actually selected by the scoring model.
  function positionDetail(before, after) {
    if (before.raw === after.raw) return 'Своя оценка прежняя. Изменились показатели лиги.';
    const positions = [...new Set([...Object.keys(before.groups),...Object.keys(after.groups)])];
    const diff = key => (after.groups[key]?.value || 0) - (before.groups[key]?.value || 0);
    const pos = positions.sort((a,b)=>Math.abs(diff(b))-Math.abs(diff(a)))[0];
    const a = before.groups[pos]?.players || {}, b = after.groups[pos]?.players || {};
    const names = (from,to) => Object.keys(from).filter(id=>!to[id])
      .map(id=>esc(from[id][0])+' ('+from[id][1]+')').join(', ');
    const out = names(a,b), added = names(b,a);
    const notes = [];
    if (out || added) notes.push((out || 'нет игрока')+' → '+(added || 'нет игрока'));
    const shared = Object.keys(b).filter(id=>a[id] && (b[id][3]!==a[id][3] || b[id][4]!==a[id][4]));
    const impact = id => Math.abs(b[id][3]*b[id][4]-a[id][3]*a[id][4]);
    if (shared.length) {
      const id = shared.sort((x,y)=>impact(y)-impact(x))[0];
      const [name,ovr,dev,value,share] = b[id], old = a[id];
      const details = [];
      if (share!==old[4]) details.push('доля '+num(old[4]*100,0)+'% → '+num(share*100,0)+'%');
      if (dev!==old[2]) details.push(traits[old[2]]+' → '+traits[dev]);
      if (ovr!==old[1]) details.push('OVR '+old[1]+' → '+ovr);
      if (!details.length) details.push('оценка '+num(old[3])+' → '+num(value));
      notes.push(esc(name)+' · '+details.join(', '));
    }
    const league = !absolute && (after.raw-before.raw)*(after.score-before.score)<0;
    return (league?'На фоне лиги динамика обратная. ':'')+
      '<b>'+pos+'</b> · '+(notes.join('. ') || 'изменение оценки группы');
  }

  function showPoint(i) {
    selected = i;
    const p = points[i], prev = points[i-1], row = p.teams[current];
    const prior = prev?.teams[current];
    const amount = prev ? change(prev,p,current) : 0;
    const same = prior && amount===0 && Object.keys(weights).every(k=>scoreOf(row.units[k])===scoreOf(prior.units[k]));
    const title = prev ? `<span class="${tone(amount)}">${delta(amount)}</span> к прошлой точке` : 'Первый доступный срез';
    const note = !prev ? 'Сравнение начнётся со следующей точки.' :
      same ? 'Оценки пяти групп остались прежними.' :
      `Вклад групп с ${date(prev)} · в баллах общего рейтинга`;
    const units = Object.entries(weights).map(([k,w])=>{
      const a = prior?.units[k], b = row.units[k];
      const gain = a ? (scoreOf(b)-scoreOf(a))*w : 0;
      const text = a && !same && Math.abs(gain)>=.005 ? positionDetail(a,b) : '';
      return {gain, text, label:labels[k], html:`<div><div class="factor"><b>${labels[k]}</b>
        <strong class="${tone(gain)}">${a && !same ? delta(gain,2) : num(scoreOf(b))}</strong></div>
        ${text ? `<p>${text}</p>` : ''}</div>`};
    }).sort((a,b)=>Math.abs(b.gain)-Math.abs(a.gain));
    const status = p.games && p.played<p.games ? ' · '+p.played+' из '+p.games+' игр' : '';
    const tip = document.querySelector('#jump-tip');
    const driver = units.find(u=>u.gain*amount>0);
    tip.hidden = true;
    if (driver && Math.abs(amount)>=large) {
      tip.innerHTML = `<b>${delta(amount)} · ${driver.label} ${delta(driver.gain,2)}</b><div>${driver.text}</div>`;
    } else tip.replaceChildren();
    document.querySelectorAll('#timeline [data-point]').forEach(g=>{
      g.setAttribute('aria-pressed',+g.dataset.point===i);
    });
    document.querySelector('#explanation').innerHTML = `<div class="caption">
      <div><b>${period(p)}</b><small>${date(p)}${status}</small></div>
      <div><b>${current} · ${num(scoreOf(row))} · № ${rankOf(row)}</b>
      ${compare?`<small>${compare} · ${num(scoreOf(p.teams[compare]))} · № ${rankOf(p.teams[compare])}</small>`:''}</div>
      <div><b>${title}</b><small>${note}</small></div></div>
      <div class="factors">${units.map(u=>u.html).join('')}</div>`;
  }

  function graph() {
    const box = document.querySelector('#timeline');
    const width = Math.max(box.clientWidth,points.length*27+32);
    const compact = width < 680, height = compact ? 242 : 300;
    const left = width<360 ? 23 : 32, step = (width-left-6)/points.length;
    const x = i => left+(i+.5)*step;
    const score = (i,c=current) => scoreOf(points[i].teams[c]);
    const values = points.flatMap((p,i)=>compare?[score(i),score(i,compare)]:[score(i)]);
    const tick = Math.max(...values)-Math.min(...values)>23 ? 10 : 5;
    const low = Math.max(0,Math.floor((Math.min(...values)-1)/tick)*tick);
    const high = Math.min(100,Math.ceil((Math.max(...values)+2)/tick)*tick);
    const y = v => 54+(height-60)*(high-v)/(high-low);
    const label = (x,y,text,cls='') => `<text x="${x}" y="${y}" class="${cls}">${text}</text>`;
    let art = '';
    for (let i=0; i<points.length;) {
      const start = i, season = points[i].season;
      while(i<points.length && points[i].season===season) i++;
      const l = left+start*step, w = (i-start)*step;
      art += `<rect x="${l}" width="${w}" height="${height+38}" fill="${season%2?'transparent':'#e9e5d9'}"/>`;
      art += label(l+w/2,20,(w<75?'С':'СЕЗОН ')+season,'season');
    }
    for (let v=low; v<=high; v+=tick) {
      art += `<path class="grid ${v===50?'mean':''}" d="M${left} ${y(v)}H${width-6}"/>`+label(14,y(v)+4,v,'scale');
    }
    for (const c of [compare,current].filter(Boolean)) {
      const peer = c!==current;
      for(let i=1;i<points.length;i++) {
        const a=points[i-1], b=points[i], d=change(a,b,c);
        const gap=a.season!==b.season || b.week-a.week>1;
        const color = peer?'peer':Math.abs(d)>=large?tone(d):'base';
        art += `<path class="trace ${color}" ${gap?'stroke-dasharray="6 6"':''}
          d="M${x(i-1)} ${y(score(i-1,c))}L${x(i)} ${y(score(i,c))}"/>`;
      }
      if(peer) art+=points.map((p,i)=>{
        const value=score(i,c), cy=y(value);
        const offset = cy<y(score(i))-49 ? -13 : 19;
        const show = (i===0 || i===points.length-1) && cy+offset<height+6 &&
          Math.abs(cy+offset-y(score(i)))>13;
        return `<circle cx="${x(i)}" cy="${cy}" r="4" fill="var(--peer)"/>`+
          (show ? label(x(i),cy+offset,num(value),'value peer') : '');
      }).join('');
    }
    points.forEach((p,i)=>{
      const d = i ? change(points[i-1],p,current) : 0;
      const big = Math.abs(d)>=large, cy=y(score(i));
      const tag = p.week ? (compact?'Н':'Нед. ')+p.week : (step<100?'Пред.':'После драфта');
      const value = num(score(i)), color = big?tone(d):'base';
      art+=`<g data-point="${i}" tabindex="0" role="button" aria-label="${period(p)}, ${value}, место ${rankOf(p.teams[current])}">
        <path class="guide" d="M${x(i)} 29V${height}"/>
        <circle class="halo" cx="${x(i)}" cy="${cy}" r="12"/>
        <circle class="dot ${color}" cx="${x(i)}" cy="${cy}" r="${big?7:5}"/>
        ${label(x(i),cy-17,value,'value '+color)}
        ${label(x(i),height+22,tag,'tag')}
        <rect x="${x(i)-step/2}" y="0" width="${step}" height="${height+38}" fill="transparent"/></g>`;
    });
    box.innerHTML=`<svg width="${width}" height="${height+38}" role="group" aria-label="Сила состава по неделям">${art}</svg>`;
    const tip = document.querySelector('#jump-tip');
    box.onpointerleave = box.onscroll = ()=>{tip.hidden=true;};
    for(const g of box.querySelectorAll('[data-point]')) {
      const activate = ()=>{
        const i = +g.dataset.point;
        if(selected!==i) showPoint(i);
        if(tip.childElementCount) {
          const center = x(i)-box.scrollLeft;
          tip.hidden=false;
          tip.style.left = (center>box.clientWidth/2 ? center-tip.offsetWidth-18 : center+18)+'px';
          const cy = y(score(i));
          const top = cy>tip.offsetHeight+55 ? cy-tip.offsetHeight-40 : cy+32;
          tip.style.top = Math.max(4,Math.min(height+30-tip.offsetHeight,top))+'px';
        }
      };
      g.onpointermove = e=>{ if(e.pointerType==='mouse') activate(); };
      g.onblur = ()=>{tip.hidden=true;};
      g.onfocus = g.onclick = activate;
      g.onkeydown = e=>{
        if(['Enter',' '].includes(e.key)) { e.preventDefault(); activate(); }
        if(e.key==='Escape') tip.hidden=true;
        if(e.key==='ArrowRight') g.nextElementSibling?.focus();
        if(e.key==='ArrowLeft') g.previousElementSibling?.focus();
      };
    }
    showPoint(selected);
    if(width>box.clientWidth) box.scrollLeft=x(selected)-box.clientWidth/2;
  }

  function table() {
    const rows = options.map(([c,name])=>({c,name,gain:change(first,last,c),rank:rankOf(last.teams[c])}));
    rows.sort((a,b)=>sort==='rank'?a.rank-b.rank:sort==='loss'?a.gain-b.gain:b.gain-a.gain);
    document.querySelector('#league').innerHTML = rows.map(({c,name,gain,rank})=>{
      const coords=points.map((p,i)=>[i*120/(points.length-1),40-scoreOf(p.teams[c])*.5].join(',')).join(' ');
      return `<a class="team-row" href="${MegaUI.route('roster',name)}${absolute?'&scale=absolute':''}" ${current===c?'aria-current="true"':''}>
        <span>${logo(name)} ${name}</span><svg viewBox="-2 -12 124 56" aria-hidden="true">
        <polyline points="${coords}" class="${tone(gain)}"/></svg>
        <span>${num(scoreOf(first.teams[c]))}</span><b>${num(scoreOf(last.teams[c]))}</b>
        <b class="${tone(gain)}">${delta(gain)}</b><span>№ ${rank}</span></a>`;
    }).join('');
  }

  function draw(name) {
    current=club(name).code;
    if(window.rosterHistory.modelVersion!==3 || last.source!==MEGA.power.snapshotId) {
      main.innerHTML='<p role="alert">Срезы состава и текущего выпуска не совпадают.</p>';
      return;
    }
    if(current===compare) compare='';
    const end=last.teams[current], gain=change(first,last,current);
    const changes=points.map((p,i)=>i?Math.abs(change(points[i-1],p,current)):0);
    selected=keepPoint ?? changes.indexOf(Math.max(...changes));
    keepPoint=undefined;
    const choices=[['','Без сравнения'],...options.filter(([c])=>c!==current)];
    main.innerHTML=`<section id="trend">
      <div class="headline"><div><small>${edition}　/　${date(first)} — ${date(last)}</small>
        <h1>Динамика состава</h1></div>
        <label>Сравнение ${select('compare','Сравнить с командой',choices,compare)}</label></div>
      <div class="scales" role="group" aria-label="Шкала силы состава">
        <button data-scale="relative" aria-pressed="${!absolute}">Относительная</button>
        <button data-scale="absolute" aria-pressed="${absolute}">Абсолютная</button>
        <span>${absolute?'Единая шкала по лиге на '+date(first)+' · Сезон '+first.season+', неделя '+first.week:
          'Сравнение с 32 командами в каждом срезе'}</span>
      </div>
      <div class="summary-row"><div>${logo(name)} <strong>${name}</strong></div>
        <div><small>Сила</small><strong>${num(scoreOf(end))}</strong></div>
        <div><small>Место</small><strong>№ ${rankOf(end)}</strong></div>
        <div><small>С первого среза</small><strong class="${tone(gain)}">${delta(gain)}</strong></div>
      </div>
      <div class="key"><b>━ ${name}</b><b id="peer"></b><span class="up">● Рост от 2</span>
      <span class="down">● Спад от 2</span><span>┄ Пропуск срезов</span></div>
      <div class="plot"><div id="timeline"></div><div id="jump-tip" aria-hidden="true" hidden></div></div>
      <div id="explanation" aria-live="polite"></div>
      <p class="hint">Наведите на точку или коснитесь её, чтобы увидеть разбор. Сначала показан самый большой скачок.</p>
      <details class="rules"><summary>Какие данные доступны и как читать график</summary>
      <p>Первый экспорт Madden 27 сохранился на 12-й неделе сезона 1. Неделя 18 — конец регулярки. Между ней и предсезонкой сезона 2 прошли плей-офф, межсезонье и драфт. Разделить их влияние по этим данным нельзя. Следующий срез — неделя 4 сезона 2.</p>
      <p>Каждый шаг — последний доступный срез недели. Даты взяты из обновлений игроков NeonSportz. Пунктир соединяет точки через пропущенные периоды. «Пред.» означает предсезонку после драфта. Данные неполной недели могут измениться.</p>
      <p>Шкала от 0 до 100, ориентир по лиге — 50. В относительном режиме каждый срез сравнивается с лигой на свою дату. В абсолютном режиме среднее и разброс для каждой группы зафиксированы по первому срезу. Места в обоих режимах считаются среди команд выбранного среза по соответствующей шкале.</p>
      <p>${Object.entries(weights).map(([k,w])=>labels[k]+' — '+num(w*100,0)+'%').join(', ')}. Все срезы пересчитаны по одной формуле. FB не влияет на оценку. В расчёте участвуют три WR, два HB и по одному игроку каждой позиции OL. Из-за округления сумма вкладов может немного отличаться от общего изменения.</p>
      <p>Для каждой группы показана позиция с наибольшим изменением до сравнения с лигой. В скобках указан OVR. Замена в расчётной группе не обязательно означает трейд. Если состав группы сохранился, показано главное изменение у игрока.</p></details>
    </section>
    <section id="clubs"><div class="headline"><h2>Все команды</h2>
      ${select('sort','Сортировка',[['gain','Сначала рост'],['loss','Сначала спад'],['rank','По месту']],sort)}</div>
      <div class="team-row headings"><span>Команда</span><span>Динамика</span><span>Старт</span><span>Сейчас</span><span>Δ</span><span>Место</span></div>
      <div id="league"></div></section>`;
    for (const button of main.querySelectorAll('[data-scale]')) {
      button.onclick=()=>{
        if (button.getAttribute('aria-pressed')==='true') return;
        keepPoint=selected;
        absolute=button.dataset.scale==='absolute';
        const url=new URL(location.href);
        url.searchParams.set('scale',button.dataset.scale);
        history.replaceState(null,'',url);
        repaint();
        main.querySelector('[data-scale][aria-pressed=true]').focus({preventScroll:true});
      };
    }
    document.querySelector('#compare').onchange=e=>{
      compare=e.target.value;
      document.querySelector('#peer').textContent=compare?'━ '+codeName(compare):'';
      graph();
    };
    document.querySelector('#sort').onchange=e=>{sort=e.target.value;table();};
    document.querySelector('#peer').textContent=compare?'━ '+codeName(compare):'';
    graph();
    table();
  }
  const repaint=run(draw);
  let width=main.clientWidth;
  new ResizeObserver(()=>{
    if(width!==main.clientWidth && document.querySelector('#timeline')) {
      width=main.clientWidth;
      graph();
    }
  }).observe(main);
})();
