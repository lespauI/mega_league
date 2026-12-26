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
  const steelers = MEGA.allplay.rows.find(r=>r.team==='Steelers' && r.weekIndex===index);
  if (games.length!==4 || games.some(r=>!(r.allPlaySampleSize>0)) || !steelers?.allPlaySampleSize) return {};
  const rams = games[3];
  const link = (team,week) => route('index',team)+'&week='+week+'#allplay';
  const lead = `<article class="week-column">
    <div class="lead-story">
      <b class="rubric">Разбор недели · All-Play</b>
      <h1>29 очков принесли бы Rams <em>${rams.allPlayW} побед из ${rams.allPlaySampleSize}</em></h1>
      <a class="boxscore" href="${route('edition',team)}&week=${index}#scores">${logo('Falcons')} Falcons <strong>63 – 29</strong> Rams ${logo('Rams')}</a>
      <p>${MegaUI.teamLink('Rams')} провели свой самый результативный матч сезона. И проиграли с разницей в 34 очка. Steelers набрали на семь меньше и выиграли. Что решил календарь?</p>
      <details class="read-on"><summary>Читать разбор</summary>
      <p>Против Детройта хватило 21 очка, против Хьюстона — 24. А если оставить всем очки четвёртого тура и поменять пары? У ${MegaUI.teamLink('Steelers')} нашлось бы всего ${steelers.allPlayW} соперников с результатом ниже 22. Один из них как раз выпал им по календарю. Итог — 22:17 против ${MegaUI.teamLink('Chargers')}.</p>
      <p>Но у сравнения есть предел. Пять передач ${MegaUI.playerLink('555223526','Rams','Мэттью Стаффорда',index)} перехватили, а ${MegaUI.playerLink('555221555','Rams','Блейк Корум',index)} допустил фамбл. Мы не знаем, сколько очков эти шесть потерь стоили Rams. Зато знаем, что из всех соперников им досталась самая результативная команда тура — ${MegaUI.teamLink('Falcons')}.</p>
      <p>По меркам этой недели 29 очков хватало почти в двух матчах из трёх. Сыграли бы Rams так же против другой защиты? На этот вопрос All-Play ответить не может.</p>
      ${MEGA.weekly.weekIndex===index && MEGA.rooting.games.some(g=>g.id===MEGA.watch?.id&&[g.home,g.away].includes('Rams'))?
        '<a class="more" href="#watch">Сколько стоит следующая победа Rams в гонке за плей-офф? ↓</a>':''}</details>
    </div>
    <a class="cover-art" href="#cover" aria-label="Герои недели">${art}</a>
    <div class="column-chart">
      <h3>Сколько команд набрали меньше Rams?</h3>
      <p>Красным выделен четвёртый тур. Длина полосы показывает долю соперников, набравших меньше очков.</p>
      ${games.map(r=>`<a href="${link('Rams',r.weekIndex)}">
        <span>${r.weekIndex+1} · ${logo(r.opponent)} ${r.opponent}</span>
        <strong>${r.teamScore}:${r.opponentScore}</strong>
        <i><i style="width:${100*r.allPlayW/r.allPlaySampleSize}%"></i></i>
        <b>${r.allPlayW}/${r.allPlaySampleSize}</b></a>`).join('')}
      <a class="column-more" href="${link('Rams',index)}">Сравнить команды в All-Play →</a>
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
      <p>${player('555221132','Eagles','Сейкуон Баркли')} вынес 184 ярда за 19 попыток. Ему же досталась единственная точная передача Eagles. Ещё один ярд.</p>
      <p>В первом туре Баркли набрал на приёме даже больше, чем на выносе. Против Денвера пасовая игра исчезла. У ${player('555222231','Eagles','Джейлена Хёртса')} три перехвата на десять попыток, а Eagles уступили 17:27, несмотря на два TD раннинбека.</p>
      ${bars('Ярды Barkley на приёме',receiving('555221132'))}
      <a class="more" href="${playerURL('555221132','Eagles',index)}">Все матчи Баркли →</a>
    </article>
    <article><b class="rubric">${logo('Browns')} Защита</b>
      <h2>Сэков больше, чем точных передач</h2>
      <p>${player('555221799','Ravens','Джо Фаньяно')} сделал шесть точных передач. Защита Кливленда уложила его на газон девять раз. Балтимор проиграл 10:32.</p>
      <p>Больше всех сэков сделал ${player('555221971','Browns','Мейсон Грэм')} — 3,5. Ещё 5,5 набрали четверо его партнёров. Харрисон Филлипс к своим полутора сэкам добавил сейфти.</p>
      ${bars('Сэки Browns против Ravens',sacks)}
      <a class="more" href="${playerURL('555221971','Browns',index)}">Сезон Грэма →</a>
    </article>
    <article><b class="rubric">${logo('Cardinals')} Находка недели</b>
      <h2>Что скрывает среднее у 171-го пика?</h2>
      <p>Шестой раунд, 11 приёмов, 190 ярдов. У ${player('555221327','Cardinals','Тёрмана Блэкшира')} в среднем 63 ярда за игру. Но за два матча из трёх он набрал всего 73 ярда в сумме.</p>
      <p>На третьей неделе ресивер Cardinals поймал шесть передач на 117 ярдов и занёс оба своих TD. Против Сан-Франциско — один приём на 16 ярдов. Удастся ли новичку снова стать одной из главных целей?</p>
      ${bars('Ярды на приёме в трёх играх',receiving('555221327'))}
      <a class="more" href="${route('rookies','Cardinals')}">Другие находки драфта →</a>
    </article>
  </section>`;
  return {lead,briefs};
});

window.weeklyArticle.register({
  "season": 2,
  "week": 5,
  "snapshotId": "9356c3311f598a20",
  "radio": { "file": "s2-w5.mp3", "duration": "3:06" },
  "lead": {
    "rubric": "Raiders 37–7 Bengals · Брэндон Айюк",
    "title": "Ресивер Айюк против квотербека Айюка",
    "twitchClip": "CredulousInterestingPepperoniThunBeast-w5DwAulVniDIScGR",
    "paragraphs": [
      "Открываешь статистику Raiders на приёме. У Брэндона Айюка четыре пойманных паса, 54 ярда и тачдаун. Переключаешься на пасовую — опять Айюк, опять 54 ярда и тачдаун.",
      "В первой строчке ему понадобились четыре приёма. Во второй он управился за один бросок. А вот кому достался мяч, в таблице пасующих не написано.",
      "Заглянем к ресиверам. У Дариуса Слейтона три приёма на 108 ярдов. Все три закончились тачдаунами. Самый длинный — ровно на 54 ярда. Мог этот пас бросить Фернандо Мендоса? У основного квотербека Raiders самый длинный комплит за весь матч — 44 ярда. Других пасующих, кроме Мендосы и Айюка, у Лас-Вегаса не было.",
      "С адресатом разобрались. А знаете, что в этом пасе действительно необычно для Raiders? Его бросил ресивер. Обычно эту работу у них поручают тайт-энду.",
      "Брок Бауэрс бросал в каждом из первых четырёх матчей. Против Майами он дважды попал в своих на 52 ярда в сумме. Сам Бауэрс в тот день поймал всего один пас на два ярда.",
      "За 73 матча первых пяти недель мы насчитали всего девять пасов от игроков, которые в заявке не числятся квотербеками. Шесть попыток у Бауэрса, одна у Айюка. Вся остальная лига бросила ещё два паса.",
      "А у самого Айюка теперь есть полный комплект. Против Майами он дважды занёс на выносе. Против Цинциннати поймал тачдаун и бросил ещё один. Куда его ставить в следующий раз?"
    ],
    "linkLabel": "Открыть протокол Raiders — Bengals",
    "href": "https://neonsportz.com/leagues/MEGA/games/45554643",
    "chart": {
      "visual": "non-qb",
      "title": "Кто ещё бросает мяч?",
      "unit": "пасы",
      "period": "Недели 1–5",
      "note": "Столбцы — недели. ● точный пас, × неточный. Нажми на попытки, чтобы открыть матч.",
      "rows": [
        {
          "week": 1,
          "gameId": "45554580",
          "team": "49ers",
          "id": "555222713",
          "label": "Christian McCaffrey",
          "position": "HB",
          "attempts": 1,
          "complete": 1,
          "value": 0
        },
        {
          "week": 1,
          "gameId": "45554574",
          "team": "Saints",
          "id": "555223472",
          "label": "Callum Church",
          "position": "WR",
          "attempts": 1,
          "complete": 1,
          "value": 6
        },
        {
          "week": 1,
          "gameId": "45554576",
          "team": "Raiders",
          "id": "555221266",
          "label": "Brock Bowers",
          "position": "TE",
          "attempts": 2,
          "complete": 2,
          "value": 52
        },
        {
          "week": 2,
          "gameId": "45554597",
          "team": "Raiders",
          "id": "555221266",
          "label": "Brock Bowers",
          "position": "TE",
          "attempts": 1,
          "complete": 0,
          "value": 0
        },
        {
          "week": 3,
          "gameId": "45554612",
          "team": "Raiders",
          "id": "555221266",
          "label": "Brock Bowers",
          "position": "TE",
          "attempts": 2,
          "complete": 1,
          "value": 25
        },
        {
          "week": 4,
          "gameId": "45554633",
          "team": "Raiders",
          "id": "555221266",
          "label": "Brock Bowers",
          "position": "TE",
          "attempts": 1,
          "complete": 0,
          "value": 0
        },
        {
          "week": 5,
          "gameId": "45554643",
          "team": "Raiders",
          "id": "555221017",
          "label": "Brandon Aiyuk",
          "position": "WR",
          "attempts": 1,
          "complete": 1,
          "value": 54
        }
      ]
    },
    "coverTeams": [
      "Raiders"
    ],
    "coverCaption": "Brandon Aiyuk · WR / QB",
    "more": "Кому Айюк бросил тачдаун?",
    "split": [
      {
        "label": "Ярды на приёме",
        "value": 54,
        "caption": "4 приёма · 1 TD"
      },
      {
        "label": "Ярды пасом",
        "value": 54,
        "caption": "1 попытка · 1 TD"
      }
    ],
    "editorial": {
      "mechanism": "dual-role",
      "heroes": "Brandon Aiyuk",
      "conclusion": "54 ярда и TD в каждой из двух ролей."
    }
  },
  "briefs": [
    {
      "rubric": "Мадден меня ебёт",
      "title": "На 46 ярдов больше. Откуда минус 16 на табло?",
      "paragraphs": [
        "Commanders обошли Giants и по ярдам пасом, и по ярдам на выносе. Даже по перехватам впереди — два против одного. На табло — 21:37.",
        "За первые четыре матча Джейден Дэниелс отдал ровно сто пасов. Свои поймали 64. Против Giants из 30 передач дошли всего 13. И ведь ни одного дропа у принимающих Commanders.",
        "А у сейфти Giants Тайлера Нубина — четыре сбитых паса. Ещё только один игрок за весь сезон сбил столько передач за матч."
      ],
      "verdict": "Жалобу принимаем. Нубина вызываем как свидетеля. Хотя с четырьмя сбитыми пасами он уже скорее подозреваемый.",
      "href": "https://neonsportz.com/leagues/MEGA/games/45554638",
      "linkLabel": "Открыть протокол Commanders — Giants",
      "chart": {
        "visual": "field",
        "title": "Ярды нападения",
        "period": "Сезон 2 · неделя 5",
        "unit": "ярды",
        "note": "Пас с учётом потерь на сэках плюс вынос. Три сэка стоили Вашингтону 28 ярдов.",
        "rows": [
          {
            "team": "Commanders",
            "label": "Вашингтон · 224 + 128",
            "value": 352
          },
          {
            "team": "Giants",
            "label": "Нью-Йорк · 189 + 117",
            "value": 306
          }
        ]
      },
      "editorial": {
        "mechanism": "yards-score",
        "heroes": "Commanders, Giants",
        "conclusion": "После 64 точных пасов из 100 за четыре тура Дэниелс попал в своих 13 раз из 30. У Нубина четыре сбитые передачи."
      },
      "teaserTeam": "Commanders",
      "teaser": "На 46 ярдов больше, на 16 очков меньше"
    },
    {
      "rubric": "А что, так можно было?",
      "title": "Оба забили шесть из семи. Откуда у Jets плюс два?",
      "paragraphs": [
        "Кэмерон Дикер забил все шесть экстра-пойнтов за Chargers. У Зейна Гонсалеса из Jets — пять из шести. Пока Дикер впереди на одно очко.",
        "Зато Гонсалес попал с 53 ярдов, а Дикер смазал свой единственный филд-гол с дистанции 50+. Вот и вся разница между 44 и 42. Остальные 72 очка команды поделили поровну.",
        "В Грин-Бее оба кикера пробили по три филд-гола. Трей Смак забил все три, включая удар с 62 ярдов. Брэндон Обри — два. Packers выиграли у Cowboys 16:13."
      ],
      "linkLabel": "Открыть протокол Jets — Chargers",
      "href": "https://neonsportz.com/leagues/MEGA/games/45554637",
      "chart": {
        "title": "Сколько очков набрали кикеры?",
        "unit": "очки",
        "period": "Сезон 2 · неделя 5",
        "note": "Удары сгруппированы по типу, порядок условный.",
        "visual": "kicks",
        "team": "Jets",
        "rows": [
          {
            "team": "49ers",
            "opponent": "Bears",
            "score": 15,
            "fg": 3,
            "fa": 3,
            "xp": 0,
            "xa": 0,
            "value": 9
          },
          {
            "team": "Bears",
            "opponent": "49ers",
            "score": 22,
            "fg": 0,
            "fa": 1,
            "xp": 2,
            "xa": 2,
            "value": 2
          },
          {
            "team": "Bengals",
            "opponent": "Raiders",
            "score": 7,
            "fg": 0,
            "fa": 0,
            "xp": 1,
            "xa": 1,
            "value": 1
          },
          {
            "team": "Bills",
            "opponent": "Patriots",
            "score": 6,
            "fg": 2,
            "fa": 2,
            "xp": 0,
            "xa": 0,
            "value": 6
          },
          {
            "team": "Broncos",
            "opponent": "Chiefs",
            "score": 15,
            "fg": 1,
            "fa": 1,
            "xp": 0,
            "xa": 1,
            "value": 3
          },
          {
            "team": "Browns",
            "opponent": "Cardinals",
            "score": 30,
            "fg": 3,
            "fa": 3,
            "xp": 3,
            "xa": 3,
            "value": 12
          },
          {
            "team": "Buccaneers",
            "opponent": "Jaguars",
            "score": 20,
            "fg": 2,
            "fa": 2,
            "xp": 2,
            "xa": 2,
            "value": 8
          },
          {
            "team": "Cardinals",
            "opponent": "Browns",
            "score": 38,
            "fg": 1,
            "fa": 1,
            "xp": 5,
            "xa": 5,
            "value": 8
          },
          {
            "team": "Chargers",
            "opponent": "Jets",
            "score": 42,
            "fg": 0,
            "fa": 1,
            "xp": 6,
            "xa": 6,
            "value": 6
          },
          {
            "team": "Chiefs",
            "opponent": "Broncos",
            "score": 28,
            "fg": 0,
            "fa": 0,
            "xp": 4,
            "xa": 4,
            "value": 4
          },
          {
            "team": "Commanders",
            "opponent": "Giants",
            "score": 21,
            "fg": 0,
            "fa": 1,
            "xp": 3,
            "xa": 3,
            "value": 3
          },
          {
            "team": "Cowboys",
            "opponent": "Packers",
            "score": 13,
            "fg": 2,
            "fa": 3,
            "xp": 1,
            "xa": 1,
            "value": 7
          },
          {
            "team": "Dolphins",
            "opponent": "Eagles",
            "score": 45,
            "fg": 1,
            "fa": 1,
            "xp": 6,
            "xa": 6,
            "value": 9
          },
          {
            "team": "Eagles",
            "opponent": "Dolphins",
            "score": 17,
            "fg": 1,
            "fa": 1,
            "xp": 2,
            "xa": 2,
            "value": 5
          },
          {
            "team": "Falcons",
            "opponent": "Saints",
            "score": 35,
            "fg": 0,
            "fa": 0,
            "xp": 5,
            "xa": 5,
            "value": 5
          },
          {
            "team": "Giants",
            "opponent": "Commanders",
            "score": 37,
            "fg": 0,
            "fa": 0,
            "xp": 5,
            "xa": 5,
            "value": 5
          },
          {
            "team": "Jaguars",
            "opponent": "Buccaneers",
            "score": 23,
            "fg": 3,
            "fa": 3,
            "xp": 2,
            "xa": 2,
            "value": 11
          },
          {
            "team": "Jets",
            "opponent": "Chargers",
            "score": 44,
            "fg": 1,
            "fa": 1,
            "xp": 5,
            "xa": 6,
            "value": 8
          },
          {
            "team": "Lions",
            "opponent": "Vikings",
            "score": 34,
            "fg": 0,
            "fa": 0,
            "xp": 2,
            "xa": 2,
            "value": 2
          },
          {
            "team": "Packers",
            "opponent": "Cowboys",
            "score": 16,
            "fg": 3,
            "fa": 3,
            "xp": 1,
            "xa": 1,
            "value": 10
          },
          {
            "team": "Panthers",
            "opponent": "Texans",
            "score": 34,
            "fg": 2,
            "fa": 3,
            "xp": 4,
            "xa": 4,
            "value": 10
          },
          {
            "team": "Patriots",
            "opponent": "Bills",
            "score": 37,
            "fg": 3,
            "fa": 3,
            "xp": 4,
            "xa": 4,
            "value": 13
          },
          {
            "team": "Raiders",
            "opponent": "Bengals",
            "score": 37,
            "fg": 3,
            "fa": 3,
            "xp": 4,
            "xa": 4,
            "value": 13
          },
          {
            "team": "Rams",
            "opponent": "Seahawks",
            "score": 13,
            "fg": 2,
            "fa": 2,
            "xp": 1,
            "xa": 1,
            "value": 7
          },
          {
            "team": "Saints",
            "opponent": "Falcons",
            "score": 28,
            "fg": 0,
            "fa": 0,
            "xp": 4,
            "xa": 4,
            "value": 4
          },
          {
            "team": "Seahawks",
            "opponent": "Rams",
            "score": 10,
            "fg": 1,
            "fa": 2,
            "xp": 1,
            "xa": 1,
            "value": 4
          },
          {
            "team": "Texans",
            "opponent": "Panthers",
            "score": 6,
            "fg": 2,
            "fa": 2,
            "xp": 0,
            "xa": 0,
            "value": 6
          },
          {
            "team": "Vikings",
            "opponent": "Lions",
            "score": 28,
            "fg": 0,
            "fa": 0,
            "xp": 4,
            "xa": 4,
            "value": 4
          }
        ]
      },
      "editorial": {
        "mechanism": "kick-value",
        "heroes": "Zane Gonzalez, Cameron Dicker",
        "conclusion": "Цена шести попаданий оказалась разной."
      },
      "teaserTeam": "Jets",
      "teaser": "Оба забили 6 из 7. Откуда у Jets +2?"
    },
    {
      "rubric": "Переобуваемся",
      "title": "Ну что, зря мы сомневались в Блэкшире?",
      "paragraphs": [
        "В прошлом номере мы заметили, что 117 из 190 ярдов Тёрман Блэкшир набрал за один матч. Против Кливленда у 171-го пика драфта три приёма на 42 ярда. Самый длинный — на 24.",
        "По ярдам на приёме в этом матче он четвёртый у Cardinals. А вот по тачдаунам на приёме за сезон у него уже три. И один из них — против той самой защиты, которая неделю назад девять раз уложила квотербека Ravens."
      ],
      "verdict": "Пока не переобуваемся. Больше половины ярдов Блэкшира за сезон всё ещё приходится на матч с Commanders. Зато теперь он заносил в двух разных играх.",
      "href": "player.html?team=AZ&id=555221327#week-4",
      "linkLabel": "Все матчи Блэкшира",
      "previousWeek": 4,
      "quote": "Удастся ли новичку снова стать одной из главных целей?",
      "chart": {
        "visual": "trend",
        "title": "Тёрман Блэкшир против четырёх соперников",
        "unit": "ярды на приёме",
        "period": "Недели 1–5",
        "note": "Против Commanders — 117 ярдов. В остальных трёх матчах с приёмами вместе — 115.",
        "rows": [
          {
            "team": "Steelers",
            "label": "Нед. 1",
            "value": 57
          },
          {
            "team": "Commanders",
            "label": "Нед. 3",
            "value": 117
          },
          {
            "team": "49ers",
            "label": "Нед. 4",
            "value": 16
          },
          {
            "team": "Browns",
            "label": "Нед. 5",
            "value": 42
          }
        ]
      },
      "editorial": {
        "mechanism": "scoring-role",
        "heroes": "Thurman Blackshear",
        "conclusion": "Четвёртый в команде по ярдам на приёме в матче, но снова с TD."
      },
      "teaserTeam": "Cardinals",
      "teaser": "Зря сомневались в Блэкшире?"
    },
    {
      "rubric": "49ers 15–22 Bears",
      "title": "Восемь перехватов. Ни одного дубля",
      "paragraphs": [
        "Из 26 передач Брока Парди только три не поймал вообще никто. 18 достались своим, пять — пяти разным защитникам Чикаго.",
        "У квотербека Bears Тайлера Шака три перехвата, и все три тоже у разных игроков. А в Тампе оба перехвата Jaguars забрал себе один Паркер Хьюз."
      ],
      "linkLabel": "Открыть протокол 49ers — Bears",
      "href": "https://neonsportz.com/leagues/MEGA/games/45554645",
      "chart": {
        "title": "Кому достались перехваты?",
        "unit": "номера игроков",
        "period": "Сезон 2 · неделя 5",
        "note": "У каждого по одному INT. Нажмите на джерси, чтобы открыть профиль.",
        "rows": [
          {
            "team": "Bears",
            "label": "Coby Bryant",
            "value": 2
          },
          {
            "team": "Bears",
            "label": "T.J. Edwards",
            "value": 53
          },
          {
            "team": "49ers",
            "label": "Minkah Fitzpatrick",
            "value": 30
          },
          {
            "team": "49ers",
            "label": "Renardo Green",
            "value": 0
          },
          {
            "team": "Bears",
            "label": "Jaylon Johnson",
            "value": 1
          },
          {
            "team": "49ers",
            "label": "Malik Mustapha",
            "value": 6
          },
          {
            "team": "Bears",
            "label": "Clark Phillips III",
            "value": 20
          },
          {
            "team": "Bears",
            "label": "Dillon Thieneman",
            "value": 31
          }
        ],
        "visual": "jerseys"
      },
      "editorial": {
        "mechanism": "unique-defenders",
        "heroes": "Bears, 49ers",
        "conclusion": "Восемь перехватов сделали восемь разных защитников."
      }
    },
    {
      "rubric": "Lions 34–28 Vikings · Новички",
      "title": "Новичок Vikings набрал больше ярдов, чем все WR вместе",
      "paragraphs": [
        "Тайт-энд Джордан Белтран, 90-й пик драфта, набрал 96 ярдов за пять приёмов. Ровно половину дал один розыгрыш на 48 ярдов. У трёх ресиверов Vikings на всех вышло 89. Причём без Джастина Джефферсона у них было бы больше.",
        "Тай Фелтон набрал 82 ярда, Джордан Аддисон добавил 12. Джефферсон на трёх приёмах ушёл в минус на пять ярдов. И всё же в зачётку он попал, а Белтран — нет.",
        "Удержится ли Белтран впереди всех WR Vikings по ярдам на приёме в следующем матче?"
      ],
      "linkLabel": "Открыть протокол Lions — Vikings",
      "href": "https://neonsportz.com/leagues/MEGA/games/45554644",
      "chart": {
        "title": "Ярды на приёме · Vikings",
        "unit": "ярды на приёме",
        "period": "Сезон 2 · неделя 5",
        "note": "Тай Фелтон набрал 82 ярда, Джордан Аддисон — 12, Джастин Джефферсон — минус 5.",
        "rows": [
          {
            "team": "Vikings",
            "label": "Jordan Beltran",
            "value": 96
          },
          {
            "team": "Vikings",
            "label": "Все WR",
            "value": 89,
            "parts": [
              {
                "label": "Tai Felton",
                "team": "Vikings",
                "value": 82
              },
              {
                "label": "Jordan Addison",
                "team": "Vikings",
                "value": 12
              },
              {
                "label": "Justin Jefferson",
                "team": "Vikings",
                "value": -5
              }
            ]
          },
          {
            "team": "Vikings",
            "label": "T.J. Hockenson",
            "value": 34
          }
        ],
        "visual": "field"
      },
      "editorial": {
        "mechanism": "one-vs-unit",
        "heroes": "Jordan Beltran",
        "conclusion": "Новичок набрал больше ярдов на приёме, чем все WR Vikings вместе.",
        "question": "Удержится ли Белтран впереди всех WR Vikings по ярдам на приёме в следующем матче?"
      }
    },
    {
      "rubric": "Falcons 35–28 Saints",
      "title": "Биджану хватило бы и без этих 48 ярдов",
      "paragraphs": [
        "Уберите у Биджана Робинсона самый длинный вынос матча. Останется 174 ярда. Это всё равно на 42 больше, чем он набрал на выносе за весь матч с Rams.",
        "А с тем самым рывком у него 222 ярда за 22 попытки. И вторую неделю подряд — три тачдауна на выносе."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554635",
      "linkLabel": "Протокол матча",
      "editorial": {
        "heroes": "Bijan Robinson",
        "mechanism": "efficiency",
        "conclusion": "Биджану хватило бы и без этих 48 ярдов"
      }
    },
    {
      "rubric": "Broncos и Seahawks · Пантеры",
      "title": "По три панта внутрь двадцатки. И ни одной победы",
      "paragraphs": [
        "Из четырёх пантов Джереми Кроушоу три оставили Chiefs внутри их 20-ярдовой линии. Во всей лиге такой же результат только у Майкла Диксона. Ему против Rams понадобилось семь пантов.",
        "Seahawks уступили 10:13. А у соперника Broncos нашёлся Кеннет Уокер. Какая разница, откуда начинать, если за один вынос он прошёл 80 ярдов? Денвер проиграл 15:28."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554647",
      "linkLabel": "Протокол Broncos — Chiefs",
      "editorial": {
        "heroes": "Jeremy Crawshaw, Michael Dickson",
        "mechanism": "field-position",
        "conclusion": "Три панта внутри 20 у каждого, обе команды проиграли."
      }
    }
  ],
  "numbers": [
    {
      "team": "Chiefs",
      "value": 200,
      "caption": "ярдов пробежал Кеннет Уокер. В командной статистике Chiefs осталось 194 — шесть ярдов на выносе потерял Патрик Махоумс."
    },
    {
      "team": "Patriots",
      "value": 149,
      "caption": "ярдов на четырёх приёмах у Джейлена Уоддла. Это на 33 ярда больше, чем Bills набрали за 25 попыток паса."
    }
  ]
});
