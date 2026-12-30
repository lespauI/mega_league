import assert from 'node:assert/strict';
import {issueState} from '../weekly_pitch.cjs';

const meta={snapshotId:'fixture',seasonNumber:2};
const summary=(weekIndex,completedGames,scheduledGames=14)=>({weekIndex,summary:{completedGames,scheduledGames}});
const data={
  awards:{...meta,weeks:[summary(0,2)]},allplay:meta,draft:meta,weekly:null
};
const written=(season,index)=>season===2 && index===0;
assert.equal(issueState(data,meta,written),'waiting');
data.awards.weeks=[summary(0,14),summary(1,2,16)];
assert.throws(()=>issueState(data,meta,written));
data.weekly={...meta,weekIndex:0,period:{complete:true,completedGames:14,scheduledGames:14},
  rows:Array.from({length:14},()=>({kind:'result'}))};
assert.equal(issueState(data,meta,written),'ready');
assert.equal(issueState(data,meta,()=>false),'write');
const holiday={...data,newYear:true,weekly:{...data.weekly,weekIndex:6},
  awards:{...meta,weeks:[summary(6,14)]}};
assert.equal(issueState(holiday,meta,()=>false),'special');
assert.equal(issueState({...holiday,newYear:false},meta,()=>false),'write');
assert.equal(issueState({...data,newYear:true},meta,()=>false),'write');
assert.throws(()=>issueState(data,{...meta,snapshotId:'other'},written));
assert.throws(()=>issueState(data,{...meta,seasonNumber:3},written));
data.power={weekIndex:1,period:{partial:true,scheduledGames:16,capturedGames:15}};
data.awards.weeks[1]=summary(1,15,15);
data.awards.weeks[1].summary.forceWinsExcluded=1;
assert.equal(issueState(data,meta,written),'ready');
data.power.period.partial=false;
assert.throws(()=>issueState(data,meta,written));
data.awards.weeks[1]=summary(1,16,16);
assert.throws(()=>issueState(data,meta,written));
data.weekly={...data.weekly,weekIndex:1,period:{complete:true,completedGames:16,scheduledGames:16},
  rows:Array.from({length:16},()=>({kind:'result'}))};
assert.equal(issueState(data,meta,written),'write');
data.weekly.rows.pop();
assert.throws(()=>issueState(data,meta,written));

// A complete bye week can be installed only after review. The approved layout
// is a partial editorial example, never an input for automatic publication.
import {readFileSync,writeFileSync,mkdtempSync,mkdirSync,rmSync,copyFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {runInNewContext} from 'node:vm';
import {job,finalize,prepare,install,preview,checkPlan} from '../weekly_editor.cjs';

const teams=['Jets','Chargers','Raiders','Bengals'];
const fixture={
  weekly:{...meta,weekIndex:4,period:{complete:true,completedGames:2,scheduledGames:2}},
  weeklyHistory:[{weekIndex:3}],teams:teams.map(name=>({names:[name]})),
  allplay:{rows:teams.map((team,i)=>({team,opponent:teams[i^1],gameId:String(i>>1),
    teamScore:i,opponentScore:i^1,weekIndex:4,forceWin:i>1}))},
  performances:{4:{appearances:teams.map((team,id)=>({team,id,game:{id:String(id>>1)}})),
    lines:[{fGMade:1,fGAtt:1},{xPMade:1,xPAtt:1}]}}
};
const task=job(fixture);
assert.deepEqual(task.gameIds,['0']);
assert.throws(()=>finalize({...task,mode:'проба'},fixture),/mode/);
function story(rubric,visual,mechanism){
  return {rubric,title:'Тест',paragraphs:['Текст','Вывод'],href:'edition.html',linkLabel:'Матч',
    editorial:{mechanism,heroes:'Jets',conclusion:'Вывод'},
    chart:{visual,team:'Jets',title:'Тест',unit:'ярды',period:'Тур',note:'Пример',
      rows:[1,2].map(value=>({team:'Jets',label:String(value),value}))}};
}
const draft={...task,
  lead:{...story('Главное','table','dual-role'),coverTeams:['Jets'],coverStat:2,coverCaption:'Тест'},
  briefs:[{...story(task.rubrics[0],'field','yards-score'),verdict:'Принято'},
    story(task.rubrics[1],'kicks','kick-value'),
    {...story(task.optionalRubric,'trend','scoring-role'),previousWeek:4,quote:task.questions[0].question,verdict:'Вывод'}],
  numbers:[1,2].map(value=>({team:'Jets',value,caption:'Факт'})),
  checks:Array.from({length:6},()=>({source:'fixture',gameId:'0',calculation:'fixture'}))};
assert.throws(()=>finalize(draft,fixture),/вычитан/);
draft.review={mode:'self',approved:true};
assert.throws(()=>finalize({...draft,snapshotId:'old'},fixture),/snapshotId/);
assert.throws(()=>finalize({...draft,briefs:[]},fixture),/рубрики/);
const copy=finalize(draft,fixture);
const tall={...draft,numbers:Array.from({length:9},(_,i)=>({...draft.numbers[0],value:i+1})),
  checks:Array(14).fill(draft.checks[0])};
assert.equal(finalize(tall,fixture).numbers.length,9);
assert.throws(()=>finalize({...tall,numbers:[...tall.numbers,...draft.numbers.slice(0,1)]},fixture),/Цифры недели/);
assert.equal(copy.briefs[0].chart.rows.length,2);
assert.deepEqual(task.rubrics,['Мадден меня ебёт','А что, так можно было?']);
assert(task.blocked.includes('allplay'));
assert.equal(task.questions[0].question,copy.briefs[2].quote);
const short={...draft,briefs:draft.briefs.slice(0,2)};
assert.equal(finalize(short,fixture).briefs.length,2);
const expanded=structuredClone(draft);
expanded.briefs.push({...story('Новости','table','close-streak'),chart:undefined});
expanded.checks.push(expanded.checks[0]);
expanded.briefs[0].chart.rows[1].parts=[3,-1].map(value=>({team:'Jets',label:'WR',value}));
expanded.lead.chart.visual='non-qb';
const withPass=structuredClone(fixture);
const box=withPass.performances[4];
for(const p of box.appearances){
  Object.assign(p,{name:'Fixture',position:p.team==='Chargers'?'QB':'WR'});
  Object.assign(box.lines[p.id] ??= {},{passAtt:1,passComp:1,passYds:15});
}
assert.equal(finalize(expanded,withPass).lead.chart.rows.length,1);
expanded.briefs[0].chart.rows[1].parts[0].value=4;
assert.throws(()=>finalize(expanded,withPass),/Сумма ярдов/);
const season=structuredClone(draft);
season.lead.chart={...season.lead.chart,visual:'calendar',teams:['Jets','Chargers']};
season.briefs[0].chart.visual='touches';
for(const p of box.appearances){
  p.playerId=String(p.id);
  box.lines[p.id].rushAtt=2;
  box.lines[p.id].recCatches=1;
}
const sample=finalize(season,withPass);
assert.deepEqual(sample.lead.chart.rows.map(g=>[g.week,g.value]),[[5,-1],[5,1]]);
assert.deepEqual(sample.briefs[0].chart.rows.map(r=>[r.team,r.count,r.total]),[['Jets',3,3],['Chargers',3,3]]);
const pair=structuredClone(season);
pair.briefs[0].chart={...pair.briefs[0].chart,visual:'backfield',teams:['Chargers','Jets']};
const rush=structuredClone(withPass);
const rb=rush.performances[4];
for(const player of rb.appearances)player.position='HB';
rb.appearances.push({...rb.appearances[0],id:4,playerId:'second'});
rb.lines[4]={rushAtt:1,rushYds:-2,recCatches:7};
const backs=finalize(pair,rush).briefs[0].chart;
assert.deepEqual(backs.rows.map(r=>[r.team,r.shared,r.total]),[['Jets',1,3],['Chargers',0,2]]);
assert.equal(backs.recent[0].players[1].yards,-2);
assert.deepEqual(backs.teams,['Chargers','Jets']);
pair.briefs[0].chart.teams.push('Jets');
assert.throws(()=>finalize(pair,rush),/сравнении HB/);
const five=structuredClone(draft);
five.lead.coverTeams=[...teams,'Broncos'];
const fiveTeams={...fixture,teams:[...fixture.teams,{names:['Broncos']}]};
assert.throws(()=>finalize(five,fiveTeams),/Обложка/);
five.lead.chart.visual='qb-impact';
five.lead.chart.omitTeams=['unknown'];
assert.throws(()=>finalize(five,fiveTeams),/Неизвестная защита/);
const altered=structuredClone(draft);
altered.briefs[2].quote='Редакция такого не писала';
assert.throws(()=>finalize(altered,fixture),/цитаты/);
altered.briefs.pop();
altered.lead.editorial.mechanism='allplay';
assert.throws(()=>finalize(altered,fixture),/Повтор механики/);
const future={...fixture,allplay:{rows:fixture.allplay.rows.map(g=>({...g,weekIndex:7}))},performances:{7:fixture.performances[4]},weekly:{...fixture.weekly,weekIndex:7}};
const futureTask=job(future,[copy]);
assert(futureTask.blocked.includes('dual-role'));
assert(futureTask.blocked.includes('blowout'));
assert(!futureTask.blocked.includes('shutout'));
assert.deepEqual(futureTask.questions,[]);
const older={...draft,week:8,briefs:structuredClone(draft.briefs)};
older.briefs[2].previousWeek=4;
assert.equal(finalize(older,future,[]).briefs.length,3);
const previous=structuredClone(copy);
previous.week=1;
previous.lead.editorial.question=previous.lead.title;
assert.equal(job(future,[previous]).questions[0].week,1);
assert.throws(()=>finalize({...short,week:8},future,[previous]),/Смени график/);
const first={...fixture,allplay:{rows:fixture.allplay.rows.map(g=>({...g,weekIndex:0}))},performances:{0:fixture.performances[4]},weekly:{...fixture.weekly,weekIndex:0}};
const firstDraft=structuredClone({...short,week:1});
firstDraft.briefs[0].chart={...firstDraft.briefs[0].chart,visual:'allplay',team:'Jets'};
firstDraft.briefs[0].editorial.mechanism='allplay';
assert.equal(finalize(firstDraft,first,[]).briefs[0].chart.rows.length,2);
assert.throws(()=>finalize({...draft,week:1},first,[]),/вердикт/);
assert.equal(copy.briefs[1].chart.rows[0].value,3);
assert(!('checks' in copy || 'review' in copy));
fixture.weekly.period.complete=false;
assert.throws(()=>finalize(draft,fixture),/Неполная/);


// Round-trip the sync handoff in isolation without changing the live registry.
fixture.weekly.period.complete=true;
fixture.weekly.seasonNumber=draft.season=999;
draft.briefs.pop();
const dir=mkdtempSync(join(tmpdir(),'weekly-'));
try {
  mkdirSync(join(dir,'analytics_ui'));
  const article=join(dir,'analytics_ui/article.js');
  copyFileSync(new URL('../../analytics_ui/article.js',import.meta.url),article);
  prepare(job(fixture),dir);
  writeFileSync(join(dir,job(fixture).draft),JSON.stringify(draft));
  prepare(job(fixture),dir);
  assert.throws(()=>install(fixture,dir),/предпросмотр/);
  fixture.power={...meta,seasonNumber:999,weekIndex:4,period:{seasonNumber:999,capturedGames:2,scheduledGames:2}};
  const special=JSON.parse(readFileSync(new URL('../../analytics_ui/specials/newyear-2026/issue.json',import.meta.url)));
  const annual={power:{snapshotId:special.snapshotId,weekIndex:special.week-1,period:{
    seasonNumber:special.season,capturedGames:special.played,scheduledGames:special.scheduled}}};
  const page=readFileSync(preview(annual,special,dir),'utf8');
  assert.match(page,/id="annual"/);
  assert.ok(page.includes(`сыграно ${special.played} из ${special.scheduled}`));
  assert.ok(page.includes('home.html?week=5'));
  const {games,homeTeams,teams}=JSON.parse(readFileSync(new URL('../../analytics_ui/specials/newyear-2026/snapshot.json',import.meta.url)));
  const market=Object.values(teams).flatMap(team=>team.arrivals);
  const production=(rows,kind,col)=>rows.filter(r=>r[1]===kind).reduce((sum,r)=>sum+r[col],0);
  assert.equal(production(teams.Dolphins.arrivals,'trade',2),4);
  assert.equal(production(teams.Dolphins.arrivals,'fa',2),7);
  assert.equal(production(market,'trade',8),6);
  assert.equal(production(teams.Jets.arrivals,'fa',8),5.5);
  assert.equal(new Set(games.map(g=>g[8])).size,354);
  assert.equal(games.filter(g=>g[7]>18).length,13);
  assert.ok(games.every(g=>g.slice(0,2).includes(homeTeams[g[8]])));
  for(const [club,team] of Object.entries(teams)){
    const wins=games.filter(g=>g[0]===club && g[4]<0).length;
    const losses=games.filter(g=>g[1]===club && g[4]>0).length;
    assert.deepEqual(team.vs,[wins,wins+losses]);
  }
  assert.match(page,/newyear-weekly\.js/);
  assert.doesNotMatch(page,/analytics_ui\/home\.js|wrapped\.html|@@/);
  assert.throws(()=>preview(annual,{...special,snapshotId:'old'},dir),/снимку/);
  const trial=preview(fixture,{...draft,mode:'проба'},dir);
  assert(!readFileSync(trial,'utf8').includes('analytics_ui/home.js'));
  assert.throws(()=>install(fixture,dir),/предпросмотр/);
  const pending=structuredClone(fixture);
  pending.awards={weeks:[{weekIndex:4,summary:{scheduledGames:2,completedGames:2,forceWinsExcluded:1}}]};
  Object.assign(pending.power.period,{partial:true,scheduledGames:3});
  const proofPath=preview(pending,{...draft,mode:'проба',scheduled:3},dir);
  assert(readFileSync(proofPath,'utf8').includes('analytics_ui/home.js'));
  assert(readFileSync(join(dir,job(fixture).directory,'trial.js'),'utf8').includes('weeklyArticle.proof=true'));
  assert.throws(()=>install(fixture,dir),/предпросмотр/);
  const proof=preview(fixture,draft,dir);
  assert(readFileSync(proof,'utf8').includes('analytics_ui/home.js'));
  const changed=structuredClone(draft);
  changed.briefs[0].chart.visual='table';
  assert.throws(()=>checkPlan(draft,changed),/Изменилась графика/);
  const detailed=structuredClone(draft);
  detailed.briefs[0].chart.rows[0].parts=[{}];
  assert.throws(()=>checkPlan(detailed,draft),/Изменилась графика/);
  assert.throws(()=>checkPlan({...draft,lead:{...draft.lead,split:[{},{}]}},draft),/Изменилась графика/);
  changed.visualChanges={'yards-score':'В новом протоколе нет разбивки'};
  checkPlan(draft,changed);
  writeFileSync(join(dir,job(fixture).draft),JSON.stringify({...draft,numbers:draft.numbers.slice().reverse()}));
  assert.throws(()=>install(fixture,dir),/предпросмотр/);
  writeFileSync(join(dir,job(fixture).draft),JSON.stringify(draft));
  install(fixture,dir);
  const registry={MegaIssue:{render:d=>d}};
  runInNewContext(readFileSync(article,'utf8'),{window:registry,MEGA:fixture});
  assert.equal(registry.weeklyArticle(4).lead.title,draft.lead.title);
  assert.throws(()=>install(fixture,dir),/уже существует/);
} finally { rmSync(dir,{recursive:true,force:true}); }

// A headline, the visible lead and its continuation share one set of marks.
{
  assert.equal(copy.teamMarks,true);
  const win={weeklyArticle:{}};
  const href='https://example.org/';
  const MegaUI={esc:v=>String(v).replaceAll('<','&lt;'),logo:t=>`<img alt="${t}">`,
    club:t=>({primary:'blue'}),route:(page,t)=>page+'/'+t};
  runInNewContext(readFileSync(new URL('../../analytics_ui/issue.js',import.meta.url),'utf8'),{
    window:win,MegaUI,MEGA:{...fixture,rooting:{games:[]}},URL,location:{href},document:{currentScript:{src:href},addEventListener(){}}
  });
  const lead={...copy.lead,chart:{visual:'table'},coverTeams:['Jets'],title:'«Кольтс»',
    paragraphs:['Индианаполис','Нью-Йорк <тест>','У Индианаполиса Colts']};
  const issue={...copy,lead,briefs:[{...lead},{...lead}],numbers:[{team:'Colts',value:1,caption:'У «Кольтс» против Цинциннати'}]};
  const rendered=win.MegaIssue.render(issue);
  assert.equal(rendered.lead.match(/alt="Colts"/g).length,1);
  assert.equal(rendered.lead.match(/href="index\/Colts"/g).length,4);
  assert.match(rendered.lead,/Нью-Йорк &lt;тест>/);
  assert.equal(rendered.briefs.match(/alt="Colts"/g).length,2);
  assert.equal(rendered.figures.match(/alt="Colts"/g).length,1);
  assert.match(rendered.figures,/alt="Bengals"/);
  delete issue.teamMarks;
  assert(!Object.values(win.MegaIssue.render(issue)).join('').includes('mw-club'));
}
