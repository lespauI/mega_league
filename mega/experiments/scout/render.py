"""Self-contained Russian HTML report for the scout experiment."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from typing import Any

from mega.experiments import ASSET_DIR


TEAM_LOGOS = {
    team["names"][0]: team["code"].lower()
    for team in json.loads((ASSET_DIR / "teams.json").read_text(encoding="utf-8"))
}


PAGE = r'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <link rel="icon" href="data:,">
  <title>Скаутинг соперника · MEGA</title>
  <style>
    :root{font-family:Arial,sans-serif;color:#171610;background:#faf6ec;font-synthesis:none;text-rendering:optimizeLegibility;--paper:#faf6ec;--ink:#171610;--muted:#665f52;--line:#cfc8ba;--red:#c91b23;--blue:#c9e6f4;--blue-ink:#183f5a;--risk:#c91b23;--neutral:#b9b1a3}
    *{box-sizing:border-box}html{background:var(--paper)}body{max-width:1600px;min-width:320px;margin:0 auto;padding:0 clamp(16px,3vw,48px);background:var(--paper);color:var(--ink);font:16px/1.38 Arial,sans-serif}a{color:inherit;text-decoration:none}button,select{font:inherit}strong,h1,h2,h3,.wordmark,.metric-value,.hero-stat{font-family:"Arial Black",Arial,sans-serif;font-weight:900;letter-spacing:-.055em}h1,h2,h3,p{margin-top:0}button,select{color:var(--ink)}::selection{background:var(--red);color:white}
    .masthead{display:grid;grid-template-columns:auto auto minmax(390px,1fr);align-items:center;gap:clamp(16px,3vw,42px);padding:16px 0 14px;border-bottom:5px solid var(--red)}.brand{display:flex;align-items:center;gap:16px}.wordmark{font-size:clamp(34px,4.2vw,58px);line-height:.9;letter-spacing:-.09em}.rubric{display:inline-block;padding:8px 18px;background:var(--red);color:white;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(14px,1.35vw,19px);font-style:italic;letter-spacing:-.035em;transform:skew(-6deg)}.controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;justify-self:end;width:min(100%,550px)}.control{display:grid;min-width:0;gap:4px}.control label{font-size:10px;font-weight:800;letter-spacing:.11em;text-transform:uppercase}.control select{width:100%;min-width:0;min-height:40px;padding:7px 28px 7px 9px;border:1.5px solid var(--ink);border-radius:0;background:transparent;font-size:13px;font-weight:700}.control select:focus-visible,summary:focus-visible{outline:3px solid #6aa9cb;outline-offset:3px}.meta-line{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:9px 0;border-bottom:1px solid var(--ink);font-size:12px;font-weight:700}.meta-line .snapshot{color:var(--muted);font-variant-numeric:tabular-nums}
    main{padding:24px 0 52px}.hero{padding:0 0 12px}.kicker{margin:0 0 7px;color:var(--red);font-size:11px;font-weight:900;letter-spacing:.16em;text-transform:uppercase}.hero h1{margin:0 0 5px;font-size:clamp(36px,5.5vw,76px);line-height:.98;letter-spacing:-.085em}.takeaway{max-width:1000px;margin:0;color:#332f29;font-size:clamp(16px,1.8vw,25px);line-height:1.22}.sample-line{margin-top:9px;color:var(--muted);font-size:12px;font-weight:700}
    .matchup{display:grid;grid-template-columns:minmax(0,1fr) 108px minmax(0,1fr);align-items:center;gap:18px;padding:14px 0 16px;border-bottom:3px solid var(--ink)}.match-team{display:grid;grid-template-columns:84px minmax(0,1fr);align-items:center;gap:16px;min-width:0}.match-team.right{grid-template-columns:minmax(0,1fr) 84px;text-align:right}.team-logo{display:block;width:84px;height:76px;object-fit:contain}.team-name{display:block;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(21px,2.7vw,37px);line-height:1.02;letter-spacing:-.07em}.team-record{display:block;margin-top:5px;font-size:14px;font-weight:700}.vs{text-align:center;color:#81796c;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(17px,2vw,25px);letter-spacing:-.04em}.selection-note{margin:0;padding:8px 0;border-bottom:1px solid var(--line);font-size:12px;font-weight:700}.selection-note.manual{color:var(--muted)}
    .comparison{padding:16px 0 12px}.section-heading{display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin-bottom:8px}.section-heading h2{margin:0;font-size:clamp(22px,2.3vw,31px);line-height:1.05}.section-heading p{margin:0;color:var(--muted);font-size:12px}.legend{display:flex;align-items:center;flex-wrap:wrap;gap:15px;margin:10px 0 13px;color:#4e493f;font-size:11px;font-weight:700}.legend-item{display:flex;align-items:center;gap:6px}.swatch{display:inline-block;width:11px;height:11px}.swatch.good{background:var(--blue)}.swatch.bad{background:var(--red)}.swatch.league{width:2px;height:14px;background:var(--ink)}.chart-list{border-top:1px solid var(--ink)}.metric-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(154px,210px) minmax(0,1fr);align-items:center;gap:clamp(9px,1.6vw,22px);min-height:58px;padding:8px 0;border-bottom:1px solid var(--line)}.metric-side{display:grid;align-items:center;gap:11px;min-width:0}.metric-side.left{grid-template-columns:minmax(42px,65px) minmax(0,1fr)}.metric-side.right{grid-template-columns:minmax(0,1fr) minmax(42px,65px)}.metric-value{font-size:clamp(14px,1.55vw,21px);line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap}.metric-side.right .metric-value{text-align:right}.metric-value.better{color:var(--blue-ink)}.metric-value.worse{color:var(--risk)}.metric-track{position:relative;height:9px;background:#e8e2d7}.value-bar{position:absolute;top:0;bottom:0;min-width:0;background:var(--neutral)}.metric-side.left .value-bar{right:0}.metric-side.right .value-bar{left:0}.value-bar.better{background:var(--blue)}.value-bar.worse{background:var(--red)}.league-mark{position:absolute;z-index:2;top:-4px;bottom:-4px;width:2px;background:var(--ink)}.metric-side.left .league-mark{right:var(--league)}.metric-side.right .league-mark{left:var(--league)}.metric-caption{text-align:center}.metric-caption strong{display:block;font-size:13px;line-height:1.12;letter-spacing:-.025em}.metric-caption small{display:block;margin-top:4px;color:var(--muted);font-size:10px;font-weight:700}.metric-caption .down{color:var(--red)}.empty{padding:15px 0;border-top:1px solid var(--line);color:var(--muted)}
    .two-col,.report-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(20px,4vw,58px);margin-top:26px}.editorial-section{min-width:0;border-top:5px solid var(--red);padding-top:10px}.editorial-section h2{margin:0 0 12px;font-size:clamp(22px,2.1vw,30px);line-height:1.05}.section-note{margin:0 0 10px;color:var(--muted);font-size:12px;line-height:1.45}.finding-list{border-top:1px solid var(--line)}.finding{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 12px;padding:10px 0;border-bottom:1px solid var(--line)}.finding strong{font-family:Arial,sans-serif;font-size:14px;letter-spacing:0}.finding .rank{font-size:12px;font-weight:800}.finding p{grid-column:1/-1;margin:0;color:#504a40;font-size:12px}.finding.risk .rank{color:var(--red)}.finding.good .rank{color:var(--blue-ink)}
    .data-table-wrap{max-width:100%;overflow-x:auto;border-top:1px solid var(--ink)}table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:12px}th,td{padding:9px 7px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{font-size:10px;font-weight:800;letter-spacing:.04em;text-transform:uppercase}td{font-variant-numeric:tabular-nums}th:first-child,td:first-child{width:34%}.outcome{font-weight:800}.outcome.W{color:var(--blue-ink)}.outcome.L{color:var(--red)}.outcome.T{color:var(--muted)}.form-list{border-top:1px solid var(--ink)}.form-game{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;padding:9px 0;border-bottom:1px solid var(--line);font-size:12px}.form-game .score{font-weight:800;font-variant-numeric:tabular-nums}.small{margin:8px 0 0;color:var(--muted);font-size:11px;line-height:1.45}
    .leaders{margin-top:28px}.leader-list{border-top:1px solid var(--ink)}.leader{display:grid;grid-template-columns:52px minmax(0,1.4fr) minmax(120px,.8fr) minmax(90px,.55fr);align-items:center;gap:14px;padding:12px 0;border-bottom:1px solid var(--line)}.leader-index{color:var(--red);font-family:"Arial Black",Arial,sans-serif;font-size:22px}.leader-name{font-family:"Arial Black",Arial,sans-serif;font-size:18px;line-height:1.05}.leader-detail{margin-top:4px;color:var(--muted);font-size:11px}.leader-total{font-family:"Arial Black",Arial,sans-serif;font-size:clamp(18px,2vw,26px);font-variant-numeric:tabular-nums}.leader-share{color:#4e493f;font-size:11px;line-height:1.35;text-align:right}
    .method{margin-top:30px;padding:14px 0 4px;border-top:5px solid var(--ink)}.method h2{margin:0 0 10px;font-size:clamp(22px,2.1vw,29px)}.method-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 34px}.method-grid p{margin:0;color:#514b41;font-size:12px;line-height:1.5}.method-grid strong{font-family:Arial,sans-serif;letter-spacing:0}.source-list{margin:10px 0 0;padding-left:17px;color:var(--muted);font-size:11px}.source-list li{margin:5px 0;overflow-wrap:anywhere}details{margin-top:11px;border-top:1px solid var(--line);padding-top:8px}summary{cursor:pointer;font-size:12px;font-weight:700}code{font-size:10px;overflow-wrap:anywhere}.footer{display:flex;justify-content:space-between;gap:16px;margin-top:27px;padding:12px 0;border-top:2px solid var(--ink);font-size:11px;font-weight:700}
    @media(max-width:900px){.masthead{grid-template-columns:auto auto minmax(0,1fr);gap:14px}.controls{gap:7px}.matchup{grid-template-columns:minmax(0,1fr) 74px minmax(0,1fr);gap:10px}.match-team{grid-template-columns:62px minmax(0,1fr);gap:10px}.match-team.right{grid-template-columns:minmax(0,1fr) 62px}.team-logo{width:62px;height:60px}.metric-row{grid-template-columns:minmax(0,1fr) minmax(135px,170px) minmax(0,1fr)}.leader{grid-template-columns:38px minmax(0,1.3fr) minmax(100px,.8fr) minmax(78px,.6fr);gap:9px}}
    @media(max-width:620px){body{padding:0 16px}.masthead{grid-template-columns:1fr auto;gap:10px;padding:13px 0 11px}.brand{gap:11px}.wordmark{font-size:35px}.rubric{padding:7px 12px;font-size:14px}.controls{grid-column:1/-1;justify-self:stretch;width:100%;gap:8px}.control label{font-size:9px}.control select{min-height:36px;padding:5px 18px 5px 6px;font-size:11px}.meta-line{font-size:10px}.meta-line .snapshot{max-width:52%;text-align:right}.meta-line #meta{display:flex;gap:5px;flex-wrap:wrap}main{padding-top:18px}.hero h1{font-size:clamp(35px,10.5vw,49px)}.takeaway{font-size:16px}.sample-line{font-size:10px}.matchup{grid-template-columns:minmax(0,1fr) 39px minmax(0,1fr);gap:5px;padding:11px 0 12px}.match-team{grid-template-columns:42px minmax(0,1fr);gap:7px}.match-team.right{grid-template-columns:minmax(0,1fr) 42px}.team-logo{width:42px;height:44px}.team-name{font-size:clamp(16px,4.6vw,21px);overflow-wrap:anywhere}.team-record{font-size:10px}.vs{font-size:13px}.selection-note{font-size:10px}.comparison{padding-top:13px}.section-heading{align-items:flex-start;flex-direction:column;gap:4px}.section-heading h2{font-size:23px}.legend{gap:8px 12px;font-size:9px}.metric-row{grid-template-columns:minmax(0,1fr) 82px minmax(0,1fr);gap:7px;min-height:55px;padding:7px 0}.metric-side{gap:5px}.metric-side.left{grid-template-columns:33px minmax(0,1fr)}.metric-side.right{grid-template-columns:minmax(0,1fr) 33px}.metric-value{font-size:13px}.metric-caption strong{font-size:10px}.metric-caption small{font-size:8px}.metric-track{height:7px}.two-col,.report-grid{grid-template-columns:1fr;gap:22px;margin-top:22px}.editorial-section h2{font-size:23px}.finding strong{font-size:13px}.finding p{font-size:11px}.data-table-wrap{overflow:visible}table{font-size:10px}th,td{padding:7px 4px}th{font-size:8px}th:first-child,td:first-child{width:33%}.leaders{margin-top:23px}.leader{grid-template-columns:28px minmax(0,1fr) auto;gap:8px;padding:10px 0}.leader-index{font-size:17px}.leader-name{font-size:15px}.leader-detail{font-size:10px}.leader-total{font-size:17px;text-align:right}.leader-share{grid-column:2/-1;text-align:left;font-size:10px}.method-grid{grid-template-columns:1fr;gap:10px}.footer{font-size:9px}}
    @media(max-width:370px){body{padding:0 12px}.wordmark{font-size:32px}.rubric{font-size:12px}.controls{grid-template-columns:1fr}.metric-row{grid-template-columns:minmax(0,1fr) 73px minmax(0,1fr);gap:5px}.metric-side.left{grid-template-columns:29px minmax(0,1fr)}.metric-side.right{grid-template-columns:minmax(0,1fr) 29px}.metric-value{font-size:12px}.metric-caption strong{font-size:9px}.team-name{font-size:16px}}
  </style>
</head>
<body>
<header class="masthead" id="top">
  <div class="brand"><a class="wordmark" href="#top" aria-label="MEGA">MEGA</a><span class="rubric">Скаутинг</span></div>
  <div class="meta-title">Предматчевая записка</div>
  <div class="controls">
    <div class="control"><label for="focus-team">Готовимся</label><select id="focus-team" aria-label="Команда, к которой готовимся"></select></div>
    <div class="control"><label for="opponent">Соперник</label><select id="opponent" aria-label="Соперник"></select></div>
  </div>
</header>
<div class="meta-line"><div id="meta"></div><span class="snapshot" id="snapshot"></span></div>
<main>
  <section class="hero" aria-labelledby="page-title">
    <p class="kicker" id="headline-kicker">Madden 27 · сезон 2</p>
    <h1 id="page-title">Скаутинг соперника</h1>
    <p class="takeaway" id="takeaway"></p>
    <p class="sample-line" id="sample-line"></p>
  </section>
  <section class="matchup" id="matchup" aria-label="Команды сравнения"></section>
  <p class="selection-note" id="schedule-note" role="status" aria-live="polite"></p>
  <section class="comparison" aria-labelledby="comparison-title">
    <div class="section-heading"><h2 id="comparison-title">Где лежит преимущество</h2><p>Среднее за игру · игровые протоколы</p></div>
    <div class="legend" aria-label="Условные обозначения">
      <span class="legend-item"><i class="swatch good"></i> преимущество по смыслу метрики</span>
      <span class="legend-item"><i class="swatch bad"></i> уступает сопернику</span>
      <span class="legend-item"><i class="swatch league"></i> среднее лиги</span>
    </div>
    <div class="chart-list" id="comparison-chart" aria-label="Зеркальное сравнение команд"></div>
  </section>
  <div class="two-col">
    <section class="editorial-section"><h2>Сильные стороны соперника</h2><p class="section-note">Места 1–8 среди команд с доступным значением. Сравнение со средним командных средних.</p><div class="finding-list" id="strengths"></div></section>
    <section class="editorial-section"><h2>Риски соперника</h2><p class="section-note">Места 25–32. Порог четверти лиги помечен как экспериментальный.</p><div class="finding-list" id="risks"></div></section>
  </div>
  <div class="report-grid">
    <section class="editorial-section"><h2>В победах и поражениях</h2><div class="data-table-wrap"><table><thead><tr><th>Метрика</th><th>Победы</th><th>Поражения</th><th>Δ</th></tr></thead><tbody id="outcomes"></tbody></table></div><p class="small" id="outcomes-note"></p></section>
    <section class="editorial-section"><h2>Последние матчи</h2><p class="section-note" id="form-sample"></p><div class="form-list" id="form-games"></div><p class="small" id="form-note"></p></section>
  </div>
  <section class="editorial-section leaders"><h2>Лидеры текущего состава</h2><p class="section-note" id="player-note"></p><div class="leader-list" id="players"></div></section>
  <section class="method"><h2>Как читать этот срез</h2>
    <div class="method-grid">
      <p><strong>Сравнение.</strong> Командное значение — среднее на игру, лига — среднее командных средних. Каждая команда имеет одинаковый вес. Для пропущенных очков и ярдов меньшее значение лучше.</p>
      <p><strong>Зависимость от лидера.</strong> Доля делится на сумму индивидуальных показателей игроков текущего состава в протоколах. Это не доля от командных ярдов. Переходы и подтверждённые копии учитываются по ID.</p>
      <p><strong>Форма.</strong> Последние три завершённые игры сравниваются с предыдущими тремя. При меньшей истории показываются доступные игры, а разница остаётся пустой с причиной.</p>
      <p><strong>Границы.</strong> Протоколы не раскрывают схемы, маршруты или тактические намерения. Force Win исключается для обеих команд аналитики; официальный счёт остаётся источником результата.</p>
    </div>
    <ul class="source-list" id="limitations"></ul>
    <details><summary>Источники и SHA-256</summary><ul class="source-list" id="sources"></ul></details>
  </section>
  <footer class="footer"><span>MEGA · независимый локальный аналитический срез</span><span id="footer-snapshot"></span></footer>
</main>
<script>
const DATA = __REPORT__;
const TEAM_LOGOS = __TEAM_LOGOS__;
const $ = (id) => document.getElementById(id);
const rows = new Map(DATA.rows.map((row) => [row.team, row]));
const fmt = (value, digits = 1) => value === null || value === undefined ? "нет данных" : Number(value).toLocaleString("ru-RU", {maximumFractionDigits: digits, minimumFractionDigits: 0});
const weekLabel = (index) => `неделя ${Number(index) + 1}`;
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
const record = (row) => `${row.record.wins}–${row.record.losses}–${row.record.ties} · ${row.sampleSize} игр`;
const firstTeam = DATA.rows.find((row) => row.nextOpponent)?.team || DATA.rows[0]?.team || "";
const logo = (team, className = "team-logo") => TEAM_LOGOS[team] ? `<img class="${className}" src="assets/teams/${TEAM_LOGOS[team]}.png" alt="" width="84" height="76">` : `<span class="${className}" aria-hidden="true"></span>`;

function renderMeta() {
  $("meta").textContent = `${DATA.edition} · сезон ${DATA.seasonNumber} · ${DATA.coverage.eligibleGames} игр`;
  $("snapshot").textContent = `Снимок ${DATA.snapshotId}`;
  $("footer-snapshot").textContent = `weekIndex ${DATA.weekIndex} · ${DATA.snapshotId}`;
}
function updateOpponentOptions() {
  const team = $("focus-team").value;
  const own = rows.get(team);
  const schedule = own?.nextOpponent;
  const options = [];
  if (schedule) options.push(`<option value="schedule">${esc(schedule.opponent)} · ${weekLabel(schedule.weekIndex)}</option>`);
  else options.push(`<option value="schedule">Матч по расписанию не найден</option>`);
  for (const row of DATA.rows) if (row.team !== team) options.push(`<option value="${esc(row.team)}">Вручную · ${esc(row.team)}</option>`);
  $("opponent").innerHTML = options.join("");
  $("opponent").value = "schedule";
}
function comparisonSentence(team, opponent) {
  const stat = team.metrics.pointsFor;
  const other = opponent.metrics.pointsFor;
  if (stat.perGame === null || other.perGame === null || stat.perGame === other.perGame) {
    return "Показатели на игру сопоставлены со средним лиги; там, где игровых протоколов недостаточно, выводы остаются пустыми.";
  }
  const winner = stat.perGame > other.perGame ? team : opponent;
  const difference = Math.abs(stat.perGame - other.perGame);
  return `${winner.team} набирает на ${fmt(difference)} очка за игру больше. Сравнение основано на доступных игровых протоколах.`;
}
function teamBlock(row, side) {
  const content = `<div><span class="team-name">${esc(row.team)}</span><span class="team-record">${record(row)}</span></div>`;
  return side === "right"
    ? `<div class="match-team right">${content}${logo(row.team)}</div>`
    : `<div class="match-team">${logo(row.team)}${content}</div>`;
}
function track(value, kind, side, max, league) {
  const width = value === null ? 0 : Math.max(0, Math.min(100, Math.abs(value) / max * 100));
  const leaguePos = league === null ? null : Math.max(0, Math.min(100, Math.abs(league) / max * 100));
  const mark = leaguePos === null ? "" : `<span class="league-mark" style="--league:${leaguePos}%"></span>`;
  return `<div class="metric-track ${side}" aria-hidden="true">${mark}<i class="value-bar ${kind}" style="width:${width}%"></i></div>`;
}
function chartRow(team, opponent, key) {
  const meta = DATA.metrics[key];
  const a = team.metrics[key], b = opponent.metrics[key];
  const league = a.leagueMeanPerTeam;
  const values = [a.perGame, b.perGame, league].filter((value) => value !== null && value !== undefined);
  const max = Math.max(1, ...values.map((value) => Math.abs(value)));
  const betterA = a.perGame !== null && b.perGame !== null && a.perGame !== b.perGame && (meta.higherIsBetter ? a.perGame > b.perGame : a.perGame < b.perGame);
  const betterB = a.perGame !== null && b.perGame !== null && a.perGame !== b.perGame && (meta.higherIsBetter ? b.perGame > a.perGame : b.perGame < a.perGame);
  const kindA = a.perGame === null || (!betterA && !betterB) ? "neutral" : betterA ? "better" : "worse";
  const kindB = b.perGame === null || (!betterA && !betterB) ? "neutral" : betterB ? "better" : "worse";
  const direction = meta.higherIsBetter ? "" : ` <span class="down" aria-label="меньше лучше">↓</span>`;
  const label = `${meta.label}${meta.unit ? `, ${meta.unit} на игру` : ""}`;
  return `<div class="metric-row" role="group" aria-label="${esc(label)}: ${esc(team.team)} ${fmt(a.perGame)}, ${esc(opponent.team)} ${fmt(b.perGame)}, среднее лиги ${fmt(league)}">
    <div class="metric-side left"><span class="metric-value ${kindA}">${fmt(a.perGame)}${betterA ? " •" : ""}</span>${track(a.perGame, kindA, "left", max, league)}</div>
    <div class="metric-caption"><strong>${esc(meta.label)}${direction}</strong><small>лига ${fmt(league)} · ${a.sampleSize}/${b.sampleSize} игр</small></div>
    <div class="metric-side right">${track(b.perGame, kindB, "right", max, league)}<span class="metric-value ${kindB}">${fmt(b.perGame)}${betterB ? " •" : ""}</span></div>
  </div>`;
}
function chart(team, opponent) {
  const order = ["pointsFor","pointsAgainst","offPassYds","offRushYds","offTotalYds","defPassYds","defRushYds","defTotalYds","tODiff"];
  $("comparison-chart").innerHTML = order.map((key) => chartRow(team, opponent, key)).join("");
}
function findingHtml(item, risk) {
  const comparator = item.differenceFromLeague === 0 ? "на уровне среднего" : item.differenceFromLeague > 0 ? "выше среднего" : "ниже среднего";
  const rank = item.leagueRank === null ? "место не рассчитано" : `место ${item.leagueRank} из ${item.leagueTeamCount}`;
  return `<article class="finding ${risk ? "risk" : "good"}"><strong>${esc(item.label)} · ${fmt(item.teamPerGame)} ${esc(item.unit)}/игру</strong><span class="rank">${rank}</span><p>${esc(comparator)} команды лиги ${fmt(item.leagueMeanPerTeam)}; выборка ${item.sampleSize} игр.</p></article>`;
}
function findings(targetId, items, risk) {
  $(targetId).innerHTML = items.length ? items.map((item) => findingHtml(item, risk)).join("") : `<div class="empty">Нет показателей с доступной выборкой в выбранном диапазоне мест.</div>`;
}
function players(row) {
  const leaders = Object.values(row.keyPlayers || {}).filter(Boolean);
  $("players").innerHTML = leaders.length ? leaders.map((player, index) => `<article class="leader"><span class="leader-index">${String(index + 1).padStart(2, "0")}</span><div><div class="leader-name">${esc(player.name)}</div><div class="leader-detail">${esc(player.position || "позиция н/д")} · ${esc(player.label)} · ${player.sampleSize} игр с протоколом</div></div><strong class="leader-total">${fmt(player.total)} ${esc(player.unit)}</strong><span class="leader-share">${player.sharePercent === null ? "доля недоступна" : `${fmt(player.sharePercent,2)}% · ${esc(player.shareDescription)}`}</span></article>`).join("") : `<div class="empty">В протоколах текущего состава нет доступных положительных значений для лидеров.</div>`;
  const reasons = Object.entries(row.keyPlayerReasons || {}).filter(([key,reason]) => !row.keyPlayers?.[key] && reason).map(([,reason]) => reason);
  $("player-note").textContent = `Доли рассчитаны внутри суммы индивидуальных показателей игроков текущего состава, не от командной статистики.${reasons.length ? ` Причины пропусков: ${[...new Set(reasons)].join("; ")}.` : ""}`;
}
function outcomes(row) {
  const keys = ["pointsFor","pointsAgainst","offTotalYds","defTotalYds","tODiff"];
  $("outcomes").innerHTML = keys.map((key) => {
    const item = row.winLossDifferences[key];
    return `<tr><td>${esc(DATA.metrics[key].label)}</td><td>${fmt(item.winsPerGame)} (${item.winSampleSize})</td><td>${fmt(item.lossesPerGame)} (${item.lossSampleSize})</td><td>${fmt(item.difference)}</td></tr>`;
  }).join("");
  $("outcomes-note").textContent = "Среднее на игру; в скобках — число матчей. Δ = победы минус поражения. Ничьи вынесены отдельно.";
}
function form(row) {
  const info = row.form;
  $("form-sample").textContent = `Последние ${info.recentSampleSize} · предыдущие ${info.previousSampleSize}/3`;
  const games = info.recentGames;
  $("form-games").innerHTML = games.length ? [...games].reverse().map((game) => `<div class="form-game"><span><b>${weekLabel(game.weekIndex)}</b> · ${esc(game.opponent)}</span><span class="score"><b class="outcome ${game.outcome}">${game.outcome}</b> · ${fmt(game.values.pointsFor,0)}:${fmt(game.values.pointsAgainst,0)}</span></div>`).join("") : `<div class="empty">Нет завершённых игр для формы.</div>`;
  const change = info.changes.pointsFor;
  $("form-note").textContent = change.difference === null
    ? `Сравнение двух отрезков пока недоступно: ${change.missingReason}. До полного окна недостаёт ${info.gamesNeeded} игр.`
    : `Очки за игру: ${fmt(change.recentPerGame)} на последнем отрезке против ${fmt(change.previousPerGame)} на предыдущем; изменение ${fmt(change.difference)} (${change.recentSampleSize} и ${change.previousSampleSize} игр).`;
}
function clearOpponent(team) {
  $("page-title").textContent = `${team.team} · соперник не найден`;
  $("takeaway").textContent = "Для выбранной команды нет незавершённой игры в оставшемся расписании. Выберите соперника вручную.";
  $("sample-line").textContent = `${record(team)} · данные текущего снимка`;
  $("matchup").innerHTML = `${teamBlock(team,"left")}<div class="vs">НЕТ<br>МАТЧА</div><div class="match-team right"><div><span class="team-name">Выберите соперника</span></div></div>`;
  $("schedule-note").className = "selection-note manual";
  $("schedule-note").textContent = "Расписание команды проверено; ниже показаны доступные данные выбранной команды.";
  $("comparison-chart").innerHTML = `<div class="empty">Выберите соперника, чтобы построить зеркальное сравнение.</div>`;
  findings("strengths", [], false); findings("risks", [], true);
  $("players").innerHTML = ""; $("player-note").textContent = "";
  $("outcomes").innerHTML = ""; $("form-games").innerHTML = ""; $("form-note").textContent = "";
}
function render() {
  const team = rows.get($("focus-team").value);
  if (!team) return;
  const manual = $("opponent").value !== "schedule";
  const opponentName = manual ? $("opponent").value : team.nextOpponent?.opponent;
  const opponent = rows.get(opponentName);
  if (!opponent) { clearOpponent(team); return; }
  const match = !manual ? team.nextOpponent : null;
  const matchWeek = match?.weekIndex;
  $("page-title").textContent = `${team.team} против ${opponent.team}`;
  $("takeaway").textContent = comparisonSentence(team, opponent);
  $("sample-line").textContent = `Выборка: ${team.sampleSize} игр у ${team.team} и ${opponent.sampleSize} у ${opponent.team} · среднее лиги рассчитано по ${team.metrics.pointsFor.leagueTeamCount} командам.`;
  $("matchup").innerHTML = `${teamBlock(team,"left")}<div class="vs">${manual ? "VS" : esc(weekLabel(matchWeek))}</div>${teamBlock(opponent,"right")}`;
  $("schedule-note").className = `selection-note${manual ? " manual" : ""}`;
  $("schedule-note").textContent = manual
    ? `Соперник выбран вручную. Ближайшая игра ${team.team} по расписанию показана отдельно в данных отчёта.`
    : `По расписанию: ${team.team} — ${opponent.team}, ${weekLabel(matchWeek)}. Bye обработан автоматически.`;
  chart(team, opponent);
  findings("strengths", opponent.strengths, false); findings("risks", opponent.risks, true);
  players(opponent); outcomes(opponent); form(opponent);
}
function init() {
  $("focus-team").innerHTML = DATA.rows.map((row) => `<option value="${esc(row.team)}">${esc(row.team)}</option>`).join("");
  $("focus-team").value = firstTeam;
  updateOpponentOptions();
  $("focus-team").addEventListener("change", () => { updateOpponentOptions(); render(); });
  $("opponent").addEventListener("change", render);
  $("limitations").innerHTML = DATA.limitations.map((text) => `<li>${esc(text)}</li>`).join("");
  $("sources").innerHTML = DATA.sources.map((source) => `<li><code>${esc(source.path)}</code> · <code>${esc(source.sha256)}</code></li>`).join("");
  renderMeta(); render();
}
init();
</script>
</body>
</html>
'''


def render_html(report: dict[str, Any]) -> str:
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    team_logos = json.dumps(TEAM_LOGOS, ensure_ascii=False, separators=(",", ":"))
    return PAGE.replace("__REPORT__", payload).replace("__TEAM_LOGOS__", team_logos)


def write_report(report: dict[str, Any], out: Path) -> tuple[Path, Path]:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "report.json"
    html_path = out / "index.html"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    html_path.write_text(render_html(report), encoding="utf-8")
    if ASSET_DIR.is_dir():
        shutil.copytree(ASSET_DIR, out / "assets", dirs_exist_ok=True)
    return html_path, json_path
