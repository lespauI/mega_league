// The sync agent uses this after the offline build, before publishing.
function issueState(data, meta, hasIssue) {
  const {weekly, awards, allplay, draft} = data;
  for (const section of [awards, allplay, draft, ...(weekly ? [weekly] : [])]) {
    if (!meta.snapshotId || section?.snapshotId !== meta.snapshotId)
      throw new Error('Снимки расходятся. Пересобери сайт после импорта.');
  }
  const {pendingForce}=require('./weekly_editor.cjs');
  const complete = awards.weeks.filter(w=>w.summary.scheduledGames>0 &&
    w.summary.completedGames===w.summary.scheduledGames && !pendingForce(data,w));
  if (!complete.length && !weekly) return 'waiting';
  if (!weekly || weekly.seasonNumber!==meta.seasonNumber || !weekly.period.complete ||
      !weekly.period.scheduledGames || weekly.period.completedGames!==weekly.period.scheduledGames ||
      weekly.weekIndex!==Math.max(...complete.map(w=>w.weekIndex)) ||
      weekly.rows.filter(r=>r.kind==='result').length!==weekly.period.scheduledGames)
    throw new Error('Выпуск не совпадает с последней полной неделей. Проверь расписание и результаты.');
  if (data.newYear && weekly.seasonNumber===2 && weekly.weekIndex===6) return 'special';
  return hasIssue(weekly.seasonNumber,weekly.weekIndex) ? 'ready' : 'write';
}

function facts({weekly, performances, allplay, draft}) {
  const week = weekly.weekIndex;
  const games = allplay.rows.filter(r => r.weekIndex === week && !r.forceWin && Number.isFinite(r.teamScore));
  const box = performances[week];
  const players = box.appearances.filter(p => games.some(g => g.gameId === p.game.id))
    .map(p => ({...p, ...box.lines[p.id]}));
  const source = id => 'https://neonsportz.com/leagues/MEGA/games/' + id;
  const upset = games.filter(g => g.realL && g.allPlaySampleSize).sort((a,b) => b.allPlayWinPct - a.allPlayWinPct)[0];
  if (upset) console.log(`Календарь · ${upset.team} уступили ${upset.opponent} ${upset.teamScore}:${upset.opponentScore}. Баланс All-Play — ${upset.allPlayW}–${upset.allPlayL}–${upset.allPlayT}.`, source(upset.gameId));
  const offense = players.filter(p => games.some(g => g.team === p.team && g.realL))
    .map(p => ({...p, yards:(p.rushYds||0)+(p.recYds||0)})).sort((a,b) => b.yards-a.yards)[0];
  if (offense?.yards>0) console.log(`Нападение · ${offense.name} (${offense.team}) в проигранном матче. Ярды на выносе — ${offense.rushYds||0}, на приёме — ${offense.recYds||0}.`, source(offense.game.id));
  const qb = players.filter(p => p.passSacks>0).sort((a,b) => b.passSacks-a.passSacks)[0];
  if (qb) console.log(`Защита · ${qb.game.homeTeam} — ${qb.game.awayTeam}. ${qb.name} (${qb.team}) · точные пасы ${qb.passComp}/${qb.passAtt}, сэки ${qb.passSacks}.`, source(qb.game.id));

  const picks = new Map(draft.rows.filter(p => p.linkStatus==='linked' && p.round>=draft.summary.lateFindThreshold.roundFrom)
    .map(p => [String(p.rosterId),p]));
  const rookie = players.filter(p => picks.has(String(p.playerId)) && (p.defTDs || p.defInts || p.defSacks || p.passTDs || p.recTDs || p.rushTDs))
    .sort((a,b) => picks.get(String(b.playerId)).overallPick-picks.get(String(a.playerId)).overallPick)[0];
  if (rookie) {
    const events = ['defTDs','defInts','defSacks','passTDs','recTDs','rushTDs'].filter(k=>rookie[k]).map(k=>k+' '+rookie[k]);
    console.log(`Поздний пик № ${picks.get(String(rookie.playerId)).overallPick} · ${rookie.name} (${rookie.team}) · ${events.join(', ')}.`, source(rookie.game.id));
  }
  for (const r of weekly.rows.filter(r=>r.id.startsWith('record:'))) {
    const {weekBest,previousValue}=r.values;
    if (Number.isFinite(previousValue) && weekBest>previousValue)
      console.log(`Новый максимум · ${r.title} · ${weekBest}, прежний — ${previousValue}. Проверь охват сравнения и матч в ${r.id}.`);
  }
}

function main() {
  const editor=require('./weekly_editor.cjs');
  const install=process.argv.includes('--install');
  const meta=require('../docs/data/import_metadata.json');
  const build=require('../docs/data/build_manifest.json');
  if (meta.snapshotId!==build.snapshotId) throw new Error('Сначала собери сайт для текущего импорта.');
  if (install && !build.taskIds.includes('weekly')) throw new Error('Выпуск недоступен');
  if (!build.taskIds.includes('weekly')) {
    if (meta.completedThroughWeek>0) throw new Error('В сборке отсутствует MEGA Weekly.');
    return console.log('До первых результатов выпуск не нужен.');
  }
  global.window={};
  require('../docs/weekly/data.js');
  require('../analytics_ui/article.js');
  const data=window.MEGA;
  const state=issueState(data,meta,window.weeklyArticle.hasIssue);
  const preview=process.argv.indexOf('--preview');
  if(preview!==-1){
    if(install)throw new Error('Предпросмотр и установка выполняются отдельно');
    const file=process.argv[preview+1] || (state==='write' && editor.job(data).draft);
    if(!file)throw new Error('Укажи путь к JSON пробного выпуска');
    const draft=JSON.parse(require('node:fs').readFileSync(file,'utf8'));
    if(draft.mode!=='проба' && state!=='write')throw new Error('Нет новой полной недели без выпуска');
    return editor.preview(data,draft);
  }
  if (install) {
    if (state!=='write') throw new Error('Нет новой полной недели без выпуска');
    return editor.install(data);
  }
  if (state==='waiting') return console.log('Ждём первую полную неделю. Обнови только текущие данные.');
  const {seasonNumber,weekIndex}=data.weekly;
  console.log(`Снимок ${meta.snapshotId} · сезон ${seasonNumber} · выпуск № ${weekIndex+1} · ключ ${seasonNumber}/${weekIndex}`);
  if (state==='special') return console.log('Новогодний №7 уже опубликован. Обновлены результаты тура, повторный выпуск не нужен.');
  if (state==='ready') console.log('Выпуск уже написан. Сохрани статьи и проверь актуальные данные.');
  else {
    console.log('Нужны статьи. Выполни редакционный этап из analytics_ui/ARTICLE.md.');
    if (process.argv.includes('--prepare')) editor.prepare(editor.job(data));
    if (process.argv.includes('--check')) process.exitCode=1;
  }
  if (state==='write' || process.argv.includes('--facts')) facts(data);
}

if (require.main===module) main();
module.exports={issueState};
