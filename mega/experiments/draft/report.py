"""Standalone editorial HTML report for the draft experiment."""
from __future__ import annotations

import html
import json
from typing import Any


TEAM_NAMES = {
    "SF": "49ers", "CHI": "Bears", "CIN": "Bengals", "BUF": "Bills",
    "DEN": "Broncos", "CLE": "Browns", "TB": "Buccaneers", "AZ": "Cardinals",
    "LAC": "Chargers", "KC": "Chiefs", "IND": "Colts", "WAS": "Commanders",
    "DAL": "Cowboys", "MIA": "Dolphins", "PHI": "Eagles", "ATL": "Falcons",
    "NYG": "Giants", "JAX": "Jaguars", "NYJ": "Jets", "DET": "Lions",
    "GB": "Packers", "CAR": "Panthers", "NE": "Patriots", "LV": "Raiders",
    "LAR": "Rams", "BAL": "Ravens", "NO": "Saints", "SEA": "Seahawks",
    "PIT": "Steelers", "HOU": "Texans", "TEN": "Titans", "MIN": "Vikings",
}
TEAM_CODES_BY_NAME = {name.casefold(): code for code, name in TEAM_NAMES.items()}


def _text(value: Any, empty: str = "—") -> str:
    return html.escape(str(value)) if value is not None and value != "" else empty


def _delta(value: Any, digits: int = 1) -> str:
    if value is None:
        return "—"
    return f"{float(value):+.{digits}f}"


def _value(value: Any, unit: str) -> str:
    return f"{float(value):.2f} {html.escape(unit)}" if value is not None else "—"


def _badge(code: Any, alt: Any = None, css: str = "") -> str:
    code = str(code or "").strip().upper()
    if code not in TEAM_NAMES:
        return "<span class='team-mark missing' aria-hidden='true'>—</span>"
    name = alt or TEAM_NAMES[code]
    return (
        f"<span class='team-mark {css}'><img src='assets/teams/{code.lower()}.png' "
        f"alt='{_text(name)}' width='30' height='30'></span>"
    )


def _round_strip(report: dict[str, Any]) -> str:
    values = report["rounds"]
    maximum = max((abs(row["averageOvrChange"] or 0) for row in values), default=0) or 1
    result = []
    for row in values:
        width = max(0, min(100, abs(row["averageOvrChange"] or 0) / maximum * 100))
        result.append(
            "<div class='round-stat'>"
            f"<div class='round-stat-head'><b>Раунд {row['round']}</b><span>{_delta(row['averageOvrChange'])} OVR</span></div>"
            f"<div class='round-track' role='img' aria-label='Раунд {row['round']}: {_delta(row['averageOvrChange'])} OVR'>"
            f"<i style='width:{width:.1f}%'></i></div><small>n={row['sampleSize']}</small></div>"
        )
    return "".join(result)


def render_html(report: dict[str, Any]) -> str:
    summary = report["summary"]
    rows = report["rows"]
    rounds = "".join(
        f"<option value='{item['round']}'>{item['round']}</option>" for item in report["rounds"]
    )
    positions = sorted({row["currentPosition"] or row["draftedPosition"] for row in rows if row["currentPosition"] or row["draftedPosition"]})
    teams = sorted({row["currentTeam"] for row in rows if row["currentTeam"]})
    position_options = "".join(f"<option value='{_text(item)}'>{_text(item)}</option>" for item in positions)
    team_options = "".join(f"<option value='{_text(item)}'>{_text(item)}</option>" for item in teams)
    mean_positions = sorted({item["position"] for item in report["positionMetrics"]})
    mean_position_options = "".join(f"<option value='{_text(item)}'>{_text(item)}</option>" for item in mean_positions)

    position_mean_rows = "".join(
        f"<tr data-position='{_text(item['position'])}'>"
        f"<th scope='row'>{_text(item['position'])}</th><td>{_text(item['label'])}</td>"
        f"<td class='number'>{_value(item['average'], item['unit'])}</td>"
        f"<td class='sample'>n={item['sampleSize']}</td></tr>"
        for item in report["positionMetrics"]
    ) or "<tr><td colspan='4'>Нет позиционных показателей в доступных стат-выгрузках.</td></tr>"
    development_rows = "".join(
        f"<tr><th scope='row'>{_text(item['position'])}</th><td>{item['improved']}</td>"
        f"<td>{item['unchanged']}</td><td>{item['declined']}</td><td>{item['unknown']}</td>"
        f"<td>n={item['sampleSize']}</td></tr>"
        for item in report["developmentByPosition"]
    ) or "<tr><td colspan='6'>Нет записей о dev trait.</td></tr>"
    team_rows = "".join(
        "<tr>"
        f"<td class='rank'>{row['rank']:02d}</td><td><span class='club-cell'>{_badge(row['team'])}<b>{_text(TEAM_NAMES.get(row['team'], row['team']))}</b></span></td>"
        f"<td class='number'>{row['linkedPlayers']}/{row['players']}</td>"
        f"<td class='number'>{_delta(row['averageOvrChange'])}</td>"
        f"<td class='number'>{_delta(row['aboveExpected'])}</td><td>{row['devImproved']}</td>"
        f"<td>{row['statAboveMeanPlayers']}/{row['linkedPlayers']}</td>"
        f"<td>{row['expectationCoverage']}/{row['sampleSize']}</td><td>{row['movedPlayers']}</td></tr>"
        for row in report["teams"]
    ) or "<tr><td colspan='9'>Нет классов драфта.</td></tr>"
    redraft_rows = "".join(
        "<tr>"
        f"<td class='rank'>{row['alternativePick']:02d}</td>"
        f"<td><span class='club-cell'>{_badge(row['draftedTeam'])}<b>{_text(row['name'])}</b></span></td>"
        f"<td class='number'>{row['currentOvr']}</td><td>#{row['actualOverallPick']}</td>"
        f"<td>{_text(row['draftedTeam'])}</td><td>{_text(row['currentTeam'])}</td></tr>"
        for row in report["redraftFirstRound"]
    ) or "<tr><td colspan='6'>Нет связанных игроков для альтернативного раунда.</td></tr>"
    checkpoint_rows = "".join(
        f"<tr><th scope='row'>Неделя {item['week']}</th>"
        f"<td>{'Снимок есть' if item['status'] == 'captured' else 'Ожидает завершения'}</td>"
        f"<td>{item['sampleSize']}</td></tr>"
        for item in report["checkpoints"]
    )
    limitations = "".join(f"<li>{_text(item)}</li>" for item in report["limitations"])
    source_rows = "".join(
        f"<li><code>{_text(source['path'])}</code> · SHA-256 <code>{_text(source['sha256'])}</code></li>"
        for source in report["sources"]
    )
    pick_options = "".join(
        f"<option value='{row['overallPick']}'>#{row['overallPick']} · {_text(row['name'])} · {_text(row['draftedTeam'])}</option>"
        for row in rows if row["linkStatus"] == "linked" and row["overallPick"] is not None
    )
    default_pick = next(
        (row for row in rows if row["ovrChange"] is not None and row["ovrChange"] <= 0 and row["impactPositive"] > 0),
        next((row for row in rows if row["linkStatus"] == "linked"), None),
    )
    default_round = default_pick["round"] if default_pick else (report["rounds"][0]["round"] if report["rounds"] else 1)
    default_pick_number = default_pick["overallPick"] if default_pick else ""
    data = json.dumps(report, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    dev_up = summary["devImproved"]
    stat_rows = summary["playersWithStats"]
    without_ovr = summary["playersWithNoOvrGainButAboveAverageStats"]

    return f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#faf6ec">
  <link rel="icon" href="data:,">
  <title>Переоценка драфта {report['period']['year']} · MEGA</title>
  <style>
    :root {{ color-scheme:light; --paper:#faf6ec; --ink:#171610; --muted:#625e54; --line:#aaa397; --red:#c91b23; --blue:#c9e6f4; --bad:#efb9b6; --neutral:#e8e2d6; --white:#fffdf7; --rule:1px solid var(--ink); font-family:Arial,sans-serif; font-synthesis:none; text-rendering:optimizeLegibility; }}
    * {{ box-sizing:border-box }} html {{ background:var(--paper); scroll-behavior:smooth }} body {{ margin:0; min-width:320px; background:var(--paper); color:var(--ink); font:16px/1.45 Arial,sans-serif }}
    a {{ color:inherit }} button,input,select {{ font:inherit }} button,select {{ cursor:pointer }} ::selection {{ background:var(--red); color:white }}
    .wrap {{ width:min(1350px,calc(100% - 64px)); margin:0 auto }}
    .mast {{ display:flex; align-items:center; gap:30px; min-height:82px; border-bottom:5px solid var(--red) }}
    .brand {{ flex:none; color:var(--ink); font:1000 54px/.9 'Arial Black',Arial,sans-serif; letter-spacing:-.08em; text-decoration:none }}
    .rubric {{ padding:9px 16px 8px; background:var(--red); color:white; font:italic 900 14px/1 Arial,sans-serif; letter-spacing:.03em; transform:skew(-5deg) }}
    .mast-meta {{ margin-left:auto; font-size:13px; font-weight:700; text-align:right }}
    .edition {{ display:flex; justify-content:space-between; gap:18px; padding:11px 0 9px; border-bottom:1px solid var(--ink); font-size:12px; font-weight:700 }}
    main {{ padding:22px 0 70px }} h1,h2,h3,.huge,.number {{ font-family:'Arial Black',Arial,sans-serif; font-weight:1000; letter-spacing:-.055em }}
    .hero {{ display:grid; grid-template-columns:minmax(0,1.35fr) minmax(255px,.65fr); gap:34px; padding:22px 0 26px; border-bottom:2px solid var(--ink) }}
    .kicker {{ margin:0 0 10px; color:var(--red); font-size:12px; font-weight:900; letter-spacing:.11em; text-transform:uppercase }}
    h1 {{ max-width:860px; margin:0; font-size:clamp(38px,5.5vw,76px); line-height:.97 }} h1 span {{ color:var(--red) }}
    .lede {{ max-width:800px; margin:14px 0 0; font-size:clamp(17px,2vw,24px); line-height:1.28 }}
    .finding {{ max-width:760px; margin:18px 0 0; padding:10px 0 0 16px; border-left:5px solid var(--red); font-size:16px; font-weight:700 }}
    .hero-side {{ display:grid; grid-template-columns:1fr 1fr; align-content:end; gap:0 18px; border-top:1px solid var(--ink) }}
    .hero-stat {{ min-width:0; padding:14px 0 13px; border-bottom:1px solid var(--line) }} .hero-stat strong {{ display:block; font:1000 clamp(32px,4vw,58px)/.95 'Arial Black',Arial,sans-serif; letter-spacing:-.08em }}
    .hero-stat span {{ display:block; max-width:170px; margin-top:5px; font-size:11px; font-weight:700; line-height:1.3 }}
    section {{ margin-top:31px }} .section-head {{ display:flex; justify-content:space-between; align-items:end; gap:24px; padding-bottom:9px; border-bottom:2px solid var(--ink) }}
    .section-head h2 {{ margin:0; font-size:clamp(25px,3vw,39px); line-height:1.02 }} .section-head p {{ max-width:620px; margin:0; color:var(--muted); font-size:12px; text-align:right }}
    .round-summary {{ display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:15px; padding:16px 0 18px; border-bottom:1px solid var(--line) }}
    .round-stat {{ min-width:0 }} .round-stat-head {{ display:flex; justify-content:space-between; gap:8px; margin-bottom:7px; font-size:12px }} .round-stat-head b {{ font-weight:800 }} .round-stat-head span {{ font-weight:700; white-space:nowrap }} .round-track {{ height:9px; background:#ddd7cb }} .round-track i {{ display:block; height:100%; background:var(--ink) }} .round-stat small {{ display:block; margin-top:4px; color:var(--muted); font-size:10px }}
    .chart-tools {{ display:flex; justify-content:space-between; align-items:end; gap:16px; padding:14px 0 10px }} .controlset {{ display:flex; gap:13px; flex-wrap:wrap }} label {{ display:grid; gap:4px; font-size:10px; font-weight:800; letter-spacing:.06em; text-transform:uppercase }}
    select,input {{ min-height:36px; border:1.5px solid var(--ink); border-radius:0; padding:6px 9px; background:transparent; color:var(--ink); font:700 13px Arial,sans-serif }} select:focus-visible,input:focus-visible,button:focus-visible,summary:focus-visible,.pick-point:focus-visible {{ outline:3px solid var(--red); outline-offset:2px }}
    .legend {{ display:flex; flex-wrap:wrap; gap:12px; color:var(--muted); font-size:11px }} .legend span {{ display:inline-flex; align-items:center; gap:6px }} .swatch {{ display:inline-block; width:12px; height:12px; border:1px solid #6f6a60 }} .swatch.good {{ background:var(--blue) }} .swatch.bad {{ background:var(--bad) }} .swatch.base {{ width:20px; height:0; border:0; border-top:2px dashed var(--ink) }}
    .chart-frame {{ border-top:1px solid var(--line); border-bottom:1px solid var(--line); overflow-x:auto }} #pick-chart {{ display:block; width:100%; min-width:860px; height:auto; overflow:visible }} #pick-chart text {{ fill:var(--ink); font:11px Arial,sans-serif }} #pick-chart .grid {{ stroke:#d4cec1; stroke-width:1 }} #pick-chart .axis {{ stroke:var(--ink); stroke-width:1.2 }} #pick-chart .expectation {{ fill:none; stroke:var(--ink); stroke-width:2; stroke-dasharray:7 6 }} #pick-chart .connector {{ stroke:#817c71; stroke-width:1; stroke-opacity:.58 }} #pick-chart .point-square {{ stroke:#827d72; stroke-width:1 }} #pick-chart .point-square.good {{ fill:var(--blue) }} #pick-chart .point-square.bad {{ fill:var(--bad) }} #pick-chart .point-square.neutral {{ fill:var(--neutral) }} #pick-chart .pick-point {{ cursor:pointer }} #pick-chart .pick-point.selected .point-square {{ stroke:var(--red); stroke-width:3 }} #pick-chart .pick-point:focus .point-square {{ stroke:var(--red); stroke-width:3 }} #pick-chart .team-logo {{ pointer-events:none }}
    .chart-caption {{ display:flex; justify-content:space-between; gap:15px; margin:9px 0 0; color:var(--muted); font-size:11px }}
    .pick-inspector {{ display:grid; grid-template-columns:1fr 1fr 1.2fr; gap:18px; margin-top:17px; padding:12px 0; border-top:1px solid var(--ink); border-bottom:1px solid var(--ink) }} .pick-ident {{ display:flex; align-items:center; gap:10px }} .pick-ident .team-mark {{ width:48px; height:48px; border-width:2px }} .pick-ident .team-mark img {{ width:38px; height:38px }} .pick-ident h3 {{ margin:0; font-size:20px }} .pick-ident p {{ margin:2px 0 0; color:var(--muted); font-size:11px }} .pick-numbers {{ display:grid; grid-template-columns:repeat(3,1fr); align-content:center; gap:12px; border-left:1px solid var(--line); padding-left:16px }} .pick-numbers b {{ display:block; font:1000 20px/1.1 'Arial Black',Arial,sans-serif }} .pick-numbers span {{ color:var(--muted); font-size:10px }} .pick-impact {{ align-self:center; font-size:11px }} .pick-impact strong {{ display:block; margin-bottom:4px; font-size:13px }} .pick-impact ul {{ display:flex; flex-wrap:wrap; gap:5px 13px; margin:0; padding:0; list-style:none }}
    .data-table-wrap {{ max-width:100%; overflow:auto; border-top:1px solid var(--ink); border-bottom:1px solid var(--ink) }} table {{ width:100%; border-collapse:collapse; text-align:left; font-size:12px }} th,td {{ padding:10px 8px; border-bottom:1px solid var(--line); vertical-align:middle }} thead th {{ position:sticky; top:0; z-index:1; background:var(--paper); border-bottom:2px solid var(--ink); font-size:10px; font-weight:900; letter-spacing:.045em; text-transform:uppercase }} tbody tr:last-child th,tbody tr:last-child td {{ border-bottom:0 }} tbody tr:hover {{ background:#f3ecdc }} .number,.rank {{ font-variant-numeric:tabular-nums }} .rank {{ color:var(--red); font-family:'Arial Black',Arial,sans-serif }} .sample {{ color:var(--muted); font-size:11px }} .club-cell {{ display:inline-flex; align-items:center; gap:8px; min-width:170px }} .club-cell b {{ font-weight:800 }} .team-mark {{ display:inline-grid; flex:none; place-items:center; width:34px; height:34px; border:1px solid var(--line); background:var(--white) }} .team-mark img {{ display:block; width:27px; height:27px; object-fit:contain }} .team-mark.missing {{ font-weight:700 }}
    .player-tools {{ display:flex; align-items:end; flex-wrap:wrap; gap:10px; padding:14px 0 9px }} .player-tools label.search {{ min-width:220px; flex:1 }} .player-tools input {{ width:100% }} .player-tools .reset {{ min-height:36px; padding:5px 11px; border:1.5px solid var(--ink); border-radius:0; background:var(--ink); color:var(--paper); font-size:11px; font-weight:800 }} .count-line {{ margin:4px 0 8px; color:var(--muted); font-size:11px }} .sort {{ border:0; padding:0; background:transparent; color:inherit; font:inherit; font-weight:900; letter-spacing:inherit; text-transform:inherit }} .player-table {{ min-width:920px }} .player-table th,.player-table td {{ white-space:nowrap; vertical-align:top }} .player-table .impact-cell {{ min-width:310px; max-width:420px; white-space:normal }} .player-table details {{ max-width:420px }} summary {{ cursor:pointer; font-weight:800 }} .metric-list {{ margin:7px 0 0; padding-left:18px }} .metric-list li {{ margin:3px 0; font-size:11px }} .positive {{ color:#255c76 }} .negative {{ color:#a51d24 }} .neutral {{ color:var(--muted) }}
    .two-col {{ display:grid; grid-template-columns:minmax(0,.84fr) minmax(0,1.16fr); gap:30px }} .two-col section {{ min-width:0 }} .method {{ display:grid; grid-template-columns:1fr 1fr; gap:24px }} .method p,.method li,.limits li {{ font-size:12px }} .method ul,.limits ul {{ padding-left:18px }} .method li+li,.limits li+li {{ margin-top:6px }} .checkpoint {{ max-width:570px; margin-top:13px }} .sources {{ font-size:10px; color:var(--muted) }} .sources code,code {{ color:var(--ink); font:10px/1.4 Arial,sans-serif; overflow-wrap:anywhere }} .source-list {{ columns:2; column-gap:22px; margin:10px 0 0; padding-left:16px }} .source-list li {{ break-inside:avoid; margin:0 0 5px }}
    .page-foot {{ display:flex; justify-content:space-between; gap:18px; margin-top:44px; padding:10px 0; border-top:2px solid var(--ink); font-size:10px; font-weight:700 }} .error-note {{ margin:12px 0; padding:10px 0; border-top:1px solid var(--red); color:#a51d24; font-size:12px }} .sr-only {{ position:absolute; width:1px; height:1px; padding:0; margin:-1px; overflow:hidden; clip:rect(0,0,0,0); white-space:nowrap; border:0 }}
    @media(max-width:760px) {{ .wrap {{ width:calc(100% - 30px) }} .mast {{ min-height:70px; gap:12px; border-bottom-width:4px }} .brand {{ font-size:42px }} .rubric {{ padding:8px 10px; font-size:11px }} .mast-meta {{ font-size:10px }} .edition {{ font-size:10px }} main {{ padding-top:14px }} .hero {{ grid-template-columns:1fr; gap:18px; padding-top:16px }} h1 {{ font-size:clamp(38px,10.5vw,58px) }} .lede {{ font-size:17px }} .hero-side {{ grid-template-columns:repeat(4,minmax(0,1fr)); gap:0 9px }} .hero-stat {{ padding:9px 0 }} .hero-stat strong {{ font-size:30px }} .hero-stat span {{ font-size:9px }} section {{ margin-top:24px }} .section-head {{ display:block }} .section-head p {{ margin-top:6px; text-align:left }} .round-summary {{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:11px 14px }} .chart-tools {{ align-items:start; flex-direction:column }} .controlset {{ width:100% }} .controlset label:first-child {{ min-width:95px }} .controlset label:last-child {{ min-width:0; flex:1 }} .controlset select {{ max-width:100%; width:100%; font-size:11px }} .legend {{ font-size:10px }} .chart-caption {{ flex-direction:column; gap:4px }} .pick-inspector {{ grid-template-columns:1fr; gap:11px }} .pick-numbers {{ padding:9px 0 0; border-left:0; border-top:1px solid var(--line) }} .two-col,.method {{ grid-template-columns:1fr; gap:18px }} .player-tools label.search {{ min-width:calc(100% - 10px); flex-basis:100% }} .player-tools label {{ flex:1; min-width:calc(50% - 10px) }} .player-table {{ min-width:860px }} .source-list {{ columns:1 }} .page-foot {{ flex-direction:column; gap:6px }} }}
    @media(max-width:420px) {{ .mast {{ gap:8px }} .brand {{ font-size:38px }} .rubric {{ font-size:9px; padding:7px 8px }} .mast-meta {{ max-width:88px; font-size:9px }} .hero-side {{ grid-template-columns:repeat(2,minmax(0,1fr)) }} .hero-stat strong {{ font-size:33px }} .controlset {{ display:grid; grid-template-columns:1fr 1fr; gap:7px }} .player-tools label {{ min-width:100% }} }}
    @media(prefers-reduced-motion:reduce) {{ html {{ scroll-behavior:auto }} }}
    .rookies .player-table {{font-size:14px}}
    .rookies .metric-list li {{font-size:13px;line-height:1.45;margin:5px 0}}
    .rookies .player-table summary {{cursor:pointer}}
    .rookies .player-table td:nth-child(2) {{font-weight:700}}
    @media(max-width:1020px) {{
      .rookies .player-table,.rookies #players-body {{display:block;min-width:0;width:100%}}
      .rookies .player-table thead {{display:none}}
      .rookies .player-table tr {{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;padding:12px 0;border-bottom:1px solid}}
      .rookies .player-table td {{border:0;padding:0;white-space:normal}}
      .rookies .player-table .impact-cell {{min-width:0;width:100%;max-width:none}}
      .rookies .player-table td:nth-child(5)::before {{content:'ΔOVR '}}
      .rookies .player-table td:nth-child(6)::before {{content:'Dev '}}
      .rookies .player-tools {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}}
      .rookies .player-tools label.search {{grid-column:1/-1}}
      .rookies select {{width:100%;min-width:0}}
    }}
  </style>
</head>
<body>
<header class='mast wrap'>
  <a class='brand' href='#top' aria-label='MEGA'>MEGA</a>
  <div class='rubric'>Переоценка драфта</div>
  <div class='mast-meta'>СЕЗОН {report['seasonIndex'] + 1}<br>НЕДЕЛЯ {report['weekIndex'] + 1}</div>
</header>
<div class='edition wrap' id='top'><span>MADDEN 27 &nbsp;·&nbsp; ДРАФТ {report['period']['year']}</span><span>{summary['linkedPlayers']}/{summary['draftedPicks']} СВЯЗАНО ПО ID</span></div>
<main class='wrap'>
  <section class='hero' aria-labelledby='headline'>
    <div><p class='kicker'>Данные на неделю {report['weekIndex'] + 1}</p>
      <h1 id='headline'>Рейтинг вырос у <span>{summary['positiveOvrChange']}</span> игроков</h1>
      <p class='lede'>Но OVR не показывает всю отдачу. У {without_ovr} игроков без роста рейтинга уже есть метрики выше среднего по позиции.</p>
      <p class='finding'>Смотрим вместе: развитие игрока, его фактическую статистику и результат относительно ожиданий для позиции и пика.</p>
    </div>
    <div class='hero-side' aria-label='Итоги контрольного снимка'>
      <div class='hero-stat'><strong>{_delta(summary['averageOvrChange'])}</strong><span>среднее изменение OVR</span></div>
      <div class='hero-stat'><strong>{dev_up}</strong><span>улучшений dev trait</span></div>
      <div class='hero-stat'><strong>{stat_rows}</strong><span>игроков со строкой статистики</span></div>
      <div class='hero-stat'><strong>{summary['playersAbovePositionMean']}</strong><span>с хотя бы одной метрикой выше среднего</span></div>
    </div>
  </section>

  <section aria-labelledby='round-title'>
    <div class='section-head'><h2 id='round-title'>Изменение OVR по раундам</h2><p>Среднее изменение к текущему рейтингу среди связанных выборов. Все 32 пика каждого раунда учтены.</p></div>
    <div class='round-summary'>{_round_strip(report)}</div>
  </section>

  <section aria-labelledby='pick-title'>
    <div class='section-head'><h2 id='pick-title'>Что получил каждый пик</h2><p>Фактический прирост OVR сопоставлен с ожидаемым для позиции и диапазона выбора.</p></div>
    <div class='chart-tools'>
      <div class='controlset'>
        <label>Раунд<select id='chart-round'>{rounds}</select></label>
        <label>Выбрать пик<select id='chart-pick'>{pick_options}</select></label>
      </div>
      <div class='legend' aria-label='Легенда графика'>
        <span><i class='swatch good'></i>выше ожиданий</span><span><i class='swatch bad'></i>ниже ожиданий</span><span><i class='swatch base'></i>ожидаемый прирост OVR</span>
      </div>
    </div>
    <div class='chart-frame' tabindex='0' aria-label='График OVR по выбранному раунду; график можно прокручивать по горизонтали'>
      <svg id='pick-chart' viewBox='0 0 1200 390' role='img' aria-labelledby='pick-chart-title pick-chart-desc'>
        <title id='pick-chart-title'>Фактическое и ожидаемое изменение OVR по пикам</title><desc id='pick-chart-desc'>Эмблемы клубов стоят в точке фактического изменения рейтинга. Пунктир показывает ожидание. Голубой фон означает результат выше ожидания, красный — ниже.</desc>
      </svg>
    </div>
    <div class='chart-caption'><span>Эмблема стоит на фактическом ΔOVR; пунктир — индивидуальная позиционная когорта. Цвет квадрата показывает разницу с ожиданием.</span><span>Выбор по клику на эмблему или списку.</span></div>
    <div class='pick-inspector' id='pick-inspector' aria-live='polite'></div>
  </section>

  <section aria-labelledby='players-title'>
    <div class='section-head'><h2 id='players-title'>Игроки и их статистика</h2><p>Каждое сравнение дано отдельно: значение игрока, среднее его позиции, разница и n.</p></div>
    <div class='player-tools'>
      <label class='search'>Найти игрока<input id='search' type='search' placeholder='Имя или ID' autocomplete='off'></label>
      <label>Статус<select id='status'><option value='all'>Все</option><option value='played'>Есть статистика</option><option value='linked'>Связанные</option><option value='late'>Поздняя находка по OVR</option><option value='undrafted'>Недрафтованный новичок</option><option value='moved'>Сменил команду</option><option value='unmatched'>Без связи</option><option value='impact'>Выше среднего по метрике</option><option value='stalled-impact'>OVR без роста, есть импакт</option><option value='no-stats'>Нет стат-строк</option></select></label>
      <label>Позиция<select id='position'><option value='all'>Все позиции</option>{position_options}</select></label>
      <label>Текущий клуб<select id='team'><option value='all'>Все клубы</option>{team_options}</select></label>
      <button id='clear-filters' class='reset' type='button'>Сбросить</button>
    </div>
    <p id='visible-count' class='count-line' aria-live='polite'></p>
    <div class='data-table-wrap'><table class='player-table' id='players-table'><thead><tr>
      <th><button class='sort' data-key='overallPick'>Пик ↕</button></th><th><button class='sort' data-key='name'>Игрок ↕</button></th>
      <th>Выбрала / сейчас</th><th>Позиция</th><th><button class='sort' data-key='ovrChange'>ΔOVR ↕</button></th>
      <th><button class='sort' data-key='devChange'>Dev trait ↕</button></th><th>Игра на позиции</th>
    </tr></thead><tbody id='players-body'></tbody></table></div>
  </section>

  <div class='two-col'>
    <section aria-labelledby='means-title'>
      <div class='section-head'><h2 id='means-title'>Средние по позиции</h2></div>
      <p class='count-line'>В выборку входят игроки текущего ростера с подходящей строкой в выгрузке.</p>
      <label>Позиция<select id='mean-position'><option value='all'>Все позиции</option>{mean_position_options}</select></label>
      <div class='data-table-wrap' style='margin-top:9px'><table><thead><tr><th>Позиция</th><th>Показатель</th><th>Среднее</th><th>Выборка</th></tr></thead><tbody id='means-body'>{position_mean_rows}</tbody></table></div>
    </section>
    <section aria-labelledby='dev-title'>
      <div class='section-head'><h2 id='dev-title'>Изменение dev trait</h2></div>
      <p class='count-line'>Переходы по позиции игрока сейчас; trait не конвертируется в условные очки импакта.</p>
      <div class='data-table-wrap'><table><thead><tr><th>Позиция</th><th>Выше</th><th>Без изм.</th><th>Ниже</th><th>Нет данных</th><th>n</th></tr></thead><tbody>{development_rows}</tbody></table></div>
      <div class='checkpoint'><h3>Контрольные недели</h3><div class='data-table-wrap'><table><thead><tr><th>Точка</th><th>Состояние</th><th>Игроков</th></tr></thead><tbody>{checkpoint_rows}</tbody></table></div><p class='count-line'>Истории прошлых снимков пока нет; график недельных изменений появится после отдельного модуля истории.</p></div>
    </section>
  </div>

  <section aria-labelledby='teams-title'>
    <div class='section-head'><h2 id='teams-title'>Как сработали классы клубов</h2><p>Ранг построен по OVR сверх когорты. Dev trait и статистические показатели остаются отдельными измерениями.</p></div>
    <div class='data-table-wrap'><table><thead><tr><th>№</th><th>Выбравший клуб</th><th>Игроки</th><th>Среднее ΔOVR</th><th>Сверх ожиданий</th><th>Dev ↑</th><th>Статы выше среднего</th><th>Когорта</th><th>Переходы</th></tr></thead><tbody>{team_rows}</tbody></table></div>
  </section>

  <section aria-labelledby='redraft-title'>
    <div class='section-head'><h2 id='redraft-title'>Если бы первый раунд выбрали сегодня</h2><p>Ретроспектива по текущему OVR: не прогноз и не оценка решения на дату драфта.</p></div>
    <div class='data-table-wrap'><table><thead><tr><th>Новый пик</th><th>Игрок</th><th>Сейчас OVR</th><th>Фактический пик</th><th>Выбрала</th><th>Сейчас</th></tr></thead><tbody>{redraft_rows}</tbody></table></div>
  </section>

  <div class='method'>
    <section aria-labelledby='method-title'><div class='section-head'><h2 id='method-title'>Как считаем</h2></div>
      <p><b>ΔOVR</b> = текущий OVR в MEGA_players.csv − Drafted OVR в MEGA_draft.csv. Сравнение с ожиданием — leave-one-out средняя по позиции и близкому пику; при нехватке выборки используется позиция, раунд или весь класс. Когорта экспериментальная.</p>
      <p><b>Dev trait:</b> Normal → Star → Superstar → X-Factor, переход показывается отдельно. <b>Статистика:</b> сезонные суммы объединяются по rosterId; значения за игру делятся на gamesPlayed, проценты и эффективность — на попытки. Позиционная средняя исключает игрока из его собственного сравнения.</p>
      <ul><li>QB: пас и вынос; HB/FB: вынос и приём; WR/TE: приём.</li><li>Защита: tackles, sacks, INT, deflections и потери мяча; K/P: специальные команды.</li><li>Выгрузки не содержат индивидуальную статистику блокирования OL и возвратов.</li></ul>
    </section>
    <section class='limits' aria-labelledby='limits-title'><div class='section-head'><h2 id='limits-title'>Границы данных</h2></div>
      <ul>{limitations}</ul>
      <p>Порог поздней находки — 5-й раунд или позже и прирост OVR не менее 3. Он служит для просмотра, а не для объявления других пиков неудачными.</p>
    </section>
  </div>

  <section class='sources' aria-labelledby='sources-title'>
    <div class='section-head'><h2 id='sources-title'>Источники и проверка снимка</h2><p>SnapshotId <code>{_text(report['snapshotId'])}</code> · JSON v{report['schemaVersion']} · seasonIndex={report['seasonIndex']} · weekIndex={report['weekIndex']}</p></div>
    <p>Хеши канонических входов сверены с активными метаданными. Политика performance evidence исключает Force Win матчи из аналитики; текущий manifest указывает ноль исключений и ноль trade corrections.</p>
    <ul class='source-list'>{source_rows}</ul>
  </section>
  <footer class='page-foot'><span>MEGA · переоценка драфта · Madden 27 / сезон 2</span><span>Локальный эксперимент · для совместной проверки</span></footer>
</main>
<script id='report-data' type='application/json'>{data}</script>
<script>
const report=JSON.parse(document.getElementById('report-data').textContent);
const filters=['search','status','position','team'].map(id=>document.getElementById(id));
const body=document.getElementById('players-body');
const chart=document.getElementById('pick-chart');
const roundControl=document.getElementById('chart-round');
const pickControl=document.getElementById('chart-pick');
let sortKey='overallPick',descending=false;
const NS='http://www.w3.org/2000/svg';
const fmt=value=>value===null||value===undefined?'—':(Number(value)>0?'+':'')+Number(value).toFixed(2);
const teamName=code=>({json.dumps(TEAM_NAMES, ensure_ascii=False)}[code]||code||'—');
const rowForPick=value=>report.rows.find(row=>String(row.overallPick)===String(value)&&row.linkStatus==='linked');
function td(value,className=''){{const cell=document.createElement('td');cell.textContent=value;if(className)cell.className=className;return cell;}}
function badge(code,name){{const holder=document.createElement('span');holder.className='team-mark';if(!code||!teamName(code)||teamName(code)===code&& !{json.dumps(list(TEAM_NAMES))}.includes(code)){{holder.textContent='—';return holder;}}const img=document.createElement('img');img.src='assets/teams/'+String(code).toLowerCase()+'.png';img.alt=name||teamName(code);img.width=30;img.height=30;holder.append(img);return holder;}}
function metricDetails(row){{
  const cell=document.createElement('td');cell.className='impact-cell';
  if(row.statStatus==='no_stat_rows'){{cell.textContent='Нет строки статистики';return cell;}}
  if(!row.impactMetrics.length){{cell.textContent='Нет профильных показателей в выгрузке';return cell;}}
  const details=document.createElement('details'),summary=document.createElement('summary');
  summary.textContent=row.impactCompared?row.impactPositive+' выше / '+row.impactNegative+' ниже среднего · '+row.impactCompared+' сравн.':'Нет применимых попыток или матчей';details.append(summary);
  const list=document.createElement('ul');list.className='metric-list';
  for(const metric of row.impactMetrics){{const item=document.createElement('li');item.className=metric.favorable===true?'positive':metric.favorable===false?'negative':'neutral';
    if(document.body.classList.contains('rookies')&&metric.value!==null){{
      const value=n=>n===null?'—':n.toLocaleString('ru-RU',{{maximumFractionDigits:2}});
      const label=metric.label.replace(' / game',' за матч').replace(' / attempt',' за попытку');
      const strong=document.createElement('strong');
      strong.textContent=label+' · '+value(metric.value);
      item.append(strong);
      if(metric.positionAverage!==null)item.append(document.createElement('br'),'Среднее по позиции '+value(metric.positionAverage)+' · Δ '+fmt(metric.deltaFromPositionMean).replace('.',',')+' · n='+metric.positionSampleSize);
      list.append(item);
      continue;
    }}
    item.textContent=metric.value===null?metric.label+': нет значения ('+(metric.reason==='no_stat_row'?'нет строки':'нет попыток или матчей')+')':metric.label+': '+fmt(metric.value)+' '+metric.unit+'; позиционное среднее '+fmt(metric.positionAverage)+'; Δ '+fmt(metric.deltaFromPositionMean)+'; n='+metric.positionSampleSize;list.append(item);}}
  details.append(list);cell.append(details);return cell;
}}
function renderPlayers(){{
  const [search,status,position,team]=filters,query=search.value.trim().toLocaleLowerCase('ru');
  let items=report.rows.filter(row=>{{
    const identity=(row.name+' '+(row.playerId||'')).toLocaleLowerCase('ru'),pos=row.currentPosition||row.draftedPosition||'';
    const isLate=row.linkStatus==='linked'&&row.round>=report.summary.lateFindThreshold.roundFrom&&row.ovrChange!==null&&row.ovrChange>=report.summary.lateFindThreshold.minimumOvrChange;
    const qualifies=status.value==='all'||(status.value==='played'?row.statRows>0:status.value==='late'?isLate:status.value==='moved'?row.movedTeams:status.value==='unmatched'?row.linkStatus!=='linked'&&row.linkStatus!=='undrafted':status.value==='impact'?row.impactPositive>0:status.value==='stalled-impact'?row.ovrChange!==null&&row.ovrChange<=0&&row.impactPositive>0:status.value==='no-stats'?row.statRows===0:row.linkStatus===status.value);
    return(!query||(search.dataset.player?String(row.playerId)===search.dataset.player:identity.includes(query)))&&qualifies&&(position.value==='all'||pos===position.value)&&(team.value==='all'||row.currentTeam===team.value);
  }});
  items.sort((a,b)=>{{let av=a[sortKey],bv=b[sortKey];if(typeof av==='string'){{av=av.toLocaleLowerCase('ru');bv=(bv||'').toLocaleLowerCase('ru');}}if(av===null||av===undefined)return 1;if(bv===null||bv===undefined)return-1;const result=av<bv?-1:av>bv?1:0;return descending?-result:result;}});
  body.replaceChildren();
  for(const row of items){{const tr=document.createElement('tr'),pos=row.currentPosition||row.draftedPosition||'—';
    tr.append(td(row.round&&row.pick?row.round+'.'+row.pick+' (#'+row.overallPick+')':'—'));
    const name=td(row.name+(row.playerId&&!document.body.classList.contains('rookies')?' · '+row.playerId:'')+(row.linkStatus==='undrafted'?' · UDFA':row.linkStatus!=='linked'?' · без связи':''));
    const club=document.createElement('td');club.append(badge(row.draftedTeam,row.draftedTeam));const currentCode=Object.keys({json.dumps(TEAM_NAMES, ensure_ascii=False)}).find(code=>teamName(code)===row.currentTeam);if(currentCode&&currentCode!==row.draftedTeam){{club.append(document.createTextNode(' / '));club.append(badge(currentCode,row.currentTeam));}}club.append(document.createTextNode(' '+(row.currentTeam||'—')));
    tr.append(name,club,td(pos));
    const gap=row.changeVsExpected, tone=gap===null?'neutral':gap>0?'positive':gap<0?'negative':'neutral';
    tr.append(td(fmt(row.ovrChange),tone),td((row.draftedDev||'—')+' → '+(row.currentDev||'—'),row.devStatus==='improved'?'positive':row.devStatus==='declined'?'negative':'neutral'),metricDetails(row));body.append(tr);
  }}
  document.getElementById('visible-count').textContent='Показано игроков: '+items.length+' из '+report.rows.length+'. Цвет ΔOVR — относительно ожиданий для позиции и пика.';
}}
function svg(name,attrs={{}},text=null){{const node=document.createElementNS(NS,name);for(const [key,value] of Object.entries(attrs))node.setAttribute(key,String(value));if(text!==null)node.textContent=text;return node;}}
function renderInspector(row){{
  const host=document.getElementById('pick-inspector');host.replaceChildren();if(!row){{host.textContent='Нет доступной записи для выбранного пика.';return;}}
  const identify=document.createElement('div');identify.className='pick-ident';identify.append(badge(row.draftedTeam,row.draftedTeam));
  const label=document.createElement('div'),heading=document.createElement('h3'),sub=document.createElement('p');heading.textContent='#'+row.overallPick+' · '+row.name;sub.textContent=teamName(row.draftedTeam)+' выбрали / '+(row.currentTeam||'—')+' сейчас · '+(row.currentPosition||row.draftedPosition||'позиция не указана');label.append(heading,sub);identify.append(label);host.append(identify);
  const numbers=document.createElement('div');numbers.className='pick-numbers';
  for(const [value,caption] of [[fmt(row.ovrChange),'фактический ΔOVR'],[fmt(row.expectedChange),'ожидание · n='+row.sampleSize],[fmt(row.changeVsExpected),'выше / ниже ожиданий']]){{const item=document.createElement('div'),b=document.createElement('b'),span=document.createElement('span');b.textContent=value;span.textContent=caption;item.append(b,span);numbers.append(item);}}host.append(numbers);
  const impact=document.createElement('div');impact.className='pick-impact';const title=document.createElement('strong');
  const dev=(row.draftedDev||'нет данных')+' → '+(row.currentDev||'нет данных');title.textContent='Dev trait: '+dev+' · Статы: '+row.impactPositive+' выше / '+row.impactNegative+' ниже';impact.append(title);
  const list=document.createElement('ul');const favorable=row.impactMetrics.filter(metric=>metric.favorable===true).slice(0,3);
  for(const metric of favorable){{const item=document.createElement('li');item.textContent=metric.label+' '+fmt(metric.value)+' '+metric.unit+' (среднее '+fmt(metric.positionAverage)+', n='+metric.positionSampleSize+')';list.append(item);}}
  if(!favorable.length){{const item=document.createElement('li');item.textContent=row.statRows?'Нет профильной метрики выше среднего.':'Нет строки статистики.';list.append(item);}}impact.append(list);host.append(impact);
}}
function choosePick(value){{const row=rowForPick(value);if(!row)return;pickControl.value=String(row.overallPick);roundControl.value=String(row.round);renderChart();renderInspector(row);}}
function renderChart(){{
  const round=Number(roundControl.value),items=report.rows.filter(row=>row.linkStatus==='linked'&&Number(row.round)===round&&row.ovrChange!==null&&row.expectedChange!==null).sort((a,b)=>a.pick-b.pick);
  const old=chart.querySelectorAll(':scope > *:not(title):not(desc)');old.forEach(node=>node.remove());
  if(!items.length){{chart.append(svg('text',{{x:600,y:185,'text-anchor':'middle'}},'Для раунда нет связанного набора значений.'));return;}}
  const W=1200,H=390,left=58,right=30,top=28,bottom=52,plotW=W-left-right,plotH=H-top-bottom;
  const values=items.flatMap(row=>[Number(row.ovrChange),Number(row.expectedChange)]),minRaw=Math.min(...values),maxRaw=Math.max(...values),span=Math.max(2,maxRaw-minRaw),lo=Math.floor(minRaw-span*.12),hi=Math.ceil(maxRaw+span*.12);
  const x=index=>left+(items.length<2?plotW/2:index*plotW/(items.length-1)),y=value=>top+(hi-value)/(hi-lo)*plotH;
  const ySteps=5;
  for(let i=0;i<=ySteps;i++){{const val=lo+(hi-lo)*i/ySteps,yy=y(val);chart.append(svg('line',{{x1:left,y1:yy,x2:W-right,y2:yy,class:'grid'}}));chart.append(svg('text',{{x:left-10,y:yy+4,'text-anchor':'end'}},(val>0?'+':'')+val.toFixed(0)));}}
  chart.append(svg('line',{{x1:left,y1:top,x2:left,y2:top+plotH,class:'axis'}}));chart.append(svg('line',{{x1:left,y1:top+plotH,x2:W-right,y2:top+plotH,class:'axis'}}));
  const expectation=items.map((row,index)=>(index?'L':'M')+x(index)+' '+y(Number(row.expectedChange))).join(' ');
  chart.append(svg('path',{{d:expectation,class:'expectation'}}));
  items.forEach((row,index)=>{{const xx=x(index),actual=y(Number(row.ovrChange)),expected=y(Number(row.expectedChange)),diff=Number(row.ovrChange)-Number(row.expectedChange);let state=diff>0.005?'good':diff<-.005?'bad':'neutral';
    chart.append(svg('line',{{x1:xx,y1:expected,x2:xx,y2:actual,class:'connector'}}));
    const group=svg('g',{{class:'pick-point'+(String(row.overallPick)===String(pickControl.value)?' selected':''),tabindex:'0',role:'button','aria-label':'Пик '+row.overallPick+', '+row.name+', изменение OVR '+fmt(row.ovrChange)+', ожидание '+fmt(row.expectedChange)}});
    const square=svg('rect',{{x:xx-17,y:actual-17,width:34,height:34,rx:1,class:'point-square '+state}});group.append(square);
    const image=svg('image',{{x:xx-12,y:actual-12,width:24,height:24,href:'assets/teams/'+String(row.draftedTeam).toLowerCase()+'.png',class:'team-logo','aria-hidden':'true'}});group.append(image);
    const desc=svg('title',{{}},'#'+row.overallPick+' · '+row.name+' · '+teamName(row.draftedTeam)+' · ΔOVR '+fmt(row.ovrChange)+' vs ожидание '+fmt(row.expectedChange)+' ('+fmt(row.changeVsExpected)+')');group.append(desc);
    group.addEventListener('click',()=>choosePick(row.overallPick));group.addEventListener('keydown',event=>{{if(event.key==='Enter'||event.key===' '){{event.preventDefault();choosePick(row.overallPick);}}}});chart.append(group);
    if(index===0||index===items.length-1||row.pick%4===0){{chart.append(svg('text',{{x:xx,y:H-19,'text-anchor':'middle'}},String(row.pick)));}}
  }});
  chart.append(svg('text',{{x:W/2,y:H-2,'text-anchor':'middle'}},'Пик внутри раунда'));chart.append(svg('text',{{x:12,y:top+plotH/2,transform:'rotate(-90 12 '+(top+plotH/2)+')','text-anchor':'middle'}},'Изменение OVR'));
}}
filters.forEach(control=>control.addEventListener(control.tagName==='INPUT'?'input':'change',renderPlayers));
document.getElementById('clear-filters').addEventListener('click',()=>{{document.getElementById('search').value='';['status','position','team'].forEach(id=>document.getElementById(id).value='all');renderPlayers();}});
document.querySelectorAll('.sort').forEach(button=>button.addEventListener('click',()=>{{if(sortKey===button.dataset.key)descending=!descending;else{{sortKey=button.dataset.key;descending=sortKey==='name';}}renderPlayers();}}));
document.getElementById('mean-position').addEventListener('change',event=>{{document.querySelectorAll('#means-body tr[data-position]').forEach(row=>row.hidden=event.target.value!=='all'&&row.dataset.position!==event.target.value);}});
roundControl.addEventListener('change',()=>{{const picks=report.rows.filter(row=>row.linkStatus==='linked'&&Number(row.round)===Number(roundControl.value)).sort((a,b)=>a.pick-b.pick);if(!picks.some(row=>String(row.overallPick)===String(pickControl.value))&&picks.length)pickControl.value=String(picks[0].overallPick);renderChart();renderInspector(rowForPick(pickControl.value));}});
pickControl.addEventListener('change',()=>choosePick(pickControl.value));
document.addEventListener('error',event=>{{if(event.target instanceof HTMLImageElement){{const note=document.getElementById('asset-errors');note.hidden=false;note.textContent='Не удалось загрузить эмблему: '+event.target.currentSrc;}}}},true);
const params=new URLSearchParams(location.search);
if(['draft','rookies'].includes(params.get('focus')))document.querySelector('.mast').remove();
if(params.get('focus')==='rookies'){{
  document.body.classList.add('rookies');
  const heading=document.getElementById('players-title'),section=heading.closest('section');
  heading.textContent='Новички на поле';
  heading.nextElementSibling.textContent='Неделя '+(report.weekIndex+1)+' · Сравнение со средним на позиции. Нажмите на показатели игрока для подробностей.';
  const hero=document.querySelector('.hero');
  hero.before(section);
  const more=document.createElement('a');
  more.href='#headline';more.textContent='Переоценка драфта, раунды и рейтинги клубов ↓';
  section.querySelector('.player-tools').before(more);
  filters[1].value='played';
  const player=params.has('player')&&report.rows.find(row=>String(row.playerId)===params.get('player'));
  if(player){{
    filters[1].value='all';
    filters[0].value=player.name;
    filters[0].dataset.player=player.playerId;
    filters[0].addEventListener('input',()=>delete filters[0].dataset.player,{{capture:true}});
  }}
}}
roundControl.value=String({default_round});pickControl.value=String({json.dumps(default_pick_number)});renderPlayers();renderChart();renderInspector(rowForPick(pickControl.value));
if(params.has('player')&&body.children.length===1){{
  const details=body.querySelector('details');
  if(details)details.open=true;
}}
</script>
<div class='wrap error-note' id='asset-errors' hidden role='alert'></div>
</body>
</html>'''
