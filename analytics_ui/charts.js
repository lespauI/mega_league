window.MegaCharts = (() => {
  const {esc, src, num, pct, delta, club, tone} = window.MegaUI;
  const svg = (width, height, title, body) => `<svg class="plot" viewBox="0 0 ${width} ${height}"
    aria-label="${esc(title)}" role="group">${body}</svg>`;
  const line = (x, y, x2, y2, attrs = 'stroke="var(--rule)"') =>
    `<path d="M${x} ${y} L${x2} ${y2}" ${attrs}/>`;
  const label = (x, y, value, size, anchor = 'middle', color = 'currentColor') =>
    `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${color}" font-weight="bold">${esc(value)}</text>`;
  const logo = (x, y, name, size) =>
    `<image href="${src(name)}" x="${x-size/2}" y="${y-size/2}" width="${size}" height="${size}"/>`;
  const mark = (team, desc, content, attributes='') => `<g role="button" tabindex="0" data-team="${esc(team)}" ${attributes}
    aria-label="${esc(desc)}"><title>${esc(desc)}</title>${content}</g>`;
  const colors = ['#124899','#00848b','#687797','#c65117','#81213e','#25714b'];

  function ranks(width, weeks, rows, selected) {
    const small = width < 460;
    const series = rows.filter(r=>r.rank!=null).map(({team, rankMovement}, i) => ({
      team, rankMovement, color:team===selected?'var(--blue)':colors[i%colors.length],
      values:weeks.map(w => w.rows.find(r => r.team === team)?.rank)
    }));
    const ticks = Array.from({length:series.length},(_,i)=>i+1);
    const step = small ? 30 : 34;
    const radius = small ? 10 : 11;
    const left = small ? 16 : 40;
    const right = width - (small ? 78 : 177);
    const x = i => weeks.length === 1 ? right : left + i * (right-left) / (weeks.length-1);
    const y = v => (small ? 46 : 62) + step * (v-1);
    const height = y(rows.length) + radius + 9;
    let grid = '', paths = '', labels = '';
    weeks.forEach((week, i) => {
      grid += label(x(i), 18, (small ? 'Н' : 'Неделя ') + (week.weekIndex + 1), small ? 13 : 16)
        + line(x(i), 29, x(i), y(ticks.length)+radius+3);
    });
    ticks.forEach(t => {
      if (!small) grid += label(12, y(t)+5, t, 16);
      grid += line(left-radius-5, y(t), right+radius+4, y(t));
    });
    for (const {team, rankMovement, values, color} of series.reverse()) {
      let dots = '';
      values.forEach((rank, i) => {
        if (!Number.isFinite(rank)) return;
        const u=x(i), v=y(rank);
        if (Number.isFinite(values[i-1])) {
          const mid=(x(i-1)+u)/2, prev=y(values[i-1]);
          const d=`M${x(i-1)} ${prev} C${mid} ${prev} ${mid} ${v} ${u} ${v}`;
          paths += `<path d="${d}" stroke="var(--paper)" stroke-width="5"/>
            <path d="${d}" stroke="${color}" stroke-width="${team===selected?4:2}" opacity="${team===selected?1:.55}"/>`;
        }
        dots += `<circle cx="${u}" cy="${v}" r="${radius}" fill="${team===selected?color:'var(--paper)'}" stroke="${color}" stroke-width="1.6"/>`
          + label(u, v+4, rank, 12, 'middle', team===selected?'white':color);
      });
      const end = y(values.at(-1));
      dots += logo(right+26, end, team, 24);
      if (!small) dots += label(right+43, end+5, team, 14, 'start');
      const change = rankMovement ? delta(rankMovement,0) : '—';
      dots += label(width-3, end+(small?5:6), change, 14, 'end',
        tone(rankMovement) === 'up' ? 'var(--blue)' : rankMovement ? 'var(--red)' : '#777');
      labels += mark(team, team + ' · места по неделям ' + values.join(' → '), dots);
    }
    rows.slice(ticks.length).forEach(({team, excludedForceWinGames},i)=>{
      const v=y(ticks.length+i+1);
      const note='Вне рейтинга'+(excludedForceWinGames?' · '+excludedForceWinGames+' FW':'');
      labels+=mark(team,team+' · '+note,logo(16,v,team,24)+label(36,v+5,team,14,'start')
        +label(width-3,v+5,note,13,'end','var(--muted)'));
    });
    return svg(width, height, 'Места в рейтинге силы по неделям', grid + '<g fill="none">' + paths + '</g>' + labels);
  }

  // Prefer points on the same win-rate line. Reserve the captions before
  // placing any team and keep a wider search for tied records early in a season.
  const offsets = [];
  for(let dy=-120;dy<=120;dy+=4)for(let dx=-120;dx<=120;dx+=4){
    offsets.push([dx,dy,dx*dx+dy*dy*1.6]);
  }
  offsets.sort((a,b)=>a[2]-b[2]);

  function scatter(width, rows, selected, {xLabel,yLabel,zones,xScale,yScale,predict,desc}) {
    const small=width<650;
    const size=small?30:Math.min(48,Math.round(width/20)), font=small?11:16;
    const x1=small?54:78, x2=width-size/2-5, y1=small?64:76, y2=y1+(small?410:Math.max(442,width*.43));
    const X=xScale.range([x1,x2]), Y=yScale.range([y2,y1]);
    const mean=k=>rows.reduce((s,r)=>s+r[k],0)/rows.length;
    const mx=X(mean('x')), my=Y(mean('y'));
    let grid=label(x1,19,yLabel+' ↑',font,'start')+label(x2,19,xLabel+' →',font,'end');
    for(const tick of Y.ticks(5)){
      grid+=line(x1,Y(tick),x2,Y(tick))+label(x1-size/2-5,Y(tick)+4,Y.tickFormat(5)(tick),font,'end');
    }
    const count=small?5:10;
    for(const tick of X.ticks(count)){
      grid+=line(X(tick),y1-size/2,X(tick),y2+size/2)+label(X(tick),y2+size/2+21,X.tickFormat(count)(tick),font);
    }
    const mid='stroke="#726e64" stroke-width="1.6" stroke-dasharray="6 6"';
    grid+=line(mx,y1-size/2,mx,y2+size/2,mid)+line(x1,my,x2,my,mid);
    const used=[];
    const zoneFont=Math.min(39,width*.034,(Math.min(mx-x1,x2-mx)-5)/9);
    const outside=small || zoneFont<20 || Math.min(my-y1,y2-my)<180;
    for(const [i,text] of zones.entries()){
      const left=i%2===0;
      const cx=left?(x1+mx)/2:(mx+x2)/2;
      const cy=i<2?y1+(my-y1)*.31:y2-(y2-my)*.31;
      const f=outside?Math.min(22,width/23):zoneFont;
      const u=outside?(left?width*.26:width*.76):cx;
      const v=outside?(i<2?37:y2+size/2+46):cy;
      grid+=`<text class="quad-zone" x="${u}" y="${v+f*.34}" font-size="${f}" text-anchor="middle">${text}</text>`;
      if(!outside)used.push([u,v,Math.min(text.length*f*.28,(left?mx-x1:x2-mx)/2),f*.52]);
    }
    if(predict){
      const [min,max]=X.domain(), [low,high]=Y.domain();
      const slope=(predict(max)-predict(min))/(max-min);
      const breaks=slope?[low,high].map(n=>min+(n-predict(min))/slope).filter(v=>min<v&&v<max):[];
      const points=[min,...breaks,max].sort((a,b)=>a-b).map(v=>X(v)+','+Y(Math.min(high,Math.max(low,predict(v)))));
      grid+=`<polyline points="${points.join(' ')}" fill="none" stroke="#142b41" stroke-width="${small?2:3}"/>`;
    }
    let lines='',marks='',highlight='';
    for(const r of rows){
      const diff=r.favor, x=X(r.x), y=Y(r.y);
      const free=(u,v)=>u>=x1&&u<=x2&&v>=y1&&v<=y2&&
        used.every(([a,b,w,h])=>Math.abs(u-a)>=w+size/2+2||Math.abs(v-b)>=h+size/2+2);
      let pos;
      for(const [i,j] of offsets){
        const u=x+i,v=y+j;
        if(free(u,v)){pos=[u,v];break}
      }
      if(!pos){
        let best=Infinity;
        for(let v=y1;v<=y2;v+=5)for(let u=x1;u<=x2;u+=5){
          const d=(u-x)**2+(v-y)**2;
          if(d<best&&free(u,v)){pos=[u,v];best=d}
        }
      }
      const [u,v]=pos||[x,y];
      used.push([u,v,size/2,size/2]);
      const distance=Math.max(Math.abs(u-x),Math.abs(v-y));
      if(distance>size/2+2){
        const trim=size/2/distance, endX=u-(u-x)*trim, endY=v-(v-y)*trim;
        const leader=line(x,y,endX,endY,'stroke="var(--paper)" stroke-width="3"')+
          line(x,y,endX,endY,'stroke="#53606b" stroke-width="1.3"')+
          `<circle cx="${x}" cy="${y}" r="2.7" stroke="var(--paper)" fill="#152c42"/>`;
        if(selected===r.team)highlight=leader;
        else lines+=leader;
      }
      const fill=diff>0?'#d4e7f5':diff<0?'#f9d6d0':'var(--track)';
      const border=diff>0?'#84b7da':diff<0?'#e49c92':'var(--rule)';
      marks+=mark(r.team,r.team+' · '+desc(r),
        `<rect x="${u-size/2}" y="${v-size/2}" width="${size}" height="${size}" rx="6" fill="${fill}" stroke="${border}"/>`+
        logo(u,v,r.team,size-4),`aria-pressed="${selected===r.team}" data-club="${esc(club(r.team).code)}"`);
    }
    return svg(width,y2+size/2+(outside?65:34),yLabel+' и '+xLabel,grid+lines+marks+'<g pointer-events="none">'+highlight+'</g>');
  }

  // The team profile runs without D3.
  function scale(min,max,step,format=String){
    let start,end;
    const project=v=>start+(v-min)/(max-min)*(end-start);
    project.range=([a,b])=>{start=a;end=b;return project};
    project.domain=()=>[min,max];
    project.tickFormat=()=>format;
    project.ticks=()=>{
      const ticks=[];
      for(let v=Math.ceil(min/step)*step;v<=max;v+=step)ticks.push(v);
      return ticks;
    };
    return project;
  }

  function quadrant(width,team,axis='overallScore'){
    const elo=axis==='elo',trend=elo?'eloTrend':'scoreTrend';
    const model=MEGA.gm.models[elo?'eloTrend':'overallScoreTrend'];
    const rows=MEGA.gm.rows.filter(r=>[r[axis],r.record.winPct,r[trend].differencePp].every(Number.isFinite))
      .sort((a,b)=>b[trend].differencePp-a[trend].differencePp);
    if(!rows.length || !Number.isFinite(model?.slope) || !Number.isFinite(model?.intercept))
      return '<p>Для сравнения пока недостаточно данных.</p>';
    const small=width<650, step=elo?(small?60:30):(small?10:5);
    const values=rows.map(r=>r[axis]);
    const min=Math.floor(Math.min(...values)/step)*step-(small?0:step/2);
    const max=Math.max(min+step,Math.ceil(Math.max(...values)/step)*step+(small?0:step/2));
    const plot=scatter(width,rows.map(r=>({team:r.team,x:r[axis],y:r.record.winPct,favor:r[trend].differencePp})),team,{
      xLabel:elo?'Стартовый Elo':'Сила состава',yLabel:'Победы, %',
      zones:elo?['Открытие сезона','Держат марку','В поисках игры','Ниже ожиданий']:
        ['Тащат на скилле','Всё по плану','Идёт перестройка','Вопросы к GM'],
      xScale:scale(min,max,step),yScale:scale(0,1,.25,v=>pct(v,0)),
      predict:v=>v*model.slope+model.intercept,
      desc:r=>`${num(r.x)} · ${pct(r.y)} · ${delta(r.favor)} п. п.`
    });
    const r=rows.find(r=>r.team===team);
    const extremes=[rows[0],rows.at(-1)].map(a=>
      `${esc(a.team)} <b class="${tone(a[trend].differencePp)}">${delta(a[trend].differencePp)} п. п.</b>`);
    return `<div class="quad">
      <h2>${elo?'Кто опережает стартовый Elo?':'Кто тащит состав, <span>а кого тащит состав?</span>'}</h2>
      <p>Самые большие отклонения от тренда — ${extremes.join(' и ')}.</p>
      <div class="quad-key"><span>Выше тренда</span><span>Ниже тренда</span><span>Тренд лиги</span><span>Средние по лиге</span></div>
      ${plot}
      <div class="quad-result" aria-live="polite">${r?`<b>${esc(team)}　${MegaUI.record(r.record)}</b>
        <span>${elo?'Elo':'Состав'} <b>${num(r[axis])}</b></span><span>Победы <b>${pct(r.record.winPct)}</b></span>
        <span>По тренду <b>${num(r[trend].expectedWinPct)}%</b></span>
        <span>Разница <b class="${tone(r[trend].differencePp)}">${delta(r[trend].differencePp)} п. п.</b></span>`:
        team?esc(team)+' · Недостаточно данных':'Выберите логотип команды'}</div>
      <small>Выберите логотип для сравнения. Линии от сдвинутых логотипов ведут к точным позициям команд.</small>
    </div>`;
  }

  function fullWeek(index){
    const period=MEGA.weeklyHistory.find(w=>w.weekIndex===index)?.period;
    return period?.complete===true && period.scheduledGames>0 && period.completedGames===period.scheduledGames;
  }
  function conferences(power, index, width, team) {
    const history = power.history.filter(w=>w.weekIndex<=index).slice(-4).map(week => {
      const counts = {AFC:0, NFC:0};
      const rows = [...week.rows].sort((a,b)=>(a.rank??Infinity)-(b.rank??Infinity))
        .map(r=>({...r, rank:r.rank==null?null:++counts[r.conference]}));
      return {...week, rows};
    });
    const current = history.at(-1).rows.map(r=>{
      const previous = fullWeek(index) && fullWeek(index-1) && history.at(-1).weekIndex===index
        && history.at(-2)?.weekIndex===index-1 && history.at(-2).rows.find(p=>p.team===r.team);
      return {...r, rankMovement:previous && previous.rank!=null && r.rank!=null ? previous.rank-r.rank : null};
    });
    const order=current.find(r=>r.team===team)?.conference==='NFC'?['NFC','AFC']:['AFC','NFC'];
    const charts = '<div class="conferences">' + order.map(conf =>
        `<div><h3 data-conf="${conf}">${conf}</h3>${ranks(width >= 880 ? (width-32)/2 : width,history,current.filter(r=>r.conference===conf),team)}</div>`
      ).join('') + '</div>'
    return {current, charts};
  }
  return {...window.MegaCharts,conferences,scatter,quadrant,fullWeek};
})();
