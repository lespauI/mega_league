"""Build selected analytics experiments locally without publishing to the site."""
import argparse
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from mega.experiments import ASSET_DIR
from mega.experiments.portal import add_sections, report_week

CACHE = ROOT / ".cache"
OUT = CACHE / "preview"
GROUPS = {
    "Главная": {"weekly": "Обзор недели", "awards": "Награды недели"},
    "Команды": {"power": "Power Rankings", "gm": "GM Efficiency", "luck": "Luck Index",
                "allplay": "All-Play", "form": "Форма", "dna": "Стиль игры"},
    "Скаутинг": {"scout": "Сравнение команд", "rivals": "Личные встречи"},
    "Игроки": {"players": "Гонка за MVP", "draft": "Переоценка драфта"},
    "Плей-офф": {"rooting": "Цена матча"},
    "Данные": {"history": "История снимков"},
}
NAMES = {key: title for group in GROUPS.values() for key, title in group.items()}


def load_report(key, metadata):
    folder = OUT / key
    data = json.loads((folder / "report.json").read_text())
    for field, expected in (("feature", key), ("snapshotId", metadata["snapshotId"]),
                            ("seasonIndex", metadata["seasonIndex"]), ("schemaVersion", 1)):
        if data.get(field) != expected:
            raise ValueError(f"{key}: {field} != {expected}")
    if not isinstance(data.get("rows"), list) or not (folder / "index.html").stat().st_size:
        raise ValueError(f"Incomplete preview: {key}")
    return data


def write_portal(reports, metadata, fetch=False):
    """Bundle one coherent league snapshot for offline use via file://."""
    output = CACHE / "portal"
    target = output / "data.js"
    modules = GROUPS["Команды"]
    if not modules.keys() <= reports.keys():
        target.unlink(missing_ok=True)
        return False

    teams = json.loads((ASSET_DIR / "teams.json").read_text())
    names = {team["names"][0] for team in teams}
    if len(teams) != 32 or len(names) != 32:
        raise ValueError("Expected 32 distinct teams")
    bundle = {"teams": teams}
    for key in modules:
        report = reports[key]
        if report["weekIndex"] != report_week(key, metadata):
            raise ValueError(f"{key}: different report week")
        rows = report["rows"]
        if {row["team"] for row in rows} != names or (key != "allplay" and len(rows) != len(names)):
            raise ValueError(f"{key}: different team set")

    (output / "teams").mkdir(parents=True, exist_ok=True)
    for team in teams:
        if team["code"] == "AZ":
            team["slug"] = "az"
        logo = ASSET_DIR / "teams" / (team["slug"] + ".png")
        destination = output / "teams" / logo.name
        if not destination.exists() or destination.read_bytes() != logo.read_bytes():
            shutil.copyfile(logo, destination)
    add_sections(bundle, ROOT, output, reports, metadata, fetch)
    if "history" in reports:
        shutil.copyfile(ROOT / "mega/experiments/history/portal.html", output / "history.html")
    payload = json.dumps(bundle, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    temporary = target.with_suffix(".tmp")
    temporary.write_text("window.MEGA=" + payload + ";\n", encoding="utf-8")
    temporary.replace(target)
    return True


def write_index(metadata, reports, fetch=False):
    parts = ['''<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MEGA · Проверка аналитики</title>
<style>body{max-width:920px;margin:auto;padding:24px;background:#faf6ec;color:#191715;font:17px Arial}
h1,h2{letter-spacing:-.04em}h2{border-top:3px solid #bf1b22;padding-top:10px}
p{display:flex;flex-wrap:wrap;gap:14px;border-bottom:1px solid #d6cec1;padding-bottom:10px}
a{color:#174c74}p a:first-child{color:inherit;font-weight:bold;margin-right:auto}</style>
<h1>MEGA · Проверка аналитики</h1>''',
             f'Сезон {metadata["seasonNumber"]} · Снимок {metadata["snapshotId"]} · Локальные версии']
    if write_portal(reports, metadata, fetch) and (ROOT / "analytics_ui/index.html").is_file():
        pages = {"Газета": ("home", "Главная"), "Статистика": ("stats", "Команды"),
                 "Прогнозы": ("playoffs", "Плей-офф")}
        links = [f'<a href="../../analytics_ui/{file}.html">{title}</a>'
                 for title, (file, group) in pages.items()
                 if GROUPS[group].keys() <= reports.keys() and (ROOT / f"analytics_ui/{file}.html").is_file()]
        if "history" in reports:
            links.append('<a href="../portal/history.html">Снимки</a>')
        parts.append('<h2>Единый портал</h2><p>' + ' '.join(links) + '</p>')
    for group, items in GROUPS.items():
        parts.append(f"<h2>{group}</h2>")
        for key, title in items.items():
            if key not in reports:
                parts.append(f"<p>{title} — нет сборки для этого снимка</p>")
                continue
            week = reports[key]["weekIndex"] + 1
            parts.append(f'<p><a href="{key}/index.html">{title}</a>Неделя {week}'
                         f'<a href="{key}/report.json">JSON</a></p>')
    parts.append("</html>")
    (OUT / "index.html").write_text("\n".join(parts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modules", nargs="*", help=", ".join(NAMES))
    parser.add_argument("--all", action="store_true", help="Rebuild all modules")
    parser.add_argument("--compare", action="store_true", help="Compare all JSONs with the original snapshot")
    parser.add_argument("--fetch-portraits", action="store_true", help="Cache missing award and race portraits from EA and ESPN")
    parser.add_argument("--site", action="store_true", help="Render public pages inside a staged build")
    args = parser.parse_args()
    if args.site and not args.all:
        parser.error("--site requires --all")
    if set(args.modules) - NAMES.keys() or (args.modules and args.all):
        parser.error("Choose --all or known module names")
    metadata = json.loads((ROOT / "docs/data/import_metadata.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    selected = list(NAMES) if args.all else args.modules
    for key in selected:
        cmd = [sys.executable, "-m", "mega.experiments." + key, "--root", str(ROOT),
               "--out", str(OUT / key)]
        if key in ("weekly", "awards"):
            cmd.extend(["--week-index", str(report_week(key, metadata))])
        if key == "history":
            cmd.extend(["--history-dir", str(CACHE / "history")])
        subprocess.run(cmd, cwd=ROOT, check=True)
    reports = {}
    for key in NAMES:
        try:
            reports[key] = load_report(key, metadata)
        except (FileNotFoundError, ValueError) as error:
            if key in selected or args.compare:
                raise
            print(error, file=sys.stderr)
    if args.compare:
        with zipfile.ZipFile(CACHE / "originals.zip") as original:
            for key, data in reports.items():
                reference = json.loads(original.read(f"{key}/.cache/preview/{key}/report.json"))
                if reference != data:
                    raise ValueError(f"Different JSON: {key}")
        print(f"Matched {len(reports)} original reports")
    write_index(metadata, reports, args.fetch_portraits)
    if args.site:
        from mega.experiments.publication import publish_weekly
        publish_weekly(ROOT, NAMES)
    print(OUT / "index.html")


if __name__ == "__main__":
    main()
