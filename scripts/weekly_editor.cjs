const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const editionRubrics=require('../analytics_ui/issue.js');
const root=path.resolve(__dirname,'..');

const {memory,reviewStories}=require('./weekly_memory.cjs');

function registered(source=fs.readFileSync(path.join(root,'analytics_ui/article.js'),'utf8')){
  const registry={};
  require('node:vm').runInNewContext(source,{window:registry});
  return registry.weeklyArticle;
}

function job(data,issues=registered().issues) {
  const {seasonNumber:season,weekIndex,period,snapshotId}=data.weekly;
  const week=weekIndex+1, key=`s${season}-w${week}`;
  const directory=`.cache/weekly-editor/${key}-${snapshotId}`;
  const plan=`.cache/weekly-editor/plans/${key}.json`;
  return {season,week,played:period.completedGames,scheduled:period.scheduledGames,snapshotId,
    mode:'выпуск',rubrics:editionRubrics(),optionalRubric:'Переобуваемся',...memory(issues,season,week),directory,draft:directory+'/draft.json',
    plan:fs.existsSync(path.join(root,plan))?plan:null,
    gameIds:[...new Set(eligible(data,week).map(g=>g.gameId))],
    instructions:'Выполни разделы 3–5 analytics_ui/ARTICLE.md по analytics_ui/EDITOR.md. Пересчитай план на полном туре. Проверь графику через node scripts/weekly_pitch.cjs --preview до установки.'};
}

function prepare(task,workspace=root) {
  const dir=path.join(workspace,task.directory);
  fs.mkdirSync(dir,{recursive:true});
  fs.writeFileSync(path.join(dir,'task.json'),JSON.stringify(task,null,2)+'\n');
  console.log(task.directory+'/task.json',task.instructions);
}

function eligible(data,week) {
  return data.allplay.rows.filter(g=>g.weekIndex===week-1 && !g.forceWin && g.gameId &&
    Number.isFinite(g.teamScore) && Number.isFinite(g.opponentScore));
}

function leagueRows(data,week,visual) {
  const games=eligible(data,week);
  const box=data.performances[week-1];
  return games.map(g=>{
    const team=g.team;
    if(visual==='allplay')return {team,value:g.teamScore};
    const lines=box.appearances.filter(p=>p.team===team && p.game.id===g.gameId).map(p=>box.lines[p.id]);
    assert(lines.length && games.some(o=>o.gameId===g.gameId && o.team===g.opponent),'Нет протокола '+team);
    const sum=k=>lines.reduce((s,p)=>s+(p[k]||0),0);
    const fg=sum('fGMade'), xp=sum('xPMade');
    return {team,opponent:g.opponent,score:g.teamScore,fg,fa:sum('fGAtt'),xp,xa:sum('xPAtt'),value:3*fg+xp};
  });
}

function passingRows(data,week){
  const rows=[];
  for(let w=1;w<=week;w++){
    const games=new Set(eligible(data,w).map(g=>g.gameId));
    if(!games.size)continue;
    const box=data.performances[w-1];
    for(const p of box.appearances){
      if(!games.has(p.game.id)||!p.position||p.position==='QB')continue;
      const line=box.lines[p.id];
      if(line.passAtt>0)rows.push({week:w,gameId:p.game.id,team:p.team,id:p.playerId,label:p.name,
        position:p.position,attempts:line.passAtt,complete:line.passComp||0,value:line.passYds||0});
    }
  }
  assert(rows.length,'Нет пасов игроков других позиций');
  return rows;
}

function qbImpact(data,week){
  // Same passer rating as mega.stats.performance.aggregate, using pooled attempts.
  function rating(lines){
    const sum=k=>lines.reduce((n,l)=>n+l[k],0);
    const a=sum('passAtt');
    return [(sum('passComp')/a-.3)*5,(sum('passYds')/a-3)/4,
      sum('passTDs')/a*20,2.375-sum('passInts')/a*25]
      .reduce((n,x)=>n+Math.min(2.375,Math.max(0,x)),0)*100/6;
  }
  const players=new Map(), defenses=new Map();
  for(let w=1;w<=week;w++){
    const games=new Map(eligible(data,w).map(g=>[g.gameId,g]));
    if(!games.size)continue;
    const box=data.performances[w-1];
    for(const p of box.appearances){
      const g=games.get(p.game.id), line=box.lines[p.id];
      if(!g || p.position!=='QB' || !(line.passAtt>0))continue;
      const defense=p.team===g.team?g.opponent:g.team;
      if(!players.has(p.playerId))players.set(p.playerId,[]);
      players.get(p.playerId).push({defense,line,gameId:g.gameId,team:p.team,label:p.name,week:w});
    }
  }
  for(const games of players.values()){
    for(const {defense,line,...game} of games){
      if(line.passAtt<10)continue;
      const rest=games.filter(g=>g.defense!==defense).map(g=>g.line);
      if(rest.reduce((n,l)=>n+l.passAtt,0)<40)continue;
      const value=rating([line]), baseline=rating(rest);
      assert(Number.isFinite(value+baseline),'Неполная статистика QB');
      if(!defenses.has(defense))defenses.set(defense,[]);
      defenses.get(defense).push({...game,value,baseline});
    }
  }
  return [...defenses].filter(([,games])=>games.length>=4).map(([team,games])=>({
    team,games:games.sort((a,b)=>a.week-b.week),
    value:games.reduce((s,g)=>s+g.value-g.baseline,0)/games.length
  })).sort((a,b)=>a.value-b.value);
}

function backfieldRows(data,week,backs,start=1){
  const teams=new Map();
  for(let w=start;w<=week;w++){
    const games=new Set(eligible(data,w).map(g=>g.gameId));
    if(!games.size)continue;
    const box=data.performances[w-1];
    for(const p of box.appearances){
      if(!games.has(p.game.id))continue;
      const line=box.lines[p.id];
      if(backs && p.position!=='HB')continue;
      const count=(line.rushAtt||0)+(backs?0:line.recCatches||0);
      if(!count)continue;
      if(!teams.has(p.team))teams.set(p.team,new Map());
      const roster=teams.get(p.team);
      const player=roster.get(p.playerId)||{team:p.team,id:p.playerId,label:p.name,count:0};
      player.count+=count;
      if(backs){
        (player.weeks??=[]).push(w);
        player.yards=(player.yards||0)+(line.rushYds||0);
      }
      roster.set(p.playerId,player);
    }
  }
  return [...teams.values()].map(roster=>{
    const players=[...roster.values()].sort((a,b)=>b.count-a.count);
    const total=players.reduce((s,p)=>s+p.count,0);
    if(backs){
      const [first,second]=players;
      const shared=first.weeks.filter(w=>second?.weeks.includes(w)).length;
      return {team:first.team,players:players.slice(0,2).map(({weeks,...p})=>p),shared,total,value:100*(second?.count||0)/total};
    }
    return {...players[0],total,value:100*players[0].count/total};
  }).sort((a,b)=>{
    const threshold=Math.min(3,week-start+1);
    if(backs && (a.shared>=threshold)!==(b.shared>=threshold))return b.shared-a.shared;
    return b.value-a.value;
  });
}

function readerCopy(d,data,issues=registered().issues) {
  const {season,week,snapshotId,lead,briefs,numbers}=d;
  const clubs=new Set(data.teams.map(t=>t.names[0]));
  const text=v=>typeof v==='string' && v.trim().length>0 && !/<[^>]+>/.test(v);
  const value=v=>Number.isFinite(v)||text(v);
  const rubrics=editionRubrics(briefs);
  assert(briefs.length>=2 && briefs.length<=rubrics.length+5,'Нужны две рубрики и до пяти дополнительных заметок');
  assert.deepEqual(briefs.slice(0,2).map(b=>b.rubric),editionRubrics());
  for(const [i,b] of briefs.entries()){
    if(b.featured)assert(i===2 && rubrics.length===2 && b.chart && b.teaser && b.teaserTeam,'Проверь третью статью оглавления');
    if(i>=rubrics.length)assert(![...rubrics,'Переобуваемся'].includes(b.rubric),'Нарушен порядок рубрик');
    if(i!==2 || rubrics.length===2)assert(!b.quote && !b.previousWeek,'Цитата прошлого номера только в «Переобуваемся»');
  }
  assert(text(briefs[0].verdict),'Нужно решение редакции');
  if(rubrics.length===3){
    const follow=briefs[2];
    assert(text(follow.verdict) && text(follow.quote) && follow.previousWeek<week &&
      data.weeklyHistory.some(w=>w.weekIndex===follow.previousWeek-1),'Нужны цитата прошлого выпуска и вердикт');
  }
  assert(numbers.length>=2 && numbers.length<=9 && numbers.every(n=>clubs.has(n.team)&&value(n.value)&&text(n.caption)),'Цифры недели');
  assert(lead.coverTeams.length>=1 && lead.coverTeams.length<=(lead.chart?.visual==='qb-impact'?5:3) && new Set(lead.coverTeams).size===lead.coverTeams.length && lead.coverTeams.every(t=>clubs.has(t)) && text(lead.coverCaption),'Обложка');
  if(lead.split)assert(lead.split.length===2 && lead.split.every(s=>text(s.label)&&value(s.value)&&text(s.caption)),'Две роли');
  else if(lead.chart?.visual!=='qb-impact' || lead.coverTeams.length===1)assert(value(lead.coverStat),'Число обложки');
  const games=eligible(data,week);
  const visuals=new Set();
  for(const a of [lead,...briefs]){
    assert([a.title,a.rubric,a.linkLabel,a.href,...a.paragraphs].every(text) && a.paragraphs.length>=2,'Текст статьи');
    if(a.teaserTeam!==undefined)assert(clubs.has(a.teaserTeam),'Клуб в оглавлении');
    if(a.teaser!==undefined)assert(text(a.teaser),'Заголовок в оглавлении');
    const page=a.href.split(/[?#]/)[0];
    assert((/^[a-z]+\.html$/.test(page) && fs.existsSync(path.join(root,'analytics_ui',page))) ||
      games.some(g=>a.href==='https://neonsportz.com/leagues/MEGA/games/'+g.gameId),'Ссылка '+a.href);
    if(!a.chart && briefs.indexOf(a)>=rubrics.length)continue;
    const c=a.chart;
    assert([c.title,c.period,c.unit,c.note].every(text),'Подписи графика');
    visuals.add(c.visual);
    if(c.visual==='qb-impact'){
      const omit=c.omitTeams??[];
      assert(Array.isArray(omit) && omit.every(t=>clubs.has(t)),'Неизвестная защита');
      c.rows=qbImpact(data,week).map((r,i)=>({...r,rank:i+1})).filter(r=>!omit.includes(r.team));
      const required=a===lead?[...lead.coverTeams,c.team]:[c.team];
      assert(required.every(t=>c.rows.some(r=>r.team===t)),'Недостаточно сравнений QB');
    }else if(c.visual==='calendar'){
      assert(c.teams?.length>=2 && c.teams.every(t=>clubs.has(t)),'Клубы календаря');
      c.rows=Array.from({length:week},(_,i)=>eligible(data,i+1)).flat()
        .filter(g=>c.teams.includes(g.team))
        .map(({weekIndex,gameId,team,opponent,teamScore,opponentScore})=>
          ({week:weekIndex+1,gameId,team,opponent,teamScore,opponentScore,value:teamScore-opponentScore}));
      assert(c.teams.every(t=>c.rows.some(r=>r.team===t)),'Нет матчей для календаря');
    }else if(c.visual==='touches'||c.visual==='backfield'){
      c.rows=backfieldRows(data,week,c.visual==='backfield');
      if(c.visual==='backfield'){
        const teams=c.teams??[c.team];
        assert(Array.isArray(teams) && teams.length && new Set(teams).size===teams.length &&
          teams.every(team=>c.rows.some(r=>r.team===team)),'Проверь команды в сравнении HB');
        c.recent=week>2?backfieldRows(data,week,true,week-1):[];
      }
      assert(c.rows.length>=2,'Нет данных о касаниях');
    }else if(c.visual==='non-qb'){
      c.rows=passingRows(data,week);
    }else if(['kicks','allplay'].includes(c.visual)){
      c.rows=leagueRows(data,week,c.visual);
      assert(c.rows.some(r=>r.team===c.team),'Нет матча '+c.team);
    }else{
      assert(['trend','table','field','jerseys'].includes(c.visual),'Тип графика');
      const validRow=r=>clubs.has(r.team)&&text(r.label)&&Number.isFinite(r.value);
      assert(c.rows.length>=2 && c.rows.every(validRow),'Данные графика');
      for(const row of c.rows)if(row.parts){
        assert(c.visual==='field' && row.parts.length>=2 && row.parts.every(validRow) &&
          row.parts.reduce((s,r)=>s+r.value,0)===row.value,'Сумма ярдов не сходится');
      }
    }
  }
  assert(visuals.size>=3,'Нужны три разных вида графики');
  reviewStories(d,issues,rubrics.length);
  return {season,week,snapshotId,teamMarks:true,lead,briefs,numbers,...(d.radio?{radio:d.radio}:{})};
}

function finalize(d,data,issues=registered().issues){
  const task=job(data,issues);
  for(const key of ['mode','season','week','snapshotId','played','scheduled'])assert.equal(d[key],task[key],key);
  assert(task.played>0 && task.played===task.scheduled && data.weekly.period.complete,'Неполная неделя');
  assert(d.review?.approved===true && ['independent','self'].includes(d.review.mode),'Выпуск не вычитан');
  assert(Array.isArray(d.checks) && d.checks.length>=1+d.briefs.length+d.numbers.length &&
    d.checks.every(c=>task.gameIds.includes(c.gameId) && c.source?.trim() && c.calculation?.trim()),'Сверь протоколы и расчёты');
  return readerCopy(d,data,issues);
}

// Only compare retained stories. New facts may change the line-up and all values.
function checkPlan(plan,draft){
  const articles=[draft.lead,...draft.briefs];
  const format=a=>a.chart?.visual==='field' && a.chart.rows?.some(r=>r.parts)
    ? 'field+parts' : a.chart?.visual;
  for(const old of [plan.lead,...plan.briefs]){
    const key=old.editorial?.mechanism;
    const story=key && articles.find(a=>a.editorial.mechanism===key);
    if(!story)continue;
    const changed=(old.chart && format(old)!==format(story)) || (!!old.split!==!!story.split);
    if(changed)assert(draft.visualChanges?.[key]?.trim(),
      'Изменилась графика «'+story.title+'». Восстанови её или объясни замену в visualChanges.'+key);
  }
}

function previewSource(issue){
  return `if(!window.weeklyArticle.hasIssue(${issue.season},${issue.week-1}))window.weeklyArticle.register(${JSON.stringify(issue)});\n`;
}

// Every playable game is in, but the official calendar still has an open FW.
function pendingForce(data,{weekIndex,summary:s}){
  const power=data.power;
  const p=power?.period;
  return !!(s.forceWinsExcluded && s.scheduledGames>0 && s.completedGames===s.scheduledGames &&
    power?.weekIndex===weekIndex && p?.partial && p.scheduledGames===s.scheduledGames+s.forceWinsExcluded &&
    p.capturedGames>=s.completedGames && p.capturedGames<p.scheduledGames);
}

const home='<script defer src="../../analytics_ui/home.js"></script>';

function renderSpecial(template,dir,name,base,src,draft){
  const folder=path.join(root,'analytics_ui/specials/newyear-2026');
  const read=file=>fs.readFileSync(path.join(folder,file),'utf8');
  assert.deepEqual(draft,JSON.parse(read('issue.json')),'Проверь снимок спецвыпуска');
  const page=template.replace('<base href="docs/weekly/">',`<base href="${base}">`)
    .replace(/<title>.*?<\/title>/,()=>`<title>${base?'Черновик · ':''}${draft.title}</title>`)
    .replace(/  <link rel="stylesheet" href="(.*?)">/g,'  <style>@import url("$1") layer(portal);</style>')
    .replace(home,`<script defer src="../../analytics_ui/scorigami-26.js"></script>
<script defer src="../../analytics_ui/scorigami.js"></script>
<script defer src="${src}"></script>`)
    .replace('</head>',()=>`<style>
      @layer reset {
        :where(#annual,#annual *:not(svg *)), #annual *::before, #annual *::after { all:revert }
      }
      @scope (#annual) {
        ${fs.readFileSync(path.join(root,'analytics_ui/scorigami.css'),'utf8')}
        ${read('issue.css')}
      }
    </style></head>`)
    .replace(/<div class="strip" id="period"><\/div>\s*<main>.*?<\/main>/,()=>'<main id="annual">'+read('body.inc')+'</main>');
  assert(page.includes('<main id="annual">'),'Изменился шаблон главной');
  const file=path.join(dir,name+'.html');
  fs.writeFileSync(path.join(dir,base?name+'.js':src),`(()=>{\nconst snapshot=${read('snapshot.json')};\n${read('issue.js')}\n})();`);
  fs.writeFileSync(file,page);
  console.log(file);
  return file;
}

if(require.main===module){
  const dir=path.join(root,'docs/weekly');
  const draft=require('../analytics_ui/specials/newyear-2026/issue.json');
  assert.equal(draft.snapshotId,'98174b9f3f29e383');
  renderSpecial(fs.readFileSync(path.join(dir,'home.html'),'utf8'),dir,'newyear','','reports/newyear.js',draft);
}

function preview(data,draft,workspace=root){
  assert(['проба','выпуск'].includes(draft.mode),'Режим предпросмотра');
  const trial=draft.mode==='проба';
  const period=trial?data.power.period:data.weekly.period;
  const season=trial?period.seasonNumber:data.weekly.seasonNumber;
  const week=(trial?data.power.weekIndex:data.weekly.weekIndex)+1;
  const snapshotId=data.power.snapshotId;
  assert.equal(draft.snapshotId,snapshotId,'Обнови черновик по текущему снимку');
  assert.equal(draft.season,season);
  assert.equal(draft.week,week);
  assert.equal(draft.played,trial?period.capturedGames:period.completedGames);
  assert.equal(draft.scheduled,period.scheduledGames);
  const dir=path.join(workspace,'.cache/weekly-editor',`s${season}-w${week}-${snapshotId}`);
  fs.mkdirSync(dir,{recursive:true});
  const base=path.relative(dir,path.join(workspace,'docs/weekly')).split(path.sep).join('/')+'/';
  const special=draft.special==='newyear-2026';
  const name=special?'newyear-weekly':trial?'trial':'preview';
  const src=path.relative(path.join(workspace,'docs/weekly'),dir).split(path.sep).join('/')+'/'+name+'.js';

  const template=fs.readFileSync(path.join(root,'index.html'),'utf8');
  assert(template.includes(home) && template.includes('<base href="docs/weekly/">'),'Проверь шаблон главной');
  if(special){
    assert(trial,'Для предпросмотра спецвыпуска нужен режим пробы');
    return renderSpecial(template,dir,name,base,src,draft);
  }
  const issue=readerCopy(draft,data);
  const proof=trial && data.awards?.weeks.some(w=>pendingForce(data,w));
  const html=template.replace('<base href="docs/weekly/">',`<base href="${base}">`)
    .replace(home,`<script defer src="${src}"></script>`+(trial&&!proof?'':home))
    .replace('<title>', '<title>Черновик · ');
  const source=proof?previewSource(issue)+'window.weeklyArticle.proof=true;':trial?`
    Magazine.renderHead();
    document.querySelector('#period').textContent='Пробный выпуск · Неделя ${week} · ${draft.played} из ${draft.scheduled} матчей';
    const preview=MegaIssue.render(${JSON.stringify(issue)},MegaUI.homeClub);
    Magazine.main.innerHTML='<div class="front" id="story">'+preview.lead+preview.figures+'</div>'+preview.briefs;
    Magazine.main.querySelector('.mw-index')?.remove();
  `:previewSource(issue);
  fs.writeFileSync(path.join(dir,name+'.js'),source);
  const file=path.join(dir,name+'.html');
  fs.writeFileSync(file,html);
  console.log(file);
  return file;
}

function install(data,workspace=root) {
  const file=path.join(workspace,'analytics_ui/article.js');
  const original=fs.readFileSync(file,'utf8');
  const registry=registered(original);
  const task=job(data,registry.issues);
  assert(!registry.hasIssue(task.season,task.week-1),'Выпуск уже существует');
  const draft=JSON.parse(fs.readFileSync(path.join(workspace,task.draft),'utf8'));
  const issue=finalize(draft,data,registry.issues);
  const plan=path.join(workspace,'.cache/weekly-editor/plans',`s${task.season}-w${task.week}.json`);
  if(fs.existsSync(plan))checkPlan(JSON.parse(fs.readFileSync(plan,'utf8')),draft);
  const proof=path.join(workspace,task.directory,'preview.js');
  assert(fs.existsSync(proof) && fs.readFileSync(proof,'utf8')===previewSource(issue),
    'Сначала обнови и проверь предпросмотр: node scripts/weekly_pitch.cjs --preview');
  const line=`window.weeklyArticle.register(${JSON.stringify(issue,null,2)});`;
  const temp=file+'.'+process.pid+'.tmp';
  try {
    fs.writeFileSync(temp,original+'\n'+line+'\n',{flag:'wx'});
    assert.equal(fs.readFileSync(file,'utf8'),original,'Файл выпусков изменился');
    fs.renameSync(temp,file);
  } finally { fs.rmSync(temp,{force:true}); }
  console.log('Выпуск добавлен в analytics_ui/article.js. Проверь сайт и обложку.');
}
module.exports={pendingForce,job,prepare,readerCopy,finalize,install,preview,checkPlan};
