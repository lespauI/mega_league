"""Editorial local HTML presentation for the Luck Index report."""

from __future__ import annotations

import json


def render_html(report: dict) -> str:
    data = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = r'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:,">
  <title>Luck Index · MEGA League</title>
  <style>
    :root { color-scheme:light; --paper:#faf6ec; --ink:#171610; --muted:#716d64; --rule:#c91b23; --blue:#c9def0; --red:#f0c2bd; --line:#c8c0b3; --white:#fffdf7; }
    * { box-sizing:border-box; }
    html { background:var(--paper); scroll-behavior:smooth; }
    body { margin:0; background:var(--paper); color:var(--ink); font:16px/1.45 Arial,sans-serif; }
    main { max-width:1440px; margin:auto; padding:0 clamp(16px,5.2vw,76px) 64px; }
    .masthead { display:flex; align-items:center; gap:18px; min-height:76px; border-bottom:1px solid var(--ink); }
    .brand { font:900 34px/.9 "Arial Black",Arial,sans-serif; letter-spacing:-.075em; }
    .brand-note,.issue { font-size:10px; font-weight:700; letter-spacing:.13em; line-height:1.35; text-transform:uppercase; }
    .issue { margin-left:auto; text-align:right; }
    .red-rule { height:4px; margin-top:8px; background:var(--rule); }
    .intro { padding:31px 0 22px; border-bottom:1px solid var(--ink); }
    .kicker { color:var(--rule); font:900 12px/1.2 "Arial Black",Arial,sans-serif; letter-spacing:.12em; text-transform:uppercase; }
    h1 { max-width:940px; margin:10px 0 9px; font:900 clamp(42px,6.6vw,92px)/.93 "Arial Black",Arial,sans-serif; letter-spacing:-.075em; }
    .dek { max-width:650px; margin:0; color:#46433e; font-size:clamp(16px,1.6vw,21px); line-height:1.35; }
    .leaders { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:30px; margin-top:27px; }
    .leader { display:grid; grid-template-columns:72px minmax(0,1fr); align-items:center; gap:14px; min-width:0; padding-top:13px; border-top:2px solid var(--ink); }
    .logo-box { display:grid; place-items:center; width:64px; height:64px; background:var(--white); }
    .logo-box.good { background:var(--blue); } .logo-box.bad { background:var(--red); } .logo-box.even { background:#e5dfd3; }
    .logo-box img { display:block; width:80%; height:80%; object-fit:contain; }
    .leader-label { color:var(--muted); font-size:11px; font-weight:700; letter-spacing:.08em; text-transform:uppercase; }
    .leader-team { margin:1px 0 0; font:900 clamp(21px,2.4vw,30px)/1.05 "Arial Black",Arial,sans-serif; letter-spacing:-.045em; }
    .leader-number { margin:3px 0 0; font:900 clamp(30px,3.4vw,44px)/1 "Arial Black",Arial,sans-serif; letter-spacing:-.06em; }
    .good-ink { color:#31566f; } .bad-ink { color:#a51a20; } .even-ink { color:#605d56; }
    .leader-context { margin-top:4px; color:var(--muted); font-size:12px; font-variant-numeric:tabular-nums; }
    .snapshot-line { display:flex; flex-wrap:wrap; gap:7px 25px; padding:13px 0; border-bottom:1px solid var(--ink); font-size:12px; font-variant-numeric:tabular-nums; }
    .snapshot-line strong { font-family:"Arial Black",Arial,sans-serif; }
    .section { margin-top:36px; }
    .section-head { display:flex; align-items:end; justify-content:space-between; gap:20px; border-bottom:2px solid var(--ink); padding-bottom:9px; }
    h2 { margin:0; font:900 clamp(22px,3vw,34px)/1.04 "Arial Black",Arial,sans-serif; letter-spacing:-.05em; }
    .section-note { max-width:460px; margin:0; color:var(--muted); font-size:12px; text-align:right; }
    .legend { display:flex; flex-wrap:wrap; gap:8px 19px; margin:13px 0 18px; font-size:12px; }
    .legend-item { display:inline-flex; align-items:center; gap:7px; }
    .swatch { width:13px; height:13px; background:var(--blue); } .swatch.bad { background:var(--red); } .swatch.even { background:#e5dfd3; }
    .controls { display:flex; flex-wrap:wrap; gap:16px 27px; align-items:end; padding:12px 0; border-top:1px solid var(--line); border-bottom:1px solid var(--line); }
    label { display:grid; gap:5px; min-width:min(220px,100%); color:var(--muted); font-size:11px; font-weight:700; }
    select { width:100%; min-height:42px; padding:8px 34px 8px 10px; border:1px solid var(--ink); border-radius:0; background:var(--white); color:var(--ink); font:14px Arial,sans-serif; }
    select:focus-visible { outline:3px solid var(--rule); outline-offset:2px; }
    .chart-wrap { margin-top:15px; }
    .chart-axis,.chart-row { display:grid; grid-template-columns:34px minmax(115px,190px) minmax(90px,1fr) 62px; align-items:center; gap:10px; }
    .chart-axis { margin:0 0 5px; color:var(--muted); font-size:10px; }
    .axis-label { position:relative; height:16px; }
    .axis-label span { position:absolute; top:0; transform:translateX(-50%); }
    .axis-label .left { left:0; transform:none; } .axis-label .middle { left:50%; } .axis-label .right { right:0; transform:none; }
    .chart-row { min-height:46px; border-top:1px solid var(--line); }
    .team-logo { display:grid; place-items:center; width:31px; height:31px; }
    .team-logo.good { background:var(--blue); } .team-logo.bad { background:var(--red); } .team-logo.even { background:#e5dfd3; }
    .team-logo img { width:80%; height:80%; object-fit:contain; }
    .team-label { min-width:0; }
    .team-label strong { display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:13px; }
    .team-label small { color:var(--muted); font-size:10px; font-variant-numeric:tabular-nums; }
    .rail { position:relative; height:22px; }
    .zero-line { position:absolute; z-index:1; top:0; bottom:0; left:50%; width:1px; background:#615d55; }
    .bar { position:absolute; top:6px; height:10px; }
    .bar.good { left:50%; background:#9dbdd4; } .bar.bad { right:50%; background:#d9908a; } .bar.even { left:calc(50% - 3px); width:6px!important; background:#8b857a; }
    .index-value { text-align:right; font:900 14px/1 "Arial Black",Arial,sans-serif; font-variant-numeric:tabular-nums; }
    .good-ink { color:#31566f; } .bad-ink { color:#a51a20; } .even-ink { color:#605d56; }
    .detail-list { margin-top:4px; }
    .detail-row { display:grid; grid-template-columns:minmax(125px,1fr) repeat(4,minmax(85px,.75fr)); gap:10px; align-items:center; min-height:44px; padding:7px 0; border-bottom:1px solid var(--line); font-variant-numeric:tabular-nums; }
    .detail-head { border-bottom:2px solid var(--ink); color:var(--muted); font-size:11px; }
    .detail-team { font-weight:700; } .detail-team small { display:block; color:var(--muted); font-size:10px; font-weight:400; }
    .detail-cell { color:#49463f; font-size:12px; } .detail-cell strong { display:block; color:var(--ink); font-size:14px; }
    .cell-label { display:none; color:var(--muted); font-size:9px; }
    .game-list { margin-top:3px; }
    .game { display:grid; grid-template-columns:110px minmax(180px,1.1fr) minmax(180px,1fr) minmax(150px,.8fr); gap:12px; align-items:center; min-height:62px; padding:9px 0; border-bottom:1px solid var(--line); }
    .game-week { color:var(--muted); font-size:11px; }
    .score { font:900 17px/1.15 "Arial Black",Arial,sans-serif; }
    .game-meta { color:#48453f; font-size:12px; }
    .tag { display:inline-block; margin:2px 6px 2px 0; padding:2px 6px; border:1px solid var(--line); font-size:10px; }
    .tag.bad { border-color:#bc716b; color:#8d161c; } .tag.good { border-color:#7e9db5; color:#31566f; }
    .method { display:grid; grid-template-columns:minmax(250px,.8fr) minmax(0,1.2fr); gap:30px; margin-top:36px; padding:20px 0 0; border-top:4px solid var(--rule); }
    .formula { margin:10px 0; font:900 clamp(19px,2.2vw,27px)/1.2 "Arial Black",Arial,sans-serif; letter-spacing:-.04em; overflow-wrap:anywhere; }
    .method p { margin:7px 0; color:#46433e; font-size:13px; }
    .method-list { margin:0; padding-left:19px; }
    .method-list li { margin:0 0 7px; color:#46433e; font-size:13px; }
    .source-list { display:grid; gap:5px; margin-top:12px; }
    .source { color:#555149; font:10px/1.35 Arial,sans-serif; overflow-wrap:anywhere; }
    .source code { color:var(--ink); }
    .empty { padding:14px 0; color:var(--muted); }
    footer { display:flex; justify-content:space-between; gap:20px; margin-top:34px; padding-top:10px; border-top:1px solid var(--ink); color:var(--muted); font-size:10px; }
    @media(max-width:700px) {
      main { padding:0 16px 42px; }
      .masthead { min-height:62px; gap:11px; }
      .brand { font-size:29px; } .brand-note,.issue { font-size:9px; }
      .intro { padding:23px 0 17px; }
      h1 { font-size:clamp(40px,11vw,62px); }
      .leaders { gap:15px; margin-top:20px; }
      .leader { grid-template-columns:48px minmax(0,1fr); gap:8px; }
      .logo-box { width:44px; height:44px; }
      .leader-team { font-size:19px; } .leader-number { font-size:26px; }
      .leader-context { font-size:10px; }
      .snapshot-line { gap:6px 15px; font-size:11px; }
      .section { margin-top:29px; }
      .section-head { display:block; } .section-note { text-align:left; margin-top:5px; }
      .legend { margin:8px 0 10px; gap:7px 12px; }
      .controls { padding:8px 0; }
      .chart-axis,.chart-row { grid-template-columns:30px minmax(76px,94px) minmax(50px,1fr) 47px; gap:7px; }
      .chart-row { min-height:43px; } .team-label strong { font-size:11px; } .team-label small { font-size:9px; }
      .index-value { font-size:12px; }
      .controls { gap:8px; } label { flex:1 1 0; min-width:0; font-size:10px; }
      select { min-width:0; padding:8px 20px 8px 7px; font-size:12px; }
      .detail-row { grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px 12px; }
      .detail-head { display:none; }
      .detail-team { grid-column:1/-1; padding-top:3px; }
      .cell-label { display:block; }
      .detail-cell strong { font-size:12px; }
      .game { grid-template-columns:1fr auto; gap:5px 10px; }
      .game-week { grid-column:1; } .score { grid-column:1/-1; grid-row:2; }
      .game-meta { grid-column:1/-1; } .game-tags { grid-column:1/-1; }
      .method { grid-template-columns:1fr; gap:12px; margin-top:29px; }
      footer { flex-direction:column; gap:5px; }
    }
    @media(max-width:370px) {
      main { padding-right:12px; padding-left:12px; }
      .leaders { gap:10px; }
      .leader { grid-template-columns:40px minmax(0,1fr); gap:6px; }
      .logo-box { width:38px; height:38px; }
      .leader-team { font-size:16px; } .leader-number { font-size:23px; }
      .chart-axis,.chart-row { grid-template-columns:27px minmax(68px,81px) minmax(43px,1fr) 43px; gap:5px; }
    }
  </style>
</head>
<body>
<main>
  <header class="masthead"><div class="brand">MEGA</div><div class="brand-note">League<br>Analytics</div><div class="issue">Field Notes / 02<br>Luck Index</div></header>
  <div class="red-rule"></div>
  <section class="intro" aria-labelledby="page-title">
    <div class="kicker">Luck Index · Madden 27 · сезон 2</div>
    <h1 id="page-title">Выше ожиданий?</h1>
    <p class="dek">Победы относительно ожидания по набранным и пропущенным очкам.</p>
    <div class="leaders" id="leaders" aria-label="Крайние значения индекса"></div>
  </section>
  <div class="snapshot-line" id="snapshot-line" aria-label="Покрытие данных"></div>
  <section class="section" aria-labelledby="chart-title">
    <div class="section-head"><h2 id="chart-title">Отклонение в победах</h2><p class="section-note">Длина полосы показывает величину разницы. Нулевая ось разделяет результат выше и ниже ожидания.</p></div>
    <div class="legend" aria-label="Обозначения графика"><span class="legend-item"><i class="swatch"></i>выше ожидания по победам</span><span class="legend-item"><i class="swatch bad"></i>ниже ожидания</span><span class="legend-item"><i class="swatch even"></i>около нуля или нет данных</span></div>
    <div class="controls">
      <label>Команда<select id="teamFilter" aria-label="Фильтр по команде"></select></label>
      <label>Матч<select id="eventFilter" aria-label="Фильтр по типу игры"><option value="all">Все игры</option><option value="close3">Разница ≤3</option><option value="close8">Разница ≤8</option><option value="turnover">Победа, tODiff &lt; 0</option><option value="yardage">Поражение, больше ярдов</option></select></label>
    </div>
    <div class="chart-wrap" id="chart" aria-label="Luck Index всех команд MEGA League"></div>
  </section>
  <section class="section" aria-labelledby="detail-title">
    <div class="section-head"><h2 id="detail-title">Состав индекса</h2><p class="section-note">Фактические и ожидаемые победы, записи W–L–T и игровые признаки для выбранной команды.</p></div>
    <div class="detail-list" id="teamDetails"></div>
  </section>
  <section class="section" aria-labelledby="games-title">
    <div class="section-head"><h2 id="games-title">Матчи за цифрами</h2><p class="section-note">Протоколы показывают сопутствующие обстоятельства матча, но не устанавливают причину результата.</p></div>
    <div class="game-list" id="games"></div>
  </section>
  <section class="method" aria-labelledby="method-title">
    <div><div class="kicker">Метод и границы</div><h2 id="method-title">Как читать Luck Index</h2><div class="formula">W + 0,5 × T − матчи × pythExpWinPct</div><p>Ожидаемая доля побед берётся из существующего поля <code>pythExpWinPct</code>. Ничья даёт половину победы. Положительное значение — побед больше ожидания; отрицательное — меньше.</p></div>
    <div><ul class="method-list" id="limitations"></ul><p>Порог ≤3 очков входит и в порог ≤8. Учтены завершённые матчи регулярного сезона текущего снимка. Force Win исключён для обеих команд. Показатели tODiff и ярдов взяты из проверенных протоколов по полю game ID.</p><div class="source-list" id="sources"></div></div>
  </section>
  <footer><span>MEGA League · экспериментальная рубрика для совместной проверки</span><span id="snapshot"></span></footer>
</main>
<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script>
const report = JSON.parse(document.getElementById('report-data').textContent);
const teamFilter = document.getElementById('teamFilter');
const eventFilter = document.getElementById('eventFilter');
const fmt = value => value == null ? '—' : new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2}).format(value);
const clean = value => value == null ? null : (Math.abs(value) < 0.005 ? 0 : value);
const signed = value => { value=clean(value); return value == null ? '—' : (value > 0 ? '+' : '') + fmt(value); };
const el = (tag, cls, content) => { const node=document.createElement(tag); if(cls) node.className=cls; if(content!==undefined) node.textContent=content; return node; };
const tone = value => { value=clean(value); return value===null?'even':value>0?'good':value<0?'bad':'even'; };
function teamImage(row, cls='logo-box') { const box=el('span',cls+' '+tone(row.luckIndex)); const image=document.createElement('img'); image.src=row.logo; image.alt=''; image.width=52; image.height=52; box.append(image); return box; }
function renderLeaders() {
  const root=document.getElementById('leaders'); root.replaceChildren();
  const selected=teamFilter.value;
  const rows=selected ? report.rows.filter(row=>row.team===selected) : [report.rows.find(row=>row.luckIndex!==null), [...report.rows].reverse().find(row=>row.luckIndex!==null)];
  const labels=selected ? ['Выбранная команда'] : ['Выше ожидания','Ниже ожидания'];
  rows.filter(Boolean).forEach((row,index)=>{
    const item=el('article','leader'); item.append(teamImage(row)); const copy=el('div','');
    copy.append(el('div','leader-label',labels[index]||'Значение индекса'));
    copy.append(el('h3','leader-team',row.team));
    const value=clean(row.luckIndex), state=tone(value);
    copy.append(el('div','leader-number '+state+'-ink',signed(value)));
    copy.append(el('div','leader-context',`побед · факт ${fmt(row.actualWinEquivalents)} · ожидание ${fmt(row.expectedWinCount)} · ${row.record.wins}–${row.record.losses}–${row.record.ties}`));
    item.append(copy); root.append(item);
  });
  root.style.gridTemplateColumns=selected?'minmax(0,1fr)':'repeat(2,minmax(0,1fr))';
}
function renderSnapshot() {
  const c=report.weeklyCoverage, root=document.getElementById('snapshot-line'); root.replaceChildren();
  for(const text of [report.period,`${report.rows.length} команд`,`${report.sampleSize} учтённых матчей`,`Неделя ${c.weekIndex+1}: ${c.completedGames} / ${c.scheduledGames} игр`,`${report.excludedForceWinGames} Force Win исключено`]) root.append(el('span','',text));
}
function renderChart() {
  const root=document.getElementById('chart'); root.replaceChildren(); const selected=teamFilter.value;
  const rows=report.rows.filter(row=>!selected||row.team===selected); const max=Math.max(1,...rows.map(row=>Math.abs(row.luckIndex||0)));
  const axis=el('div','chart-axis'); axis.append(el('span',''),el('span','')); const labels=el('div','axis-label'); labels.append(el('span','left','−'+fmt(max)),el('span','middle','0'),el('span','right','+'+fmt(max))); axis.append(labels,el('span','')); root.append(axis);
  for(const row of rows) {
    const line=el('div','chart-row'); const value=clean(row.luckIndex);
    line.setAttribute('aria-label',`${row.team}: ${signed(value)} побед относительно ожидания`);
    line.append(teamImage(row,'team-logo'));
    const team=el('div','team-label'); team.append(el('strong','',row.team),el('small','',`${row.record.wins}–${row.record.losses}–${row.record.ties} · ${row.sampleSize} игр`)); line.append(team);
    const rail=el('div','rail'); rail.append(el('span','zero-line'));
    if(value!==null) { const bar=el('span','bar '+tone(value)); bar.style.width=value===0?'6px':`calc(${Math.abs(value)/max*46}%)`; rail.append(bar); }
    line.append(rail,el('div','index-value '+tone(value)+'-ink',signed(value))); root.append(line);
  }
}
function cell(label,value,detail) {
  const node=el('div','detail-cell'); node.append(el('span','cell-label',label),el('strong','',value),el('span','',detail)); return node;
}
function renderDetails() {
  const root=document.getElementById('teamDetails'); root.replaceChildren(); const selected=teamFilter.value;
  const heading=el('div','detail-row detail-head');
  for(const label of ['Команда','Факт / ожидание','Pyth %','≤3 / ≤8','TO / ярды']) heading.append(el('div','',label));
  root.append(heading);
  for(const row of report.rows.filter(item=>!selected||item.team===selected)) {
    const line=el('div','detail-row'),team=el('div','detail-team',row.team);
    team.append(el('small','',`W–L–T ${row.record.wins}–${row.record.losses}–${row.record.ties} · n=${row.sampleSize}`));
    line.append(team,cell('Факт / ожидание',`${fmt(row.actualWinEquivalents)} / ${fmt(row.expectedWinCount)}`,`${signed(row.luckIndex)} побед`),cell('Pyth %',`${fmt(row.pythExpWinPct*100)}%`,'pythExpWinPct'),cell('≤3 / ≤8',`${row.closeGamesWithin3} / ${row.closeGamesWithin8}`,'матчей'),cell('TO / ярды',`${row.winsWithNegativeTurnoverDiff} / ${row.lossesWithYardageAdvantage}`,'побед / поражений'));
    root.append(line);
  }
}
function matchesEvent(game,event,teamSide) {
  const sides=teamSide?[teamSide]:['home','away'];
  if(event==='close3') return game.closeWithin3;
  if(event==='close8') return game.closeWithin8;
  if(event==='turnover') return sides.some(side=>game[side+'WinWithNegativeTurnoverDiff']);
  if(event==='yardage') return sides.some(side=>game[side+'LossWithYardageAdvantage']);
  return true;
}
function renderGames() {
  const root=document.getElementById('games'); root.replaceChildren(); const selected=teamFilter.value, event=eventFilter.value;
  const items=report.games.filter(game=>(!selected||game.homeTeam===selected||game.awayTeam===selected)&&matchesEvent(game,event,selected?(game.homeTeam===selected?'home':'away'):null));
  if(!items.length) { root.append(el('div','empty','По выбранным фильтрам матчей нет.')); return; }
  for(const game of items) {
    const row=el('article','game'); row.append(el('div','game-week',`Неделя ${game.weekIndex+1} · ID ${game.gameId}`));
    row.append(el('div','score',`${game.homeTeam} ${game.homeScore} — ${game.awayScore} ${game.awayTeam}`));
    row.append(el('div','game-meta',`Ярды ${fmt(game.homeTotalYards)} — ${fmt(game.awayTotalYards)} · tODiff ${signed(game.homeTurnoverDiff)} / ${signed(game.awayTurnoverDiff)}`));
    const tags=el('div','game-tags');
    if(game.homeWinWithNegativeTurnoverDiff||game.awayWinWithNegativeTurnoverDiff) tags.append(el('span','tag bad','Победа при отрицательном tODiff'));
    if(game.homeLossWithYardageAdvantage||game.awayLossWithYardageAdvantage) tags.append(el('span','tag good','Поражение при преимуществе по ярдам'));
    if(game.closeWithin3) tags.append(el('span','tag','≤3 очков · также входит в ≤8'));
    else if(game.closeWithin8) tags.append(el('span','tag','≤8 очков'));
    row.append(tags); root.append(row);
  }
}
function renderSources() {
  const list=document.getElementById('limitations'); for(const text of report.limitations) list.append(el('li','',text));
  document.getElementById('snapshot').textContent=`Snapshot ${report.snapshotId} · S${report.seasonIndex+1} · W${report.weekIndex+1}`;
  const root=document.getElementById('sources');
  const sources=[...report.sources,{path:report.presentationAssets.teamMap,sha256:report.presentationAssets.teamMapSha256}];
  for(const source of sources) { const line=el('div','source'); line.append(el('code','',source.path),document.createTextNode(` · SHA-256 ${source.sha256}`)); root.append(line); }
}
const allTeams=el('option','','Все команды'); allTeams.value=''; teamFilter.append(allTeams);
for(const row of report.rows) { const option=el('option','',row.team); option.value=row.team; teamFilter.append(option); }
function render() { renderLeaders(); renderChart(); renderDetails(); renderGames(); }
renderSnapshot(); renderSources(); render();
teamFilter.addEventListener('change',render); eventFilter.addEventListener('change',renderGames);
</script>
</body>
</html>
'''
    return html.replace("__REPORT_DATA__", data)
