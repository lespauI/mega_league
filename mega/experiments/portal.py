"""Read-only data adapters for the local multi-page review."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import urlopen

from mega.experiments.awards.report import load_inputs, weekly_performances
from mega.experiments.newspaper import active_pages, front_page, game_to_watch
from mega.experiments.weekly.__main__ import build_report


def verified_bytes(root, snapshot, key):
    manifest = json.loads((root / "output/build_manifest.json").read_text())
    raw = (root / key).read_bytes()
    if (not manifest["complete"] or manifest["snapshotId"] != snapshot or
            manifest["artifacts"][key] != hashlib.sha256(raw).hexdigest()):
        raise ValueError(f"{key} does not match the reviewed snapshot")
    return raw


def verified_json(root, snapshot, key):
    return json.loads(verified_bytes(root, snapshot, key))


def image_candidates(player):
    custom = player["custom_portrait_url"].strip()
    if custom and urlparse(custom).scheme == "https" and urlparse(custom).hostname == "a.espncdn.com":
        yield "NeonSportz", custom
    portrait = player["portraitId"].strip()
    if portrait.isdigit() and int(portrait):
        for year in (27, 26):
            yield f"Madden {year}", f"https://ratings-images-prod.pulse.ea.com/madden-nfl-{year}/portraits/{portrait}.png"


def load_portraits(root, output, reports, fetch):
    ids = {str(p["playerId"]) for w in reports["awards"]["weeks"] for row in w["rows"]
           for p in row["winners"] if p.get("playerId")}
    ids.update(p["playerId"] for w in reports["performances"].values() for side in w["heroes"].values()
               for group in side.values() for p in group)
    ids.update(str(p["id"]) for race in reports["players"]["races"].values() for p in race[:3])
    paths, sources = {}, {}
    folder = output / "portraits"
    folder.mkdir(exist_ok=True)
    with (root / "MEGA_players.csv").open(encoding="utf-8-sig") as file:
        for p in csv.DictReader(file):
            key = p["rosterId"]
            if key not in ids:
                continue
            for source, url in image_candidates(p):
                name = hashlib.sha256(url.encode()).hexdigest()[:24]
                existing = next((f for f in (folder / (name + suffix) for suffix in (".png", ".jpg"))
                                 if f.is_file()), None)
                if not existing and fetch:
                    try:
                        with urlopen(url, timeout=6) as result:
                            raw = result.read(4_000_001)
                    except (URLError, TimeoutError):
                        continue
                    if len(raw) > 4_000_000 or not raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
                        continue
                    existing = folder / (name + (".png" if raw.startswith(b"\x89PNG") else ".jpg"))
                    existing.write_bytes(raw)
                if existing:
                    paths[key] = "../.cache/portal/portraits/" + existing.name
                    sources[key] = source
                    break
    return paths, sources


def report_week(key, metadata):
    # Display weeks are one-based. The export can already point at an empty week.
    if key in ("weekly", "awards", "power", "allplay") and metadata.get("completedThroughWeek"):
        return metadata["completedThroughWeek"] - 1
    return metadata["exportWeekIndex"]


def portal_report(key, report):
    """Keep full detail in preview/<module>/report.json, outside the shared page payload."""
    if key == "history":
        versions = []
        for version in report["versions"]:
            rows = [{field: row[field] for field in ("team", "record", "elo", "rosterStrength", "forecast")}
                    for row in version["rows"]]
            versions.append({**version, "rows": rows})
        return {"feature": key, "versions": versions}
    if key == "rooting":
        return {k: v for k, v in report.items() if k not in ("observations", "rows")}
    if key == "rivals":
        fields = ("type", "period", "entityA", "entityB", "wins", "losses", "ties", "timeline")
        pairs = [{k: row[k] for k in fields} for row in report["rows"]
                 if row["type"] == "team_pair" and row["period"] == "all"]
        return {"feature": key, "rows": pairs}
    return report


def complete_issue(period):
    return (period["complete"] and period["scheduledGames"] > 0
            and period["completedGames"] == period["scheduledGames"])


def add_sections(bundle, root: Path, output: Path, reports, metadata, fetch=False):
    for key, report in reports.items():
        if key not in ("scout", "rooting") and report["weekIndex"] != report_week(key, metadata):
            raise ValueError(f"{key}: different report week")
        bundle[key] = portal_report(key, report)
    if "snapshotId" in metadata:
        bundle["catalog"] = active_pages(root, metadata)
        if "gm" in reports:
            roster = verified_bytes(root, metadata["snapshotId"], "output/power_rankings_roster.csv")
            bundle["rosterRanks"] = {
                row["team_name"]: {key: int(row[key]) for key in (
                    "overall_rank", "off_pass_rank", "off_run_rank", "def_cover_rank",
                    "def_pass_rush_rank", "def_run_rank")}
                for row in csv.DictReader(roster.decode("utf-8-sig").splitlines())
            }
        prepare_reports(root, output, bundle["catalog"], bundle["teams"], fetch)
    if "rooting" in reports:
        bundle["watch"] = game_to_watch(reports["rooting"])
        draft = verified_bytes(root, metadata["snapshotId"], "output/draft_race/draft_race_report.md")
        bundle["pickRace"] = []
        for line in draft.decode().splitlines():
            fields = [v.strip() for v in line.strip("|").split("|")]
            if len(fields) == 4 and fields[0].isdigit():
                rank, team, record, sos = fields
                bundle["pickRace"].append({"rank": int(rank), "team": team.split(" (")[0],
                                           "record": record, "sos": float(sos)})
        if not bundle["pickRace"]:
            raise ValueError("Missing draft projection rows")
        bundle["playoffProbabilities"] = verified_json(
            root, metadata["snapshotId"], "output/playoff_probabilities.json")
        bundle["schedules"] = verified_json(
            root, metadata["snapshotId"], f"docs/data/schedules_season{metadata['seasonNumber']}.json")
    if "awards" in reports:
        bundle["performances"] = weekly_performances(load_inputs(root), reports["awards"])
    if "awards" in reports and "players" in reports:
        bundle["portraits"], bundle["portraitSources"] = load_portraits(root, output, bundle, fetch)
    if "weekly" in reports and "awards" in reports:
        current = reports["weekly"]
        weeks = sorted({w["weekIndex"] for w in reports["awards"]["weeks"]
                        if w["weekIndex"] < current["weekIndex"] and w["summary"]["completedGames"]})
        candidates = [build_report(root, week_index=index) for index in weeks] + [current]
        bundle["weeklyHistory"] = [w for w in candidates if complete_issue(w["period"])]
        bundle["weekly"] = bundle["weeklyHistory"][-1] if bundle["weeklyHistory"] else None
        bundle["stories"] = {}
        previous = None
        for issue in bundle["weeklyHistory"]:
            index = issue["weekIndex"]
            story = front_page(reports["allplay"]["rows"], index, previous)
            bundle["stories"][index] = story
            previous = story and story["kind"]


def prepare_reports(root, output, catalog, teams, fetch):
    """Keep the original report markup and controls, adapting navigation for offline preview."""
    import re
    folder = output / "reports"
    folder.mkdir(exist_ok=True)
    slugs = {t["names"][0]:t["slug"] for t in teams}
    # Resolve the same declared datasets for local file previews, without
    # asking the browser to fetch file:// URLs.
    docs = root / "docs"
    manifest = json.loads((docs/"data/data_manifest.json").read_text())
    enabled = {item["path"] for item in catalog}
    pages = json.loads((docs/"site_manifest.json").read_text())["pages"]
    keys = {key for page in pages if page["path"] in enabled for key in page.get("requiresData", [])}
    payload = {"data_manifest.json":json.dumps(manifest)}
    for key in sorted(keys):
        relative = manifest["data"][key]
        path = (docs/"data"/relative).resolve()
        path.relative_to(root.resolve())
        payload[relative] = path.read_text()
    (folder/"datasets.js").write_text("window.weeklyFiles="+json.dumps(payload,ensure_ascii=False)+";")
    # Same d3 dependency as the legacy charts, with a cached local copy when available.
    library = folder/"d3.min.js"
    if library.is_file():
        (folder/"plot-lib.js").write_bytes(library.read_bytes())
    else:
        (folder/"plot-lib.js").write_text("document.write('<script src=\"https://cdn.jsdelivr.net/npm/d3@7\"></script>')")
    for item in catalog:
        name = item["path"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]+\.html", name):
            continue
        page = (root / "docs" / name).read_text()
        if name in {"rankings_explorer.html", "team_stats_explorer.html", "team_stats_correlations.html"}:
            item["pairs"] = [
                [x, y] for x, y, rest in re.findall(
                    r"xKey:\s*'([a-zA-Z0-9_]+)',\s*yKey:\s*'([a-zA-Z0-9_]+)'([^}]*)", page
                ) if "alternate: true" not in rest
            ]
            page = page.replace("chart => drawScatter(root, rows, chart)", """chart => {
              drawScatter(root, rows, chart);
              root.node().lastElementChild.dataset.pair = chart.xKey + '-' + chart.yKey;
            }""")
        page = page.replace("</head>", '<script defer src="../../../analytics_ui/report-nav.js"></script></head>')
        page = page.replace('href="shared/', 'href="../../../docs/shared/')
        page = page.replace("</head>", '<link rel="stylesheet" href="../../../analytics_ui/reports.css"></head>')
        page = page.replace("🏈 Гонка за плей-офф MEGA League", "Гонка за плей-офф")
        page = page.replace('Пауэр-рейтинг составов <span class="pill">По составам</span>', "Сила составов")
        page = re.sub(r'Драфт-класс (\d+) — аналитика <span class="pill">\1</span>', r'Драфт-класс \1', page)
        if name == "team_scenarios.html":
            page = page.replace("rgba(16, 185, 129, 0.2)", "rgba(20,94,158,0.2)").replace("#10b981", "#145e9e")
        if (folder/"d3.min.js").is_file():
            page = page.replace("https://cdn.jsdelivr.net/npm/d3@7", "d3.min.js")
        loader = '<script src="shared/data.js"></script>'
        page = page.replace(loader, loader+'<script src="datasets.js"></script><script src="../../../analytics_ui/report-data.js"></script>')
        if name in {"matchup_gameplan.html", "team_elo_correlations.html"} or "sos_elo_season.js" in page:
            page = embed_report_modules(page, docs)
        if name in {"playoff_race.html", "playoff_race_table.html"}:
            for conf in ("AFC", "NFC"):
                for tag, title in (('div class="conference-header"', conf),
                                   ('h2', 'Расклад в ' + conf), ('span', conf)):
                    page = page.replace(f'<{tag}>{title}<', f'<{tag} data-conf="{conf}">{title}<')
        if name == "playoff_race.html":
            # The embedded table already has the title and week metadata.
            page = page.replace("</head>", """<style>
                .container>h1,.container>.subtitle {display:none}
                .container {padding:0}
                .table-embed {display:block;margin:0 0 16px}
                body {padding:0}
            </style></head>""")
        if name == "playoff_race_table.html":
            for title, short in (("Дивизион", "Див."), ("Баланс", "В–П"), ("Выход в плей-офф", "Плей-офф")):
                page = page.replace(f"<th>{title}</th>",
                                    f'<th><span class="wide-name">{title}</span><abbr title="{title}">{short}</abbr></th>')
            for team in teams:
                label = team["names"][0]
                page = page.replace(f"<span>{label}</span></a>",
                                    f'<span class="wide-name">{label}</span><abbr title="{label}">{team["code"]}</abbr></a>')
            page = page.replace("row.scrollIntoView({block: 'center', inline: 'nearest'});", "")
            page = page.replace("</head>", """<style>
                @media(max-width:650px){
                  .header h1 {font-size:21px}
                  .header {padding:12px}
                  .conference-header::after {content:"Листайте вправо →";float:right;font:12px Arial}
                  .table-scroll td.team-name,.table-scroll td:has(.team-cell) {background:white;position:sticky;left:0;z-index:1}
                }
            </style></head>""")
        page = re.sub(r'<a [^>]*href="../index.html"[^>]*>.*?</a>', '', page)
        page = page.replace("document.getElementById('home-link').hidden = true", "void 0")
        page = page.replace('src="shared/', 'src="../../../docs/shared/')
        page = page.replace('href="../Formula.md"', 'href="../../../Formula.md"')
        page = page.replace('href="data/', 'href="../../../docs/data/')
        shell = '../../../analytics_ui/report.html?view='
        page = page.replace('href="playoff_race_table.html"', 'target="_top" href="'+shell+'playoff_race.html"')
        page = page.replace("href='power_rankings_roster_charts.html'", "target='_top' href='"+shell+"power_rankings_roster_charts.html'")
        page = re.sub(r'(<a\b[^>]*?href=")([a-zA-Z0-9_-]+\.html)"',
                      lambda m: m[1]+shell+m[2]+'" target="_top"' if m[2] in enabled else m[0],page)
        for team, slug in slugs.items():
            if name == "power_rankings_roster.html":
                tag = f'<span class="team-tag">{team}<span>'
                page = page.replace(tag, f'<img class="report-crest" src="../teams/{slug}.png" alt="">' + tag)
            page = page.replace('href="team_scenarios.html?team='+team+'"',
                                'href="'+shell+'team_scenarios.html&amp;club='+team+'"')
            if name == "playoff_race_table.html":
                page = re.sub(r'src="https://cdn.neonsportz.com/[^"]+"(?= class="team-logo" alt=""><span class="wide-name">'
                              + re.escape(team) + r'</span>)', f'src="../teams/{slug}.png"', page)
            page = re.sub(r'<img src="https://cdn.neonsportz.com/[^"]+" class="team-logo" alt=""><span>'+re.escape(team)+'</span>',
                          f'<img src="../teams/{slug}.png" class="team-logo" alt=""><span>{team}</span>',page)
            page = re.sub(r'src="https://cdn.neonsportz.com/teamlogos/[^"]+" alt="'+re.escape(team)+'"',
                          f'src="../teams/{slug}.png" alt="{team}"', page)
        if name.startswith("draft_class_"):
            page = cache_draft_images(page, output, fetch)
        (folder/name).write_text(page)
        item["offline"] = True

    if {"playoff_race.html", "playoff_race_table.html"} <= enabled:
        build_race_sections(root, folder)


def build_race_sections(root, folder):
    """Reuse the generated content without either iframe or its resize scripts."""
    import re
    sections = {}
    styles = []
    for key, filename in (("standings", "playoff_race_table.html"), ("analysis", "playoff_race.html")):
        source = (folder / filename).read_text()
        body = source.split("<body>", 1)[1].split("<script", 1)[0]
        if key == "analysis":
            body, removed = re.subn(r'<iframe[^>]+id="tableFrame"[^>]*></iframe>', "", body)
            if removed != 1:
                raise ValueError("Unexpected Playoff Race table layout")
        if "<iframe" in body or "<script" in body:
            raise ValueError("Nested content in Playoff Race")
        sections[key] = (body.replace('../../../analytics_ui/', '').replace('../../../', '../')
                         .replace('src="../teams/', 'src="../.cache/portal/teams/'))
        css = '\n'.join(re.findall(r"<style>(.*?)</style>", source, re.S))
        styles.append((f".race-{key}", css))
    theme = (root / "analytics_ui/reports.css").read_text()
    styles.append((".race-content", re.sub(r"@import [^;]+;", "", theme)))
    rules = []
    for selector, css in styles:
        css = re.sub(r"html:root|(?:html )?\bbody\b", ":scope", css)
        rules.append("@scope (" + selector + ") {\n" + css + "\n}")
    sections["css"] = "\n".join(rules)
    (folder / "race.js").write_text("window.MegaRace=" + json.dumps(sections, ensure_ascii=False) + ";")


def cache_draft_images(page, output, fetch):
    import re
    from concurrent.futures import ThreadPoolExecutor
    folder = output / "portraits"
    folder.mkdir(exist_ok=True)
    urls = set(re.findall(r'https://ratings-images-prod\.pulse\.ea\.com/madden-nfl-\d+/portraits/\d+\.png', page))

    def resolve(url):
        path = folder / (hashlib.sha256(url.encode()).hexdigest()[:24]+".png")
        if not path.exists() and fetch:
            try:
                with urlopen(url, timeout=8) as response:
                    raw = response.read(4_000_001)
                if len(raw)<=4_000_000 and raw.startswith(b"\x89PNG"):
                    path.write_bytes(raw)
            except (URLError, TimeoutError):
                pass
        return url, "../portraits/"+path.name if path.is_file() else None

    with ThreadPoolExecutor(max_workers=5) as pool:
        portraits = dict(pool.map(resolve, sorted(urls)))

    def photo(match):
        # The card already shows the team logo when no portrait is cached.
        local = portraits.get(match[1])
        return match[0].replace(match[1], local) if local else ""

    return re.sub(r'<img class="r1-photo" src="([^"]+)"[^>]*>', photo, page)


def embed_report_modules(page, docs):
    """Serve the existing ES modules via data URLs in file:// previews."""
    from base64 import b64encode

    def module(name, dependency=None):
        source = (docs/"shared"/name).read_text()
        if dependency:
            source = source.replace("./"+dependency, module(dependency))
        return "data:text/javascript;base64,"+b64encode(source.encode()).decode()

    if "matchup_view.js" in page:
        return page.replace("shared/matchup_view.js", module("matchup_view.js","matchup.js"))
    if "sos_elo_season.js" in page:
        imports = {"../../../docs/shared/elo_sos.js":module("elo_sos.js","elo.js")}
        return page.replace("<head>", '<head><script type="importmap">'+json.dumps({"imports":imports})+'</script>')
    return page.replace("import('./shared/elo.js')", "import('"+module("elo.js")+"')")
