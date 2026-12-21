"""Run from repository root with python3 -m mega.experiments.power.backtest."""
import csv
import hashlib
import io
import json
import subprocess
import tarfile
from collections import Counter
from statistics import mean

from .engine import _bool, _is_force_win, _standardize, events_from_evidence, score_period


def blob(ref, path):
    return subprocess.check_output(["git", "show", f"{ref}:{path}"])


def rows(ref, path):
    return csv.DictReader(io.StringIO(blob(ref, path).decode("utf-8-sig")))


def season(ref, index):
    prefix = "data/performance_evidence/"
    archive = blob(ref, prefix+"snapshot.tar.gz")
    manifest = json.loads(blob(ref, prefix+"manifest.json"))
    assert hashlib.sha256(archive).hexdigest() == manifest["storage"]["sha256"]
    assert manifest["csvSeasonIndex"] == index
    games = {g["id"]:g for g in rows(ref, "MEGA_games.csv")
             if int(g["seasonIndex"]) == index and g["stageIndex"] == "1"
             and int(g["weekIndex"]) < 18 and g["status"] in ("2","3")
             and not _bool(g.get("is_superseded")) and not _is_force_win(g)}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        captures = {k:json.load(tar.extractfile(f"games/{k}.json")) for k in games}
    events = events_from_evidence(games, captures, 17)
    assert len(events) == len(games)
    return events


def prior(ref, column):
    roster = {r["team_name"]:float(r["overall_score"]) for r in rows(ref,"output/power_rankings_roster.csv")}
    elo = {r["Team"]:float(r[column]) for r in rows(ref,"mega_elo.csv")}
    assert len(roster)==32 and roster.keys()==elo.keys()
    return _standardize(elo), _standardize(roster)


def dynamic(week):
    anchors = {1:(40,25,15,5,10,5), 4:(25,15,25,15,15,5),
               9:(15,10,30,20,20,5), 18:(10,5,35,25,20,5)}
    for a,b in ((1,4),(4,9),(9,18)):
        if week <= b:
            return [x+(y-x)*(week-a)/(b-a) for x,y in zip(anchors[a],anchors[b])]


def adjusted(teams, games, seed=None, cap=None):
    """Solve SRS by damped iteration, centered within disconnected components."""
    schedule = {t:[] for t in teams}
    for g in games:
        h,a = g["homeTeam"],g["awayTeam"]
        d = g["homeScore"]-g["awayScore"]
        if cap:
            d = max(-cap,min(cap,d))
        schedule[h].append((a,d))
        schedule[a].append((h,-d))
    # With no prior, a symmetric Laplacian step preserves zero component sums.
    weight = 3 if seed is not None else 0
    x = dict.fromkeys(teams,0.)
    step = 1/(2*max(map(len,schedule.values()))+weight+1)
    for _ in range(10000):
        residual = {t:sum(d+x[o]-x[t] for o,d in opponents)
                    + (weight*(seed[t]-x[t]) if seed else 0)
                    for t,opponents in schedule.items()}
        if max(map(abs,residual.values())) < 1e-8:
            return x
        x = {t:x[t]+step*residual[t] for t in teams}
    raise ArithmeticError("SRS convergence failed")


def live_elo(teams, games, start=None):
    ratings = dict(start) if start else dict.fromkeys(teams,1000.)
    for week in sorted({g["weekIndex"] for g in games}):
        delta = Counter()
        for g in games:
            if g["weekIndex"] != week:
                continue
            h,a = g["homeTeam"],g["awayTeam"]
            expected = 1/(1+10**((ratings[a]-ratings[h])/400))
            actual = .5 if g["homeScore"]==g["awayScore"] else float(g["homeScore"]>g["awayScore"])
            delta[h] += 32*(actual-expected)
            delta[a] -= 32*(actual-expected)
        for t in teams:
            ratings[t] += delta[t]
    return ratings


def predictions(index, ref, final=None):
    events = season(ref,index)
    teams = {g[k]:{} for g in events for k in ("homeTeam","awayTeam")}
    assert len(teams)==32
    # Earliest snapshots in Git. Week 15 ELO was imported during week 16.
    priors = ({13:prior("03fdd06","Week 8+"),17:prior("d87939f","Week 15+")}
              if index==0 else {1:prior("d3ffb74","Week 0+")})
    elo = roster = None
    last = max(e["weekIndex"] for e in events)+1
    for week in range(1,last+2):
        if week in priors:
            elo, roster = priors[week]
        past = [g for g in events if g["weekIndex"] < week-1]
        if not past:
            continue
        base = {r["team"]:r for r in score_period(teams,past,week-2)}
        def metric(name):
            return _standardize({t:r[name] for t,r in base.items()})
        wins = metric("winPct")
        margins = {t:[] for t in teams}
        raw = {t:[] for t in teams}
        opponents = {t:[] for t in teams}
        for g in past:
            h,a = g["homeTeam"],g["awayTeam"]
            d = max(-28,min(28,g["homeScore"]-g["awayScore"]))
            for t,o,m in ((h,a,d),(a,h,-d)):
                raw[t].append((g["homeScore"]-g["awayScore"]) * (1 if t==h else -1))
                margins[t].append(m)
                quality = [wins[o] or 0]
                if elo:
                    quality.extend([elo[o],roster[o]])
                opponents[t].append(mean(quality))
        def avg(values,n=18):
            return _standardize({t:mean(v[-n:]) if v else None for t,v in values.items()})
        diff,form,sos = avg(margins),avg(margins,3),avg(opponents)
        def model(weights):
            features = (elo,roster,diff,wins,sos,form)
            return {t:sum(w*(f[t] or 0) for w,f in zip(weights,features) if f) for t in teams}
        models = dict(current=metric("score"),wins=wins,margin=metric("pointDiffPerGame"),cap=diff,
                      results=model((0,0,60,40,0,0)),fixed=model(dynamic(4)),
                      dynamic=model(dynamic(min(18,week))),
                      simple=model((25,15,40,20,0,0)))
        models.update(srs=adjusted(teams,past), cold=live_elo(teams,past),
                      srs28=adjusted(teams,past,cap=28))
        if elo:
            # One SD of prior strength corresponds to ten points of margin.
            seed = {t:10*(.65*elo[t]+.35*roster[t]) for t in teams}
            models["hybrid"] = adjusted(teams,past,seed,28)
            source,cut = (("d3ffb74",0) if index else
                          ("03fdd06",8) if week<17 else ("d87939f",15))
            start = {r["Team"]:float(r[f"Week {cut}+"]) for r in rows(source,"mega_elo.csv")}
            models["live"] = live_elo(teams,[g for g in past if g["weekIndex"]>=cut],start)
        for limit in (14,21,35,42):
            models[f"cap{limit}"] = avg({t:[max(-limit,min(limit,v)) for v in x] for t,x in raw.items()})
        if elo:
            models.update(cap_elo=model((25,0,75,0,0,0)),cap_roster=model((0,15,85,0,0,0)),
                          cap_both=model((25,15,60,0,0,0)))
            models.update(elo=elo,roster=roster)
        if week == last+1 and final is not None:
            final.update(models)
        for g in events:
            if g["weekIndex"]!=week-1 or g["homeScore"]==g["awayScore"]:
                continue
            h,a = g["homeTeam"],g["awayTeam"]
            if not margins[h] or not margins[a]:
                continue
            sign = 1 if g["homeScore"]>g["awayScore"] else -1
            yield index+1,week,{k:0.5 if abs(v[h]-v[a])<1e-9 else int(sign*(v[h]-v[a])>0)
                                for k,v in models.items()}


if __name__ == "__main__":
    games = list(predictions(0,"1d73e12"))+list(predictions(1,"22196f2"))
    print(Counter((s,w) for s,w,_ in games))
    for label,subset in [('S1',[v for s,w,v in games if s==1]),
                         ('S1 late',[v for s,w,v in games if s==1 and 'elo' in v]),
                         ('S2',[v for s,w,v in games if s==2]),
                         ('both priors',[v for s,w,v in games if 'elo' in v]),
                         ('all',[v for s,w,v in games])]:
        print(label,len(subset))
        for k in subset[0]:
            print(k,sum(v[k] for v in subset),round(100*mean(v[k] for v in subset),1))
