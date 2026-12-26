"""Build the standalone local report for experimental team power."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

from mega.experiments import ASSET_DIR
from .engine import build_report


PAGE = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<link rel="icon" href="data:,">
<title>MEGA · Power Rankings</title>
<style>
:root{font-family:Arial,sans-serif;color:#171610;background:#faf6ec;font-synthesis:none;text-rendering:optimizeLegibility;--ink:#171610;--muted:#655f53;--line:#cfc8ba;--red:#c91b23;--blue:#c9e3f6;--blue-ink:#145e9e;--bad:#f9c9c4;--bad-ink:#b51e25;--paper:#faf6ec}
*{box-sizing:border-box}html{background:var(--paper);scroll-behavior:smooth}body{max-width:1600px;margin:0 auto;padding:0 4.1vw;color:var(--ink);font:16px/1.35 Arial,sans-serif}button,input,select{font:inherit}button,select{cursor:pointer}::selection{background:var(--red);color:white}
.masthead{display:flex;align-items:center;gap:26px;min-height:84px;border-bottom:5px solid var(--red)}.brand{font-family:"Arial Black",Arial,sans-serif;font-size:clamp(43px,5vw,76px);font-weight:1000;letter-spacing:-.105em;line-height:.9}.rubric{padding:9px 16px;background:var(--red);color:white;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(15px,1.5vw,23px);font-style:italic;letter-spacing:-.04em;transform:skew(-6deg)}.mast-note{margin-left:auto;font-size:14px;font-weight:700;text-align:right}.strip{display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid var(--ink);font-size:13px;font-weight:bold}.strip span:last-child{text-align:right}
.lead{padding:21px 0 0}.lead h1{max-width:1250px;margin:0;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(38px,5.25vw,77px);font-weight:1000;letter-spacing:-.085em;line-height:.98}.lead-copy{margin:9px 0 18px;font-size:clamp(17px,1.65vw,24px);line-height:1.28}.lead-copy b{font-family:"Arial Black",Arial,sans-serif}
.chart-panel{margin:12px 0 22px}.chart-head{display:flex;align-items:end;justify-content:space-between;gap:18px;border-bottom:1px solid var(--ink);padding-bottom:10px}.chart-head h2,.section-title h2{margin:0;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(22px,2.1vw,31px);letter-spacing:-.065em}.chart-head p{margin:4px 0 0;color:var(--muted);font-size:13px}.chart-select{display:grid;gap:4px;min-width:215px;font-size:11px;font-weight:800;letter-spacing:.07em;text-transform:uppercase}.chart-select select,.filters select,.filters input{width:100%;min-height:39px;padding:6px 9px;border:1.5px solid var(--ink);border-radius:0;background:transparent;color:var(--ink);font-weight:bold}.chart-select select:focus-visible,.filters select:focus-visible,.filters input:focus-visible,.weight input:focus-visible{outline:3px solid #3476a5;outline-offset:2px}.chart-wrap{width:100%;overflow:hidden}.chart-wrap svg{display:block;width:100%;height:auto;overflow:visible}.chart-grid{stroke:#d9d2c5;stroke-width:1}.week-line{stroke:#d8d1c5;stroke-width:1}.axis-label{fill:#4f4b43;font:700 14px Arial,sans-serif}.rank-label{fill:#504b41;font:700 13px Arial,sans-serif}.series-under{fill:none;stroke:var(--paper);stroke-width:11;stroke-linecap:round;stroke-linejoin:round}.series-line{fill:none;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}.series-line.selected{stroke-width:7}.point-square{stroke:#faf6ec;stroke-width:2}.point-good{fill:#c9e3f6}.point-bad{fill:#f9c9c4}.point-neutral{fill:#e2ddd2}.end-name{fill:var(--ink);font:700 18px Arial,sans-serif}.end-rank{fill:var(--ink);font:900 16px "Arial Black",Arial,sans-serif}.legend{display:flex;align-items:center;flex-wrap:wrap;gap:9px 20px;margin:7px 0 0;font-size:12px;font-weight:bold;color:#49453d}.legend span{display:inline-flex;align-items:center;gap:7px}.swatch{width:14px;height:14px;display:inline-block;border:1px solid #918a7c}.swatch.good{background:#c9e3f6}.swatch.bad{background:#f9c9c4}.swatch.neutral{background:#e2ddd2}.chart-foot{display:flex;justify-content:space-between;gap:12px;margin-top:8px;padding-top:8px;border-top:1px solid var(--ink);font-size:12px;color:#49453d}.chart-foot strong{font-family:"Arial Black",Arial,sans-serif}
.section{margin-top:33px}.section-title{display:flex;align-items:end;justify-content:space-between;gap:14px;border-top:5px solid var(--red);padding-top:10px;margin-bottom:12px}.section-title p{margin:0;color:var(--muted);font-size:13px}.filters{display:grid;grid-template-columns:minmax(210px,1.7fr) minmax(150px,1fr) minmax(165px,1fr) auto;align-items:end;gap:10px;margin:12px 0;border-bottom:1px solid var(--line);padding-bottom:12px}.filter{display:grid;gap:5px;min-width:0;font-size:10px;font-weight:900;letter-spacing:.08em;text-transform:uppercase}.filter.search{min-width:0}.count{padding:0 2px 10px;color:var(--muted);font-size:12px;font-weight:bold;white-space:nowrap}
.team-list{border-top:1px solid var(--ink)}.team-row{padding:11px 0 10px;border-bottom:1px solid var(--line)}.row-main{display:grid;grid-template-columns:42px minmax(160px,1fr) 92px 126px;align-items:center;gap:10px}.rank-num{font-family:"Arial Black",Arial,sans-serif;font-size:27px;font-weight:1000;letter-spacing:-.07em}.club{display:grid;grid-template-columns:40px minmax(0,1fr);align-items:center;gap:9px;min-width:0}.club img{display:block;width:38px;height:38px;object-fit:contain}.club-name{font-family:"Arial Black",Arial,sans-serif;font-size:clamp(17px,1.65vw,24px);letter-spacing:-.045em;line-height:1.05}.record{margin-top:4px;color:var(--muted);font-size:12px;font-weight:bold}.score{text-align:right;font-family:"Arial Black",Arial,sans-serif;font-size:27px;line-height:.95;font-weight:1000;letter-spacing:-.06em;font-variant-numeric:tabular-nums}.score small{display:block;margin-top:5px;color:#5e594f;font:700 10px Arial,sans-serif;letter-spacing:.02em}.move{display:inline-block;margin-left:5px;font:700 13px Arial,sans-serif;letter-spacing:0}.move.up{color:var(--blue-ink)}.move.down{color:var(--bad-ink)}.move.same,.move.first{color:#827c71}
.signals{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:15px;margin:11px 0 0 52px}.signal{min-width:0}.signal-top{display:flex;justify-content:space-between;gap:5px;font-size:11px;font-weight:bold}.signal-top span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#514c42}.signal-top b{white-space:nowrap;font-family:"Arial Black",Arial,sans-serif;font-variant-numeric:tabular-nums}.signal-track{height:5px;margin-top:5px;background:#e6e0d4}.signal-track i{display:block;height:100%;max-width:100%}.signal-track i.good{background:#5e9fca}.signal-track i.bad{background:#c91b23}.team-detail{display:flex;justify-content:space-between;gap:12px;margin:8px 0 0 52px;color:#5d584e;font-size:11px}.reason{min-width:0;overflow-wrap:anywhere}.elo{flex:0 0 auto;text-align:right}.empty{padding:22px;border-bottom:1px solid var(--line);color:var(--muted)}
.weights{margin-top:38px;padding:20px 0 18px;border-top:5px solid var(--red);border-bottom:1px solid var(--ink)}.weight-intro{display:flex;justify-content:space-between;gap:20px}.weight-intro h2,.method h2{margin:0;font-family:"Arial Black",Arial,sans-serif;font-size:clamp(23px,2.2vw,33px);letter-spacing:-.06em}.weight-intro p{max-width:580px;margin:4px 0 0;color:var(--muted);font-size:13px}.slider-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:22px;margin-top:18px}.weight label{display:flex;justify-content:space-between;gap:7px;font-size:12px;font-weight:bold}.weight output{font-family:"Arial Black",Arial,sans-serif;color:#155f96;white-space:nowrap}.weight input{display:block;width:100%;margin:12px 0 4px;accent-color:var(--red)}.weight-note{margin:8px 0 0;color:var(--muted);font-size:12px}
.method-grid{display:grid;grid-template-columns:1.1fr .9fr;gap:34px;margin-top:35px}.method{min-width:0;padding-top:12px;border-top:5px solid var(--red)}.method h3{margin:17px 0 5px;font-size:15px}.method p,.method li{font-size:13px;line-height:1.5;color:#514c42}.method p{margin:8px 0}.method ul{padding-left:19px;margin:8px 0}.method li+li{margin-top:4px}.formula{margin:13px 0;padding:13px 15px;border-left:4px solid var(--red);background:#eee8db;font-family:"Arial Black",Arial,sans-serif;font-size:16px}.source-list{max-height:250px;overflow:auto;margin-top:8px}.source-list div{overflow-wrap:anywhere;padding:7px 0;border-bottom:1px solid var(--line);font:10px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace}.method details{margin-top:12px}.method summary{cursor:pointer;font-size:12px;font-weight:bold}.owner-decision{margin-top:18px;padding:11px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:12px;font-weight:bold}.page-foot{display:flex;justify-content:space-between;gap:10px;margin:30px 0 14px;padding-top:9px;border-top:2px solid var(--ink);font-size:11px;color:#514c42}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
@media(max-width:760px){body{padding:0 4vw}.masthead{min-height:66px;flex-wrap:wrap;justify-content:space-between;gap:9px;padding:10px 0}.brand{font-size:42px}.rubric{padding:7px 10px;font-size:14px}.mast-note{font-size:10px}.strip{font-size:11px;padding:9px 0}.lead{padding-top:17px}.lead h1{font-size:clamp(37px,10.2vw,57px)}.lead-copy{font-size:16px;margin-bottom:12px}.chart-head{align-items:flex-start;flex-direction:column;gap:9px}.chart-select{width:100%;min-width:0}.chart-wrap{margin-top:8px}.legend{font-size:10px;gap:7px 12px}.chart-foot{font-size:10px}.filters{grid-template-columns:1fr 1fr}.filter.search{grid-column:1/-1}.count{padding:3px 0}.section{margin-top:25px}.section-title{align-items:flex-start;flex-direction:column;gap:3px}.team-row{padding:10px 0}.row-main{grid-template-columns:31px 35px minmax(0,1fr) auto;gap:7px}.rank-num{font-size:22px}.club{display:block}.club img{width:32px;height:32px;float:left;margin-right:6px}.club-name{padding-top:1px;font-size:17px}.record{margin-top:3px;font-size:10px}.score{font-size:22px}.score small{font-size:9px}.move{display:block;margin:4px 0 0;font-size:11px}.signals{grid-template-columns:1fr 1fr;gap:9px 14px;margin:10px 0 0 38px}.signal-top{font-size:10px}.team-detail{display:block;margin:8px 0 0 38px;font-size:10px}.elo{text-align:left;margin-top:4px}.slider-grid{grid-template-columns:1fr 1fr;gap:14px 18px}.weight-intro{display:block}.method-grid{grid-template-columns:1fr;gap:22px;margin-top:25px}.page-foot{font-size:10px}}
@media(max-width:410px){body{padding:0 3.6vw}.masthead{gap:7px}.brand{font-size:38px}.rubric{padding:6px 8px;font-size:12px}.mast-note{max-width:108px;font-size:9px}.strip{font-size:10px}.lead h1{font-size:10.3vw}.chart-head h2,.section-title h2{font-size:22px}.chart-foot{align-items:flex-start;flex-direction:column}.filters{gap:7px}.filter{font-size:9px}.row-main{grid-template-columns:27px 31px minmax(0,1fr) auto;gap:5px}.club img{width:29px;height:29px}.club-name{font-size:15px}.score{font-size:19px}.signals{margin-left:34px}.team-detail{margin-left:34px}.method p,.method li{font-size:12px}}
</style>
</head>
<body>
<header class="masthead">
  <strong class="brand">MEGA</strong>
  <span class="rubric">Power Rankings</span>
  <div class="mast-note" id="mast-note"></div>
</header>
<div class="strip"><span id="period"></span><span id="sample"></span></div>
<main>
  <section class="lead">
    <h1 id="lead-title">Рейтинг игровой силы</h1>
    <p class="lead-copy" id="lead-copy"></p>
    <section class="chart-panel" aria-label="История мест команд">
      <div class="chart-head">
        <div><h2>Как менялись места в лиге</h2><p>Пять лидеров текущего среза и выбранная команда. Соседние недели связаны по фактическому месту.</p></div>
        <label class="chart-select" for="chart-team">Команда на графике<select id="chart-team"></select></label>
      </div>
      <div class="chart-wrap" id="history-chart"></div>
      <div class="legend"><span><i class="swatch good"></i>Выше стартового ELO</span><span><i class="swatch bad"></i>Ниже стартового ELO</span><span><i class="swatch neutral"></i>Место совпадает с ELO</span></div>
      <div class="chart-foot"><span>Цифра рядом с эмблемой — место в лиге. Ось ранга автоматически охватывает показанную выборку.</span><strong>MEGA　 /　 POWER</strong></div>
    </section>
  </section>

  <section class="section" aria-labelledby="teams-heading">
    <div class="section-title"><h2 id="teams-heading">Рейтинг команд</h2><p>Фильтры и веса пересчитывают места сразу</p></div>
    <div class="filters">
      <label class="filter search" for="search">Поиск команды<input id="search" type="search" autocomplete="off" placeholder="Например, Chiefs"></label>
      <label class="filter" for="conference">Конференция<select id="conference"><option value="">Обе конференции</option></select></label>
      <label class="filter" for="movement-filter">Движение места<select id="movement-filter"><option value="">Любое</option><option value="up">Поднялись</option><option value="down">Опустились</option><option value="same">Без изменения</option><option value="first">Первый срез</option></select></label>
      <div class="count" id="result-count" aria-live="polite"></div>
    </div>
    <div id="teams" class="team-list"></div>
  </section>

  <section class="weights" aria-labelledby="weights-heading">
    <div class="weight-intro"><div><h2 id="weights-heading">Чувствительность к весам</h2><p>Измените вес любого сигнала. Веса нормируются до 100%; индекс, места, движение, причины и график пересчитываются.</p></div></div>
    <div class="slider-grid" id="sliders"></div>
    <p class="weight-note" id="weight-total" aria-live="polite"></p>
  </section>

  <section class="method-grid">
    <article class="method">
      <h2>Как читать рейтинг</h2>
      <div class="formula">Индекс = 100 + 10 × сумма (вес × z)</div>
      <p>Каждый сигнал стандартизируется относительно среднего лиги. Итоговое место сортируется по индексу; равные значения делят место. При равной силе средний индекс лиги равен 100.</p>
      <ul>
        <li>75% — средняя разница очков. В каждом матче учитываем максимум ±28.</li>
        <li>25% — стартовый ELO. Для клуба без менеджера вклад ELO нейтральный.</li>
      </ul>
      <p>На строках компонентов голубой означает результат выше среднего по смыслу сигнала; красный — ниже. На графике квадрат показывает, что место силы выше или ниже стартового ELO.</p>
    </article>
    <article class="method">
      <h2>Источники и ограничения</h2>
      <ul id="limitations"></ul>
      <p>Состав источников и SHA-256 подтверждены метаданными снимка. Протоколы взяты из проверенного комплекта по экспортному полю id игры.</p>
      <details><summary>Показать файлы и SHA-256</summary><div class="source-list" id="sources"></div></details>
      <div class="owner-decision">Для решения владельца: принять или изменить веса и отдельно утвердить смысл названия «Power Rankings».</div>
    </article>
  </section>
</main>
<footer class="page-foot"><span>Локальный эксперимент · рейтинг игровой силы отдельно от рейтинга состава</span><span id="snapshot"></span></footer>
<script type="application/json" id="report-data">__REPORT_JSON__</script>
<script>
const report=JSON.parse(document.getElementById("report-data").textContent);
const keys=Object.keys(report.weights);
const labels=report.componentLabels;
const logoSlugs={"Giants":"nyg","Jaguars":"jax","Colts":"ind","Browns":"cle","Commanders":"was","Jets":"nyj","Dolphins":"mia","Packers":"gb","Chiefs":"kc","Broncos":"den","Chargers":"lac","Seahawks":"sea","Steelers":"pit","Cardinals":"az","Texans":"hou","Falcons":"atl","Vikings":"min","Saints":"no","Lions":"det","Raiders":"lv","Patriots":"ne","Bengals":"cin","Bears":"chi","Eagles":"phi","Cowboys":"dal","Rams":"lar","49ers":"sf","Panthers":"car","Buccaneers":"tb","Ravens":"bal","Bills":"buf","Titans":"ten"};
const lineColors=["#124899","#25714b","#81213e","#c65117","#00848b","#687797"];
let weights={...report.weights};
const $=id=>document.getElementById(id);
const esc=value=>String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const logoURL=name=>"assets/teams/"+(logoSlugs[name]||"")+".png";
const baseRows=report.rows;
const histories=report.history;
function rating(rows,weightSet){
  const total=keys.reduce((n,k)=>n+Number(weightSet[k]||0),0);
  const list=rows.map(row=>({...row,liveScore:row.games?100+10*(total?keys.reduce((n,k)=>n+(Number(weightSet[k]||0)/total)*(row.componentZ[k]||0),0):0):null}));
  const lowest=Math.min(...list.filter(r=>r.games).map(r=>r.liveScore));
  if(Number.isFinite(lowest)){
    for(const row of list)if(!row.games && row.excludedForceWinGames)row.liveScore=lowest-0.01;
  }
  list.sort((a,b)=>a.liveScore===null?1:b.liveScore===null?-1:b.liveScore-a.liveScore||a.team.localeCompare(b.team,"ru"));
  let lastScore=null,lastRank=0;
  list.forEach((row,index)=>{if(row.liveScore===null)row.liveRank=null;else{if(lastScore===null||Math.abs(row.liveScore-lastScore)>1e-10){lastRank=index+1;lastScore=row.liveScore}row.liveRank=lastRank}});
  return list;
}
function rankMap(rows,weightSet){return new Map(rating(rows,weightSet).map(row=>[row.id,row.liveRank]))}
function state(){const now=rating(baseRows,weights);const prior=histories.length>1?rankMap(histories[histories.length-2].rows,weights):new Map();return {now,prior}}
function delta(row,prior){const old=prior.get(row.id);return old==null||row.liveRank==null?null:old-row.liveRank}
function signed(v){return (v>0?"+":"")+Number(v).toFixed(2)+"σ"}
function rankWord(value){const n=Math.abs(value)%100;if(n>=11&&n<=14)return "мест";switch(n%10){case 1:return "место";case 2:case 3:case 4:return "места";default:return "мест"}}
function rankMove(row,value){if(value==null)return "первый срез";if(value>0)return "▲ "+value+" "+rankWord(value);if(value<0)return "▼ "+Math.abs(value)+" "+rankWord(value);return "— без движения"}
function renderMeta(){
  const p=report.period;
  $("mast-note").textContent=p.edition+" · сезон "+p.seasonNumber+" · "+p.calendarYear;
  $("period").textContent=p.weekLabel;
  $("sample").textContent=report.sample.includedGamesThroughWeek+" учтённых матчей · "+p.capturedGames+" из "+p.scheduledGames+" игр недели";
  $("snapshot").textContent="snapshotId "+report.snapshotId;
}
function renderLead(){
  const {now,prior}=state();
  const selected=now.find(row=>row.id===$("chart-team").value)||now[0];
  if(!selected)return;
  const change=delta(selected,prior);
  const eloGap=selected.eloRank-selected.liveRank;
  const againstElo=eloGap>0?"сильнее стартового ELO на "+eloGap+" мест":eloGap<0?"ниже стартового ELO на "+Math.abs(eloGap)+" мест":"на месте стартового ELO";
  $("lead-title").textContent=selected.team+" — №"+selected.liveRank+" рейтинга силы";
  $("lead-copy").innerHTML="<b>"+(change==null?"первый доступный срез":(change>0?"+"+change+" "+rankWord(change):change<0?change+" "+rankWord(change):"без движения"))+"</b> к прошлой неделе · стартовый ELO №"+selected.eloRank+" · "+esc(againstElo)+".";
}
function renderSliders(){
  $("sliders").innerHTML=keys.map(key=>'<div class="weight"><label for="weight-'+key+'"><span>'+esc(labels[key])+'</span><output id="out-'+key+'"></output></label><input id="weight-'+key+'" type="range" min="0" max="60" step="5" value="'+weights[key]+'" aria-label="Вес: '+esc(labels[key])+'"></div>').join("");
  keys.forEach(key=>$("weight-"+key).addEventListener("input",event=>{weights[key]=Number(event.target.value);renderAll()}));
  renderWeights();
}
function renderWeights(){
  const total=keys.reduce((n,k)=>n+weights[k],0);
  keys.forEach(key=>{$("out-"+key).textContent=weights[key]+"% · доля "+(total?Math.round(weights[key]/total*100):0)+"%"});
  $("weight-total").textContent=total?"Сумма исходных весов: "+total+"%. Доли в индексе нормированы до 100%.":"Все веса равны нулю: сигналы отключены, команды с доступными играми делят первое место.";
}
function setupFilters(){
  [...new Set(baseRows.map(row=>row.conference).filter(Boolean))].sort().forEach(name=>{const option=document.createElement("option");option.value=name;option.textContent=name;$("conference").append(option)});
  ["search","conference","movement-filter"].forEach(id=>$((id)).addEventListener(id==="search"?"input":"change",renderCards));
  const selector=$("chart-team");
  [...baseRows].sort((a,b)=>a.team.localeCompare(b.team,"ru")).forEach(row=>{const option=document.createElement("option");option.value=row.id;option.textContent=row.team;selector.append(option)});
  if(baseRows.length)selector.value=baseRows[0].id;
  selector.addEventListener("change",()=>{renderLead();renderChart()});
}
function componentHTML(key,z){
  const value=z==null?null:Number(z);
  const width=value==null?0:Math.min(100,Math.abs(value)*34);
  const color=value==null?"":value>=0?"good":"bad";
  return '<div class="signal"><div class="signal-top"><span>'+esc(labels[key])+'</span><b>'+ (value==null?"нет данных":signed(value))+'</b></div><div class="signal-track" aria-label="'+esc(labels[key])+": "+(value==null?"нет данных":signed(value))+'"><i class="'+color+'" style="width:'+width+'%"></i></div></div>';
}
function reasonsFor(row,weightSet){
  if(!row.games && row.excludedForceWinGames)return row.rankReasons.join(" ");
  const index=histories.length-1;
  if(index<1)return "первый доступный срез";
  const before=histories[index-1].rows.find(item=>item.id===row.id);
  if(!before)return "нет предыдущего среза";
  const total=keys.reduce((n,k)=>n+Number(weightSet[k]||0),0);
  const parts=keys.map(key=>{
    const old=before.componentZ[key],fresh=row.componentZ[key];
    if(old==null||fresh==null)return null;
    return {label:labels[key].toLocaleLowerCase("ru"),value:(fresh-old)*(total?Number(weightSet[key]||0)/total:0)};
  }).filter(Boolean).sort((a,b)=>Math.abs(b.value)-Math.abs(a.value)).slice(0,2);
  return parts.length?parts.map(item=>item.label+": "+(item.value>0?"+":"")+item.value.toFixed(2)+" вклада").join(" · "):"нет данных о вкладе";
}
function renderCards(){
  const {now,prior}=state();
  const query=$("search").value.trim().toLocaleLowerCase("ru");
  const conf=$("conference").value;
  const filter=$("movement-filter").value;
  const shown=now.filter(row=>{
    const change=delta(row,prior);
    return (!query||row.team.toLocaleLowerCase("ru").includes(query))&&(!conf||row.conference===conf)&&(!filter||(filter==="up"&&change>0)||(filter==="down"&&change<0)||(filter==="same"&&change===0)||(filter==="first"&&change==null));
  });
  $("result-count").textContent="Показано "+shown.length+" из "+now.length;
  if(!shown.length){$("teams").innerHTML='<div class="empty">Команды по этим фильтрам не найдены.</div>';return}
  $("teams").innerHTML=shown.map(row=>{
    const change=delta(row,prior);
    const moveClass=change==null?"first":change>0?"up":change<0?"down":"same";
    const gap=row.eloRank-row.liveRank;
    const eloText=gap>0?"выше ELO на "+gap+" мест":gap<0?"ниже ELO на "+Math.abs(gap)+" мест":"равно ELO";
    return '<article class="team-row"><div class="row-main"><div class="rank-num">#'+(row.liveRank??"—")+'</div><div class="club"><img src="'+logoURL(row.team)+'" alt="'+esc(row.team)+'" width="38" height="38"><div><div class="club-name">'+esc(row.team)+'</div><div class="record">'+esc(row.conference||"Лига")+" · "+row.wins+"–"+row.losses+"–"+row.ties+" · "+row.games+' игр<span class="move '+moveClass+'">'+rankMove(row,change)+'</span></div></div></div><div class="score">'+(row.liveScore==null?"—":row.liveScore.toFixed(2))+'<small>индекс силы</small></div><div class="elo"></div></div><div class="signals">'+keys.map(key=>componentHTML(key,row.componentZ[key])).join("")+'</div><div class="team-detail"><span class="reason"><b>Причины:</b> '+esc(reasonsFor(row,weights))+'</span><span class="elo">Стартовый ELO #'+row.eloRank+" · "+esc(eloText)+'</span></div></article>';
  }).join("");
}
function pointState(id,rank){
  const baseline=baseRows.find(row=>row.id===id);
  if(!baseline||baseline.eloRank==null)return "point-neutral";
  if(rank<baseline.eloRank)return "point-good";
  if(rank>baseline.eloRank)return "point-bad";
  return "point-neutral";
}
function drawPath(points){
  if(!points.length)return "";
  let d="M "+points[0].x+" "+points[0].y;
  for(let i=1;i<points.length;i++){
    const mid=(points[i-1].x+points[i].x)/2;
    d+=" C "+mid+" "+points[i-1].y+" "+mid+" "+points[i].y+" "+points[i].x+" "+points[i].y;
  }
  return d;
}
function renderChart(){
  const chosen=$("chart-team").value;
  const now=rating(baseRows,weights);
  const selected=now.find(row=>row.id===chosen)||now[0];
  if(!selected){$("history-chart").innerHTML="";return}
  const leaders=now.filter(row=>row.liveRank!=null).slice(0,5);
  const series=[...leaders];
  if(!series.some(row=>row.id===selected.id))series.push(selected);
  series.sort((a,b)=>a.liveRank-b.liveRank);
  const isMobile=window.matchMedia("(max-width: 620px)").matches;
  const plotted=isMobile?[selected]:series;
  const W=isMobile?390:1240,H=isMobile?440:535;
  const left=isMobile?70:64,right=isMobile?355:850,top=55,bottom=isMobile?370:455;
  const weeks=histories.map(item=>item.weekIndex);
  const xAt=i=>weeks.length===1?(left+right)/2:left+i*(right-left)/Math.max(1,weeks.length-1);
  const sampleRanks=plotted.flatMap(team=>histories.map(item=>{
    const rank=rankMap(item.rows,weights).get(team.id);
    return rank==null?null:rank;
  }).filter(value=>value!=null));
  const maxRank=Math.max(2,...sampleRanks);
  const step=Math.max(1,Math.ceil(maxRank/6));
  const ticks=[1];
  for(let tick=step;tick<maxRank;tick+=step)if(!ticks.includes(tick))ticks.push(tick);
  if(!ticks.includes(maxRank))ticks.push(maxRank);
  const yAt=rank=>top+(rank-1)*(bottom-top)/Math.max(1,maxRank-1);
  let svg='<svg viewBox="0 0 '+W+" "+H+'" role="img" aria-label="Движение мест в рейтинге силы"><title>Изменение места команды по недельным срезам, сравнение со стартовым ELO</title>';
  ticks.forEach(rank=>{
    const y=yAt(rank);
    svg+='<line class="chart-grid" x1="'+left+'" x2="'+right+'" y1="'+y+'" y2="'+y+'"/><text class="rank-label" x="8" y="'+(y+4)+'">#'+rank+'</text>';
  });
  weeks.forEach((week,index)=>{
    const x=xAt(index);
    svg+='<line class="week-line" x1="'+x+'" x2="'+x+'" y1="'+(top-18)+'" y2="'+(bottom+12)+'"/><text class="axis-label" x="'+x+'" y="28" text-anchor="middle">Неделя '+(week+1)+'</text>';
  });
  plotted.forEach((team,index)=>{
    const points=histories.map((period,periodIndex)=>{
      const rank=rankMap(period.rows,weights).get(team.id);
      if(rank==null)return null;
      return {x:xAt(periodIndex),y:yAt(rank),rank:rank,week:period.weekIndex,id:team.id,team:team.team};
    }).filter(Boolean);
    const color=lineColors[index%lineColors.length];
    const selectedClass=team.id===selected.id?" selected":"";
    const d=drawPath(points);
    svg+='<path class="series-under" d="'+d+'"/><path class="series-line'+selectedClass+'" d="'+d+'" stroke="'+color+'"/>';
    points.forEach(point=>{
      const size=isMobile?27:34;
      svg+='<rect class="point-square '+pointState(point.id,point.rank)+'" x="'+(point.x-size/2)+'" y="'+(point.y-size/2)+'" width="'+size+'" height="'+size+'" rx="3"/><image href="'+logoURL(point.team)+'" x="'+(point.x-size/2+3)+'" y="'+(point.y-size/2+3)+'" width="'+(size-6)+'" height="'+(size-6)+'" preserveAspectRatio="xMidYMid meet"><title>'+esc(point.team)+" · Неделя "+(point.week+1)+" · место "+point.rank+'</title></image>';
      if(isMobile||point.week!==weeks[weeks.length-1])svg+='<text class="rank-label" x="'+(point.x+size/2+3)+'" y="'+(point.y+4)+'">#'+point.rank+'</text>';
    });
    if(!isMobile&&points.length){
      const last=points[points.length-1];
      svg+='<text class="end-rank" x="890" y="'+(last.y+5)+'">#'+last.rank+'</text><text class="end-name" x="925" y="'+(last.y+5)+'">'+esc(team.team)+'</text>';
    }
  });
  svg+="</svg>";
  $("history-chart").innerHTML=svg;
}
function renderAll(){
  renderWeights();
  renderLead();
  renderCards();
  renderChart();
}
function renderStatic(){
  $("limitations").innerHTML=report.limitations.map(item=>"<li>"+esc(item)+"</li>").join("");
  $("sources").innerHTML=report.sources.map(item=>"<div>"+esc(item.path)+" · "+esc(item.sha256)+"</div>").join("");
  renderMeta();
  renderSliders();
  setupFilters();
  renderAll();
}
window.addEventListener("resize",renderChart);
renderStatic();
</script>
</body>
</html>
'''


def render_html(report: dict[str, Any]) -> str:
    payload = json.dumps(report, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    payload = payload.replace("</", "<\\/")
    return PAGE.replace("__REPORT_JSON__", payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the standalone MEGA experimental power report")
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root with validated local inputs")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for index.html and report.json")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    out = args.out if args.out.is_absolute() else root / args.out
    report = build_report(root)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (out / "index.html").write_text(render_html(report), encoding="utf-8")
    source_assets = ASSET_DIR / "teams"
    target_assets = out / "assets" / "teams"
    target_assets.mkdir(parents=True, exist_ok=True)
    for asset in source_assets.glob("*.png"):
        shutil.copy2(asset, target_assets / asset.name)
    eligible = sum(row["rank"] is not None for row in report["rows"])
    print(f"Power report: {out / 'index.html'}")
    print(f"JSON: {out / 'report.json'}")
    print(f"Snapshot {report['snapshotId']} · Week {report['weekIndex'] + 1} · ranked teams {eligible}")
    print(f"Team logos: {len(list(target_assets.glob('*.png')))} local files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
