"""Turn the validated preview into the static Weekly edition in the staging tree."""
import json
import re
import shutil
import subprocess


def render_page(source):
    # Keep one maintained copy of scripts, stylesheets and fonts.
    source = re.sub(r'((?:src|href)=")([\w-]+\.(?:js|css)")', r'\1../../analytics_ui/\2', source)
    return source.replace("../docs/data/", "../data/").replace("../.cache/portal/", "").replace("../docs/shared/", "../shared/")


def publish_weekly(root, modules):
    cache = root / ".cache"
    portal = cache / "portal"
    site = root / "docs/weekly"
    site.mkdir(parents=True, exist_ok=True)
    payload = (portal / "data.js").read_text()
    issue = json.loads(payload.removeprefix("window.MEGA=").rstrip(";\n"))["weekly"]
    meta = json.loads((root / "docs/data/import_metadata.json").read_text())
    newyear = (meta["game"] == "Madden 27" and meta["seasonIndex"] == 1
               and meta["exportStageIndex"] == 1 and meta["exportWeekIndex"] >= 6)
    if newyear:
        payload += "window.MEGA.newYear=true;\n"
    for page in (root / "analytics_ui").glob("*.html"):
        html = render_page(page.read_text()).replace("Для просмотра нужны данные локальной сборки MEGA.", "Загружаем статистику…")
        if page.name == "home.html":
            title = f"MEGA Weekly · Сезон {meta['seasonNumber']}"
            if newyear and issue and issue["weekIndex"] <= 6:
                title += " · Новогодний выпуск №7"
            elif issue:
                title += f" · Неделя {issue['weekIndex'] + 1}"
            html = html.replace("Газета · MEGA Weekly", title)
        (site / page.name).write_text(html)
    shutil.copytree(portal / "teams", site / "teams")
    for snapshot in (cache / "history").rglob("*.snapshot.json"):
        target = site / "snapshots" / snapshot.relative_to(cache / "history")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(json.loads(snapshot.read_text()), ensure_ascii=False, separators=(",", ":")) + "\n")
    for key in modules:
        source = cache / "preview" / key / "index.html"
        target = site / "details" / key / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source.read_text().replace("assets/teams/", "../../teams/"))

    data = payload.replace("../.cache/portal/portraits/", "portraits/")
    (site / "data.js").write_text(data + "window.MEGA.published=true;\n")
    history = (portal / "history.html").read_text()
    for page in ("home", "index", "report"):
        history = history.replace(f"../../analytics_ui/{page}.html", f"{page}.html")
    (site / "history.html").write_text(history)

    reports = site / "reports"
    reports.mkdir(exist_ok=True)
    if newyear:
        subprocess.run(["node", "scripts/weekly_editor.cjs"], cwd=root, check=True)
    photos = set(re.findall(r'portraits/([a-f0-9]{24}\.(?:png|jpg))', data))
    for path in (portal / "reports").iterdir():
        if path.suffix not in (".html", ".js"):
            continue
        text = path.read_text().replace("../../../analytics_ui/report.html", "../report.html")
        text = text.replace("../.cache/portal/teams/", "teams/")
        photos.update(re.findall(r'\.\./portraits/([a-f0-9]{24}\.(?:png|jpg))', text))
        if path.suffix == ".html":
            text = re.sub(r"[ \t]+$", "", text, flags=re.MULTILINE).rstrip() + "\n"
        (reports / path.name).write_text(text)
    for photo in photos:
        (site / "portraits").mkdir(exist_ok=True)
        shutil.copyfile(portal / "portraits" / photo, site / "portraits" / photo)
