#!/usr/bin/env python3
import json
import re
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).parent.parent
DOCS_DIR = ROOT_DIR / "docs"
SITE_MANIFEST_PATH = DOCS_DIR / "site_manifest.json"
BUILD_MANIFEST_PATH = ROOT_DIR / "output" / "build_manifest.json"
try:
    from cycle_context import CycleContext
except ImportError:  # imported as a package from tests
    from scripts.cycle_context import CycleContext

try:
    from mega.pipeline.manifests import validate_browser_data
except ModuleNotFoundError:  # direct script invocation puts scripts/ first on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from mega.pipeline.manifests import validate_browser_data

from mega.pipeline.artifacts import REGULAR_SEASON_ARCHIVE_PAGE

from scripts.week18_simulator import load_games, load_teams_data, week18_state


def categorize_files(*, final_week=False):
    if not DOCS_DIR.exists() or not SITE_MANIFEST_PATH.is_file():
        return {}

    site_manifest = json.loads(SITE_MANIFEST_PATH.read_text(encoding="utf-8"))
    try:
        build_manifest = json.loads(BUILD_MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        build_manifest = {}
    try:
        import_metadata = json.loads((DOCS_DIR / "data" / "import_metadata.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        import_metadata = {}
    active_season = import_metadata.get("seasonNumber")
    try:
        current_snapshot = CycleContext.from_file(DOCS_DIR / "data" / "import_metadata.json", ROOT_DIR).snapshot_id
    except (OSError, ValueError):
        current_snapshot = None
    browser_manifest_matches = True
    browser_data = None
    browser_manifest_path = DOCS_DIR / "data" / "data_manifest.json"
    if browser_manifest_path.is_file():
        try:
            browser_data = validate_browser_data(ROOT_DIR)
        except (OSError, ValueError):
            browser_manifest_matches = False
    snapshot_matches = bool(
        current_snapshot
        and build_manifest.get("snapshotId") == current_snapshot
        and browser_manifest_matches
    )

    categories = {"Reports & Visualizations": [], "Documentation": []}
    for entry in site_manifest.get("pages", []):
        filename = entry.get("path", "")
        if entry.get("landing") or not filename or not (DOCS_DIR / filename).is_file():
            continue
        if entry.get("feature") and entry["feature"] not in import_metadata.get("enabledFeatures", []):
            continue
        if entry.get("requiresRegularSeasonResults") and import_metadata.get("completedThroughWeek") == 0:
            continue
        if entry.get("requiresFinalWeek") and not final_week:
            continue
        if entry.get("seasonScoped"):
            match = re.search(r"season(\d+)", filename)
            if not match or active_season is None or int(match.group(1)) != int(active_season):
                continue
        required_data = entry.get("requiresData", [])
        if required_data and (
            not browser_manifest_matches
            or not browser_data
            or any(key not in browser_data.get("data", {}) for key in required_data)
        ):
            continue
        requirements = entry.get("requires", [])
        if requirements:
            artifacts = build_manifest.get("artifacts", {})
            if not snapshot_matches:
                continue
            if any(
                path not in artifacts
                or not (ROOT_DIR / path).is_file()
                or _sha256(ROOT_DIR / path) != artifacts[path]
                for path in requirements
            ):
                continue
        category = "Documentation" if entry.get("kind") == "reference" else "Reports & Visualizations"
        categories[category].append(filename)

    return {key: sorted(files) for key, files in categories.items() if files}


def _sha256(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def team_schedule(games, teams):
    """Provide one upcoming regular-season matchup per team, skipping byes."""
    result = {}
    for team in sorted(teams):
        remaining = [g for g in games if not g['completed'] and team in (g['home'], g['away'])]
        game = min(remaining, key=lambda g: g['week'], default=None)
        if game is None:
            result[team] = None
        else:
            home = game['home'] == team
            result[team] = dict(opponent=game['away' if home else 'home'], home=home, week=game['week'] + 1)
    return result


def page_sections(categories, inventory, scoreboard):
    available = {name for files in categories.values() for name in files}
    groups = {}
    for entry in inventory:
        if entry['path'] in available:
            groups.setdefault(entry.get('section', 'Reports'), []).append(entry)
    html = [scoreboard]
    for group, items in groups.items():
        links = []
        for entry in sorted(items, key=lambda item: item.get('order', 0)):
            path = escape(entry['path'])
            title = escape(entry.get('title', Path(path).stem.replace('_', ' ').title()))
            desc = escape(entry.get('description', ''))
            links.append(f'<a href="docs/{path}" class="report"><span><strong>{title}</strong>'
                         f'<small>{desc}</small></span><i aria-hidden="true">↗</i></a>')
        if group == 'Game day':
            html.insert(0, '<nav id="actions" aria-label="День матча">' + ''.join(links) + '</nav>')
        else:
            html.append(f'<section><h2>{escape(group)}</h2><div class="grid">{"".join(links)}</div></section>')
    return '\n'.join(html)


def briefing(metadata, games, teams):
    season = int(metadata['seasonNumber'])
    week = int(metadata['exportWeekIndex']) + 1
    preseason = metadata.get('exportStageIndex') == 0
    phase = 'Предсезонка' if preseason else 'Регулярный сезон' if week <= 18 else 'Плей-офф'
    title = f'Неделя {week}' if week <= 18 or preseason else {19: 'Wild Card', 20: 'Divisional', 21: 'Финалы конференций'}.get(week, 'Плей-офф')
    current = [g for g in games if g['week'] + 1 == week] if not preseason else []
    completed = sum(g['completed'] for g in current)
    progress = ''
    if current:
        progress = (f'<p>Сыграно матчей: {completed} из {len(current)}</p>'
                    f'<progress value="{completed}" max="{len(current)}" aria-label="Сыграно на этой неделе"></progress>')
    from mega.experiments import ASSET_DIR
    codes = {t["names"][0]: t["code"] for t in json.loads((ASSET_DIR / "teams.json").read_text())}
    options = []
    for team, matchup in team_schedule(games, teams).items():
        attrs = ''
        if matchup:
            attrs = (f' data-opponent="{escape(matchup["opponent"])}" data-week="{matchup["week"]}"'
                     f' data-venue="{"vs" if matchup["home"] else "@"}"')
        code = escape(codes.get(team, ""))
        options.append(f'<option{attrs} data-code="{code}">{escape(team)}</option>')
    now = datetime.now(ZoneInfo('America/New_York')).strftime('%d.%m.%Y · %H:%M ET')
    summary = f'''<div class="briefing">
      <div><h1>{escape(metadata['game'])} · Сезон {season} · {phase}</h1>
      <div class="week">{title}</div>{progress}</div>
      <div class="pick"><label for="team">Моя команда</label>
      <select id="team" data-edition="{escape(metadata['game'])}"><option value="">Все команды</option>{''.join(options)}</select>
      <p id="next" aria-live="polite">Выберите команду, чтобы увидеть соперника.</p></div>
    </div><div class="stamp">Обновлено {now}</div>'''
    if not metadata['completedThroughWeek']:
        summary += '<p>Статистика регулярки и прогнозы плей-офф появятся после первых матчей.</p>'
    return summary


def score_strip(games, metadata, teams):
    if metadata.get('exportStageIndex') == 0:
        return ''
    cards = []
    for game in sorted(games, key=lambda item: not item['completed']):
        if game['week'] != metadata['exportWeekIndex']:
            continue
        rows = []
        for side in ('away', 'home'):
            team = game[side]
            logo = teams[team]['logo_url']
            icon = f'<img src="{escape(logo)}" alt="" width="24" height="24">' if logo else ''
            score = game[side + '_score'] if game['completed'] else '–'
            rows.append(f'<div>{icon}{escape(team)}<b>{score}</b></div>')
        status = 'Завершён' if game['completed'] else 'Предстоит'
        cards.append(f'<li><small>{status}</small>{"".join(rows)}</li>')
    if not cards:
        return ''
    return ('<section><h2>Матчи недели</h2><ul class="scores" tabindex="0" aria-label="Матчи недели">'
            + ''.join(cards) + '</ul></section>')


def main(*, weekly=None):
    missing = [key for key in ('MEGA_teams.csv', 'MEGA_games.csv', 'MEGA_players.csv') if not (ROOT_DIR / key).is_file()]
    body = ''
    if missing:
        body = ('<h1>Madden 27 — ожидаем данные лиги</h1><a href="README.md">Настройка</a> · '
                '<a href="archive/madden-26/README.md">Архив Madden 26</a>')
    elif (DOCS_DIR / 'data/import_metadata.json').is_file():
        metadata = json.loads((DOCS_DIR / 'data/import_metadata.json').read_text(encoding='utf-8'))
        games = load_games(metadata['seasonIndex'], csv_path=ROOT_DIR / 'MEGA_games.csv')
        teams = load_teams_data(ROOT_DIR / 'MEGA_teams.csv')
        categories = categorize_files(final_week=week18_state(games, teams) != 'unavailable')
        inventory = json.loads(SITE_MANIFEST_PATH.read_text(encoding='utf-8'))['pages']
        body = briefing(metadata, games, teams)
        body += page_sections(categories, inventory, score_strip(games, metadata, teams))
        season, elo = int(metadata['seasonNumber']), int(metadata['eloSourceWeek'])
        label = f'Неделя {elo}' if elo else 'Стартовые рейтинги'
        source = f'docs/data/elo_season{season}_week{elo}.jpg'
        if not (ROOT_DIR / source).is_file() and (season, elo) == (1, 8):
            source = 'docs/data/elo_week8.png'
        links = [f'<a href="docs/data/current_elo.csv">ELO · {label}</a>',
                 '<a href="docs/data/MEGA_users.csv">Команды и GM</a>']
        if (ROOT_DIR / source).is_file():
            links.append(f'<a href="{source}">Источник ELO</a>')
        if (ROOT_DIR / REGULAR_SEASON_ARCHIVE_PAGE).is_file():
            links.append(f'<a href="{REGULAR_SEASON_ARCHIVE_PAGE}">Архив первого сезона</a>')
        body += '<footer>' + ''.join(links) + '</footer>'
    else:
        body = '<h1>Ожидаем проверенные данные лиги</h1>'
    page = f'''<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MEGA League · Статистика и аналитика</title>
<link rel="stylesheet" href="docs/shared/league.css">
<script defer src="docs/shared/home.js"></script>
</head><body class="league">
<header><div class="wrap"><b class="brand">MEGA<span> League</span></b><small>Статистика лиги</small></div></header>
<main class="wrap">{body}</main>
</body></html>
'''
    if weekly is None and not missing and BUILD_MANIFEST_PATH.is_file():
        build = json.loads(BUILD_MANIFEST_PATH.read_text())
        weekly = "weekly" in build.get("taskIds", []) and build.get("completedThroughWeek", 0) > 0
        if weekly:
            for name in ("docs/weekly/data.js", "docs/weekly/home.html"):
                if build["snapshotId"] != metadata["snapshotId"] or _sha256(ROOT_DIR / name) != build["artifacts"][name]:
                    raise ValueError("Weekly is out of date. Run scripts/run_all.py")
    if weekly:
        (ROOT_DIR / 'catalog.html').write_text(page, encoding='utf-8')
        page = (DOCS_DIR / 'weekly/home.html').read_text(encoding='utf-8')
        page = page.replace('<head>', '<head>\n  <base href="docs/weekly/">', 1)
    (ROOT_DIR / 'index.html').write_text(page, encoding='utf-8')
    print('Generated root index.html')


if __name__ == '__main__':
    main(weekly=True if "--weekly" in sys.argv else None)
