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

window.weeklyArticle.register({
  "season": 2,
  "week": 6,
  "snapshotId": "6bcdb9d4c6638555",
  "lead": {
    "rubric": "Разбор сезона · пять защит",
    "title": "Кладбище квотербеков",
    "more": "Как Миншью вывел на первое место защиту Канзас-Сити?",
    "paragraphs": [
      "Перед встречей Browns и Chiefs обоим квотербекам стоит позвонить Дрю Аллару. Он уже сыграл и с теми, и с другими.",
      "Против Кливленда Аллар отдал 16 точных пасов, против Канзас-Сити — восемь. С перехватами у него стабильнее — по два в каждом матче.",
      "Грин-Бей обыграл Rams 37:14, трижды перехватил мяч и уступил первое место Канзас-Сити. Как так?",
      "Мы сравнили Passer Rating каждого квотербека в матче с его рейтингом против остальных защит. У Мэттью Стаффорда против Packers вышло 42,7. Но и без них у него всего 55,2. Разница в 12,5 пункта. До этого Грин-Бей снимал в среднем 36,7.",
      "А Гарднер Миншью попал в своих 20 раз из 25. Его рейтинг против всех, кроме Chiefs, вырос с 58,6 до 73,0. Те самые 101,6 против Канзас-Сити теперь куда ближе к норме. Вот так Миншью помог команде, которую сам же и обыграл.",
      "У Валеры в Денвере Джейлен Хёртс из десяти пасов один отдал Сейкуону Баркли, три — защитникам Broncos. У Баркли один ярд. У Хёртса рейтинг 0,0.",
      "Против Вашингтона Айзея Холлидей бросил пять перехватов, Брайс Янг добавил два. Сейфти Ник Кросс поймал пять мячей. Янг своим отдал четыре.",
      "А в Кливленде за первые четыре матча на 16 перехватов пришёлся один пропущенный тачдаун пасом. Потом приехал Карсон Бек и бросил четыре. Два поймал Марвин Харрисон-младший.",
      "На седьмой неделе Chiefs едут в Кливленд. Может, вместо Аллара позвонить Беку и Миншью? Только они пока обыгрывали эти две команды. Кому в Кливленде придётся тяжелее — Махоумсу или Тейлену Грину?"
    ],
    "href": "https://neonsportz.com/leagues/MEGA/games/45554662",
    "linkLabel": "Открыть протокол Packers — Rams",
    "coverTeams": [
      "Chiefs",
      "Packers",
      "Broncos",
      "Browns",
      "Commanders"
    ],
    "coverCaption": "Как меняется Passer Rating соперников",
    "editorial": {
      "heroes": "Chiefs, Packers, Broncos, Browns, Commanders",
      "mechanism": "qb-impact",
      "conclusion": "После победы Packers 37:14 у Chiefs −32,7 против −31,9 у Packers. В 19 из 26 сравнений рейтинг ниже обычного.",
      "question": "Кому в Кливленде придётся тяжелее — Махоумсу или Тейлену Грину?"
    },
    "chart": {
      "visual": "qb-impact",
      "team": "Chiefs",
      "title": "Сколько теряют квотербеки против вашей защиты?",
      "period": "Недели 1–6",
      "unit": "изменение в пунктах",
      "note": "Синяя точка — рейтинг в матче, пустая — против остальных защит. Минимум 10 попыток в матче, 40 против других защит и четыре сравнения на команду. Места указаны по всей лиге.",
      "omitTeams": [
        "Cowboys"
      ],
      "rows": [
        {
          "team": "Chiefs",
          "games": [
            {
              "gameId": "45554586",
              "team": "Broncos",
              "label": "Cam Ward",
              "week": 1,
              "value": 68.12500000000001,
              "baseline": 79.51388888888889
            },
            {
              "gameId": "45554595",
              "team": "Packers",
              "label": "Gardner Minshew",
              "week": 2,
              "value": 101.60256410256409,
              "baseline": 72.95524691358027
            },
            {
              "gameId": "45554616",
              "team": "Chargers",
              "label": "Justin Herbert",
              "week": 3,
              "value": 38.75000000000001,
              "baseline": 104.65966921119593
            },
            {
              "gameId": "45554633",
              "team": "Raiders",
              "label": "Fernando Mendoza",
              "week": 4,
              "value": 37.291666666666664,
              "baseline": 89.16666666666667
            },
            {
              "gameId": "45554658",
              "team": "Steelers",
              "label": "Drew Allar",
              "week": 6,
              "value": 18.568840579710148,
              "baseline": 81.63461538461539
            }
          ],
          "value": -32.71840314320124,
          "rank": 1
        },
        {
          "team": "Packers",
          "games": [
            {
              "gameId": "45554583",
              "team": "Vikings",
              "label": "J.J. McCarthy",
              "week": 1,
              "value": 74.23245614035089,
              "baseline": 116.30291005291006
            },
            {
              "gameId": "45554595",
              "team": "Chiefs",
              "label": "Patrick Mahomes",
              "week": 2,
              "value": 53.53535353535353,
              "baseline": 105.19005847953217
            },
            {
              "gameId": "45554618",
              "team": "49ers",
              "label": "Brock Purdy",
              "week": 3,
              "value": 50.56818181818182,
              "baseline": 78.51851851851852
            },
            {
              "gameId": "45554619",
              "team": "Buccaneers",
              "label": "Baker Mayfield",
              "week": 4,
              "value": 45.65972222222222,
              "baseline": 70.98333333333332
            },
            {
              "gameId": "45554662",
              "team": "Rams",
              "label": "Matthew Stafford",
              "week": 6,
              "value": 42.666666666666664,
              "baseline": 55.22598870056496
            }
          ],
          "value": -31.91168574041678,
          "rank": 2
        },
        {
          "team": "Broncos",
          "games": [
            {
              "gameId": "45554586",
              "team": "Chiefs",
              "label": "Patrick Mahomes",
              "week": 1,
              "value": 107.93650793650794,
              "baseline": 79.86111111111111
            },
            {
              "gameId": "45554597",
              "team": "Raiders",
              "label": "Fernando Mendoza",
              "week": 2,
              "value": 110.87962962962963,
              "baseline": 64.08132530120481
            },
            {
              "gameId": "45554611",
              "team": "Vikings",
              "label": "J.J. McCarthy",
              "week": 3,
              "value": 36.50793650793651,
              "baseline": 123.38709677419355
            },
            {
              "gameId": "45554627",
              "team": "Eagles",
              "label": "Jalen Hurts",
              "week": 4,
              "value": 0,
              "baseline": 104.56349206349206
            },
            {
              "gameId": "45554647",
              "team": "Chiefs",
              "label": "Patrick Mahomes",
              "week": 5,
              "value": 75.09920634920636,
              "baseline": 79.86111111111111
            }
          ],
          "value": -24.266171187566442,
          "rank": 3
        },
        {
          "team": "Browns",
          "games": [
            {
              "gameId": "45554580",
              "team": "49ers",
              "label": "Brock Purdy",
              "week": 1,
              "value": 24.70238095238095,
              "baseline": 76.61564625850342
            },
            {
              "gameId": "45554601",
              "team": "Bengals",
              "label": "Joe Burrow",
              "week": 2,
              "value": 10.6981981981982,
              "baseline": 64.52114427860697
            },
            {
              "gameId": "45554603",
              "team": "Steelers",
              "label": "Drew Allar",
              "week": 3,
              "value": 50,
              "baseline": 71.50537634408603
            },
            {
              "gameId": "45554622",
              "team": "Ravens",
              "label": "Joe Fagnano",
              "week": 4,
              "value": 20.55555555555556,
              "baseline": 40.64922480620155
            },
            {
              "gameId": "45554636",
              "team": "Cardinals",
              "label": "Carson Beck",
              "week": 5,
              "value": 133.17307692307693,
              "baseline": 80.11111111111111
            }
          ],
          "value": -18.85465823385949,
          "rank": 4
        },
        {
          "team": "Commanders",
          "games": [
            {
              "gameId": "45554579",
              "team": "Bills",
              "label": "Josh Allen",
              "week": 1,
              "value": 59.67261904761906,
              "baseline": 48.019972451790636
            },
            {
              "gameId": "45554602",
              "team": "Panthers",
              "label": "Isaiah Holliday",
              "week": 2,
              "value": 8.531746031746032,
              "baseline": 106.73185941043083
            },
            {
              "gameId": "45554613",
              "team": "Cardinals",
              "label": "Carson Beck",
              "week": 3,
              "value": 115.27777777777777,
              "baseline": 84.41780821917808
            },
            {
              "gameId": "45554623",
              "team": "Patriots",
              "label": "Jaxson Dart",
              "week": 4,
              "value": 92.70833333333333,
              "baseline": 111.01190476190476
            },
            {
              "gameId": "45554638",
              "team": "Giants",
              "label": "Drake Maye",
              "week": 5,
              "value": 95.3125,
              "baseline": 118.97522522522523
            },
            {
              "gameId": "45554652",
              "team": "Lions",
              "label": "Jared Goff",
              "week": 6,
              "value": 79.71491228070175,
              "baseline": 79.3918918918919
            }
          ],
          "value": -16.221795581540583,
          "rank": 6
        },
        {
          "team": "Vikings",
          "games": [
            {
              "gameId": "45554598",
              "team": "49ers",
              "label": "Brock Purdy",
              "week": 2,
              "value": 90.58333333333333,
              "baseline": 59.77011494252874
            },
            {
              "gameId": "45554611",
              "team": "Broncos",
              "label": "Cam Ward",
              "week": 3,
              "value": 62.5,
              "baseline": 80.9659090909091
            },
            {
              "gameId": "45554634",
              "team": "Bears",
              "label": "Tyler Shough",
              "week": 4,
              "value": 35.75,
              "baseline": 93.19903581267216
            },
            {
              "gameId": "45554644",
              "team": "Lions",
              "label": "Jared Goff",
              "week": 5,
              "value": 98.27898550724638,
              "baseline": 76.80214723926379
            },
            {
              "gameId": "45554654",
              "team": "Seahawks",
              "label": "Jalen Milroe",
              "week": 6,
              "value": 61.80555555555554,
              "baseline": 93.75
            }
          ],
          "value": -11.113866537847708,
          "rank": 7
        },
        {
          "team": "Falcons",
          "games": [
            {
              "gameId": "45554572",
              "team": "Jaguars",
              "label": "Trevor Lawrence",
              "week": 1,
              "value": 112.66025641025641,
              "baseline": 115.80882352941177
            },
            {
              "gameId": "45554608",
              "team": "Panthers",
              "label": "Isaiah Holliday",
              "week": 3,
              "value": 72.39583333333333,
              "baseline": 89.4386574074074
            },
            {
              "gameId": "45554631",
              "team": "Rams",
              "label": "Matthew Stafford",
              "week": 4,
              "value": 57.91666666666666,
              "baseline": 51.7330383480826
            },
            {
              "gameId": "45554635",
              "team": "Saints",
              "label": "Caleb Williams",
              "week": 5,
              "value": 87.32638888888887,
              "baseline": 105.67632850241544
            },
            {
              "gameId": "45554653",
              "team": "Buccaneers",
              "label": "Baker Mayfield",
              "week": 6,
              "value": 46.2962962962963,
              "baseline": 64.2652671755725
            }
          ],
          "value": -10.065334673489632,
          "rank": 8
        },
        {
          "team": "Steelers",
          "games": [
            {
              "gameId": "45554585",
              "team": "Cardinals",
              "label": "Carson Beck",
              "week": 1,
              "value": 40.318627450980394,
              "baseline": 103.75586854460096
            },
            {
              "gameId": "45554603",
              "team": "Browns",
              "label": "Taylen Green",
              "week": 3,
              "value": 96.83641975308642,
              "baseline": 93.29710144927536
            },
            {
              "gameId": "45554632",
              "team": "Chargers",
              "label": "Justin Herbert",
              "week": 4,
              "value": 73.46014492753623,
              "baseline": 99.64192708333333
            },
            {
              "gameId": "45554658",
              "team": "Chiefs",
              "label": "Patrick Mahomes",
              "week": 6,
              "value": 130.0347222222222,
              "baseline": 76.37195121951218
            }
          ],
          "value": -8.104233485724148,
          "rank": 9
        },
        {
          "team": "Dolphins",
          "games": [
            {
              "gameId": "45554576",
              "team": "Raiders",
              "label": "Fernando Mendoza",
              "week": 1,
              "value": 25,
              "baseline": 84.1755319148936
            },
            {
              "gameId": "45554591",
              "team": "Patriots",
              "label": "Jaxson Dart",
              "week": 2,
              "value": 134.4551282051282,
              "baseline": 101.90373563218391
            },
            {
              "gameId": "45554620",
              "team": "Texans",
              "label": "C.J. Stroud",
              "week": 4,
              "value": 41.927083333333336,
              "baseline": 68.48958333333333
            },
            {
              "gameId": "45554657",
              "team": "Bengals",
              "label": "Joe Burrow",
              "week": 6,
              "value": 72.15909090909092,
              "baseline": 45.87527964205817
            }
          ],
          "value": -6.7257070187291355,
          "rank": 10
        },
        {
          "team": "Colts",
          "games": [
            {
              "gameId": "45554571",
              "team": "Buccaneers",
              "label": "Baker Mayfield",
              "week": 1,
              "value": 75.36764705882354,
              "baseline": 58.17028985507246
            },
            {
              "gameId": "45554605",
              "team": "Patriots",
              "label": "Jaxson Dart",
              "week": 3,
              "value": 72.17261904761905,
              "baseline": 117.98245614035086
            },
            {
              "gameId": "45554628",
              "team": "Jets",
              "label": "Cade Klubnik",
              "week": 4,
              "value": 144.85294117647058,
              "baseline": 134.50520833333334
            },
            {
              "gameId": "45554656",
              "team": "Panthers",
              "label": "Isaiah Holliday",
              "week": 6,
              "value": 80.79954954954955,
              "baseline": 88.75636132315522
            }
          ],
          "value": -6.555389704862289,
          "rank": 11
        },
        {
          "team": "Texans",
          "games": [
            {
              "gameId": "45554578",
              "team": "Patriots",
              "label": "Jaxson Dart",
              "week": 1,
              "value": 78.77604166666667,
              "baseline": 117.72727272727275
            },
            {
              "gameId": "45554588",
              "team": "Buccaneers",
              "label": "Baker Mayfield",
              "week": 2,
              "value": 55.078125,
              "baseline": 64.01353276353278
            },
            {
              "gameId": "45554615",
              "team": "Rams",
              "label": "Matthew Stafford",
              "week": 3,
              "value": 63.60294117647059,
              "baseline": 56.94444444444445
            },
            {
              "gameId": "45554620",
              "team": "Dolphins",
              "label": "Malik Willis",
              "week": 4,
              "value": 122.16666666666667,
              "baseline": 81.76169590643275
            },
            {
              "gameId": "45554650",
              "team": "Panthers",
              "label": "Isaiah Holliday",
              "week": 5,
              "value": 122.80092592592592,
              "baseline": 77.24116161616162
            },
            {
              "gameId": "45554663",
              "team": "Jaguars",
              "label": "Trevor Lawrence",
              "week": 6,
              "value": 59.20138888888889,
              "baseline": 136.07142857142858
            }
          ],
          "value": -5.355574450775696,
          "rank": 12
        },
        {
          "team": "Raiders",
          "games": [
            {
              "gameId": "45554576",
              "team": "Dolphins",
              "label": "Malik Willis",
              "week": 1,
              "value": 53.448275862068975,
              "baseline": 99.43181818181819
            },
            {
              "gameId": "45554597",
              "team": "Broncos",
              "label": "Cam Ward",
              "week": 2,
              "value": 96.52777777777779,
              "baseline": 62.40530303030303
            },
            {
              "gameId": "45554612",
              "team": "Bears",
              "label": "Tyler Shough",
              "week": 3,
              "value": 92.3611111111111,
              "baseline": 81.03448275862068
            },
            {
              "gameId": "45554633",
              "team": "Chiefs",
              "label": "Patrick Mahomes",
              "week": 4,
              "value": 74.90942028985508,
              "baseline": 87.43279569892474
            },
            {
              "gameId": "45554643",
              "team": "Bengals",
              "label": "Joe Burrow",
              "week": 5,
              "value": 37.797619047619044,
              "baseline": 52.94444444444445
            },
            {
              "gameId": "45554659",
              "team": "Chargers",
              "label": "Justin Herbert",
              "week": 6,
              "value": 99.20634920634922,
              "baseline": 95.09615384615385
            }
          ],
          "value": -4.015740777580622,
          "rank": 13
        },
        {
          "team": "Patriots",
          "games": [
            {
              "gameId": "45554578",
              "team": "Texans",
              "label": "C.J. Stroud",
              "week": 1,
              "value": 61.507936507936506,
              "baseline": 64.3884015594542
            },
            {
              "gameId": "45554591",
              "team": "Dolphins",
              "label": "Malik Willis",
              "week": 2,
              "value": 80.0925925925926,
              "baseline": 92.25323624595471
            },
            {
              "gameId": "45554605",
              "team": "Colts",
              "label": "Anthony Richardson Sr",
              "week": 3,
              "value": 158.33333333333334,
              "baseline": 114.78909465020575
            },
            {
              "gameId": "45554623",
              "team": "Commanders",
              "label": "Jayden Daniels",
              "week": 4,
              "value": 44.82758620689655,
              "baseline": 86.45833333333333
            },
            {
              "gameId": "45554640",
              "team": "Bills",
              "label": "Josh Allen",
              "week": 5,
              "value": 24.75,
              "baseline": 55.34274193548388
            },
            {
              "gameId": "45554651",
              "team": "Jets",
              "label": "Cade Klubnik",
              "week": 6,
              "value": 158.33333333333334,
              "baseline": 130.8915770609319
            }
          ],
          "value": -2.7131004685452402,
          "rank": 14
        },
        {
          "team": "Jaguars",
          "games": [
            {
              "gameId": "45554572",
              "team": "Falcons",
              "label": "Sam Darnold",
              "week": 1,
              "value": 80.44871794871794,
              "baseline": 100.32894736842104
            },
            {
              "gameId": "45554610",
              "team": "Bills",
              "label": "Josh Allen",
              "week": 3,
              "value": 30.555555555555554,
              "baseline": 56.38333333333333
            },
            {
              "gameId": "45554648",
              "team": "Buccaneers",
              "label": "Baker Mayfield",
              "week": 5,
              "value": 77.08333333333333,
              "baseline": 59.49803149606299
            },
            {
              "gameId": "45554663",
              "team": "Texans",
              "label": "C.J. Stroud",
              "week": 6,
              "value": 80.49242424242425,
              "baseline": 61.93627450980393
            }
          ],
          "value": -2.3916389068975565,
          "rank": 15
        },
        {
          "team": "Rams",
          "games": [
            {
              "gameId": "45554575",
              "team": "Lions",
              "label": "Jared Goff",
              "week": 1,
              "value": 41.36904761904761,
              "baseline": 89.74156118143462
            },
            {
              "gameId": "45554600",
              "team": "Giants",
              "label": "Drake Maye",
              "week": 2,
              "value": 109.3201754385965,
              "baseline": 115.44540229885057
            },
            {
              "gameId": "45554615",
              "team": "Texans",
              "label": "C.J. Stroud",
              "week": 3,
              "value": 36.458333333333336,
              "baseline": 72.08333333333333
            },
            {
              "gameId": "45554631",
              "team": "Falcons",
              "label": "Sam Darnold",
              "week": 4,
              "value": 136.40350877192984,
              "baseline": 77.9367469879518
            },
            {
              "gameId": "45554646",
              "team": "Seahawks",
              "label": "Jalen Milroe",
              "week": 5,
              "value": 66.05392156862744,
              "baseline": 93.00986842105262
            },
            {
              "gameId": "45554662",
              "team": "Packers",
              "label": "Gardner Minshew",
              "week": 6,
              "value": 120.33333333333336,
              "baseline": 68.44418960244649
            }
          ],
          "value": -1.120463626700224,
          "rank": 16
        },
        {
          "team": "Buccaneers",
          "games": [
            {
              "gameId": "45554571",
              "team": "Colts",
              "label": "Anthony Richardson Sr",
              "week": 1,
              "value": 103.06372549019608,
              "baseline": 133.49358974358975
            },
            {
              "gameId": "45554588",
              "team": "Texans",
              "label": "C.J. Stroud",
              "week": 2,
              "value": 108.8425925925926,
              "baseline": 50.35430839002268
            },
            {
              "gameId": "45554617",
              "team": "Seahawks",
              "label": "Jalen Milroe",
              "week": 3,
              "value": 69.71153846153847,
              "baseline": 91.06770833333333
            },
            {
              "gameId": "45554619",
              "team": "Packers",
              "label": "Gardner Minshew",
              "week": 4,
              "value": 66.41414141414141,
              "baseline": 86.0354785478548
            },
            {
              "gameId": "45554648",
              "team": "Jaguars",
              "label": "Trevor Lawrence",
              "week": 5,
              "value": 131.61231884057972,
              "baseline": 111.70774647887323
            }
          ],
          "value": 1.3970970610748963,
          "rank": 17
        },
        {
          "team": "49ers",
          "games": [
            {
              "gameId": "45554580",
              "team": "Browns",
              "label": "Taylen Green",
              "week": 1,
              "value": 97.3214285714286,
              "baseline": 93.10897435897436
            },
            {
              "gameId": "45554598",
              "team": "Vikings",
              "label": "J.J. McCarthy",
              "week": 2,
              "value": 131.42361111111111,
              "baseline": 106.69765840220386
            },
            {
              "gameId": "45554618",
              "team": "Packers",
              "label": "Gardner Minshew",
              "week": 3,
              "value": 82.6388888888889,
              "baseline": 77.61363636363636
            },
            {
              "gameId": "45554629",
              "team": "Cardinals",
              "label": "Carson Beck",
              "week": 4,
              "value": 94.2550505050505,
              "baseline": 88.62179487179488
            },
            {
              "gameId": "45554645",
              "team": "Bears",
              "label": "Tyler Shough",
              "week": 5,
              "value": 60.919540229885065,
              "baseline": 89.79700854700856
            }
          ],
          "value": 2.1438893525492317,
          "rank": 18
        },
        {
          "team": "Jets",
          "games": [
            {
              "gameId": "45554589",
              "team": "Bills",
              "label": "Josh Allen",
              "week": 2,
              "value": 62.08333333333334,
              "baseline": 47.81586021505376
            },
            {
              "gameId": "45554604",
              "team": "Cowboys",
              "label": "J.C. Cantrell",
              "week": 3,
              "value": 117.40196078431372,
              "baseline": 66.0060975609756
            },
            {
              "gameId": "45554628",
              "team": "Colts",
              "label": "Anthony Richardson Sr",
              "week": 4,
              "value": 86.41666666666667,
              "baseline": 136.20495495495496
            },
            {
              "gameId": "45554637",
              "team": "Chargers",
              "label": "Justin Herbert",
              "week": 5,
              "value": 86.90476190476191,
              "baseline": 96.96815718157183
            },
            {
              "gameId": "45554651",
              "team": "Patriots",
              "label": "Jaxson Dart",
              "week": 6,
              "value": 133.1140350877193,
              "baseline": 105.03048780487806
            }
          ],
          "value": 6.779040011872146,
          "rank": 19
        },
        {
          "team": "Giants",
          "games": [
            {
              "gameId": "45554584",
              "team": "Cowboys",
              "label": "J.C. Cantrell",
              "week": 1,
              "value": 24.81884057971014,
              "baseline": 91.75995024875623
            },
            {
              "gameId": "45554600",
              "team": "Rams",
              "label": "Matthew Stafford",
              "week": 2,
              "value": 61.021505376344095,
              "baseline": 50.81845238095238
            },
            {
              "gameId": "45554621",
              "team": "Bills",
              "label": "Josh Allen",
              "week": 4,
              "value": 119.38405797101449,
              "baseline": 36.970899470899475
            },
            {
              "gameId": "45554638",
              "team": "Commanders",
              "label": "Jayden Daniels",
              "week": 5,
              "value": 81.52777777777776,
              "baseline": 77.31299212598425
            }
          ],
          "value": 7.472471869563538,
          "rank": 20
        },
        {
          "team": "Panthers",
          "games": [
            {
              "gameId": "45554573",
              "team": "Bears",
              "label": "Tyler Shough",
              "week": 1,
              "value": 140.25537634408605,
              "baseline": 68.02536231884058
            },
            {
              "gameId": "45554602",
              "team": "Commanders",
              "label": "Jayden Daniels",
              "week": 2,
              "value": 55.39215686274511,
              "baseline": 87.97619047619048
            },
            {
              "gameId": "45554608",
              "team": "Falcons",
              "label": "Sam Darnold",
              "week": 3,
              "value": 72.10144927536233,
              "baseline": 106.30274261603375
            },
            {
              "gameId": "45554624",
              "team": "Saints",
              "label": "Caleb Williams",
              "week": 4,
              "value": 131.25,
              "baseline": 97.03638497652582
            },
            {
              "gameId": "45554650",
              "team": "Texans",
              "label": "C.J. Stroud",
              "week": 5,
              "value": 55.833333333333336,
              "baseline": 66.2280701754386
            },
            {
              "gameId": "45554656",
              "team": "Colts",
              "label": "Anthony Richardson Sr",
              "week": 6,
              "value": 139.3939393939394,
              "baseline": 121.34740259740259
            }
          ],
          "value": 7.8850170081724,
          "rank": 21
        },
        {
          "team": "Chargers",
          "games": [
            {
              "gameId": "45554581",
              "team": "Ravens",
              "label": "Joe Fagnano",
              "week": 1,
              "value": 48.40116279069767,
              "baseline": 36.27873563218391
            },
            {
              "gameId": "45554599",
              "team": "Lions",
              "label": "Jared Goff",
              "week": 2,
              "value": 56.15079365079365,
              "baseline": 82.43686868686866
            },
            {
              "gameId": "45554616",
              "team": "Chiefs",
              "label": "Patrick Mahomes",
              "week": 3,
              "value": 116.75000000000001,
              "baseline": 79.06420765027322
            },
            {
              "gameId": "45554632",
              "team": "Steelers",
              "label": "Drew Allar",
              "week": 4,
              "value": 137.5,
              "baseline": 49.91438356164385
            },
            {
              "gameId": "45554637",
              "team": "Jets",
              "label": "Cade Klubnik",
              "week": 5,
              "value": 119.0217391304348,
              "baseline": 143.05555555555557
            },
            {
              "gameId": "45554659",
              "team": "Raiders",
              "label": "Fernando Mendoza",
              "week": 6,
              "value": 64.0625,
              "baseline": 78.2358156028369
            }
          ],
          "value": 12.15010481376067,
          "rank": 22
        },
        {
          "team": "Bengals",
          "games": [
            {
              "gameId": "45554582",
              "team": "Seahawks",
              "label": "Jalen Milroe",
              "week": 1,
              "value": 85.19144144144146,
              "baseline": 88.80033557046981
            },
            {
              "gameId": "45554601",
              "team": "Browns",
              "label": "Taylen Green",
              "week": 2,
              "value": 99.67105263157895,
              "baseline": 93.04166666666667
            },
            {
              "gameId": "45554614",
              "team": "Ravens",
              "label": "Joe Fagnano",
              "week": 3,
              "value": 24.679487179487182,
              "baseline": 36.36111111111111
            },
            {
              "gameId": "45554626",
              "team": "Lions",
              "label": "Jared Goff",
              "week": 4,
              "value": 98.53603603603604,
              "baseline": 74.53859060402684
            },
            {
              "gameId": "45554643",
              "team": "Raiders",
              "label": "Fernando Mendoza",
              "week": 5,
              "value": 142.32456140350877,
              "baseline": 58.905677655677664
            },
            {
              "gameId": "45554657",
              "team": "Dolphins",
              "label": "Malik Willis",
              "week": 6,
              "value": 72.02380952380953,
              "baseline": 93.41216216216218
            }
          ],
          "value": 12.894474074291274,
          "rank": 23
        },
        {
          "team": "Saints",
          "games": [
            {
              "gameId": "45554593",
              "team": "Cowboys",
              "label": "J.C. Cantrell",
              "week": 2,
              "value": 91.89814814814815,
              "baseline": 72.74449035812673
            },
            {
              "gameId": "45554607",
              "team": "Lions",
              "label": "Jared Goff",
              "week": 3,
              "value": 103.57905982905982,
              "baseline": 73.05839002267574
            },
            {
              "gameId": "45554624",
              "team": "Panthers",
              "label": "Isaiah Holliday",
              "week": 4,
              "value": 114.28571428571429,
              "baseline": 81.54761904761904
            },
            {
              "gameId": "45554661",
              "team": "Cardinals",
              "label": "Carson Beck",
              "week": 6,
              "value": 68.89880952380952,
              "baseline": 97.38175675675677
            }
          ],
          "value": 13.48236890038838,
          "rank": 24
        },
        {
          "team": "Eagles",
          "games": [
            {
              "gameId": "45554574",
              "team": "Saints",
              "label": "Caleb Williams",
              "week": 1,
              "value": 66.47727272727273,
              "baseline": 112.29005167958657
            },
            {
              "gameId": "45554592",
              "team": "Falcons",
              "label": "Sam Darnold",
              "week": 2,
              "value": 89.95098039215686,
              "baseline": 97.91666666666667
            },
            {
              "gameId": "45554609",
              "team": "Giants",
              "label": "Drake Maye",
              "week": 3,
              "value": 136.40350877192984,
              "baseline": 94.61050724637683
            },
            {
              "gameId": "45554639",
              "team": "Dolphins",
              "label": "Malik Willis",
              "week": 5,
              "value": 117.65873015873017,
              "baseline": 79.76694915254235
            },
            {
              "gameId": "45554664",
              "team": "Giants",
              "label": "Drake Maye",
              "week": 6,
              "value": 140.97222222222223,
              "baseline": 94.61050724637683
            }
          ],
          "value": 14.453606456152519,
          "rank": 25
        },
        {
          "team": "Seahawks",
          "games": [
            {
              "gameId": "45554582",
              "team": "Bengals",
              "label": "Joe Burrow",
              "week": 1,
              "value": 94.0217391304348,
              "baseline": 41.69481981981983
            },
            {
              "gameId": "45554590",
              "team": "Ravens",
              "label": "Joe Fagnano",
              "week": 2,
              "value": 67.89215686274511,
              "baseline": 25.744047619047624
            },
            {
              "gameId": "45554617",
              "team": "Buccaneers",
              "label": "Baker Mayfield",
              "week": 3,
              "value": 106.25,
              "baseline": 55.641025641025635
            },
            {
              "gameId": "45554625",
              "team": "Cowboys",
              "label": "J.C. Cantrell",
              "week": 4,
              "value": 97.62596899224808,
              "baseline": 69.40789473684211
            },
            {
              "gameId": "45554646",
              "team": "Rams",
              "label": "Matthew Stafford",
              "week": 5,
              "value": 30.277777777777775,
              "baseline": 59.070796460176986
            },
            {
              "gameId": "45554654",
              "team": "Vikings",
              "label": "J.J. McCarthy",
              "week": 6,
              "value": 74.81060606060605,
              "baseline": 117.22560975609757
            }
          ],
          "value": 17.01567579846702,
          "rank": 26
        },
        {
          "team": "Cardinals",
          "games": [
            {
              "gameId": "45554585",
              "team": "Steelers",
              "label": "Drew Allar",
              "week": 1,
              "value": 79.86111111111111,
              "baseline": 59.635416666666664
            },
            {
              "gameId": "45554587",
              "team": "Bears",
              "label": "Tyler Shough",
              "week": 2,
              "value": 80.44354838709678,
              "baseline": 84.1485507246377
            },
            {
              "gameId": "45554613",
              "team": "Commanders",
              "label": "Jayden Daniels",
              "week": 3,
              "value": 88.34876543209877,
              "baseline": 75.99358974358975
            },
            {
              "gameId": "45554629",
              "team": "49ers",
              "label": "Brock Purdy",
              "week": 4,
              "value": 132.83333333333334,
              "baseline": 48.46743295019157
            },
            {
              "gameId": "45554636",
              "team": "Browns",
              "label": "Taylen Green",
              "week": 5,
              "value": 79.55246913580248,
              "baseline": 98.3695652173913
            },
            {
              "gameId": "45554661",
              "team": "Saints",
              "label": "Caleb Williams",
              "week": 6,
              "value": 115.74074074074075,
              "baseline": 101.33101851851853
            }
          ],
          "value": 18.139065719864618,
          "rank": 27
        },
        {
          "team": "Ravens",
          "games": [
            {
              "gameId": "45554581",
              "team": "Chargers",
              "label": "Justin Herbert",
              "week": 1,
              "value": 113.33333333333333,
              "baseline": 89.28303303303305
            },
            {
              "gameId": "45554590",
              "team": "Seahawks",
              "label": "Jalen Milroe",
              "week": 2,
              "value": 130.28846153846155,
              "baseline": 81.22395833333333
            },
            {
              "gameId": "45554614",
              "team": "Bengals",
              "label": "Joe Burrow",
              "week": 3,
              "value": 48.45238095238094,
              "baseline": 54.59558823529412
            },
            {
              "gameId": "45554622",
              "team": "Browns",
              "label": "Taylen Green",
              "week": 4,
              "value": 100.92592592592592,
              "baseline": 92.88366336633663
            }
          ],
          "value": 18.753464695526155,
          "rank": 28
        },
        {
          "team": "Bears",
          "games": [
            {
              "gameId": "45554573",
              "team": "Panthers",
              "label": "Isaiah Holliday",
              "week": 1,
              "value": 120.45454545454544,
              "baseline": 77.22602739726027
            },
            {
              "gameId": "45554587",
              "team": "Cardinals",
              "label": "Carson Beck",
              "week": 2,
              "value": 121.08333333333333,
              "baseline": 84.47847682119205
            },
            {
              "gameId": "45554612",
              "team": "Raiders",
              "label": "Fernando Mendoza",
              "week": 3,
              "value": 60.06944444444445,
              "baseline": 77.46598639455782
            },
            {
              "gameId": "45554634",
              "team": "Vikings",
              "label": "J.J. McCarthy",
              "week": 4,
              "value": 144.51754385964912,
              "baseline": 96.86526479750778
            },
            {
              "gameId": "45554645",
              "team": "49ers",
              "label": "Brock Purdy",
              "week": 5,
              "value": 58.49358974358973,
              "baseline": 68.12015503875968
            }
          ],
          "value": 20.0925092772569,
          "rank": 29
        },
        {
          "team": "Bills",
          "games": [
            {
              "gameId": "45554579",
              "team": "Commanders",
              "label": "Jayden Daniels",
              "week": 1,
              "value": 150.92592592592592,
              "baseline": 60.96153846153845
            },
            {
              "gameId": "45554589",
              "team": "Jets",
              "label": "Cade Klubnik",
              "week": 2,
              "value": 128.8793103448276,
              "baseline": 139.53373015873015
            },
            {
              "gameId": "45554610",
              "team": "Jaguars",
              "label": "Trevor Lawrence",
              "week": 3,
              "value": 158.33333333333334,
              "baseline": 99.0582191780822
            },
            {
              "gameId": "45554621",
              "team": "Giants",
              "label": "Drake Maye",
              "week": 4,
              "value": 132.98611111111111,
              "baseline": 107.82657657657658
            },
            {
              "gameId": "45554640",
              "team": "Patriots",
              "label": "Jaxson Dart",
              "week": 5,
              "value": 141.46825396825395,
              "baseline": 101.05027548209365
            },
            {
              "gameId": "45554655",
              "team": "Cowboys",
              "label": "J.C. Cantrell",
              "week": 6,
              "value": 38.0952380952381,
              "baseline": 83.18014705882354
            }
          ],
          "value": 26.51294764380758,
          "rank": 30
        },
        {
          "team": "Lions",
          "games": [
            {
              "gameId": "45554575",
              "team": "Rams",
              "label": "Matthew Stafford",
              "week": 1,
              "value": 158.33333333333334,
              "baseline": 45.20676691729324
            },
            {
              "gameId": "45554599",
              "team": "Chargers",
              "label": "Justin Herbert",
              "week": 2,
              "value": 133.22368421052633,
              "baseline": 87.53156565656566
            },
            {
              "gameId": "45554607",
              "team": "Saints",
              "label": "Caleb Williams",
              "week": 3,
              "value": 98.99193548387098,
              "baseline": 103.89631043256998
            },
            {
              "gameId": "45554626",
              "team": "Bengals",
              "label": "Joe Burrow",
              "week": 4,
              "value": 91.3510101010101,
              "baseline": 44.89734299516908
            },
            {
              "gameId": "45554644",
              "team": "Vikings",
              "label": "J.J. McCarthy",
              "week": 5,
              "value": 150.49603174603175,
              "baseline": 102.21774193548386
            },
            {
              "gameId": "45554652",
              "team": "Commanders",
              "label": "Jayden Daniels",
              "week": 6,
              "value": 72.14506172839508,
              "baseline": 79.35897435897435
            }
          ],
          "value": 40.238725717851906,
          "rank": 31
        }
      ]
    }
  },
  "briefs": [
    {
      "rubric": "Мадден меня ебёт",
      "title": "Верните 16 очков. Нам в Балтиморе столько не надо",
      "paragraphs": [
        "У Seahawks после шести матчей разница очков плюс 31. Казалось бы, живи да радуйся. Только 25 из них лежат мёртвым грузом в протоколе одной игры. Зачем было обыгрывать Ravens 31:6, если хватило бы и 15:6?",
        "Шесть очков добавляем в матче с Buccaneers, четыре — с Rams. Оставшиеся шесть везём в Миннесоту. Там 29:34 превращаются в 35:34.",
        "Итого 6–0. Причём Джейлену Милроу даже не пришлось бы забирать у Vikings свои три перехвата."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554654",
      "linkLabel": "Протокол Vikings — Seahawks",
      "editorial": {
        "mechanism": "close-streak",
        "heroes": "Seahawks",
        "conclusion": "Сиэтл проиграл три матча с общей разницей в 13 очков."
      },
      "verdict": "Перенос одобрен. Комиссия — 17 очков.",
      "teaser": "Сиэтл просит вернуть сдачу",
      "teaserTeam": "Seahawks",
      "chart": {
        "visual": "trend",
        "title": "Где Сиэтл оставил свои очки",
        "unit": "разница очков",
        "period": "Недели 1–6",
        "note": "Выше нуля — победы Seahawks, ниже — поражения.",
        "rows": [
          {
            "team": "Bengals",
            "label": "Нед. 1",
            "value": 3
          },
          {
            "team": "Ravens",
            "label": "Нед. 2",
            "value": 25
          },
          {
            "team": "Buccaneers",
            "label": "Нед. 3",
            "value": -5
          },
          {
            "team": "Cowboys",
            "label": "Нед. 4",
            "value": 16
          },
          {
            "team": "Rams",
            "label": "Нед. 5",
            "value": -3
          },
          {
            "team": "Vikings",
            "label": "Нед. 6",
            "value": -5
          }
        ]
      }
    },
    {
      "rubric": "А что, так можно было?",
      "title": "Зачем платить двоим, если они делают одно и то же?",
      "paragraphs": [
        "Против Филадельфии Кэм Скаттебо набрал 114 ярдов за 11 выносов. Тэнк Бигсби — 111 за пять.",
        "В Цинциннати оба набрали по 43 ярда. Скаттебо за 11 выносов, Бигсби за четыре.",
        "Итого 157 ярдов против 154. Три ярда разницы. И тринадцать выносов.",
        "В Грин-Бее у Джоша Джейкобса 65 выносов, у Калеба Джонсона — 36. Вместе выносили однажды — 22 к двум.",
        "В Тампе делят выносы каждый тур. Против Packers Баки Ирвинг набрал 18 ярдов за восемь попыток. Кенни Гейнвелл за семь — 126.",
        "В Кливленде Ник Тейлор обогнал Дилана Сэмпсона на 59 ярдов. Угадайте, кому дали на 18 попыток больше."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554657",
      "linkLabel": "Протокол Bengals — Dolphins",
      "editorial": {
        "mechanism": "rb-committee",
        "heroes": "Cam Skattebo, Tank Bigsby, Nick Taylor, Dylan Sampson",
        "conclusion": "За два тура Бигсби уступил Скаттебо три ярда при разнице в 13 выносов."
      },
      "teaser": "Три ярда разницы. И тринадцать выносов.",
      "teaserTeam": "Dolphins",
      "chart": {
        "visual": "backfield",
        "title": "Как делят выносы в лиге",
        "period": "Без форсов",
        "unit": "только выносы HB",
        "note": "Красным — доля второго бека в выносах HB. Я/В — ярды за вынос. Чтобы сверить цифры Майами из статьи, выберите «Недели 5–6».",
        "teams": [
          "Dolphins",
          "Packers",
          "Buccaneers",
          "Browns"
        ],
        "rows": [
          {
            "team": "Browns",
            "players": [
              {
                "team": "Browns",
                "id": "555223344",
                "label": "Dylan Sampson",
                "count": 51,
                "yards": 170
              },
              {
                "team": "Browns",
                "id": "555224124",
                "label": "Nick Taylor",
                "count": 33,
                "yards": 229
              }
            ],
            "shared": 5,
            "total": 90,
            "value": 36.666666666666664
          },
          {
            "team": "Cowboys",
            "players": [
              {
                "team": "Cowboys",
                "id": "555223924",
                "label": "Javonte Williams",
                "count": 46,
                "yards": 201
              },
              {
                "team": "Cowboys",
                "id": "555221235",
                "label": "Jaydon Blue",
                "count": 26,
                "yards": 139
              }
            ],
            "shared": 3,
            "total": 76,
            "value": 34.21052631578947
          },
          {
            "team": "Texans",
            "players": [
              {
                "team": "Texans",
                "id": "555223160",
                "label": "Amir Foster",
                "count": 58,
                "yards": 253
              },
              {
                "team": "Texans",
                "id": "555222674",
                "label": "Woody Marks",
                "count": 33,
                "yards": 112
              }
            ],
            "shared": 6,
            "total": 101,
            "value": 32.67326732673267
          },
          {
            "team": "Buccaneers",
            "players": [
              {
                "team": "Buccaneers",
                "id": "555222254",
                "label": "Bucky Irving",
                "count": 69,
                "yards": 352
              },
              {
                "team": "Buccaneers",
                "id": "555221900",
                "label": "Kenny Gainwell",
                "count": 34,
                "yards": 244
              }
            ],
            "shared": 6,
            "total": 111,
            "value": 30.63063063063063
          },
          {
            "team": "Commanders",
            "players": [
              {
                "team": "Commanders",
                "id": "555223868",
                "label": "DeMarco Fowler",
                "count": 71,
                "yards": 441
              },
              {
                "team": "Commanders",
                "id": "555221573",
                "label": "Jacory Croskey-Merritt",
                "count": 21,
                "yards": 49
              }
            ],
            "shared": 5,
            "total": 92,
            "value": 22.82608695652174
          },
          {
            "team": "Steelers",
            "players": [
              {
                "team": "Steelers",
                "id": "555221700",
                "label": "Rico Dowdle",
                "count": 44,
                "yards": 229
              },
              {
                "team": "Steelers",
                "id": "555223831",
                "label": "Jaylen Warren",
                "count": 13,
                "yards": 59
              }
            ],
            "shared": 4,
            "total": 57,
            "value": 22.80701754385965
          },
          {
            "team": "Panthers",
            "players": [
              {
                "team": "Panthers",
                "id": "555221318",
                "label": "Jonathon Brooks",
                "count": 85,
                "yards": 291
              },
              {
                "team": "Panthers",
                "id": "555222203",
                "label": "Chuba Hubbard",
                "count": 22,
                "yards": 97
              }
            ],
            "shared": 5,
            "total": 107,
            "value": 20.560747663551403
          },
          {
            "team": "Eagles",
            "players": [
              {
                "team": "Eagles",
                "id": "555221132",
                "label": "Saquon Barkley",
                "count": 107,
                "yards": 696
              },
              {
                "team": "Eagles",
                "id": "555223420",
                "label": "Will Shipley",
                "count": 26,
                "yards": 77
              }
            ],
            "shared": 6,
            "total": 133,
            "value": 19.548872180451127
          },
          {
            "team": "Chargers",
            "players": [
              {
                "team": "Chargers",
                "id": "555222044",
                "label": "Omarion Hampton",
                "count": 91,
                "yards": 435
              },
              {
                "team": "Chargers",
                "id": "555223780",
                "label": "Kimani Vidal",
                "count": 22,
                "yards": 174
              }
            ],
            "shared": 6,
            "total": 118,
            "value": 18.64406779661017
          },
          {
            "team": "Dolphins",
            "players": [
              {
                "team": "Dolphins",
                "id": "555223447",
                "label": "Cam Skattebo",
                "count": 60,
                "yards": 351
              },
              {
                "team": "Dolphins",
                "id": "555221214",
                "label": "Tank Bigsby",
                "count": 14,
                "yards": 198
              }
            ],
            "shared": 3,
            "total": 77,
            "value": 18.181818181818183
          },
          {
            "team": "Bears",
            "players": [
              {
                "team": "Bears",
                "id": "555223592",
                "label": "D'Andre Swift",
                "count": 51,
                "yards": 162
              },
              {
                "team": "Bears",
                "id": "555223387",
                "label": "Jadin Wheeler",
                "count": 12,
                "yards": 19
              }
            ],
            "shared": 3,
            "total": 66,
            "value": 18.181818181818183
          },
          {
            "team": "Vikings",
            "players": [
              {
                "team": "Vikings",
                "id": "555221478",
                "label": "Demond Claiborne",
                "count": 91,
                "yards": 450
              },
              {
                "team": "Vikings",
                "id": "555221811",
                "label": "Manuel Bernal",
                "count": 18,
                "yards": 63
              }
            ],
            "shared": 3,
            "total": 109,
            "value": 16.513761467889907
          },
          {
            "team": "Rams",
            "players": [
              {
                "team": "Rams",
                "id": "555223781",
                "label": "Delbert Booker",
                "count": 73,
                "yards": 356
              },
              {
                "team": "Rams",
                "id": "555221555",
                "label": "Blake Corum",
                "count": 16,
                "yards": 166
              }
            ],
            "shared": 3,
            "total": 98,
            "value": 16.3265306122449
          },
          {
            "team": "Jets",
            "players": [
              {
                "team": "Jets",
                "id": "555222021",
                "label": "Breece Hall",
                "count": 77,
                "yards": 440
              },
              {
                "team": "Jets",
                "id": "555221029",
                "label": "Braelon Allen",
                "count": 15,
                "yards": 69
              }
            ],
            "shared": 4,
            "total": 92,
            "value": 16.304347826086957
          },
          {
            "team": "Lions",
            "players": [
              {
                "team": "Lions",
                "id": "555221925",
                "label": "Jahmyr Gibbs",
                "count": 93,
                "yards": 553
              },
              {
                "team": "Lions",
                "id": "555223047",
                "label": "Isiah Pacheco",
                "count": 19,
                "yards": 80
              }
            ],
            "shared": 4,
            "total": 117,
            "value": 16.23931623931624
          },
          {
            "team": "Giants",
            "players": [
              {
                "team": "Giants",
                "id": "555220998",
                "label": "De'Von Achane",
                "count": 83,
                "yards": 661
              },
              {
                "team": "Giants",
                "id": "555223688",
                "label": "Derron Tulloch",
                "count": 11,
                "yards": 59
              }
            ],
            "shared": 4,
            "total": 104,
            "value": 10.576923076923077
          },
          {
            "team": "Cardinals",
            "players": [
              {
                "team": "Cardinals",
                "id": "555221151",
                "label": "Enrique Morales",
                "count": 75,
                "yards": 317
              },
              {
                "team": "Cardinals",
                "id": "555221042",
                "label": "Tyler Allgeier",
                "count": 9,
                "yards": 19
              }
            ],
            "shared": 4,
            "total": 86,
            "value": 10.465116279069768
          },
          {
            "team": "Colts",
            "players": [
              {
                "team": "Colts",
                "id": "555223616",
                "label": "Jonathan Taylor",
                "count": 72,
                "yards": 457
              },
              {
                "team": "Colts",
                "id": "555221683",
                "label": "J.K. Dobbins",
                "count": 8,
                "yards": 37
              }
            ],
            "shared": 3,
            "total": 83,
            "value": 9.63855421686747
          },
          {
            "team": "Ravens",
            "players": [
              {
                "team": "Ravens",
                "id": "555222121",
                "label": "Derrick Henry",
                "count": 47,
                "yards": 180
              },
              {
                "team": "Ravens",
                "id": "555221024",
                "label": "Rasheen Ali",
                "count": 5,
                "yards": 19
              }
            ],
            "shared": 3,
            "total": 52,
            "value": 9.615384615384615
          },
          {
            "team": "Seahawks",
            "players": [
              {
                "team": "Seahawks",
                "id": "555223156",
                "label": "Jadarian Price",
                "count": 96,
                "yards": 437
              },
              {
                "team": "Seahawks",
                "id": "555222422",
                "label": "Ciante Majette",
                "count": 9,
                "yards": 36
              }
            ],
            "shared": 4,
            "total": 106,
            "value": 8.49056603773585
          },
          {
            "team": "Patriots",
            "players": [
              {
                "team": "Patriots",
                "id": "555222115",
                "label": "TreVeyon Henderson",
                "count": 77,
                "yards": 412
              },
              {
                "team": "Patriots",
                "id": "555222810",
                "label": "Kendre Miller",
                "count": 7,
                "yards": 20
              }
            ],
            "shared": 3,
            "total": 84,
            "value": 8.333333333333334
          },
          {
            "team": "Broncos",
            "players": [
              {
                "team": "Broncos",
                "id": "555222086",
                "label": "RJ Harvey",
                "count": 66,
                "yards": 384
              },
              {
                "team": "Broncos",
                "id": "555223118",
                "label": "Dameon Pierce",
                "count": 6,
                "yards": 8
              }
            ],
            "shared": 3,
            "total": 76,
            "value": 7.894736842105263
          },
          {
            "team": "Raiders",
            "players": [
              {
                "team": "Raiders",
                "id": "555222313",
                "label": "Ashton Jeanty",
                "count": 97,
                "yards": 423
              },
              {
                "team": "Raiders",
                "id": "555223834",
                "label": "Mike Washington Jr.",
                "count": 5,
                "yards": 39
              }
            ],
            "shared": 4,
            "total": 102,
            "value": 4.901960784313726
          },
          {
            "team": "Falcons",
            "players": [
              {
                "team": "Falcons",
                "id": "555223271",
                "label": "Bijan Robinson",
                "count": 103,
                "yards": 639
              },
              {
                "team": "Falcons",
                "id": "555223556",
                "label": "Derek Harris",
                "count": 4,
                "yards": 17
              }
            ],
            "shared": 3,
            "total": 107,
            "value": 3.7383177570093458
          },
          {
            "team": "Packers",
            "players": [
              {
                "team": "Packers",
                "id": "555222297",
                "label": "Josh Jacobs",
                "count": 65,
                "yards": 328
              },
              {
                "team": "Packers",
                "id": "555222362",
                "label": "Kaleb Johnson",
                "count": 36,
                "yards": 186
              }
            ],
            "shared": 1,
            "total": 112,
            "value": 32.142857142857146
          },
          {
            "team": "Jaguars",
            "players": [
              {
                "team": "Jaguars",
                "id": "555223744",
                "label": "Bhayshul Tuten",
                "count": 49,
                "yards": 344
              },
              {
                "team": "Jaguars",
                "id": "555221039",
                "label": "LeQuint Allen Jr",
                "count": 15,
                "yards": 63
              }
            ],
            "shared": 1,
            "total": 66,
            "value": 22.727272727272727
          },
          {
            "team": "Saints",
            "players": [
              {
                "team": "Saints",
                "id": "555221784",
                "label": "Travis Etienne Jr",
                "count": 71,
                "yards": 474
              },
              {
                "team": "Saints",
                "id": "555221454",
                "label": "Ty Chandler",
                "count": 9,
                "yards": 22
              }
            ],
            "shared": 1,
            "total": 95,
            "value": 9.473684210526315
          },
          {
            "team": "Bengals",
            "players": [
              {
                "team": "Bengals",
                "id": "555221337",
                "label": "Chase Brown",
                "count": 60,
                "yards": 310
              },
              {
                "team": "Bengals",
                "id": "555221324",
                "label": "Tahj Brooks",
                "count": 4,
                "yards": 48
              }
            ],
            "shared": 2,
            "total": 64,
            "value": 6.25
          },
          {
            "team": "Chiefs",
            "players": [
              {
                "team": "Chiefs",
                "id": "555223806",
                "label": "Kenneth Walker",
                "count": 116,
                "yards": 593
              },
              {
                "team": "Chiefs",
                "id": "555223474",
                "label": "Brashard Smith",
                "count": 2,
                "yards": 18
              }
            ],
            "shared": 2,
            "total": 118,
            "value": 1.694915254237288
          },
          {
            "team": "49ers",
            "players": [
              {
                "team": "49ers",
                "id": "555222713",
                "label": "Christian McCaffrey",
                "count": 68,
                "yards": 254
              },
              {
                "team": "49ers",
                "id": "555221220",
                "label": "Kaelon Black",
                "count": 1,
                "yards": 3
              }
            ],
            "shared": 1,
            "total": 69,
            "value": 1.4492753623188406
          },
          {
            "team": "Bills",
            "players": [
              {
                "team": "Bills",
                "id": "555221534",
                "label": "James Cook III",
                "count": 60,
                "yards": 344
              }
            ],
            "shared": 0,
            "total": 60,
            "value": 0
          }
        ],
        "recent": [
          {
            "team": "Eagles",
            "players": [
              {
                "team": "Eagles",
                "id": "555221132",
                "label": "Saquon Barkley",
                "count": 27,
                "yards": 125
              },
              {
                "team": "Eagles",
                "id": "555223420",
                "label": "Will Shipley",
                "count": 20,
                "yards": 64
              }
            ],
            "shared": 2,
            "total": 47,
            "value": 42.5531914893617
          },
          {
            "team": "Texans",
            "players": [
              {
                "team": "Texans",
                "id": "555222674",
                "label": "Woody Marks",
                "count": 17,
                "yards": 50
              },
              {
                "team": "Texans",
                "id": "555223160",
                "label": "Amir Foster",
                "count": 12,
                "yards": 29
              }
            ],
            "shared": 2,
            "total": 31,
            "value": 38.70967741935484
          },
          {
            "team": "Buccaneers",
            "players": [
              {
                "team": "Buccaneers",
                "id": "555222254",
                "label": "Bucky Irving",
                "count": 22,
                "yards": 173
              },
              {
                "team": "Buccaneers",
                "id": "555221900",
                "label": "Kenny Gainwell",
                "count": 11,
                "yards": 81
              }
            ],
            "shared": 2,
            "total": 34,
            "value": 32.35294117647059
          },
          {
            "team": "Dolphins",
            "players": [
              {
                "team": "Dolphins",
                "id": "555223447",
                "label": "Cam Skattebo",
                "count": 22,
                "yards": 157
              },
              {
                "team": "Dolphins",
                "id": "555221214",
                "label": "Tank Bigsby",
                "count": 9,
                "yards": 154
              }
            ],
            "shared": 2,
            "total": 31,
            "value": 29.032258064516128
          },
          {
            "team": "Panthers",
            "players": [
              {
                "team": "Panthers",
                "id": "555221318",
                "label": "Jonathon Brooks",
                "count": 28,
                "yards": 88
              },
              {
                "team": "Panthers",
                "id": "555222203",
                "label": "Chuba Hubbard",
                "count": 10,
                "yards": 15
              }
            ],
            "shared": 2,
            "total": 38,
            "value": 26.31578947368421
          },
          {
            "team": "Jets",
            "players": [
              {
                "team": "Jets",
                "id": "555222021",
                "label": "Breece Hall",
                "count": 34,
                "yards": 228
              },
              {
                "team": "Jets",
                "id": "555221029",
                "label": "Braelon Allen",
                "count": 6,
                "yards": 33
              }
            ],
            "shared": 2,
            "total": 40,
            "value": 15
          },
          {
            "team": "Chargers",
            "players": [
              {
                "team": "Chargers",
                "id": "555222044",
                "label": "Omarion Hampton",
                "count": 33,
                "yards": 112
              },
              {
                "team": "Chargers",
                "id": "555223780",
                "label": "Kimani Vidal",
                "count": 6,
                "yards": 90
              }
            ],
            "shared": 2,
            "total": 42,
            "value": 14.285714285714286
          },
          {
            "team": "Commanders",
            "players": [
              {
                "team": "Commanders",
                "id": "555223868",
                "label": "DeMarco Fowler",
                "count": 21,
                "yards": 73
              },
              {
                "team": "Commanders",
                "id": "555221573",
                "label": "Jacory Croskey-Merritt",
                "count": 3,
                "yards": 10
              }
            ],
            "shared": 2,
            "total": 24,
            "value": 12.5
          },
          {
            "team": "Giants",
            "players": [
              {
                "team": "Giants",
                "id": "555220998",
                "label": "De'Von Achane",
                "count": 25,
                "yards": 154
              },
              {
                "team": "Giants",
                "id": "555223688",
                "label": "Derron Tulloch",
                "count": 4,
                "yards": 16
              }
            ],
            "shared": 2,
            "total": 33,
            "value": 12.121212121212121
          },
          {
            "team": "Rams",
            "players": [
              {
                "team": "Rams",
                "id": "555223781",
                "label": "Delbert Booker",
                "count": 31,
                "yards": 188
              },
              {
                "team": "Rams",
                "id": "555223933",
                "label": "Kyren Williams",
                "count": 4,
                "yards": 55
              }
            ],
            "shared": 2,
            "total": 37,
            "value": 10.81081081081081
          },
          {
            "team": "Lions",
            "players": [
              {
                "team": "Lions",
                "id": "555221925",
                "label": "Jahmyr Gibbs",
                "count": 37,
                "yards": 179
              },
              {
                "team": "Lions",
                "id": "555221854",
                "label": "Jerome Ford",
                "count": 2,
                "yards": 1
              }
            ],
            "shared": 2,
            "total": 40,
            "value": 5
          },
          {
            "team": "Bears",
            "players": [
              {
                "team": "Bears",
                "id": "555223592",
                "label": "D'Andre Swift",
                "count": 4,
                "yards": 5
              },
              {
                "team": "Bears",
                "id": "555223387",
                "label": "Jadin Wheeler",
                "count": 4,
                "yards": 0
              }
            ],
            "shared": 1,
            "total": 9,
            "value": 44.44444444444444
          },
          {
            "team": "Steelers",
            "players": [
              {
                "team": "Steelers",
                "id": "555221700",
                "label": "Rico Dowdle",
                "count": 8,
                "yards": 55
              },
              {
                "team": "Steelers",
                "id": "555223831",
                "label": "Jaylen Warren",
                "count": 6,
                "yards": 29
              }
            ],
            "shared": 1,
            "total": 14,
            "value": 42.857142857142854
          },
          {
            "team": "Vikings",
            "players": [
              {
                "team": "Vikings",
                "id": "555221478",
                "label": "Demond Claiborne",
                "count": 29,
                "yards": 129
              },
              {
                "team": "Vikings",
                "id": "555221811",
                "label": "Manuel Bernal",
                "count": 7,
                "yards": 34
              }
            ],
            "shared": 1,
            "total": 36,
            "value": 19.444444444444443
          },
          {
            "team": "Cowboys",
            "players": [
              {
                "team": "Cowboys",
                "id": "555221235",
                "label": "Jaydon Blue",
                "count": 17,
                "yards": 100
              },
              {
                "team": "Cowboys",
                "id": "555222686",
                "label": "Damien Martinez",
                "count": 4,
                "yards": 86
              }
            ],
            "shared": 1,
            "total": 21,
            "value": 19.047619047619047
          },
          {
            "team": "Browns",
            "players": [
              {
                "team": "Browns",
                "id": "555223344",
                "label": "Dylan Sampson",
                "count": 9,
                "yards": 49
              },
              {
                "team": "Browns",
                "id": "555221455",
                "label": "Zach Charbonnet",
                "count": 2,
                "yards": 25
              }
            ],
            "shared": 1,
            "total": 12,
            "value": 16.666666666666668
          },
          {
            "team": "Broncos",
            "players": [
              {
                "team": "Broncos",
                "id": "555222086",
                "label": "RJ Harvey",
                "count": 15,
                "yards": 96
              },
              {
                "team": "Broncos",
                "id": "555223118",
                "label": "Dameon Pierce",
                "count": 2,
                "yards": 2
              }
            ],
            "shared": 1,
            "total": 17,
            "value": 11.764705882352942
          },
          {
            "team": "Raiders",
            "players": [
              {
                "team": "Raiders",
                "id": "555222313",
                "label": "Ashton Jeanty",
                "count": 33,
                "yards": 106
              },
              {
                "team": "Raiders",
                "id": "555223834",
                "label": "Mike Washington Jr.",
                "count": 2,
                "yards": 20
              }
            ],
            "shared": 1,
            "total": 35,
            "value": 5.714285714285714
          },
          {
            "team": "Packers",
            "players": [
              {
                "team": "Packers",
                "id": "555222297",
                "label": "Josh Jacobs",
                "count": 43,
                "yards": 163
              },
              {
                "team": "Packers",
                "id": "555222362",
                "label": "Kaleb Johnson",
                "count": 2,
                "yards": 6
              }
            ],
            "shared": 1,
            "total": 45,
            "value": 4.444444444444445
          },
          {
            "team": "Seahawks",
            "players": [
              {
                "team": "Seahawks",
                "id": "555223156",
                "label": "Jadarian Price",
                "count": 22,
                "yards": 86
              },
              {
                "team": "Seahawks",
                "id": "555222422",
                "label": "Ciante Majette",
                "count": 1,
                "yards": 2
              }
            ],
            "shared": 1,
            "total": 23,
            "value": 4.3478260869565215
          },
          {
            "team": "Saints",
            "players": [
              {
                "team": "Saints",
                "id": "555221784",
                "label": "Travis Etienne Jr",
                "count": 24,
                "yards": 201
              },
              {
                "team": "Saints",
                "id": "555221746",
                "label": "Donovan Edwards",
                "count": 1,
                "yards": 2
              }
            ],
            "shared": 1,
            "total": 25,
            "value": 4
          },
          {
            "team": "Cardinals",
            "players": [
              {
                "team": "Cardinals",
                "id": "555221151",
                "label": "Enrique Morales",
                "count": 32,
                "yards": 158
              },
              {
                "team": "Cardinals",
                "id": "555221042",
                "label": "Tyler Allgeier",
                "count": 1,
                "yards": 3
              }
            ],
            "shared": 1,
            "total": 33,
            "value": 3.0303030303030303
          },
          {
            "team": "Chiefs",
            "players": [
              {
                "team": "Chiefs",
                "id": "555223806",
                "label": "Kenneth Walker",
                "count": 37,
                "yards": 286
              },
              {
                "team": "Chiefs",
                "id": "555223474",
                "label": "Brashard Smith",
                "count": 1,
                "yards": 4
              }
            ],
            "shared": 1,
            "total": 38,
            "value": 2.6315789473684212
          },
          {
            "team": "Falcons",
            "players": [
              {
                "team": "Falcons",
                "id": "555223271",
                "label": "Bijan Robinson",
                "count": 39,
                "yards": 269
              },
              {
                "team": "Falcons",
                "id": "555223556",
                "label": "Derek Harris",
                "count": 1,
                "yards": 9
              }
            ],
            "shared": 1,
            "total": 40,
            "value": 2.5
          },
          {
            "team": "49ers",
            "players": [
              {
                "team": "49ers",
                "id": "555222713",
                "label": "Christian McCaffrey",
                "count": 13,
                "yards": 44
              }
            ],
            "shared": 0,
            "total": 13,
            "value": 0
          },
          {
            "team": "Bengals",
            "players": [
              {
                "team": "Bengals",
                "id": "555221337",
                "label": "Chase Brown",
                "count": 15,
                "yards": 82
              }
            ],
            "shared": 0,
            "total": 15,
            "value": 0
          },
          {
            "team": "Patriots",
            "players": [
              {
                "team": "Patriots",
                "id": "555222115",
                "label": "TreVeyon Henderson",
                "count": 29,
                "yards": 183
              }
            ],
            "shared": 0,
            "total": 29,
            "value": 0
          },
          {
            "team": "Bills",
            "players": [
              {
                "team": "Bills",
                "id": "555221534",
                "label": "James Cook III",
                "count": 19,
                "yards": 105
              }
            ],
            "shared": 0,
            "total": 19,
            "value": 0
          },
          {
            "team": "Jaguars",
            "players": [
              {
                "team": "Jaguars",
                "id": "555223744",
                "label": "Bhayshul Tuten",
                "count": 25,
                "yards": 162
              }
            ],
            "shared": 0,
            "total": 25,
            "value": 0
          },
          {
            "team": "Colts",
            "players": [
              {
                "team": "Colts",
                "id": "555223616",
                "label": "Jonathan Taylor",
                "count": 12,
                "yards": 33
              }
            ],
            "shared": 0,
            "total": 12,
            "value": 0
          }
        ]
      }
    },
    {
      "rubric": "Без поражений",
      "title": "У всех 6–0. Спокойно только болельщикам Giants",
      "paragraphs": [
        "В этом сезоне команды, набравшие хотя бы 30 очков, выиграли 49 матчей из 54. Два из пяти поражений им устроили Jets.",
        "Один раз Jets пропустили 31 очко и набрали 34. Chargers подняли планку до 42. Jets ответили 44.",
        "На этой неделе Jets для победы хватило 30 очков против 27 у Patriots. Во всех трёх матчах они обыграли команды, которые на старте сезона стояли выше по Elo.",
        "У соседей по стадиону совсем другая жизнь. Из пяти последних соперников Giants ближе всех к победе был Вашингтон. Он уступил 16 очков.",
        "А Jaguars за последние две недели хватило четырёх очков запаса на две победы. Сначала 23:20 с Тампой, теперь 14:13 с Хьюстоном.",
        "На двенадцатой неделе Jets сыграют с Jaguars, на шестнадцатой — с Giants. Кто из этой тройки первым проиграет?"
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554651",
      "linkLabel": "Протокол Patriots — Jets",
      "editorial": {
        "mechanism": "schedule",
        "heroes": "Giants, Jets, Jaguars",
        "conclusion": "Jets трижды обыграли команды с более высоким стартовым Elo, Giants и Jaguars с такими ещё не встречались.",
        "question": "Кто из этой тройки первым проиграет?"
      },
      "chart": {
        "visual": "calendar",
        "title": "С каким запасом побеждали",
        "unit": "разница очков",
        "period": "Недели 1–6",
        "note": "Красным выделены победы в три очка или меньше. Под логотипом соперника — разница в счёте. Нажмите на него, чтобы открыть протокол.",
        "teams": [
          "Giants",
          "Jets",
          "Jaguars"
        ],
        "rows": [
          {
            "week": 1,
            "gameId": "45554584",
            "team": "Giants",
            "opponent": "Cowboys",
            "teamScore": 17,
            "opponentScore": 10,
            "value": 7
          },
          {
            "week": 1,
            "gameId": "45554572",
            "team": "Jaguars",
            "opponent": "Falcons",
            "teamScore": 34,
            "opponentScore": 22,
            "value": 12
          },
          {
            "week": 2,
            "gameId": "45554600",
            "team": "Giants",
            "opponent": "Rams",
            "teamScore": 33,
            "opponentScore": 10,
            "value": 23
          },
          {
            "week": 2,
            "gameId": "45554589",
            "team": "Jets",
            "opponent": "Bills",
            "teamScore": 39,
            "opponentScore": 9,
            "value": 30
          },
          {
            "week": 3,
            "gameId": "45554609",
            "team": "Giants",
            "opponent": "Eagles",
            "teamScore": 31,
            "opponentScore": 13,
            "value": 18
          },
          {
            "week": 3,
            "gameId": "45554610",
            "team": "Jaguars",
            "opponent": "Bills",
            "teamScore": 35,
            "opponentScore": 0,
            "value": 35
          },
          {
            "week": 3,
            "gameId": "45554604",
            "team": "Jets",
            "opponent": "Cowboys",
            "teamScore": 34,
            "opponentScore": 31,
            "value": 3
          },
          {
            "week": 4,
            "gameId": "45554621",
            "team": "Giants",
            "opponent": "Bills",
            "teamScore": 49,
            "opponentScore": 28,
            "value": 21
          },
          {
            "week": 4,
            "gameId": "45554628",
            "team": "Jets",
            "opponent": "Colts",
            "teamScore": 38,
            "opponentScore": 24,
            "value": 14
          },
          {
            "week": 5,
            "gameId": "45554638",
            "team": "Giants",
            "opponent": "Commanders",
            "teamScore": 37,
            "opponentScore": 21,
            "value": 16
          },
          {
            "week": 5,
            "gameId": "45554648",
            "team": "Jaguars",
            "opponent": "Buccaneers",
            "teamScore": 23,
            "opponentScore": 20,
            "value": 3
          },
          {
            "week": 5,
            "gameId": "45554637",
            "team": "Jets",
            "opponent": "Chargers",
            "teamScore": 44,
            "opponentScore": 42,
            "value": 2
          },
          {
            "week": 6,
            "gameId": "45554664",
            "team": "Giants",
            "opponent": "Eagles",
            "teamScore": 41,
            "opponentScore": 7,
            "value": 34
          },
          {
            "week": 6,
            "gameId": "45554663",
            "team": "Jaguars",
            "opponent": "Texans",
            "teamScore": 14,
            "opponentScore": 13,
            "value": 1
          },
          {
            "week": 6,
            "gameId": "45554651",
            "team": "Jets",
            "opponent": "Patriots",
            "teamScore": 30,
            "opponentScore": 27,
            "value": 3
          }
        ]
      },
      "teaser": "Три дороги к 6–0",
      "teaserTeam": "Jets",
      "featured": true
    },
    {
      "rubric": "NFC East",
      "title": "У обоих 2–4. Между ними 90 очков",
      "paragraphs": [
        "У Вашингтона и Филадельфии результаты по неделям можно списывать друг у друга. Две победы на старте, потом четыре поражения подряд.",
        "У Eagles разница очков уже минус 70. А Вашингтон до сих пор живёт на то, что отложил в первых двух турах. Тогда у Bills и Panthers выиграли в сумме 52 очка. Из них ещё 20 осталось."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554652",
      "linkLabel": "Протокол Lions — Commanders",
      "editorial": {
        "mechanism": "division-race",
        "heroes": "Eagles, Commanders",
        "conclusion": "Два старта 2–0 сменились сериями 0–4."
      }
    },
    {
      "rubric": "NFC South",
      "title": "Пеникс дважды нашёл Троя Андерсена",
      "paragraphs": [
        "В первых двух турах Тампа пропустила 86 очков. За следующие четыре — всего 75. Последними в гости приехали Falcons, у которых к тому моменту было три победы подряд.",
        "На этот раз Атланта набрала 14 очков и проиграла в тачдаун. Четыре паса Майкла Пеникса поймали защитники Тампы. Два из них достались Трою Андерсену."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554653",
      "linkLabel": "Протокол Buccaneers — Falcons",
      "editorial": {
        "mechanism": "style-change",
        "heroes": "Buccaneers",
        "conclusion": "В первых двух матчах Тампа пропускала в среднем по 43 очка, в следующих четырёх — меньше 19."
      }
    },
    {
      "rubric": "Канзас-Сити",
      "title": "У Махоумса наконец два нуля",
      "paragraphs": [
        "Пять матчей подряд соперники Chiefs делали две вещи. Хотя бы раз за игру укладывали Махоумса на газон и хотя бы раз перехватывали его пас.",
        "Против Steelers он бросил 24 раза. Ни одного перехвата, ни одного сэка. А два из трёх его тачдаунов поймали Кеннет Уокер и Джейлен Роялс. У обоих это был единственный приём за матч."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554658",
      "linkLabel": "Протокол Chiefs — Steelers",
      "editorial": {
        "mechanism": "turnover-margin",
        "heroes": "Patrick Mahomes",
        "conclusion": "Первый матч без перехвата и сэка."
      }
    },
    {
      "rubric": "По всей лиге",
      "title": "Гостям достались четыре победы из тринадцати",
      "paragraphs": [
        "В первых двух турах хозяева выиграли 12 матчей из 29. В последних двух — 18 из 27.",
        "Самый убедительный приём гостям устроили Giants. Филадельфии они позволили набрать семь очков. Сами набрали 41."
      ],
      "href": "https://neonsportz.com/leagues/MEGA/games/45554664",
      "linkLabel": "Протокол Giants — Eagles",
      "editorial": {
        "mechanism": "home-field",
        "heroes": "Хозяева поля",
        "conclusion": "Хозяева выиграли 18 из 27 последних игр против 12 из 29 на старте."
      }
    }
  ],
  "numbers": [
    {
      "team": "Lions",
      "value": 21,
      "caption": "очко набрали сразу шесть победителей тура. За пять предыдущих недель с 21 очком выигрывали всего трижды."
    },
    {
      "team": "Saints",
      "value": "−7",
      "caption": "ярдов на трёх приёмах у Трэвиса Этьенна против Аризоны. На выносе дела пошли получше — 122 ярда и тачдаун."
    },
    {
      "team": "Raiders",
      "value": 4,
      "caption": "точных паса у Фернандо Мендосы. Один — на 80 ярдов Джейлену Нейлору. Остальные три — на 82 в сумме."
    },
    {
      "team": "Steelers",
      "value": 14,
      "caption": "ярдов за три выноса у ресивера Майкла Питтмана. Этого хватило, чтобы занести оба тачдауна Питтсбурга."
    },
    {
      "team": "Packers",
      "value": 135,
      "caption": "ярдов на приёме у Такера Крафта. Все остальные игроки Грин-Бея вместе набрали 127."
    },
    {
      "team": "Bengals",
      "value": 2,
      "caption": "приёма у Джамарра Чейза, оба — тачдауны. У пяти его партнёров на всех десять приёмов и ни одного TD."
    },
    {
      "team": "Texans",
      "value": 1,
      "caption": "тэкл у Азиза Аль-Шаира. Пасы Тревора Лоуренса он перехватывал вдвое чаще. Хьюстон проиграл 13:14."
    },
    {
      "team": "Colts",
      "value": 125,
      "caption": "ярдов на трёх приёмах у Алека Пирса. Джош Аллен за весь матч набросал на восемь меньше."
    }
  ]
});
