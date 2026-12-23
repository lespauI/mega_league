// The column belongs to a particular issue, even after the next export.
const columns = new Map();
window.weeklyArticle = (index,team,art) =>
  columns.get(`${MEGA.weekly.seasonNumber}/${index}`)?.(index,team,art) || {};

window.weeklyArticle.hasIssue = (season,index) => columns.has(`${season}/${index}`);
window.weeklyArticle.issues = [];
window.weeklyArticle.register = issue => {
  const key=issue.season+'/'+(issue.week-1);
  if(columns.has(key))throw new Error('Выпуск уже существует: '+key);
  window.weeklyArticle.issues.push(issue);
  columns.set(key,(_,team)=>window.MegaIssue.render(issue,team));
};

columns.set('2/3', (index,team,art) => {
  const {logo, route} = MegaUI;
  const games = MEGA.allplay.rows.filter(r=>r.team==='Rams' && r.weekIndex<=index)
    .sort((a,b)=>a.weekIndex-b.weekIndex);
  if (games.length!==4 || games.some(r=>r.allPlaySampleSize!==31)) return {};
  const link = (team,week) => route('index',team)+'&week='+week+'#allplay';
  const lead = `<article class="week-column">
    <div class="lead-story">
      <b class="rubric">Разбор недели · All-Play</b>
      <h1>29 очков хватило бы против <em>20 команд из 31</em></h1>
      <a class="boxscore" href="${route('edition',team)}&week=${index}#scores">${logo('Falcons')} Falcons <strong>63 – 29</strong> Rams ${logo('Rams')}</a>
      <p>${MegaUI.teamLink('Rams')} провели свой самый результативный матч сезона. И проиграли с разницей в 34 очка. Steelers набрали на семь меньше и выиграли. Что решил календарь?</p>
      <details class="read-on"><summary>Читать разбор</summary>
      <p>Против Lions хватило 21 очка, против Texans — 24. А если оставить всем очки четвёртого тура и поменять пары? У ${MegaUI.teamLink('Steelers')} нашлось бы всего девять соперников с результатом ниже 22. Один из них как раз выпал им по календарю. Итог — 22:17 против ${MegaUI.teamLink('Chargers')}.</p>
      <p>Но у сравнения есть предел. Пять передач ${MegaUI.playerLink('555223526','Rams','Мэттью Стаффорда',index)} перехватили, а ${MegaUI.playerLink('555221555','Rams','Блейк Корум',index)} допустил фамбл. Мы не знаем, сколько очков эти шесть потерь стоили Rams. Зато знаем, что из всех соперников им досталась самая результативная команда тура — ${MegaUI.teamLink('Falcons')}.</p>
      <p>По меркам этой недели 29 очков хватало почти в двух матчах из трёх. Сыграли бы Rams так же против другой защиты? На этот вопрос All-Play ответить не может.</p>
      ${MEGA.weekly.weekIndex===index && MEGA.rooting.games.some(g=>g.id===MEGA.watch?.id&&[g.home,g.away].includes('Rams'))?
        '<a class="more" href="#watch">Сколько стоит следующая победа Rams в гонке за плей-офф? ↓</a>':''}</details>
    </div>
    <a class="cover-art" href="#cover" aria-label="Герои недели">${art}</a>
    <div class="column-chart">
      <h3>Сколько команд набрали меньше Rams?</h3>
      <p>Красным выделен четвёртый тур. Чем длиннее полоса, тем больше потенциальных побед.</p>
      ${games.map(r=>`<a href="${link('Rams',r.weekIndex)}">
        <span>${r.weekIndex+1} · ${logo(r.opponent)} ${r.opponent}</span>
        <strong>${r.teamScore}:${r.opponentScore}</strong>
        <i><i style="width:${100*r.allPlayW/31}%"></i></i>
        <b>${r.allPlayW}</b></a>`).join('')}
      <a class="column-more" href="${link('Rams',index)}">Сравнить все 32 команды в All-Play →</a>
    </div>
  </article>`;
  const {playerLink, playerURL, num} = MegaUI;
  const player=(id,team,name)=>playerLink(id,team,name,index);
  function receiving(id){
    return games.flatMap(({weekIndex})=>{
      const w=MEGA.performances[weekIndex];
      const p=w.appearances.find(x=>x.playerId===id);
      return p && Number.isFinite(w.lines[p.id].recYds)?[[`Неделя ${weekIndex+1}`,w.lines[p.id].recYds]]:[];
    });
  }
  const week=MEGA.performances[index];
  const sacks=week.appearances.filter(p=>p.team==='Browns' && week.lines[p.id].defSacks>0)
    .map(p=>[p.name.split(' ').at(-1),week.lines[p.id].defSacks]).sort((a,b)=>b[1]-a[1]);
  function bars(title,rows){
    const max=Math.max(...rows.map(r=>r[1]));
    return `<div class="brief-chart"><strong>${title}</strong>${rows.map(([label,value])=>
      `<div>${label}<i style="width:${100*value/max}%"></i><b>${num(value,value%1?1:0)}</b></div>`).join('')}</div>`;
  }
  const briefs=`<section class="briefs" aria-label="Ещё три истории недели">
    <article><b class="rubric">${logo('Eagles')} Нападение</b>
      <h2>184 ярда по земле, один по воздуху</h2>
      <p>${player('555221132','Eagles','Saquon Barkley')} вынес 184 ярда за 19 попыток. Ему же досталась единственная точная передача Eagles. Ещё один ярд.</p>
      <p>В первом туре Barkley набрал на приёме даже больше, чем на выносе. Против Broncos пасовая игра исчезла. У ${player('555222231','Eagles','Jalen Hurts')} три перехвата на десять попыток, а Eagles уступили 17:27, несмотря на два TD раннинбека.</p>
      ${bars('Ярды Barkley на приёме',receiving('555221132'))}
      <a class="more" href="${playerURL('555221132','Eagles',index)}">Все матчи Barkley →</a>
    </article>
    <article><b class="rubric">${logo('Browns')} Защита</b>
      <h2>Сэков больше, чем точных передач</h2>
      <p>${player('555221799','Ravens','Joe Fagnano')} сделал шесть точных передач. Защита Browns добралась до него девять раз. Baltimore уступил 10:32.</p>
      <p>В протоколе первым бросается в глаза ${player('555221971','Browns','Mason Graham')} с 3,5 сэка. Но даже без него у четырёх партнёров ещё 5,5. А Harrison Phillips к своим полутора добавил сейфти.</p>
      ${bars('Сэки Browns против Ravens',sacks)}
      <a class="more" href="${playerURL('555221971','Browns',index)}">Сезон Graham →</a>
    </article>
    <article><b class="rubric">${logo('Cardinals')} Находка недели</b>
      <h2>Что скрывает среднее у 171-го пика?</h2>
      <p>Шестой раунд, 11 приёмов, 190 ярдов. У ${player('555221327','Cardinals','Thurman Blackshear')} в среднем 63 ярда за игру. Но за два матча из трёх он набрал всего 73 ярда в сумме.</p>
      <p>На третьей неделе ресивер Cardinals поймал шесть передач на 117 ярдов и занёс оба своих TD. Против 49ers остался один приём на 16 ярдов. Удастся ли новичку снова стать одной из главных целей?</p>
      ${bars('Ярды на приёме в трёх играх',receiving('555221327'))}
      <a class="more" href="${route('rookies','Cardinals')}">Другие находки драфта →</a>
    </article>
  </section>`;
  return {lead,briefs};
});
