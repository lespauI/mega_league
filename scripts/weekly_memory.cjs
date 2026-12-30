// The first three automatic covers and the hand-written fourth edition predate
// the structured registry. Only record stories actually published there.
const assert=require('node:assert/strict');
const legacy=[
  [1,'Ноль очков у Packers','Vikings, Packers','shutout','score','Vikings выиграли 10:0.'],
  [2,'34 очка и поражение Broncos','Broncos, Raiders','allplay','allplay','25 из 31 соперников набрали меньше Broncos.'],
  [3,'Dolphins выиграли с разницей в 41 очко','Dolphins, Titans','blowout','score','Самая крупная разница недели — 47:6.'],
  [4,'29 очков принесли бы Rams 19 побед из 29','Rams, Steelers','allplay','allplay','Steelers победили с 22 очками, Rams проиграли с 29.'],
  [4,'184 ярда по земле, один по воздуху','Saquon Barkley','role-split','bars','Баркли поймал единственный точный пас Eagles.'],
  [4,'Сэков больше, чем точных передач','Browns, Joe Fagnano','pressure','bars','Девять сэков против шести точных передач.'],
  [4,'Что скрывает среднее у 171-го пика?','Thurman Blackshear','outlier','bars','117 из 190 ярдов пришлись на один матч.','Удастся ли новичку снова стать одной из главных целей?']
].map(([week,title,heroes,mechanism,visual,conclusion,question])=>({season:2,week,title,heroes,mechanism,visual,conclusion,question}));

const mechanisms={
  'rating-cap':'границы формулы Passer Rating',
  'qb-moves':'результаты пасующих до и после смены клуба','free-agency':'вклад подписанных свободных агентов',
  'roster-turnover':'доля новичков клуба в результатах команды','league-scoring':'результативность лиги по сезонам',
  'rb-committee':'распределение выносов внутри пары раннинбеков',
  'qb-impact':'рейтинг QB против защиты относительно других соперников',
  'home-field':'результаты хозяев и гостей','division-race':'динамика внутри дивизиона',
  allplay:'очки против всех соперников',shutout:'сухой матч',blowout:'масштаб разгрома',
  'role-split':'распределение нагрузки по ролям',pressure:'давление на QB',outlier:'перекос среднего одной игрой',
  'dual-role':'необычное совмещение позиций','yards-score':'ярды против счёта','kick-value':'стоимость точных ударов',
  'scoring-role':'роль игрока в наборе очков','unique-defenders':'число разных авторов отборов мяча',
  'one-vs-unit':'игрок против целой группы','close-streak':'серия близких матчей',fumbles:'подборы фамблов',
  'field-position':'полевая позиция',efficiency:'отдача на попытку',dependence:'зависимость от одного игрока',
  'style-change':'смена стиля игры','draft-value':'результат относительно позиции драфта',
  'turnover-margin':'баланс потерь','red-zone':'эффективность в красной зоне','schedule':'сила календаря',
  'return-yards':'возвраты мяча','defensive-scoring':'очки защиты',penalties:'влияние штрафов'
};

function memory(issues,season,week){
  const previous=issues.filter(d=>d.season===season && d.week<week).sort((a,b)=>a.week-b.week);
  const history=legacy.filter(d=>d.season===season && d.week<week);
  for(const d of previous){
    for(const a of [d.lead,...d.briefs])history.push({season,week:d.week,title:a.title,rubric:a.rubric,
      visual:a.chart?.visual||null,heroes:a.editorial.heroes,mechanism:a.editorial.mechanism,
      conclusion:a.editorial.conclusion,question:a.editorial.question});
  }
  const lastThree=[...new Set(history.map(h=>h.week))].slice(-3);
  const blocked=[...new Set(history.filter(h=>lastThree.includes(h.week)).map(h=>h.mechanism))];
  const questions=history.filter(h=>h.question && !previous.some(d=>d.briefs.some(b=>
    b.previousWeek===h.week && b.quote?.includes(h.question)))).map(({week,question})=>({week,question}));
  return {history,blocked,questions,mechanisms};
}

function reviewStories(d,issues,rubricCount){
  const {history,blocked}=memory(issues,d.season,d.week);
  const seen=new Set(blocked);
  for(const [i,a] of [d.lead,...d.briefs].entries()){
    const e=a.editorial;
    const valid=s=>typeof s==='string' && s.trim().length>0;
    assert(e && valid(e.heroes) && valid(e.conclusion) && Object.hasOwn(mechanisms,e.mechanism),'Заполни editorial для '+a.title);
    if(a.chart?.visual==='allplay')assert.equal(e.mechanism,'allplay','Сравнение очков со всей лигой — allplay');
    assert(!seen.has(e.mechanism),'Повтор механики в номере или трёх предыдущих выпусках: '+e.mechanism);
    seen.add(e.mechanism);
    if(e.question!==undefined)assert(valid(e.question) && [a.title,...a.paragraphs,a.verdict].some(s=>s?.includes(e.question)),'Вопрос должен быть в тексте статьи');
    if(i>0 && i<=rubricCount){
      const last=history.filter(h=>h.rubric===a.rubric).at(-1);
      assert(last?.visual!==a.chart.visual,'Смени график рубрики '+a.rubric);
    }
    if(a.quote){
      const prior=issues.find(p=>p.season===d.season && p.week===a.previousWeek);
      const texts=prior?[prior.lead,...prior.briefs].flatMap(b=>[b.title,...b.paragraphs,b.verdict]):
        history.filter(h=>h.week===a.previousWeek).flatMap(h=>[h.title,h.question]);
      assert(texts.some(s=>s?.includes(a.quote)),'Нет такой цитаты в указанном выпуске');
    }
  }
}
module.exports={memory,reviewStories};
