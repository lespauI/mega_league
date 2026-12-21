"""Self-contained editorial HTML renderer for the players experiment."""
from __future__ import annotations

import html
import json
from typing import Any

from mega.experiments import ASSET_DIR


RACE_NAMES = {
    "mvp": "MVP", "opoy": "OPOY", "dpoy": "DPOY", "oroy": "OROY", "droy": "DROY",
}


def _safe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def render_html(report: dict[str, Any], teams: list[dict[str, Any]] | None = None) -> str:
    """Render report data and locally hosted team marks into one HTML document."""
    if teams is None:
        asset_file = ASSET_DIR / "teams.json"
        teams = json.loads(asset_file.read_text(encoding="utf-8")) if asset_file.exists() else []
    names = {str(name).casefold(): team["code"] for team in teams for name in team.get("names", [])}
    for team in teams:
        names.setdefault(str(team.get("code", "")).casefold(), team["code"])
    name = f"MEGA · Игроки · сезон {report['seasonNumber']}"
    return f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:,">
  <meta name="color-scheme" content="light">
  <title>{html.escape(name)}</title>
  <style>
    :root {{ color-scheme: light; --paper:#faf6ec; --ink:#171610; --red:#c91b23; --blue:#c9e2ef; --blue-ink:#274d61; --pink:#f1d0cc; --muted:#6b675e; --rule:#c9c2b5; --soft-rule:#dfd9cd; --white:#fffdf7; }}
    * {{ box-sizing:border-box; }}
    html {{ background:var(--paper); scroll-behavior:smooth; }}
    body {{ margin:0; color:var(--ink); background:var(--paper); font-family:Arial,Helvetica,sans-serif; font-size:15px; line-height:1.42; }}
    button,input,select {{ font:inherit; color:inherit; }}
    a {{ color:inherit; }}
    .page {{ max-width:1420px; margin:auto; padding:0 40px 72px; }}
    .masthead {{ display:flex; align-items:center; justify-content:space-between; min-height:67px; border-bottom:5px solid var(--red); gap:20px; }}
    .wordmark {{ font-family:Arial Black,Arial,sans-serif; font-weight:900; font-size:34px; letter-spacing:-2.2px; line-height:1; }}
    .mast-meta {{ display:flex; align-items:center; gap:22px; color:var(--muted); font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; }}
    .ribbon {{ display:inline-block; padding:8px 13px 7px; color:#fff; background:var(--red); font-family:Arial Black,Arial,sans-serif; font-size:12px; letter-spacing:.06em; text-transform:uppercase; }}
    .intro {{ display:grid; grid-template-columns:minmax(0,1.55fr) minmax(270px,.65fr); gap:44px; padding:24px 0 23px; border-bottom:1px solid var(--ink); }}
    .eyebrow {{ color:var(--red); font-size:11px; font-weight:800; letter-spacing:.1em; text-transform:uppercase; }}
    h1,h2,h3,p {{ margin-top:0; }}
    h1 {{ max-width:760px; margin:9px 0 13px; font-family:Arial Black,Arial,sans-serif; font-size:clamp(34px,4.2vw,57px); letter-spacing:-.055em; line-height:.98; }}
    .intro-copy {{ max-width:640px; margin:0; color:#4e4b43; font-size:14px; }}
    .leader {{ display:grid; grid-template-columns:1fr 112px; align-items:center; gap:16px; border-left:1px solid var(--rule); padding-left:25px; }}
    .leader-name {{ margin:5px 0 1px; font-family:Arial Black,Arial,sans-serif; font-size:23px; line-height:1.06; letter-spacing:-.035em; }}
    .leader-line {{ margin:0; color:var(--muted); font-size:12px; }}
    .leader-stat {{ text-align:right; }}
    .leader-index {{ font-family:Arial Black,Arial,sans-serif; font-size:43px; letter-spacing:-.06em; line-height:.95; }}
    .leader-caption {{ margin-top:5px; color:var(--muted); font-size:10px; font-weight:700; letter-spacing:.07em; text-transform:uppercase; }}
    .team-mark {{ display:block; width:34px; height:34px; object-fit:contain; }}
    .leader-team {{ display:flex; align-items:center; gap:8px; margin-top:9px; font-size:12px; font-weight:700; }}
    .hero-facts {{ display:flex; flex-wrap:wrap; gap:8px 17px; margin-top:10px; color:#4e4b43; font-size:11px; }}
    .hero-facts b {{ color:var(--ink); }}
    .race-strip {{ display:flex; align-items:center; gap:12px; border-bottom:1px solid var(--rule); padding:11px 0 10px; overflow-x:auto; }}
    .race-strip-label {{ flex:none; color:var(--muted); font-size:10px; font-weight:800; letter-spacing:.09em; text-transform:uppercase; }}
    .race-links {{ display:flex; flex:1; align-items:center; gap:0; min-width:max-content; }}
    .race-link {{ border:0; border-right:1px solid var(--rule); background:none; padding:2px 13px; cursor:pointer; font-family:Arial Black,Arial,sans-serif; font-size:13px; }}
    .race-link:first-child {{ padding-left:0; }}
    .race-link[aria-pressed="true"] {{ color:var(--red); }}
    .race-link:hover {{ color:var(--red); }}
    .leaderboard-mini {{ display:flex; align-items:center; gap:15px; flex:none; }}
    .mini-leader {{ display:flex; align-items:center; gap:5px; white-space:nowrap; font-size:10px; }}
    .mini-leader img {{ width:20px; height:20px; object-fit:contain; }}
    .mini-leader b {{ font-family:Arial Black,Arial,sans-serif; }}
    .chart-section {{ padding-top:18px; }}
    .section-head {{ display:flex; align-items:flex-end; justify-content:space-between; gap:20px; margin-bottom:8px; }}
    h2 {{ margin:2px 0 0; font-family:Arial Black,Arial,sans-serif; font-size:clamp(23px,2.4vw,32px); line-height:1; letter-spacing:-.045em; }}
    .chart-note {{ max-width:510px; margin:0; color:var(--muted); text-align:right; font-size:11px; }}
    .controls {{ display:grid; grid-template-columns:1fr .8fr .95fr .8fr 1.4fr auto; align-items:end; gap:12px; margin:12px 0 3px; border-top:1px solid var(--ink); border-bottom:1px solid var(--rule); padding:9px 0; }}
    .control {{ min-width:0; }}
    .control label {{ display:block; margin-bottom:4px; color:var(--muted); font-size:9px; font-weight:800; letter-spacing:.08em; text-transform:uppercase; }}
    .control select,.control input {{ width:100%; min-height:34px; border:0; border-bottom:1px solid #827d72; border-radius:0; background:transparent; padding:5px 3px; font-size:12px; }}
    .control input::placeholder {{ color:#918b7f; }}
    .clear {{ min-height:34px; border:1px solid var(--ink); background:transparent; padding:5px 10px; cursor:pointer; font-size:11px; font-weight:700; white-space:nowrap; }}
    .clear:hover {{ color:white; background:var(--ink); }}
    :focus-visible {{ outline:3px solid var(--red); outline-offset:3px; }}
    .chart-wrap {{ position:relative; width:100%; overflow-x:auto; overscroll-behavior-inline:contain; }}
    #race-chart {{ display:block; width:100%; min-width:600px; height:auto; }}
    .gridline {{ stroke:var(--soft-rule); stroke-width:1; }}
    .axisline {{ stroke:#726d62; stroke-width:1; }}
    .tick {{ fill:#635f55; font:11px Arial,sans-serif; }}
    .axis-title {{ fill:#36332c; font:700 11px Arial,sans-serif; letter-spacing:.04em; }}
    .trend {{ fill:none; stroke:var(--red); stroke-width:2; stroke-dasharray:6 5; }}
    .dot-tile {{ stroke:#fffdf7; stroke-width:1.6; }}
    .chart-tooltip {{ position:absolute; z-index:2; display:none; max-width:230px; padding:8px 10px; border:1px solid var(--ink); background:var(--white); box-shadow:3px 3px 0 #17161022; font-size:11px; pointer-events:none; }}
    .chart-footer {{ display:flex; justify-content:space-between; gap:15px; border-top:1px solid var(--ink); padding-top:8px; }}
    .legend {{ display:flex; flex-wrap:wrap; gap:7px 17px; color:#4e4b43; font-size:10px; }}
    .legend-item {{ display:flex; align-items:center; gap:6px; }}
    .swatch {{ width:13px; height:13px; border:1px solid #b8afa1; }}
    .swatch.up {{ background:var(--blue); }} .swatch.down {{ background:var(--pink); }}
    .chart-count {{ color:var(--muted); text-align:right; font-size:10px; }}
    .below-fold {{ display:grid; grid-template-columns:1fr 1fr; gap:40px; margin-top:34px; border-top:5px solid var(--red); padding-top:14px; }}
    details {{ min-width:0; }}
    details > summary {{ display:flex; align-items:baseline; justify-content:space-between; gap:12px; cursor:pointer; list-style:none; padding:4px 0 10px; border-bottom:1px solid var(--ink); font-family:Arial Black,Arial,sans-serif; font-size:21px; letter-spacing:-.035em; }}
    details > summary::-webkit-details-marker {{ display:none; }}
    details > summary::after {{ content:'+'; color:var(--red); font-family:Arial,sans-serif; font-size:23px; }}
    details[open] > summary::after {{ content:'−'; }}
    .summary-sub {{ color:var(--muted); font-family:Arial,sans-serif; font-size:10px; font-weight:400; letter-spacing:0; }}
    .leader-list {{ list-style:none; padding:0; margin:0; }}
    .leader-list li {{ display:grid; grid-template-columns:24px 1fr auto; align-items:center; gap:9px; border-bottom:1px solid var(--soft-rule); padding:9px 0; }}
    .rank {{ color:var(--red); font-family:Arial Black,Arial,sans-serif; font-size:12px; }}
    .player-name {{ display:block; font-size:12px; font-weight:800; }}
    .player-meta {{ display:block; color:var(--muted); font-size:10px; }}
    .list-value {{ font-family:Arial Black,Arial,sans-serif; font-size:16px; text-align:right; }}
    .team-line {{ display:flex; align-items:center; gap:6px; }}
    .team-line img {{ width:21px; height:21px; object-fit:contain; }}
    .method {{ margin-top:35px; border-top:5px solid var(--ink); padding-top:14px; }}
    .method-grid {{ display:grid; grid-template-columns:1.1fr 1fr 1fr; gap:25px; margin-top:13px; }}
    .method h3 {{ margin:0 0 6px; color:var(--red); font-size:10px; font-weight:800; letter-spacing:.08em; text-transform:uppercase; }}
    .method p,.method li {{ color:#4e4b43; font-size:11px; }}
    .method p {{ margin-bottom:8px; }} .method ul {{ padding-left:16px; margin:5px 0; }}
    .method details {{ margin-top:18px; }} .method details > summary {{ font-size:15px; }}
    .source-list {{ display:grid; grid-template-columns:1fr 1fr; gap:5px 20px; padding:10px 0 0; }}
    .source {{ overflow-wrap:anywhere; color:#4e4b43; font-size:10px; }} .source code {{ color:var(--ink); }}
    .full-table {{ margin-top:31px; border-top:5px solid var(--red); padding-top:13px; }}
    .table-tools {{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:10px 0; color:var(--muted); font-size:11px; }}
    .table-scroll {{ max-height:610px; overflow:auto; border-top:1px solid var(--ink); }}
    table {{ width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; }}
    th {{ position:sticky; top:0; z-index:1; background:var(--paper); color:#5f5b52; text-align:left; font-size:9px; letter-spacing:.07em; text-transform:uppercase; }}
    th,td {{ border-bottom:1px solid var(--soft-rule); padding:8px 7px; white-space:nowrap; }}
    td {{ font-size:11px; }} td.num,th.num {{ text-align:right; }}
    .name-cell {{ font-weight:800; }} .muted {{ color:var(--muted); }} .empty {{ padding:18px 0; color:var(--muted); }}
    .dependency {{ margin-top:34px; border-top:1px solid var(--ink); padding-top:15px; }}
    .dep-controls {{ display:flex; flex-wrap:wrap; gap:12px; margin:12px 0; }}
    .dep-controls .control {{ min-width:145px; }} .dep-table {{ max-height:440px; overflow:auto; border-top:1px solid var(--ink); }}
    .share-cell {{ min-width:100px; }} .sharebar {{ display:inline-block; width:54px; height:5px; margin-right:6px; vertical-align:middle; background:var(--blue); }}
    .footer {{ display:flex; justify-content:space-between; gap:20px; margin-top:42px; border-top:1px solid var(--ink); padding-top:10px; color:var(--muted); font-size:10px; }}
    @media (max-width:900px) {{
      .page {{ padding:0 25px 55px; }} .intro {{ grid-template-columns:minmax(0,1.2fr) minmax(235px,.8fr); gap:24px; }}
      .leaderboard-mini {{ display:none; }} .controls {{ grid-template-columns:repeat(3,minmax(0,1fr)); }} .clear {{ align-self:end; }}
      .below-fold {{ gap:25px; }}
    }}
    @media (max-width:600px) {{
      .page {{ padding:0 18px 42px; }} .masthead {{ min-height:59px; }} .wordmark {{ font-size:29px; }} .mast-meta {{ gap:9px; font-size:9px; }} .mast-meta span:first-child {{ display:none; }}
      .ribbon {{ padding:6px 8px; font-size:9px; }} .intro {{ display:block; padding:18px 0 15px; }} h1 {{ max-width:none; margin:7px 0 9px; font-size:39px; }} .intro-copy {{ font-size:12px; line-height:1.35; }}
      .leader {{ grid-template-columns:1fr 91px; gap:10px; margin-top:15px; padding:12px 0 0; border-left:0; border-top:1px solid var(--rule); }} .leader-name {{ font-size:20px; }} .leader-index {{ font-size:37px; }} .leader-team {{ margin-top:5px; }} .hero-facts {{ margin-top:6px; gap:4px 12px; font-size:10px; }}
      .race-strip {{ padding:9px 0; }} .race-strip-label {{ display:none; }} .race-link {{ padding:3px 12px; }} .race-link:first-child {{ padding-left:0; }}
      .chart-section {{ padding-top:15px; }} .section-head {{ display:block; }} h2 {{ font-size:26px; }} .chart-note {{ margin-top:7px; text-align:left; font-size:10px; }}
      .controls {{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px 12px; margin-top:8px; padding:8px 0; }} .control label {{ font-size:8px; }} .control select,.control input {{ min-height:32px; font-size:11px; }} .clear {{ min-height:32px; justify-self:start; }}
      #race-chart {{ min-width:0; width:100%; }} #race-chart .tick {{ font-size:13px; }} #race-chart .axis-title {{ font-size:12px; }} .chart-footer {{ display:block; }} .chart-count {{ margin-top:6px; text-align:left; }}
      .below-fold {{ display:block; margin-top:27px; }} .below-fold details + details {{ margin-top:23px; }} details > summary {{ font-size:19px; }} .summary-sub {{ font-size:9px; }}
      .method {{ margin-top:28px; }} .method-grid {{ display:block; }} .method-grid > div + div {{ margin-top:16px; }} .source-list {{ grid-template-columns:1fr; }} .full-table,.dependency {{ margin-top:27px; }} .table-tools {{ align-items:flex-start; }}
      .footer {{ display:block; line-height:1.6; }} .footer span {{ display:block; }}
    }}
  </style>
</head>
<body>
<main class="page">
  <header class="masthead">
    <div class="wordmark" aria-label="MEGA">MEGA</div>
    <div class="mast-meta"><span>{html.escape(report['period']['edition'])} · сезон {report['seasonNumber']} · {report['calendarYear']}</span><b class="ribbon">MVP race</b><span>после недели {report['period']['completedThroughWeek']}</span></div>
  </header>
  <section class="intro" aria-labelledby="page-title">
    <div>
      <div class="eyebrow">Сезон {report['seasonNumber']} / регулярный сезон / неделя {report['period']['completedThroughWeek']}</div>
      <h1 id="page-title">Гонка за MVP<br>и цифры сезона</h1>
      <p class="intro-copy">Результативность внутри позиции, текущий OVR и статистика лидеров. Учтены результаты по {report['period']['completedThroughWeek']}-ю неделю включительно.</p>
    </div>
    <aside class="leader" aria-live="polite" aria-label="Лидер выбранной гонки">
      <div><div class="eyebrow" id="hero-race-label">Текущий лидер MVP</div><div class="leader-name" id="hero-name">—</div><p class="leader-line" id="hero-position">—</p><div class="leader-team" id="hero-team"></div><div class="hero-facts" id="hero-facts"></div></div>
      <div class="leader-stat"><div class="leader-index" id="hero-index">—</div><div class="leader-caption">индекс позиции</div></div>
    </aside>
  </section>
  <nav class="race-strip" aria-label="Гонки наград">
    <span class="race-strip-label">Открыть гонку</span>
    <div class="race-links" id="race-links"></div>
    <div class="leaderboard-mini" id="leaderboard-mini" aria-label="Три лидера"></div>
  </nav>

  <section class="chart-section" aria-labelledby="chart-title">
    <div class="section-head"><div><div class="eyebrow">Сравнение результата и рейтинга</div><h2 id="chart-title">OVR против индекса</h2></div><p class="chart-note">Каждая точка — игрок из выбранной гонки. Пунктир показывает линейную тенденцию OVR среди лидеров; цвет квадрата показывает отклонение от неё.</p></div>
    <div class="controls" aria-label="Фильтры графика и таблицы">
      <div class="control"><label for="race-filter">Гонка</label><select id="race-filter"></select></div>
      <div class="control"><label for="position-filter">Позиция</label><select id="position-filter"><option value="">Все позиции</option></select></div>
      <div class="control"><label for="team-filter">Команда</label><select id="team-filter"><option value="">Все команды</option></select></div>
      <div class="control"><label for="games-filter">Матчей от</label><select id="games-filter"><option value="0">Без порога</option><option value="1">1+</option><option value="2" selected>2+</option><option value="3">3+</option><option value="4">4+</option></select></div>
      <div class="control"><label for="search-filter">Поиск игрока</label><input id="search-filter" type="search" placeholder="Имя или команда" autocomplete="off"></div>
      <button class="clear" id="clear-filters" type="button">Сбросить</button>
    </div>
    <div class="chart-wrap" id="chart-wrap"><svg id="race-chart" viewBox="0 0 1040 470" role="img" aria-labelledby="svg-title svg-desc"><title id="svg-title">OVR и индекс позиции игроков</title><desc id="svg-desc">Точечная диаграмма с линией линейной тенденции. Цвет маркера показывает, выше или ниже ожидаемого результата игрока для текущего OVR.</desc></svg><div class="chart-tooltip" id="chart-tooltip" role="status"></div></div>
    <div class="chart-footer"><div class="legend"><span class="legend-item"><i class="swatch up"></i> Выше тенденции для OVR</span><span class="legend-item"><i class="swatch down"></i> Ниже тенденции для OVR</span><span class="legend-item"><i class="swatch"></i> На линии тенденции</span></div><div class="chart-count" id="chart-count"></div></div>
  </section>

  <section class="below-fold" aria-label="Лидеры гонок и позиции">
    <details open><summary><span>Табло наград</span><span class="summary-sub">12 лидеров в каждой гонке · равенства сохранены</span></summary><div id="award-board"></div></details>
    <details open><summary><span>Лидеры позиций</span><span class="summary-sub">три лучших на позицию и направление</span></summary><div id="position-board"></div></details>
    <details open><summary><span>OVR ниже 76 · индекс от 125</span><span class="summary-sub">экспериментальный порог · ${{len(report['lowOvrHighProduction'])}} игроков</span></summary><div id="low-ovr-board"></div></details>
  </section>

  <section class="full-table" aria-labelledby="table-title">
    <div class="section-head"><div><div class="eyebrow">Индивидуальная статистика</div><h2 id="table-title">Игроки и показатели</h2></div><p class="chart-note">Таблица поддерживает гонку, позицию, команду, минимум матчей и поиск по имени. Сезонные суммы раскрываются отдельно.</p></div>
    <div class="table-tools"><span id="table-count"></span><span>Нажмите заголовок, чтобы сортировать</span></div>
    <div class="table-scroll"><table><thead><tr><th data-sort="name">Игрок</th><th data-sort="position">Позиция</th><th data-sort="team">Команда</th><th class="num" data-sort="ovr">OVR</th><th class="num" data-sort="sampleGames">Матчи</th><th class="num" data-sort="offenseIndex">Атака</th><th class="num" data-sort="defenseIndex">Защита</th><th class="num" data-sort="mvpIndex">Индекс MVP</th><th>Статистика</th></tr></thead><tbody id="player-table"></tbody></table><div class="empty" id="table-empty" hidden>Нет игроков по этим условиям.</div></div>
  </section>

  <section class="dependency" aria-labelledby="dependency-title">
    <div class="section-head"><div><div class="eyebrow">Доля игрока в объёме команды</div><h2 id="dependency-title">Зависимость от лидера</h2></div><p class="chart-note">Доля описывает объём статистики, а не качество игрока или его влияние на победу.</p></div>
    <div class="dep-controls"><div class="control"><label for="dep-team">Команда</label><select id="dep-team"></select></div><div class="control"><label for="dep-metric">Показатель</label><select id="dep-metric"></select></div><div class="control"><label for="dep-limit">Минимальная доля</label><select id="dep-limit"><option value="0">Любая</option><option value="25">25%</option><option value="50">50%</option><option value="75">75%</option></select></div></div>
    <div class="dep-table"><table><thead><tr><th>Игрок</th><th>Команда</th><th>Показатель</th><th class="num">Игрок</th><th class="num">Команда</th><th class="num">Доля</th><th class="num">Матчей команды</th></tr></thead><tbody id="dependency-table"></tbody></table><div class="empty" id="dependency-empty" hidden>Нет данных с выбранной минимальной долей.</div></div>
  </section>

  <section class="method" aria-labelledby="method-title">
    <div class="eyebrow">Редакционная методика</div><h2 id="method-title">Как читать гонку</h2>
    <div class="method-grid">
      <div><h3>Индекс позиции</h3><p id="method-index"></p><p><b>OVR-тенденция</b> — описательная линейная регрессия по точкам текущей гонки. Голубой квадрат — результат выше линии с учётом смысла индекса, красный — ниже. Это не причинная оценка и не новый балл.</p></div>
      <div><h3>Участие и новичок</h3><p id="method-participation"></p><p id="method-rookie"></p></div>
      <div><h3>Суммы и знаменатели</h3><p id="method-yardage"></p><p id="method-low-ovr"></p></div>
    </div>
    <details><summary><span>Источники и ограничения</span><span class="summary-sub">снимок, хеши, качество данных</span></summary><div class="source-list" id="source-list"></div><ul id="limitations-list"></ul></details>
  </section>
  <footer class="footer"><span>MEGA · локальный эксперимент «MVP Race и индивидуальная статистика»</span><span id="snapshot-footer"></span></footer>
</main>
<script>
const DATA = {_safe_json(report)};
const TEAM_CODES = {_safe_json(names)};
const AWARD_NAMES = {{mvp:'MVP',opoy:'OPOY',dpoy:'DPOY',oroy:'OROY',droy:'DROY'}};
const RACE_NAMES = {{all:'Все игроки',...AWARD_NAMES}};
const RACE_KEYS = {{all:'mvpIndex',mvp:'mvpIndex',opoy:'offenseIndex',dpoy:'defenseIndex',oroy:'offenseIndex',droy:'defenseIndex'}};
const RACE_LABELS = {{all:'общий рейтинг',mvp:'MVP',opoy:'OPOY',dpoy:'DPOY',oroy:'OROY',droy:'DROY'}};
const $ = id => document.getElementById(id);
const fmt = (n,d=1) => n == null || !Number.isFinite(Number(n)) ? '—' : Number(n).toLocaleString('ru-RU',{{maximumFractionDigits:d,minimumFractionDigits:0}});
const esc = value => String(value ?? '').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
const codeFor = team => TEAM_CODES[String(team||'').toLocaleLowerCase('ru-RU')] || '';
const logo = (team, cls='team-mark') => {{const code=codeFor(team);return code?`<img class="${{cls}}" src="assets/teams/${{code.toLowerCase()}}.png" alt="" loading="lazy">`:'';}};
let sortKey='mvpIndex', sortDir=-1;

function raceKey() {{return $('race-filter').value||'mvp';}}
function raceRows(key='mvp') {{
  if(key==='all')return DATA.rows.filter(r=>r.eligible&&r.mvpIndex!=null).slice().sort((a,b)=>b.mvpIndex-a.mvpIndex||a.name.localeCompare(b.name));
  return DATA.races[key]||[];
}}
function currentRows(forChart=false) {{
  const key=raceKey(), raceIds=new Set(raceRows(key).map(r=>r.id));
  const position=$('position-filter').value, team=$('team-filter').value, minGames=Number($('games-filter').value||0), query=$('search-filter').value.trim().toLocaleLowerCase('ru-RU');
  const base=key==='all'?DATA.rows:DATA.rows.filter(r=>raceIds.has(r.id));
  let rows=base.filter(r=>(!position||r.position===position) && (!team||r.team===team) && r.sampleGames>=minGames && (!query||`${{r.name}} ${{r.team}} ${{r.position}} ${{(r.statsTeams||[]).join(' ')}}`.toLocaleLowerCase('ru-RU').includes(query)))
    .sort((a,b)=>Number(b[RACE_KEYS[key]]||0)-Number(a[RACE_KEYS[key]]||0)||a.name.localeCompare(b.name));
  if(forChart&&key==='all')rows=rows.filter(r=>r.eligible&&r.mvpIndex!=null).slice(0,24);
  return rows;
}}
function buildSelect(select, values, firstText, keep=true) {{
  const current=keep?select.value:'';select.innerHTML=`<option value="">${{esc(firstText)}}</option>`+values.map(v=>`<option value="${{esc(v)}}">${{esc(v)}}</option>`).join('');
  if(current&&values.includes(current))select.value=current;
}}
function init() {{
  const race=$('race-filter');race.innerHTML=`<option value="all">Все игроки</option>`+Object.entries(AWARD_NAMES).map(([k,v])=>`<option value="${{k}}">${{v}}</option>`).join('');race.value='mvp';
  $('race-links').innerHTML=Object.entries(AWARD_NAMES).map(([k,v])=>`<button class="race-link" type="button" data-race="${{k}}" aria-pressed="${{k==='mvp'}}">${{v}}</button>`).join('');
  const positions=[...new Set(DATA.rows.map(r=>r.position).filter(Boolean))].sort();buildSelect($('position-filter'),positions,'Все позиции',false);
  const teams=[...new Set(DATA.rows.map(r=>r.team).filter(Boolean))].sort((a,b)=>a.localeCompare(b));buildSelect($('team-filter'),teams,'Все команды',false);
  buildSelect($('dep-team'),teams,'Все команды',false);buildSelect($('dep-metric'),[...new Set(DATA.teamDependence.map(r=>r.metric))].sort(),'Все показатели',false);
  $('race-filter').addEventListener('change',()=>{{document.querySelectorAll('.race-link').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.race===raceKey())));renderAll();}});
  document.querySelectorAll('.race-link').forEach(b=>b.addEventListener('click',()=>{{race.value=b.dataset.race;race.dispatchEvent(new Event('change'));}}));
  ['position-filter','team-filter','games-filter','search-filter'].forEach(id=>$(id).addEventListener(id==='search-filter'?'input':'change',renderAll));
  $('clear-filters').addEventListener('click',()=>{{race.value='mvp';$('position-filter').value='';$('team-filter').value='';$('games-filter').value='2';$('search-filter').value='';race.dispatchEvent(new Event('change'));}});
  ['dep-team','dep-metric','dep-limit'].forEach(id=>$(id).addEventListener('change',renderDependencies));
  document.querySelectorAll('th[data-sort]').forEach(th=>th.addEventListener('click',()=>{{const next=th.dataset.sort;if(sortKey===next)sortDir*=-1;else{{sortKey=next;sortDir=-1;}}renderTable();}}));
  $('method-index').textContent=DATA.method.positionIndex;$('method-participation').textContent=DATA.method.participation;$('method-yardage').textContent=DATA.method.yardageAndTouchdowns;$('method-low-ovr').textContent=DATA.method.lowOvrThreshold;
  $('method-rookie').textContent=`Новичок: rookieYear совпадает с ${{DATA.calendarYear}}; при его отсутствии используется yearsPro = 0.`;
  $('source-list').innerHTML=DATA.sources.map(s=>`<div class="source"><code>${{esc(s.path)}}</code> · SHA-256 <code>${{esc(s.sha256)}}</code>${{s.rows==null?'':` · ${{fmt(s.rows,0)}} строк`}}</div>`).join('');
  $('limitations-list').innerHTML=DATA.limitations.map(x=>`<li>${{esc(x)}}</li>`).join('');$('snapshot-footer').textContent=`snapshotId ${{DATA.snapshotId}} · сезон ${{DATA.seasonNumber}} · weekIndex ${{DATA.weekIndex}}`;
  renderAll();renderDependencies();
}}
function renderAll() {{renderHero();renderMiniBoard();renderChart();renderAwards();renderTable();}}
function renderHero() {{
  const key=raceKey(), row=raceRows(key)[0];$('hero-race-label').textContent=`Текущий лидер ${{RACE_LABELS[key]}}`;
  if(!row){{$('hero-name').textContent='Нет подходящих данных';$('hero-position').textContent='';$('hero-team').innerHTML='';$('hero-facts').innerHTML='';$('hero-index').textContent='—';return;}}
  $('hero-name').textContent=row.name;$('hero-position').textContent=`${{row.position}} · OVR ${{row.ovr??'—'}} · ${{row.sampleGames}} матч.`;
  $('hero-team').innerHTML=`${{logo(row.team)}}<span>${{esc(row.team)}}</span>`;
  const index=row[RACE_KEYS[key]], defensive=key==='dpoy'||key==='droy'||(key==='mvp'&&row.mvpBasis==='защита');$('hero-index').textContent=fmt(index,0);$('hero-facts').innerHTML=`<span><b>${{fmt(row[RACE_KEYS[key]],1)}}</b> индекс</span><span><b>${{fmt(defensive?row.defensePerGame:row.offensePerGame)}}</b> балла/матч</span><span><b>${{row.rookie?'новичок':'ветеран'}}</b></span>`;
}}
function renderMiniBoard() {{const rows=raceRows().slice(0,3);$('leaderboard-mini').innerHTML=rows.map((r,i)=>`<span class="mini-leader">${{logo(r.team)}}<b>${{i+1}}.</b> ${{esc(r.name.split(' ').slice(-1)[0])}}</span>`).join('');}}
function renderAwards() {{
  $('award-board').innerHTML=Object.entries(AWARD_NAMES).map(([key,title])=>{{const rows=DATA.races[key].slice(0,5);return `<div style="padding-top:12px"><div class="eyebrow">${{title}}</div><ol class="leader-list">${{rows.map(r=>`<li><span class="rank">${{String(r.rank).padStart(2,'0')}}</span><span><span class="team-line">${{logo(r.team)}}<span><span class="player-name">${{esc(r.name)}}</span><span class="player-meta">${{esc(r.position)}} · OVR ${{r.ovr??'—'}} · ${{r.sampleGames}} матч.</span></span></span></span><span class="list-value">${{fmt(r[RACE_KEYS[key]],1)}}</span></li>`).join('')}}</ol></div>`;}}).join('');
  const byPosition=new Map();for(const r of DATA.positionLeaders){{const key=`${{r.discipline}} ${{r.position}}`;if(!byPosition.has(key))byPosition.set(key,[]);byPosition.get(key).push(r);}}
  $('position-board').innerHTML=[...byPosition.entries()].map(([key,rows])=>`<div style="padding-top:12px"><div class="eyebrow">${{esc(key)}}</div><ol class="leader-list">${{rows.slice(0,3).map(r=>`<li><span class="rank">${{String(r.rank).padStart(2,'0')}}</span><span><span class="team-line">${{logo(r.team)}}<span><span class="player-name">${{esc(r.player)}}</span><span class="player-meta">${{esc(r.team)}} · OVR ${{r.ovr??'—'}} · ${{r.sampleGames}} матч.</span></span></span></span><span class="list-value">${{fmt(r.positionIndex,1)}}</span></li>`).join('')}}</ol></div>`).join('');
  $('low-ovr-board').innerHTML=DATA.lowOvrHighProduction.length?`<ol class="leader-list">${{DATA.lowOvrHighProduction.slice(0,15).map((r,i)=>`<li><span class="rank">${{String(i+1).padStart(2,'0')}}</span><span><span class="team-line">${{logo(r.team)}}<span><span class="player-name">${{esc(r.name)}}</span><span class="player-meta">${{esc(r.position)}} · ${{esc(r.team)}} · OVR ${{r.ovr}} · ${{r.sampleGames}} матч.</span></span></span></span><span class="list-value">${{fmt(r.awardIndex,1)}}</span></li>`).join('')}}</ol>`:'<p class="empty">На этом снимке нет игроков по выбранному порогу.</p>';
}}
function chartFit(rows,key) {{const pts=rows.map(r=>({{x:Number(r.ovr),y:Number(r[RACE_KEYS[key]])}})).filter(p=>Number.isFinite(p.x)&&Number.isFinite(p.y));if(pts.length<2)return null;const mx=pts.reduce((a,p)=>a+p.x,0)/pts.length,my=pts.reduce((a,p)=>a+p.y,0)/pts.length;const den=pts.reduce((a,p)=>a+(p.x-mx)**2,0);const slope=den?pts.reduce((a,p)=>a+(p.x-mx)*(p.y-my),0)/den:0;return {{slope,intercept:my-slope*mx}};}}
function renderChart() {{
  const svg=$('race-chart'), rows=currentRows(true), key=raceKey(), narrow=window.matchMedia('(max-width:600px)').matches,W=narrow?390:1040,H=narrow?410:470,L=narrow?45:66,R=narrow?12:25,T=15,B=narrow?47:49,pw=W-L-R,ph=H-T-B;
  svg.setAttribute('viewBox',`0 0 ${{W}} ${{H}}`);
  const maxData=Math.max(300,...rows.map(r=>Number(r[RACE_KEYS[key]])||0));const ymax=Math.max(400,Math.ceil(maxData/100)*100),xmin=60,xmax=100;
  const X=x=>L+(x-xmin)/(xmax-xmin)*pw,Y=y=>T+ph-(y/ymax)*ph;
  let out='';for(let i=0;i<=6;i++){{const y=(ymax/6)*i,yy=Y(y);out+=`<line class="gridline" x1="${{L}}" y1="${{yy}}" x2="${{W-R}}" y2="${{yy}}"/><text class="tick" x="${{L-11}}" y="${{yy+4}}" text-anchor="end">${{fmt(y,0)}}</text>`;}}
  for(let x=60;x<=100;x+=5){{const xx=X(x);out+=`<line class="gridline" x1="${{xx}}" y1="${{T}}" x2="${{xx}}" y2="${{T+ph}}"/><text class="tick" x="${{xx}}" y="${{T+ph+20}}" text-anchor="middle">${{x}}</text>`;}}
  out+=`<line class="axisline" x1="${{L}}" y1="${{T+ph}}" x2="${{W-R}}" y2="${{T+ph}}"/><line class="axisline" x1="${{L}}" y1="${{T}}" x2="${{L}}" y2="${{T+ph}}"/><text class="axis-title" x="${{L+pw/2}}" y="${{H-8}}" text-anchor="middle">OVR · ТЕКУЩИЙ PLAYERBESTOVR</text><text class="axis-title" x="14" y="${{T+ph/2}}" text-anchor="middle" transform="rotate(-90 14 ${{T+ph/2}})">ИНДЕКС ПОЗИЦИИ</text>`;
  const chosenPosition=$('position-filter').value,chosenTeam=$('team-filter').value,minGames=Number($('games-filter').value||0),query=$('search-filter').value.trim().toLocaleLowerCase('ru-RU');
  const pool=DATA.rows.filter(r=>r.eligible&&r[RACE_KEYS[key]]!=null&&(['oroy','droy'].includes(key)?r.rookie:true)&&(!chosenPosition||r.position===chosenPosition)&&(!chosenTeam||r.team===chosenTeam)&&r.sampleGames>=minGames&&(!query||`${{r.name}} ${{r.team}} ${{r.position}} ${{(r.statsTeams||[]).join(' ')}}`.toLocaleLowerCase('ru-RU').includes(query)));
  const fit=chartFit(pool,key);if(fit){{const y1=fit.intercept+fit.slope*xmin,y2=fit.intercept+fit.slope*xmax;out+=`<line class="trend" x1="${{X(xmin)}}" y1="${{Y(y1)}}" x2="${{X(xmax)}}" y2="${{Y(y2)}}"/>`;}}
  const tip=$('chart-tooltip');rows.forEach((r,i)=>{{if(r.ovr==null)return;const y=Number(r[RACE_KEYS[key]]),x=X(Number(r.ovr)),yy=Y(y),expected=fit?fit.intercept+fit.slope*Number(r.ovr):y,residual=y-expected,fill=residual>0.01?'#c9e2ef':residual<-.01?'#f1d0cc':'#e8e1d4',stroke=residual>0.01?'#274d61':residual<-.01?'#a4463f':'#777064',teamCode=codeFor(r.team),href=teamCode?`assets/teams/${{teamCode.toLowerCase()}}.png`:'';
    out+=`<g class="point" tabindex="0" role="img" aria-label="${{esc(r.name)}}, ${{esc(r.team)}}, OVR ${{r.ovr}}, индекс ${{fmt(y,1)}}"><title>${{esc(r.name)}} · ${{esc(r.team)}} · OVR ${{r.ovr}} · индекс ${{fmt(y,1)}} · отклонение ${{fmt(residual,1)}}</title><rect class="dot-tile" x="${{x-13}}" y="${{yy-13}}" width="26" height="26" rx="2" fill="${{fill}}" stroke="${{stroke}}"/>${{href?`<image href="${{href}}" x="${{x-10}}" y="${{yy-10}}" width="20" height="20" preserveAspectRatio="xMidYMid meet"/>`:''}}<rect x="${{x-15}}" y="${{yy-15}}" width="30" height="30" fill="transparent" data-tip="${{esc(r.name)}} · ${{esc(r.position)}} · ${{esc(r.team)}}<br>OVR ${{r.ovr}} · индекс ${{fmt(y,1)}}<br>Отклонение от линии: ${{fmt(residual,1)}}"/></g>`;
  }});
  svg.innerHTML=`<title id="svg-title">OVR и индекс позиции игроков</title><desc id="svg-desc">Точечная диаграмма с линией линейной тенденции. Цвет маркера показывает отклонение от ожидаемого для текущего OVR.</desc>${{out}}`;
  svg.querySelectorAll('[data-tip]').forEach(el=>{{const show=e=>{{tip.innerHTML=el.dataset.tip;tip.style.display='block';const rect=$('chart-wrap').getBoundingClientRect();const clientX=e.clientX||rect.left+150,clientY=e.clientY||rect.top+90;tip.style.left=`${{Math.max(4,Math.min(rect.width-238,clientX-rect.left+12))}}px`;tip.style.top=`${{Math.max(4,clientY-rect.top-10)}}px`;}};el.addEventListener('pointerenter',show);el.addEventListener('pointermove',show);el.addEventListener('pointerleave',()=>tip.style.display='none');el.addEventListener('focus',show);el.addEventListener('blur',()=>tip.style.display='none');}});
  $('chart-count').textContent=`${{rows.length}} игроков на графике · линия: ${{fit?pool.length:0}} игроков с индексом`;
}}
function renderTable() {{
  const rows=currentRows().slice().sort((a,b)=>{{let av=a[sortKey],bv=b[sortKey];if(sortKey==='name'||sortKey==='position'||sortKey==='team')return sortDir*String(av||'').localeCompare(String(bv||''));av=av==null?-Infinity:Number(av);bv=bv==null?-Infinity:Number(bv);return sortDir*(av-bv)||a.name.localeCompare(b.name);}});
  $('player-table').innerHTML=rows.map(r=>`<tr><td class="name-cell">${{esc(r.name)}}${{r.rookie?' <span class="muted">R</span>':''}}</td><td>${{esc(r.position)}}</td><td><span class="team-line">${{logo(r.team,'team-mark')}}${{esc(r.team)}}</span></td><td class="num">${{r.ovr??'—'}}</td><td class="num">${{r.sampleGames}}</td><td class="num">${{fmt(r.offenseIndex,1)}}</td><td class="num">${{fmt(r.defenseIndex,1)}}</td><td class="num"><b>${{fmt(r.mvpIndex,1)}}</b></td><td><details><summary class="summary-sub">раскрыть</summary>${{statSummary(r)}}</details></td></tr>`).join('');
  $('table-count').textContent=`${{rows.length}} игроков · ${{RACE_NAMES[raceKey()]}}`; $('table-empty').hidden=rows.length!==0;
}}
function statSummary(r) {{const s=r.stats, parts=[['пас',`$${{fmt(s.passTotalYds,0)}} ярд., ${{fmt(s.passTotalTDs,0)}} TD, ${{fmt(s.passTotalInts,0)}} INT`],['вынос',`$${{fmt(s.rushTotalYds,0)}} ярд., ${{fmt(s.rushTotalTDs,0)}} TD`],['приём',`$${{fmt(s.recTotalYds,0)}} ярд., ${{fmt(s.recTotalCatches,0)}} приём., ${{fmt(s.recTotalTDs,0)}} TD`],['защита',`${{fmt(s.defTotalTackles,0)}} tackles, ${{fmt(s.defTotalSacks,1)}} sacks, ${{fmt(s.defTotalInts,0)}} INT, ${{fmt(s.defTotalForcedFum,0)}} FF`]];return `<div class="muted" style="min-width:220px;white-space:normal">${{parts.map(([k,v])=>`<div><b>${{k}}:</b> ${{v}}</div>`).join('')}}<div>Команды в стат-строках: ${{esc((r.statsTeams||[]).join(', '))}}</div></div>`;}}
function renderDependencies() {{
  const team=$('dep-team').value,metric=$('dep-metric').value,limit=Number($('dep-limit').value||0);
  const rows=DATA.teamDependence.filter(r=>(!team||r.team===team)&&(!metric||r.metric===metric)&&r.share!=null&&r.share>=limit).sort((a,b)=>b.share-a.share||a.team.localeCompare(b.team)).slice(0,180);
  $('dependency-table').innerHTML=rows.map(r=>`<tr><td class="name-cell">${{esc(r.player)}}</td><td><span class="team-line">${{logo(r.team)}}${{esc(r.team)}}</span></td><td>${{esc(r.label)}}</td><td class="num">${{fmt(r.value,1)}}</td><td class="num">${{fmt(r.teamTotal,1)}}</td><td class="num share-cell"><i class="sharebar" style="width:${{Math.max(5,Math.min(54,r.share*.54))}}px"></i>${{fmt(r.share,1)}}%</td><td class="num">${{r.teamGames}}</td></tr>`).join('');$('dependency-empty').hidden=rows.length!==0;
}}
init();
</script>
</body>
</html>'''
