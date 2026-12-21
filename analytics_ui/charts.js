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
  const mark = (team, desc, content) => `<g role="button" tabindex="0" data-team="${esc(team)}"
    aria-label="${esc(desc)}"><title>${esc(desc)}</title>${content}</g>`;
  const colors = ['#124899','#00848b','#687797','#c65117','#81213e','#25714b'];

  function ranks(width, weeks, rows, selected) {
    const small = width < 460;
    const series = rows.map(({team, rankMovement}, i) => ({
      team, rankMovement, color:team===selected?'var(--blue)':colors[i%colors.length],
      values:weeks.map(w => w.rows.find(r => r.team === team)?.rank)
    }));
    const ticks = Array.from({length:rows.length},(_,i)=>i+1);
    const step = small ? 30 : 34;
    const radius = small ? 10 : 11;
    const left = small ? 16 : 40;
    const right = width - (small ? 78 : 177);
    const x = i => weeks.length === 1 ? right : left + i * (right-left) / (weeks.length-1);
    const y = v => (small ? 46 : 62) + step * ticks.indexOf(v);
    const height = y(ticks.at(-1)) + radius + 9;
    let grid = '', paths = '', labels = '';
    weeks.forEach((week, i) => {
      grid += label(x(i), 18, (small ? 'Н' : 'Неделя ') + (week.weekIndex + 1), small ? 13 : 16)
        + line(x(i), 29, x(i), height-6);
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
    return svg(width, height, 'Места в рейтинге силы по неделям', grid + '<g fill="none">' + paths + '</g>' + labels);
  }

  // Pre-sort candidate offsets by distance. The first free slot gets the crest,
  // the original point remains at its actual position and has a leader line.
  function scatter(width, rows, model, axis, trend, selected) {
    const small = width < 650, isElo = axis === 'elo';
    const size = small ? 30 : 42, font = small ? 12 : 16;
    const x1 = small ? 44 : 75, x2 = width - size/2 - 4, y1 = 26, y2 = small ? 355 : 420;
    const lo = isElo ? 880 : 15, hi = isElo ? 1120 : 85;
    const step = isElo ? (small ? 60 : 30) : (small ? 20 : 10);
    const values = rows.map(r => r[axis]).filter(Number.isFinite);
    const min = Math.min(lo, ...values), max = Math.max(hi, ...values);
    const X = v => x1 + (v-min)/(max-min) * (x2-x1);
    const Y = v => y2 - v*(y2-y1);
    let grid = '', lines = '', marks = '';
    for (const tick of [0,.25,.5,.75,1]) {
      grid += line(x1,Y(tick),x2,Y(tick)) + label(x1-8,Y(tick)+5,pct(tick,0),font,'end');
    }
    for (let tick=Math.ceil(min/step)*step;tick<=max;tick+=step) {
      grid += line(X(tick),y1,X(tick),y2) + label(X(tick),y2+size/2+17,tick,font);
    }
    grid += label((x1+x2)/2, y2+size/2+44, isElo ? 'Стартовый ELO' : 'Сила состава', font+1);
    if (Number.isFinite(model.slope) && Number.isFinite(model.intercept)) {
      const expected = v => Math.min(1, Math.max(0, v*model.slope+model.intercept));
      const breaks = [0,1].map(n => (n-model.intercept)/model.slope).filter(v => min<v && v<max);
      const points = [min,...breaks,max].sort((a,b)=>a-b).map(v => X(v)+','+Y(expected(v)));
      grid += `<polyline points="${points.join(' ')}" fill="none" stroke="var(--ink)" stroke-width="2.5" stroke-dasharray="9 6"/>`;
    }
    const used = [], offsets = [];
    for (let dy=-120;dy<=120;dy+=4) {
      for (let dx=-172;dx<=172;dx+=4) offsets.push([dx,dy,dx*dx+dy*dy*1.6]);
    }
    offsets.sort((a,b) => a[2]-b[2]);
    for (const r of [...rows].sort((a,b) => Math.abs(b[trend].differencePp)-Math.abs(a[trend].differencePp))) {
      const diff = r[trend].differencePp;
      if (![diff,r[axis],r.record.winPct].every(Number.isFinite)) continue;
      const x = X(r[axis]), y = Y(r.record.winPct);
      const [dx,dy] = offsets.find(([i,j]) =>
        x+i>=x1-4 && x+i<=x2 && y+j>=y1 && y+j<=y2 &&
        used.every(([u,v]) => Math.abs(u-x-i)>size+1 || Math.abs(v-y-j)>size+1)) || [0,0];
      const u=x+dx, v=y+dy, c=diff>0?'var(--blue)':diff<0?'var(--red)':'var(--muted)';
      used.push([u,v]);
      if (dx || dy) {
        const trim = (size / 2) / Math.max(Math.abs(dx), Math.abs(dy));
        const endX = u-dx*trim, endY = v-dy*trim;
        lines += line(x,y,endX,endY,'stroke="var(--paper)" stroke-width="3"')
          + line(x,y,endX,endY,`stroke="${c}" stroke-width="1.4"`)
          + `<circle cx="${x}" cy="${y}" r="2.8" stroke="var(--paper)" fill="${c}"/>`;
      }
      const fill = diff>0 ? '#c9e3f6' : diff<0 ? '#f9c9c4' : 'var(--track)';
      const border = selected === r.team ? 'stroke="var(--ink)" stroke-width="2.5"' : '';
      marks += mark(r.team,`${r.team} · ${num(r[axis])} · ${pct(r.record.winPct)} · ${delta(diff)} п. п.`,
        `<rect x="${u-size/2}" y="${v-size/2}" width="${size}" height="${size}" rx="4" fill="${fill}" ${border}/>`
        + logo(u,v,r.team,size-4));
    }
    return svg(width,y2+size/2+50,'Доля побед и ожидаемая доля побед',grid+marks+'<g pointer-events="none">'+lines+'</g>');
  }

  function fullWeek(index){
    const period=MEGA.weeklyHistory.find(w=>w.weekIndex===index)?.period;
    return period?.complete===true && period.scheduledGames>0 && period.completedGames===period.scheduledGames;
  }
  function conferences(power, index, width, team) {
    const history = power.history.filter(w=>w.weekIndex<=index).slice(-4).map(week => {
      const counts = {AFC:0, NFC:0};
      const rows = [...week.rows].sort((a,b)=>a.rank-b.rank)
        .map(r=>({...r, rank:++counts[r.conference]}));
      return {...week, rows};
    });
    const current = history.at(-1).rows.map(r=>{
      const previous = fullWeek(index) && fullWeek(index-1) && history.at(-1).weekIndex===index
        && history.at(-2)?.weekIndex===index-1 && history.at(-2).rows.find(p=>p.team===r.team);
      return {...r, rankMovement:previous ? previous.rank-r.rank : null};
    });
    const charts = '<div class="conferences">' + ['AFC','NFC'].map(conf =>
        `<div><h3 data-conf="${conf}">${conf}</h3>${ranks(width >= 880 ? (width-32)/2 : width,history,current.filter(r=>r.conference===conf),team)}</div>`
      ).join('') + '</div>'
    return {current, charts};
  }
  return {conferences,scatter,fullWeek};
})();
