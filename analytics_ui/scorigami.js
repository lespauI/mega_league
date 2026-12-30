const editionOf = game => game.edition ?? 27;

function scoreHistory(games,includePlayoffs=false) {
  const scores = new Map();
  const sorted = games.filter(g => includePlayoffs || !g.postseason)
    .sort((a,b) => editionOf(a)-editionOf(b) || a.seasonNumber-b.seasonNumber || a.weekNumber-b.weekNumber);
  for (const g of sorted) {
    const key = Math.max(g.homeScore,g.awayScore)+':'+Math.min(g.homeScore,g.awayScore);
    if (!scores.has(key)) scores.set(key,[]);
    scores.get(key).push(g);
  }
  return scores;
}

function mountScorigami(root, current, logo, initialTeam, archive, includePlayoffs=false) {
  function render(period,team) {
    const games=period==='26'?archive:period==='27'?current:archive.concat(current);
    const select=drawScores(root,games,logo,team,includePlayoffs && period!=='26');
    const picker=root.querySelector('.sc-period');
    picker.value=period;
    picker.onchange=()=>{
      selectTeam=render(picker.value,root.querySelector('.sc-club')?.value);
      root.querySelector('.sc-period').focus({preventScroll:true});
    };
    return select;
  }
  let selectTeam=render('',initialTeam);
  return team=>selectTeam(team);
}

function drawScores(root,games,logo,initialTeam,includePlayoffs) {
  root.innerHTML=`<h2>Scorigami</h2>
    <div class="sc-controls"><b></b>
    <select class="sc-period" aria-label="Версия Madden">
      <option value="">Madden 26 + 27</option><option value="26">Madden 26</option><option value="27">Madden 27</option>
    </select></div>`;
  const scores = scoreHistory(games,includePlayoffs);
  const rows = [...scores].sort((a,b) => b[1].length-a[1].length || a[0].localeCompare(b[0],'en',{numeric:true}));
  if (!rows.length) {
    root.querySelector('.sc-controls b').textContent = 'Ждём первых матчей регулярки.';
    return () => {};
  }
  const matches = rows.flatMap(([,list]) => list);
  const clubs = [...new Set(matches.flatMap(g => [g.homeTeam,g.awayTeam]))].sort();
  const xmax = Math.max(...matches.map(g => Math.max(g.homeScore,g.awayScore)));
  const ymax = Math.max(...matches.map(g => Math.min(g.homeScore,g.awayScore)));
  const label = (x,y,n) => '<text x="'+x+'" y="'+y+'">'+n+'</text>';
  const shades = ['#e1dbcd','#abd5ee','#74b5de','#4293c8','#2376b4','#125a93','#0b4071','#082344'];
  const thresholds=rows[0][1].length>12?[0,1,2,3,5,8,12,20]:[0,1,2,3,4,5,6,7];
  let grid = '';
  for (let x=0;x<=xmax;x++) {
    if (x%5===0) grid+=label(35+x*10,16,x);
    for (let y=0;y<=Math.min(x,ymax);y++) {
      if (x===y && y%5===0) grid+=label(12,35+y*10,y);
      const key=x+':'+y, list=scores.get(key);
      const box='<rect x="'+(30+x*10)+'" y="'+(30+y*10)+'" width="9" height="9"';
      if (!list) {grid+=box+' fill="'+shades[0]+'"/>'; continue;}
      const fill=shades[thresholds.findLastIndex(n=>list.length>=n)];
      grid+=box+' data-score="'+key+'" fill="'+fill+'"><title>'+key+' · игр: '+list.length+'</title></rect>';
    }
  }
  root.querySelector('.sc-controls b').textContent=`Матчей — ${matches.length} · Разных счетов — ${rows.length}`;
  root.querySelector('.sc-controls').insertAdjacentHTML('beforeend','<select class="sc-club" aria-label="Команда в Scorigami"><option value="">Вся лига</option></select>');
  root.insertAdjacentHTML('beforeend',`<div class="sc-layout"><div><div class="sc-key">Матчей ${shades.map((color,i)=>`<span style="--shade:${color}">${thresholds[i]}${i===shades.length-1?'+':thresholds[i+1]>thresholds[i]+1?'–'+(thresholds[i+1]-1):''}</span>`).join('')}</div>
    <svg viewBox="0 0 ${xmax*10+44} ${ymax*10+44}" role="img" aria-label="По горизонтали больший счёт, по вертикали меньший">${grid}</svg>
    <div class="sc-note">По горизонтали — больший счёт, по вертикали — меньший. Чем темнее клетка, тем чаще встречался счёт. ${includePlayoffs?'В Madden 27 учитываем и плей-офф. Форсы исключены.':'Только регулярка, без форсов и симуляций.'}</div></div>
    <div><div class="sc-count"></div><label>Выберите счёт <select aria-label="Счёт в Scorigami"></select></label>
    <div class="sc-games" aria-live="polite"></div></div></div>`);
  const [club,score] = root.querySelectorAll('.sc-club,.sc-layout select');
  for (const name of clubs) club.add(new Option(name,name));
  const cells = [...root.querySelectorAll('[data-score]')];
  const involves = g => !club.value || g.homeTeam===club.value || g.awayTeam===club.value;
  function show() {
    for (const cell of cells) cell.classList.toggle('picked',cell.dataset.score===score.value);
    const panel=root.querySelector('.sc-games');
    panel.replaceChildren();
    const list=scores.get(score.value).slice().reverse();
    if (club.value) list.sort((a,b)=>Number(involves(b))-Number(involves(a)));
    const more=document.createElement('details');
    more.innerHTML='<summary>Ещё матчей — '+(list.length-5)+'</summary>';
    for (const [i,g] of list.entries()) {
      const row=document.createElement('div');
      row.className='sc-match';
      if (club.value && involves(g)) row.classList.add('sc-highlight');
      const date=document.createElement('small');
      date.textContent='Madden '+editionOf(g)+' · С'+g.seasonNumber+' · '+(g.round||'Неделя '+g.weekNumber);
      row.append(date);
      for (const team of [g.awayTeam,g.homeTeam]) {
        const name=document.createElement('span');
        name.innerHTML=logo(team);
        name.append(team);
        row.append(name);
      }
      const result=document.createElement('b');
      result.textContent=g.awayScore+':'+g.homeScore;
      row.lastChild.before(result);
      (i<5?panel:more).append(row);
    }
    if (list.length>5) panel.append(more);
  }
  function selectTeam(team) {
    club.value=clubs.includes(team)?team:'';
    const filtered=rows.filter(([,list])=>list.some(involves));
    const debuts=filtered.filter(([,list])=>list.some(g=>involves(g) && editionOf(g)===editionOf(list[0]) && g.seasonNumber===list[0].seasonNumber && g.weekNumber===list[0].weekNumber));
    root.querySelector('.sc-count').textContent=club.value
      ? 'Разных счетов у клуба — '+filtered.length+'. Впервые за выбранный период с его участием — '+debuts.length+'.'
      : 'Лишь по разу встретились '+rows.filter(([,list])=>list.length===1).length+' из '+rows.length+' вариантов счёта.';
    score.replaceChildren();
    for (const [key,list] of filtered) score.add(new Option(key+' × '+list.length,key));
    for (const cell of cells) cell.classList.toggle('dim',!scores.get(cell.dataset.score).some(involves));
    show();
  }
  club.onchange=()=>selectTeam(club.value);
  score.onchange=show;
  root.querySelector('svg').onclick=e=>{
    if (!e.target.dataset.score || e.target.classList.contains('dim')) return;
    score.value=e.target.dataset.score;
    show();
  };
  selectTeam(initialTeam);
  return selectTeam;
}
if (typeof module!=='undefined') module.exports={scoreHistory};
