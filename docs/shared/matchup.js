function tryCsv(key) { return MegaData.loadCsv(key, text => d3.csvParse(text, d3.autoType)); }

const safeNum = MegaMetrics.number;

function pickFirst(...vals) {
  for (const v of vals) {
    if (v !== undefined && v !== null && v !== '') return v;
  }
  return null;
}

async function loadAllData() {
  const [rankings, aggregated, usage] = await Promise.all([
    tryCsv('rankings_stats'),
    tryCsv('team_stats'),
    tryCsv('player_usage')
  ]);
  const games = await tryCsv('performance_games');
  return { rankings, aggregated, usage, games };
}

function buildTeamProfiles(rankings, aggregated, usage) {
  const aggByTeam = new Map();
  aggregated.forEach(r => {
    if (r.team) aggByTeam.set(r.team, r);
  });

  const usageByTeam = new Map();
  usage.forEach(r => {
    if (r.team) usageByTeam.set(r.team, r);
  });

  const profiles = [];
  const byTeam = new Map();

  for (const r of rankings) {
    const team = r.team;
    if (!team) continue;
    const agg = aggByTeam.get(team) || {};
    const use = usageByTeam.get(team) || {};

    const logoId = pickFirst(r.logoId, agg.logoId, use.logoId);
    const logoUrl = logoId != null && logoId !== ''
      ? `https://cdn.neonsportz.com/teamlogos/256/${logoId}.png`
      : null;

    const wins = pickFirst(r.totalWins, r.wins, agg.totalWins, use.wins);
    const losses = pickFirst(r.totalLosses, r.losses, agg.totalLosses, use.losses);
    const ties = pickFirst(r.totalTies, r.ties, agg.totalTies, use.ties);
    const winPct = pickFirst(safeNum(r.win_pct), safeNum(r.winPct), safeNum(agg.win_pct), safeNum(use.win_pct));

    const profile = {
      team,
      conference: pickFirst(r.conference, agg.conference, use.conference) || '',
      division: pickFirst(r.division, agg.division, use.division) || '',
      logoId,
      logoUrl,
      record: {
        wins: safeNum(wins) ?? 0,
        losses: safeNum(losses) ?? 0,
        ties: safeNum(ties) ?? 0,
        win_pct: safeNum(r.games) === 0 ? null : winPct
      },
      rankings: {
        rank: safeNum(r.rank),
        offRank: safeNum(r.offTotalYdsRank),
        defRank: safeNum(r.defTotalYdsRank),
        elo: safeNum(r.eloIndex)
      },
      offense: {
        yardsPerPlay: safeNum(pickFirst(agg.yds_per_play, use.yds_per_play)),
        tdPerPlay: safeNum(pickFirst(agg.td_per_play, use.td_per_play)),
        passYdsPerAtt: safeNum(pickFirst(agg.pass_yds_per_att, use.pass_yds_per_att)),
        rushYdsPerAtt: safeNum(pickFirst(agg.rush_yds_per_att, use.rush_yds_per_att)),
        pointsPerGame: safeNum(pickFirst(r.ptsForPg, agg.ptsForPg)),
        totalYdsPerGame: safeNum(pickFirst(r.offTotalYdsPg, agg.offTotalYdsPg))
      },
      defense: {
        pointsPerGame: safeNum(pickFirst(r.ptsAgainstPg, agg.ptsAgainstPg)),
        totalYdsPerGame: safeNum(pickFirst(r.defTotalYdsPg, agg.defTotalYdsPg))
      },
      indices: {
        offenseIndexZ: safeNum(pickFirst(r.offenseIndexZ, agg.offenseIndexZ)),
        defenseIndexZ: safeNum(pickFirst(r.defenseIndexZ, agg.defenseIndexZ)),
        teamStrengthIndex: safeNum(pickFirst(r.teamStrengthIndex, agg.teamStrengthIndex))
      },
      rawRankings: r,
      rawAggregates: agg,
      rawUsage: use
    };

    profiles.push(profile);
    byTeam.set(team, profile);
  }

  profiles.sort((a, b) => {
    const ar = a.rankings.rank ?? 999;
    const br = b.rankings.rank ?? 999;
    if (ar !== br) return ar - br;
    return d3.ascending(a.team, b.team);
  });

  return { profiles, byTeam };
}

function buildLeagueStats(profiles) {
  const metricDefs = {
    win_pct: p => p.record.win_pct,
    ptsForPg: p => p.offense.pointsPerGame,
    ptsAgainstPg: p => p.defense.pointsPerGame,
    yds_per_play: p => p.offense.yardsPerPlay,
    td_per_play: p => p.offense.tdPerPlay,
    pass_yds_per_att: p => p.offense.passYdsPerAtt,
    rush_yds_per_att: p => p.offense.rushYdsPerAtt,
    offTotalYdsPg: p => p.offense.totalYdsPerGame,
    defTotalYdsPg: p => p.defense.totalYdsPerGame,
    pass_ints_per_game: p => safeNum(p.rawAggregates.pass_ints_per_game),
    def_ints_per_game: p => safeNum(p.rawAggregates.def_ints_per_game),
    sacks_allowed_per_game: p => safeNum(p.rawAggregates.sacks_allowed_per_game),
    def_sacks_per_game: p => safeNum(p.rawAggregates.def_sacks_per_game),
    teamStrengthIndex: p => p.indices.teamStrengthIndex
  };

  const config = {
    win_pct: { higherIsBetter: true },
    ptsForPg: { higherIsBetter: true },
    ptsAgainstPg: { higherIsBetter: false },
    yds_per_play: { higherIsBetter: true },
    td_per_play: { higherIsBetter: true },
    pass_yds_per_att: { higherIsBetter: true },
    rush_yds_per_att: { higherIsBetter: true },
    offTotalYdsPg: { higherIsBetter: true },
    defTotalYdsPg: { higherIsBetter: false },
    pass_ints_per_game: { higherIsBetter: false },
    def_ints_per_game: { higherIsBetter: true },
    sacks_allowed_per_game: { higherIsBetter: false },
    def_sacks_per_game: { higherIsBetter: true },
    teamStrengthIndex: { higherIsBetter: true }
  };

  const metrics = {};
  for (const [name, acc] of Object.entries(metricDefs)) {
    const values = profiles
      .map(acc)
      .filter(v => Number.isFinite(v));
    if (!values.length) continue;
    const mean = d3.mean(values);
    const std = d3.deviation(values) || 0;
    const sorted = values.slice().sort((a, b) => a - b);
    metrics[name] = { name, mean, std, values: sorted };
  }

  function getZ(metricName, metricValue) {
    const s = metrics[metricName];
    const v = safeNum(metricValue);
    if (!s || v === null) return null;
    if (!s.std || s.std === 0) return 0;
    return (v - s.mean) / s.std;
  }

  function getPercentile(metricName, metricValue) {
    const s = metrics[metricName];
    const v = safeNum(metricValue);
    if (!s || v === null) return null;
    const values = s.values;
    let count = 0;
    for (let i = 0; i < values.length; i++) {
      if (values[i] <= v) count++;
      else break;
    }
    return (count / values.length) * 100;
  }

  function strengthLabel(metricValue, metricName) {
    const v = safeNum(metricValue);
    if (v === null) return 'N/A';
    const conf = config[metricName] || { higherIsBetter: true };
    const rawZ = getZ(metricName, v);
    if (rawZ === null) return 'N/A';
    const adjZ = conf.higherIsBetter ? rawZ : -rawZ;
    const abs = Math.abs(adjZ);
    if (abs >= 1.5) return adjZ > 0 ? 'Major Strength' : 'Major Weakness';
    if (abs >= 0.75) return adjZ > 0 ? 'Strength' : 'Weakness';
    return 'Neutral';
  }

  return {
    metrics,
    config,
    getZ,
    getPercentile,
    strengthLabel
  };
}

function attachRecentForm(profiles, games, leagueStats, windowSize = 4) {
  if (!games || !games.length || !profiles || !profiles.length) return;

  const parsedGames = games
    .map((g, idx) => ({
      ...g,
      _idx: idx,
      seasonIndex: safeNum(g.seasonIndex),
      stageIndex: safeNum(g.stageIndex),
      weekIndex: safeNum(g.weekIndex),
      status: g.status
    }))
    .filter(g => g.homeTeam && g.awayTeam && ![true, 1, 'true', '1'].includes(typeof g.home_fw === 'string' ? g.home_fw.toLowerCase() : g.home_fw) && ![true, 1, 'true', '1'].includes(typeof g.away_fw === 'string' ? g.away_fw.toLowerCase() : g.away_fw));

  if (!parsedGames.length) return;

  const finalGames = parsedGames.filter(g => {
    const s = g.status;
    if (s === undefined || s === null || s === '') return false;
    const n = safeNum(s);
    if (Number.isFinite(n)) return [2, 3, 4].includes(n);
    const str = String(s).toLowerCase();
    return str === '3' || str === 'final' || str === 'completed';
  });

  if (!finalGames.length) return;

  const maxSeason = d3.max(
    finalGames.map(g => (Number.isFinite(g.seasonIndex) ? g.seasonIndex : 0))
  );
  const seasonGames = finalGames.filter(g => {
    const s = Number.isFinite(g.seasonIndex) ? g.seasonIndex : 0;
    return s === maxSeason;
  });

  if (!seasonGames.length) return;

  const perTeam = new Map();

  function pushGame(team, pf, pa, result, sortKey) {
    if (!team || !Number.isFinite(pf) || !Number.isFinite(pa)) return;
    let arr = perTeam.get(team);
    if (!arr) {
      arr = [];
      perTeam.set(team, arr);
    }
    arr.push({ pf, pa, result, sortKey });
  }

  seasonGames.forEach(g => {
    const homeScore = safeNum(g.homeScore);
    const awayScore = safeNum(g.awayScore);
    if (!Number.isFinite(homeScore) || !Number.isFinite(awayScore)) return;

    const season = Number.isFinite(g.seasonIndex) ? g.seasonIndex : 0;
    const stage = Number.isFinite(g.stageIndex) ? g.stageIndex : 0;
    const week = Number.isFinite(g.weekIndex) ? g.weekIndex : 0;
    const sortKey = season * 10000 + stage * 100 + week * 10 + (g._idx || 0);

    let homeResult = 0;
    if (homeScore > awayScore) homeResult = 1;
    else if (homeScore < awayScore) homeResult = -1;
    const awayResult = -homeResult;

    pushGame(g.homeTeam, homeScore, awayScore, homeResult, sortKey);
    pushGame(g.awayTeam, awayScore, homeScore, awayResult, sortKey);
  });

  const recentByTeam = new Map();

  perTeam.forEach((gamesList, team) => {
    gamesList.sort((a, b) => a.sortKey - b.sortKey);
    const window = gamesList.slice(-windowSize);
    if (!window.length) return;

    let wins = 0;
    let losses = 0;
    let ties = 0;
    let ptsFor = 0;
    let ptsAgainst = 0;

    window.forEach(g => {
      if (g.result > 0) wins += 1;
      else if (g.result < 0) losses += 1;
      else ties += 1;
      ptsFor += g.pf;
      ptsAgainst += g.pa;
    });

    const gamesPlayed = window.length;
    const win_pct = gamesPlayed ? (wins + 0.5 * ties) / gamesPlayed : null;
    const ptsForPerGame = gamesPlayed ? ptsFor / gamesPlayed : null;
    const ptsAgainstPerGame = gamesPlayed ? ptsAgainst / gamesPlayed : null;

    recentByTeam.set(team, {
      team,
      games: gamesPlayed,
      wins,
      losses,
      ties,
      win_pct,
      ptsForPerGame,
      ptsAgainstPerGame,
      offTrend: null,
      defTrend: null
    });
  });

  if (leagueStats && leagueStats.getZ) {
    profiles.forEach(p => {
      const recent = recentByTeam.get(p.team);
      if (!recent) return;

      const seasonOff = p.offense || {};
      const seasonDef = p.defense || {};

      if (Number.isFinite(recent.ptsForPerGame) && Number.isFinite(seasonOff.pointsPerGame)) {
        const seasonZ = leagueStats.getZ('ptsForPg', seasonOff.pointsPerGame);
        const recentZ = leagueStats.getZ('ptsForPg', recent.ptsForPerGame);
        if (seasonZ !== null && recentZ !== null) {
          const delta = recentZ - seasonZ;
          if (delta > 0.8) recent.offTrend = 'up';
          else if (delta < -0.8) recent.offTrend = 'down';
        }
      }

      if (Number.isFinite(recent.ptsAgainstPerGame) && Number.isFinite(seasonDef.pointsPerGame)) {
        const seasonZ = leagueStats.getZ('ptsAgainstPg', seasonDef.pointsPerGame);
        const recentZ = leagueStats.getZ('ptsAgainstPg', recent.ptsAgainstPerGame);
        if (seasonZ !== null && recentZ !== null) {
          const delta = seasonZ - recentZ;
          if (delta > 0.8) recent.defTrend = 'up';
          else if (delta < -0.8) recent.defTrend = 'down';
        }
      }
    });
  }

  profiles.forEach(p => {
    p.recentForm = recentByTeam.get(p.team) || null;
  });
}

function formatRecord(rec) {
  const w = rec.wins ?? 0;
  const l = rec.losses ?? 0;
  const t = rec.ties ?? 0;
  const base = `${w}-${l}`;
  return t ? `${base}-${t}` : base;
}

function fmtOne(v) {
  return d3.format('.1f')(v);
}

function computeSuggestions(myTeam, oppTeam, leagueStats) {
  const suggestions = [];
  if (!myTeam || !oppTeam || !leagueStats) return suggestions;

  const myOff = myTeam.offense || {};
  const oppOff = oppTeam.offense || {};
  const myDef = myTeam.defense || {};
  const oppDef = oppTeam.defense || {};
  const myAgg = myTeam.rawAggregates || {};
  const oppAgg = oppTeam.rawAggregates || {};
  const myUse = myTeam.rawUsage || {};
  const oppUse = oppTeam.rawUsage || {};

  const metrics = leagueStats.metrics || {};
  const seenKeys = new Set();

  function metricMean(name) {
    const m = metrics[name];
    return m && Number.isFinite(m.mean) ? m.mean : null;
  }

  function rawZ(name, value) {
    const v = safeNum(value);
    if (!Number.isFinite(v) || !leagueStats.getZ) return null;
    return leagueStats.getZ(name, v);
  }

  function adjZ(name, value) {
    const v = safeNum(value);
    if (!Number.isFinite(v) || !leagueStats.getZ) return null;
    const base = leagueStats.getZ(name, v);
    if (base === null) return null;
    const conf = leagueStats.config && leagueStats.config[name];
    const higherIsBetter = conf ? conf.higherIsBetter !== false : true;
    return higherIsBetter ? base : -base;
  }

  function severityFromZ(zStrong, zWeak) {
    const abs = Math.max(Math.abs(zStrong || 0), Math.abs(zWeak || 0));
    if (abs >= 1.4) return 'major';
    if (abs >= 0.8) return 'moderate';
    return null;
  }

  function addSuggestion(category, key, severity, text) {
    if (!text || !severity) return;
    const sig = category + '|' + key;
    if (seenKeys.has(sig)) return;
    seenKeys.add(sig);
    suggestions.push({ category, severity, text });
  }

  // --- Attack Weaknesses ---

  // Run game vs softer overall defense.
  if (Number.isFinite(myOff.rushYdsPerAtt) && Number.isFinite(oppDef.totalYdsPerGame)) {
    const myRushZ = adjZ('rush_yds_per_att', myOff.rushYdsPerAtt);
    const oppDefTotalZ = adjZ('defTotalYdsPg', oppDef.totalYdsPerGame);
    const sev = severityFromZ(myRushZ, oppDefTotalZ != null ? -oppDefTotalZ : null);
    if (sev && myRushZ > 0.5 && oppDefTotalZ < -0.3) {
      const leagueRush = metricMean('rush_yds_per_att');
      const txtParts = [
        'Consider testing the ground game.',
        `Your rush efficiency is ${fmtOne(myOff.rushYdsPerAtt)} YPC` +
          (Number.isFinite(leagueRush) ? ` vs league ~${fmtOne(leagueRush)}.` : '.'),
        Number.isFinite(oppDef.totalYdsPerGame)
          ? `They allow ${fmtOne(oppDef.totalYdsPerGame)} yards per game on defense.`
          : null
      ].filter(Boolean);
      addSuggestion('Attack', 'run-focus', sev, txtParts.join(' '));
    }
  }

  // Passing attack vs light pass rush / ball hawks.
  if (Number.isFinite(myOff.passYdsPerAtt)) {
    const myPassZ = adjZ('pass_yds_per_att', myOff.passYdsPerAtt);
    const oppDefIntsZ = Number.isFinite(oppAgg.def_ints_per_game)
      ? adjZ('def_ints_per_game', oppAgg.def_ints_per_game)
      : null;
    const oppDefSacksZ = Number.isFinite(oppAgg.def_sacks_per_game)
      ? adjZ('def_sacks_per_game', oppAgg.def_sacks_per_game)
      : null;
    const sev = severityFromZ(myPassZ, Math.min(oppDefIntsZ ?? 0, oppDefSacksZ ?? 0));
    if (sev && myPassZ > 0.6 && ((oppDefIntsZ != null && oppDefIntsZ < 0.2) || (oppDefSacksZ != null && oppDefSacksZ < 0.2))) {
      const leaguePass = metricMean('pass_yds_per_att');
      const txtParts = [
        'Attack: Lean into efficient passing against a defense that creates less disruption.',
        `You average ${fmtOne(myOff.passYdsPerAtt)} yards per attempt` +
          (Number.isFinite(leaguePass) ? ` vs league ~${fmtOne(leaguePass)}.` : '.'),
        Number.isFinite(oppAgg.def_sacks_per_game)
          ? `They generate only ${fmtOne(oppAgg.def_sacks_per_game)} sacks per game`
          : null,
        Number.isFinite(oppAgg.def_ints_per_game)
          ? `and ${fmtOne(oppAgg.def_ints_per_game)} INTs per game.`
          : null
      ].filter(Boolean);
      addSuggestion('Attack', 'pass-focus', sev, txtParts.join(' '));
    }
  }

  // --- Protect the Ball / QB ---

  // Turnover risk vs ball-hawking defense.
  if (Number.isFinite(myAgg.pass_ints_per_game) && Number.isFinite(oppAgg.def_ints_per_game)) {
    const myIntsZ = rawZ('pass_ints_per_game', myAgg.pass_ints_per_game);
    const oppBallHawkZ = adjZ('def_ints_per_game', oppAgg.def_ints_per_game);
    const sev = severityFromZ(myIntsZ, oppBallHawkZ);
    if (sev && myIntsZ > 0.6 && oppBallHawkZ > 0.6) {
      const leagueInts = metricMean('pass_ints_per_game');
      const txtParts = [
        'Protect: Emphasize ball security against a takeaway-focused defense.',
        `You throw ${fmtOne(myAgg.pass_ints_per_game)} INTs per game` +
          (Number.isFinite(leagueInts) ? ` vs league ~${fmtOne(leagueInts)}.` : '.'),
        `They average ${fmtOne(oppAgg.def_ints_per_game)} defensive INTs per game.`
      ];
      addSuggestion('Protect', 'turnovers', sev, txtParts.join(' '));
    }
  }

  // Sack risk vs strong pass rush.
  if (Number.isFinite(myAgg.sacks_allowed_per_game) && Number.isFinite(oppAgg.def_sacks_per_game)) {
    const mySacksZ = rawZ('sacks_allowed_per_game', myAgg.sacks_allowed_per_game);
    const oppRushZ = adjZ('def_sacks_per_game', oppAgg.def_sacks_per_game);
    const sev = severityFromZ(mySacksZ, oppRushZ);
    if (sev && mySacksZ > 0.6 && oppRushZ > 0.6) {
      const leagueSacksAllowed = metricMean('sacks_allowed_per_game');
      const txtParts = [
        'Protect: Keep the QB clean versus a strong pass rush.',
        `You allow ${fmtOne(myAgg.sacks_allowed_per_game)} sacks per game` +
          (Number.isFinite(leagueSacksAllowed) ? ` vs league ~${fmtOne(leagueSacksAllowed)}.` : '.'),
        `They record ${fmtOne(oppAgg.def_sacks_per_game)} sacks per game on defense.`
      ];
      addSuggestion('Protect', 'sacks', sev, txtParts.join(' '));
    }
  }

  // --- Defensive Priorities ---

  // Opponent elite passing vs shaky pass defense proxy.
  if (Number.isFinite(oppOff.passYdsPerAtt) && Number.isFinite(myDef.pointsPerGame)) {
    const oppPassZ = adjZ('pass_yds_per_att', oppOff.passYdsPerAtt);
    const myDefPtsZ = adjZ('ptsAgainstPg', myDef.pointsPerGame);
    const sev = severityFromZ(oppPassZ, myDefPtsZ != null ? -myDefPtsZ : null);
    if (sev && oppPassZ > 0.8 && myDefPtsZ < 0.2) {
      addSuggestion(
        'Defend',
        'pass-defense',
        sev,
        'Defend: Prioritize coverage against their strong passing attack — lean on split-safety looks, disguise coverages, and limit explosive plays.'
      );
    }
  }

  // Opponent strong rushing vs soft run defense proxy.
  if (Number.isFinite(oppOff.rushYdsPerAtt) && Number.isFinite(myDef.totalYdsPerGame)) {
    const oppRushZ = adjZ('rush_yds_per_att', oppOff.rushYdsPerAtt);
    const myDefTotalZ = adjZ('defTotalYdsPg', myDef.totalYdsPerGame);
    const sev = severityFromZ(oppRushZ, myDefTotalZ != null ? -myDefTotalZ : null);
    if (sev && oppRushZ > 0.8 && myDefTotalZ < 0.2) {
      addSuggestion(
        'Defend',
        'run-defense',
        sev,
        'Defend: Commit extra bodies to the run on early downs — load the box, fit aggressively, and force them into obvious passing situations.'
      );
    }
  }

  // --- Usage-Driven Suggestions (opponent tendencies) ---

  if (Number.isFinite(oppUse.wr1_share) && Number.isFinite(oppUse.top3_share)) {
    const wr1Share = oppUse.wr1_share;
    const top3Share = oppUse.top3_share;
    if (wr1Share >= 28 && top3Share >= 65) {
      const sev = wr1Share >= 32 && top3Share >= 70 ? 'major' : 'moderate';
      const wr1Name = [oppUse.wr1_position, oppUse.wr1_name].filter(Boolean).join(' ');
      addSuggestion(
        'Defend',
        'wr1-bracket',
        sev,
        `Consider extra coverage for ${wr1Name}, who has ${fmtOne(wr1Share)}% of team catches. The top three qualifying players have ${fmtOne(top3Share)}%.`
      );
    }
  }

  if (Number.isFinite(oppUse.te_target_share) && oppUse.te_target_share >= 24) {
    const sev = oppUse.te_target_share >= 30 ? 'major' : 'moderate';
    addSuggestion(
      'Defend',
      'te-usage',
      sev,
      `Tight ends account for ${fmtOne(oppUse.te_target_share)}% of catches. Consider protecting the seams.`
    );
  }

  if (Number.isFinite(oppUse.rb1_share)) {
    const rbbcFlag = String(oppUse.rbbc).toLowerCase() === 'true';
    if (!rbbcFlag && oppUse.rb1_share >= 65) {
      const sev = oppUse.rb1_share >= 75 ? 'major' : 'moderate';
      const rb1Name = [oppUse.rb1_position, oppUse.rb1_name].filter(Boolean).join(' ');
      addSuggestion(
        'Defend',
        'bellcow-rb',
        sev,
        `${rb1Name} handles ${fmtOne(oppUse.rb1_share)}% of team rushes. Fit the run with him as the primary focus.`
      );
    } else if (rbbcFlag && oppUse.rb1_share >= 35 && Number.isFinite(oppUse.rb2_share) && oppUse.rb2_share >= 25) {
      const sev = 'moderate';
      addSuggestion(
        'Defend',
        'rbbc',
        sev,
        'Defend: They use a RB committee — plan for multiple backs with different styles and adjust personnel packages accordingly.'
      );
    }
  }

  // Fallback: if nothing triggered, still provide at least a light guidance item.
  if (!suggestions.length && Number.isFinite(myTeam.indices.teamStrengthIndex) && Number.isFinite(oppTeam.indices.teamStrengthIndex)) {
    const myStr = myTeam.indices.teamStrengthIndex;
    const oppStr = oppTeam.indices.teamStrengthIndex;
    const labelMy = leagueStats.strengthLabel(myStr, 'teamStrengthIndex');
    const labelOpp = leagueStats.strengthLabel(oppStr, 'teamStrengthIndex');
    suggestions.push({
      category: 'Attack',
      severity: 'moderate',
      text: `Overall: You profile as a ${labelMy.toLowerCase()} team vs their ${labelOpp.toLowerCase()} profile — lean into what you already do well and avoid overcomplicating the plan.`
    });
  }

  return suggestions;
}

export { loadAllData, buildTeamProfiles, buildLeagueStats, attachRecentForm, computeSuggestions, formatRecord, safeNum, fmtOne };
