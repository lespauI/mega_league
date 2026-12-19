import { loadAllData, buildTeamProfiles, buildLeagueStats, attachRecentForm, computeSuggestions, formatRecord, safeNum, fmtOne } from './matchup.js';

function renderMatchupOverview(root, myTeam, oppTeam, leagueStats, windowMode) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Select both My team and Opponent to see the matchup overview.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Choose two different teams to compare.');
    return;
  }

  const teamsRow = root.append('div').attr('class', 'teams-row');

  function formatRecentRecord(rec) {
    if (!rec) return '';
    const w = rec.wins ?? 0;
    const l = rec.losses ?? 0;
    const t = rec.ties ?? 0;
    const base = `${w}-${l}`;
    return t ? `${base}-${t}` : base;
  }

  function addTeamCard(holder, team, isOpponent) {
    const card = holder.append('div')
      .attr('class', 'team-card' + (isOpponent ? ' opponent' : ''));

    const logo = card.append('div').attr('class', 'team-logo');
    if (team.logoUrl) {
      logo.append('img').attr('src', team.logoUrl).attr('alt', team.team + ' logo');
    } else {
      logo.append('span').text(team.team[0] || '?');
    }

    const meta = card.append('div').attr('class', 'team-meta');
    meta.append('div')
      .attr('class', 'team-name')
      .text(team.team);

    const rec = team.record || {};
    const rank = team.rankings || {};
    const recent = team.recentForm || null;
    const subParts = [`${rec.wins + rec.losses + rec.ties} eligible games`];
    subParts.push(`Record: ${formatRecord(rec)}${Number.isFinite(rec.win_pct) ? ` (${d3.format('.1%')(rec.win_pct)})` : ''}`);
    if (Number.isFinite(rank.rank)) subParts.push(`Rank: #${rank.rank}`);
    if (Number.isFinite(rank.elo)) subParts.push(`ELO: ${d3.format('.1f')(rank.elo)}`);

    meta.append('div')
      .attr('class', 'team-sub')
      .text(subParts.join(' • '));

    const tags = meta.append('div').attr('class', 'team-tags');
    if (team.conference || team.division) {
      tags.append('span')
        .attr('class', 'pill light')
        .text(`${team.conference || ''}${team.conference && team.division ? ' • ' : ''}${team.division || ''}`);
    }

    const strengthIndex = team.indices.teamStrengthIndex;
    if (Number.isFinite(strengthIndex) && leagueStats) {
      const label = leagueStats.strengthLabel(strengthIndex, 'teamStrengthIndex');
      tags.append('span')
        .attr('class', 'pill')
        .text(`Team strength: ${label}`);
    } else if (leagueStats && Number.isFinite(rec.win_pct)) {
      const label = leagueStats.strengthLabel(rec.win_pct, 'win_pct');
      tags.append('span')
        .attr('class', 'pill')
        .text(`Win profile: ${label}`);
    }

    if (Number.isFinite(team.offense.pointsPerGame)) {
      tags.append('span')
        .attr('class', 'pill light')
        .text(`Off PPG: ${d3.format('.1f')(team.offense.pointsPerGame)}`);
    }
    if (Number.isFinite(team.defense.pointsPerGame)) {
      tags.append('span')
        .attr('class', 'pill light red')
        .text(`Def PPG allowed: ${d3.format('.1f')(team.defense.pointsPerGame)}`);
    }

    if (windowMode === 'recent4' && recent && recent.games) {
      tags.append('span')
        .attr('class', 'pill light')
        .text(
          `Last ${recent.games} g: ${formatRecentRecord(recent)}` +
          (Number.isFinite(recent.win_pct) ? ` (${d3.format('.1%')(recent.win_pct)})` : '')
        );

      if (recent.offTrend === 'up') {
        tags.append('span')
          .attr('class', 'pill')
          .text('Offense trending up');
      } else if (recent.offTrend === 'down') {
        tags.append('span')
          .attr('class', 'pill red')
          .text('Offense trending down');
      }

      if (recent.defTrend === 'up') {
        tags.append('span')
          .attr('class', 'pill')
          .text('Defense trending up');
      } else if (recent.defTrend === 'down') {
        tags.append('span')
          .attr('class', 'pill red')
          .text('Defense trending down');
      }
    }
  }

  addTeamCard(teamsRow, myTeam, false);
  addTeamCard(teamsRow, oppTeam, true);

  const edge = root.append('div').attr('class', 'edge-summary');

  const myWin = myTeam.record.win_pct;
  const oppWin = oppTeam.record.win_pct;
  const myStrength = myTeam.indices.teamStrengthIndex;
  const oppStrength = oppTeam.indices.teamStrengthIndex;

  let headline = 'On paper this looks like a fairly even matchup.';
  let who = 'Even';

  const comparable = [myWin, oppWin, myStrength, oppStrength].every(Number.isFinite);
  const combined = comparable ? (myWin - oppWin) * 3 + (myStrength - oppStrength) / 2 : null;

  if (!comparable) {
    who = 'Insufficient data';
    headline = 'Both teams need a win rate and a strength index to compare them.';
  } else if (combined > 0.8) {
    headline = 'Your team has a clear overall edge in this matchup.';
    who = 'Strong edge: Your team';
  } else if (combined > 0.25) {
    headline = 'Your team has a slight but noticeable edge.';
    who = 'Slight edge: Your team';
  } else if (combined < -0.8) {
    headline = 'The opponent holds a clear advantage on paper.';
    who = 'Strong edge: Opponent';
  } else if (combined < -0.25) {
    headline = 'The opponent has a small statistical edge.';
    who = 'Slight edge: Opponent';
  }

  edge.append('span')
    .attr('class', 'edge-highlight')
    .text(who);

  edge.append('span')
    .attr('class', 'edge-secondary')
    .text(headline);

  const detail = [];
  const fmtWinPct = d3.format('.1%');
  if (Number.isFinite(myWin) && Number.isFinite(oppWin)) {
    detail.push(`Season win%: ${fmtWinPct(myWin)} vs ${fmtWinPct(oppWin)}`);
  }
  if (Number.isFinite(myStrength) && Number.isFinite(oppStrength)) {
    const labelMy = leagueStats ? leagueStats.strengthLabel(myStrength, 'teamStrengthIndex') : '';
    const labelOpp = leagueStats ? leagueStats.strengthLabel(oppStrength, 'teamStrengthIndex') : '';
    detail.push(`Team strength index: ${d3.format('.2f')(myStrength)} (${labelMy}) vs ${d3.format('.2f')(oppStrength)} (${labelOpp})`);
  }
  if (Number.isFinite(myTeam.offense.pointsPerGame) && Number.isFinite(oppTeam.offense.pointsPerGame)) {
    detail.push(`Offense PPG: ${d3.format('.1f')(myTeam.offense.pointsPerGame)} vs ${d3.format('.1f')(oppTeam.offense.pointsPerGame)}`);
  }
  if (Number.isFinite(myTeam.defense.pointsPerGame) && Number.isFinite(oppTeam.defense.pointsPerGame)) {
    detail.push(`Defense PPG allowed: ${d3.format('.1f')(myTeam.defense.pointsPerGame)} vs ${d3.format('.1f')(oppTeam.defense.pointsPerGame)}`);
  }

  const myRecent = myTeam.recentForm || null;
  const oppRecent = oppTeam.recentForm || null;
  if (windowMode === 'recent4' && myRecent && oppRecent && myRecent.games && oppRecent.games) {
    if (Number.isFinite(myRecent.win_pct) && Number.isFinite(oppRecent.win_pct)) {
      detail.push(
        `Last ${[myRecent.games, oppRecent.games].join(" / ")} games win%: ` +
        `${fmtWinPct(myRecent.win_pct)} vs ${fmtWinPct(oppRecent.win_pct)}`
      );
    }
    if (Number.isFinite(myRecent.ptsForPerGame) && Number.isFinite(oppRecent.ptsForPerGame)) {
      detail.push(
        `Recent PPG (last ${[myRecent.games, oppRecent.games].join(" / ")}): ` +
        `${d3.format('.1f')(myRecent.ptsForPerGame)} vs ${d3.format('.1f')(oppRecent.ptsForPerGame)}`
      );
    }
    if (Number.isFinite(myRecent.ptsAgainstPerGame) && Number.isFinite(oppRecent.ptsAgainstPerGame)) {
      detail.push(
        `Recent PPG allowed (last ${[myRecent.games, oppRecent.games].join(" / ")}): ` +
        `${d3.format('.1f')(myRecent.ptsAgainstPerGame)} vs ${d3.format('.1f')(oppRecent.ptsAgainstPerGame)}`
      );
    }
  }

  if (detail.length) {
    edge.append('span')
      .attr('class', 'edge-secondary')
      .text(detail.join(' • '));
  }
}

function comparisonRow(leagueStats, col, label, myVal, myMetric, oppVal, oppMetric, opts = {}) {
  const row = col.append('div').attr('class', 'metric-row');
  row.append('div').attr('class', 'metric-label').text(label);
  const right = row.append('div').attr('class', 'metric-values');

  const parts = [];
  if (Number.isFinite(myVal)) {
    const base = opts.format ? opts.format(myVal) : fmtOne(myVal);
    let text = `You: ${base}`;
    if (leagueStats && myMetric) {
      const lbl = leagueStats.strengthLabel(myVal, myMetric);
      text += ` (${lbl})`;
    }
    parts.push(text);
  }

  if (Number.isFinite(oppVal)) {
    const base = opts.format ? opts.format(oppVal) : fmtOne(oppVal);
    let text = `Them: ${base}`;
    if (leagueStats && oppMetric) {
      const lbl = leagueStats.strengthLabel(oppVal, oppMetric);
      text += ` (${lbl})`;
    }
    parts.push(text);
  }

  right.text(parts.length ? parts.join(' • ') : 'N/A');
}

function renderOffenseVsDefense(root, myTeam, oppTeam, leagueStats, windowMode) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Select both My team and Opponent to see how your offense stacks up against their defense.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Choose two different teams to see matchup tendencies.');
    return;
  }

  const off = myTeam.offense || {};
  const myAgg = myTeam.rawAggregates || {};
  const oppDef = oppTeam.defense || {};
  const oppAgg = oppTeam.rawAggregates || {};
  const myRecent = myTeam.recentForm || null;
  const oppRecent = oppTeam.recentForm || null;

  const grid = root.append('div').attr('class', 'metric-grid');

  const effCol = grid.append('div').attr('class', 'metric-col');
  effCol.append('h4').text('Efficiency');

  const addRow = comparisonRow.bind(null, leagueStats);

  addRow(
    effCol,
    'Pass yards per attempt',
    off.passYdsPerAtt,
    'pass_yds_per_att',
    null,
    null,
    { format: fmtOne }
  );
  addRow(
    effCol,
    'Rush yards per attempt',
    off.rushYdsPerAtt,
    'rush_yds_per_att',
    null,
    null,
    { format: fmtOne }
  );
  addRow(
    effCol,
    'Offense vs defense · yards per game',
    off.totalYdsPerGame,
    'offTotalYdsPg',
    oppDef.totalYdsPerGame,
    'defTotalYdsPg',
    { format: fmtOne }
  );

  const scoringCol = grid.append('div').attr('class', 'metric-col');
  scoringCol.append('h4').text('Scoring & Explosiveness');

  addRow(
    scoringCol,
    'Offensive PPG vs def PPG allowed',
    off.pointsPerGame,
    'ptsForPg',
    oppDef.pointsPerGame,
    'ptsAgainstPg',
    { format: fmtOne }
  );
  if (windowMode === 'recent4' && myRecent && oppRecent) {
    addRow(
      scoringCol,
      'Recent PPG vs recent PPG allowed (last 4)',
      safeNum(myRecent.ptsForPerGame),
      null,
      safeNum(oppRecent.ptsAgainstPerGame),
      null,
      { format: fmtOne }
    );
  }
  addRow(
    scoringCol,
    MegaMetrics.definitions.explosive_plays_per_game.label,
    safeNum(myAgg.explosive_plays_per_game),
    null,
    safeNum(oppAgg.explosive_plays_per_game),
    null,
    { format: fmtOne }
  );

  const turnoverCol = grid.append('div').attr('class', 'metric-col');
  turnoverCol.append('h4').text('Turnovers & Pressure');

  addRow(
    turnoverCol,
    'Turnover differential · player totals',
    safeNum(myAgg.turnover_diff),
    null,
    safeNum(oppAgg.turnover_diff),
    null,
    { format: v => d3.format('+.1f')(v) }
  );
  addRow(
    turnoverCol,
    'INTs thrown vs def INTs / game',
    safeNum(myAgg.pass_ints_per_game),
    null,
    safeNum(oppAgg.def_ints_per_game),
    null,
    { format: fmtOne }
  );
  addRow(
    turnoverCol,
    'Sacks allowed vs def sacks / game',
    safeNum(myAgg.sacks_allowed_per_game),
    null,
    safeNum(oppAgg.def_sacks_per_game),
    null,
    { format: fmtOne }
  );

  root.append('div')
    .attr('class', 'metric-note')
    .text('League-context labels show whether each side is a strength, weakness, or roughly league average. Use the Last 4 games view to see recent scoring trends.');
}

function renderDefenseVsOffense(root, myTeam, oppTeam, leagueStats, windowMode) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Select both teams to compare your defense against their offense.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Choose two different teams to see matchup tendencies.');
    return;
  }

  const myDef = myTeam.defense || {};
  const myAgg = myTeam.rawAggregates || {};
  const oppOff = oppTeam.offense || {};
  const oppAgg = oppTeam.rawAggregates || {};
  const myRecent = myTeam.recentForm || null;
  const oppRecent = oppTeam.recentForm || null;

  const grid = root.append('div').attr('class', 'metric-grid');

  const effCol = grid.append('div').attr('class', 'metric-col');
  effCol.append('h4').text('Efficiency');

  const addRow = comparisonRow.bind(null, leagueStats);

  addRow(
    effCol,
    'Defense vs offense · yards per game',
    myDef.totalYdsPerGame,
    'defTotalYdsPg',
    oppOff.totalYdsPerGame,
    'offTotalYdsPg',
    { format: fmtOne }
  );
  addRow(
    effCol,
    'Points allowed vs offense PPG',
    myDef.pointsPerGame,
    'ptsAgainstPg',
    oppOff.pointsPerGame,
    'ptsForPg',
    { format: fmtOne }
  );
  if (windowMode === 'recent4' && myRecent && oppRecent) {
    addRow(
      effCol,
      'Recent PPG allowed vs recent PPG (last 4)',
      safeNum(myRecent.ptsAgainstPerGame),
      null,
      safeNum(oppRecent.ptsForPerGame),
      null,
      { format: fmtOne }
    );
  }

  const havocCol = grid.append('div').attr('class', 'metric-col');
  havocCol.append('h4').text('Havoc & Takeaways');

  addRow(
    havocCol,
    'Def sacks vs sacks allowed / game',
    safeNum(myAgg.def_sacks_per_game),
    null,
    safeNum(oppAgg.sacks_allowed_per_game),
    null,
    { format: fmtOne }
  );
  addRow(
    havocCol,
    'Def INTs vs INTs thrown / game',
    safeNum(myAgg.def_ints_per_game),
    null,
    safeNum(oppAgg.pass_ints_per_game),
    null,
    { format: fmtOne }
  );
  addRow(
    havocCol,
    'Turnover differential · player totals',
    safeNum(myAgg.turnover_diff),
    null,
    safeNum(oppAgg.turnover_diff),
    null,
    { format: v => d3.format('+.1f')(v) }
  );

  root.append('div')
    .attr('class', 'metric-note')
    .text('Look for defenses with strong havoc numbers matched up against offenses that give the ball away or take a lot of sacks.');
}

function describePassStyle(usageRow) {
  if (!usageRow) return '';
  const ratio = safeNum(usageRow.pass_rush_ratio);
  if (!Number.isFinite(ratio)) return '';
  if (ratio >= 1.8) return 'Very pass-heavy';
  if (ratio >= 1.4) return 'Pass leaning';
  if (ratio <= 0.75) return 'Very run-heavy';
  if (ratio <= 0.95) return 'Run leaning';
  return 'Balanced';
}

function renderTendencies(root, myTeam, oppTeam) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Select both teams to see pass/run distribution, key skill players, and usage concentration.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Choose two different teams to compare tendencies.');
    return;
  }

  const grid = root.append('div').attr('class', 'tendencies-grid');

  function addTeamBlock(team, heading) {
    const usage = team.rawUsage || {};
    const box = grid.append('div').attr('class', 'tendencies-team');
    box.append('h4').text(heading + ': ' + team.team);

    const ratio = safeNum(usage.pass_rush_ratio);
    if (Number.isFinite(ratio)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Pass / rush ratio: ${fmtOne(ratio)} (${describePassStyle(usage)})`);
    }

    const wrShare = safeNum(usage.wr_target_share);
    const teShare = safeNum(usage.te_target_share);
    const rbShare = safeNum(usage.rb_target_share);
    if (Number.isFinite(wrShare) || Number.isFinite(teShare) || Number.isFinite(rbShare)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(
          'Share of catches · WR / TE / RB · ' +
          [wrShare, teShare, rbShare].map(v => Number.isFinite(v) ? fmtOne(v) + '%' : '—').join(' / ')
        );
    }

    const top3 = safeNum(usage.top3_share);
    const passConc = safeNum(usage.pass_concentration);
    const rushConc = safeNum(usage.rush_concentration);
    if (Number.isFinite(top3)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Top 3 receivers share: ${fmtOne(top3)}%`);
    }
    if (Number.isFinite(passConc)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Catch concentration index (5+ catches) · ${fmtOne(passConc)}`);
    }
    if (Number.isFinite(rushConc)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Rush concentration index (10+ carries) · ${fmtOne(rushConc)}`);
    }

    box.append('div').attr('class', 'tendencies-line')
      .text('Catch leader · ' + MegaMetrics.catchLeader(usage, usage.total_catches));

    const rb1 = usage.rb1_name;
    const rb1Share = safeNum(usage.rb1_share);
    if (rb1 && Number.isFinite(rb1Share)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Rush leader · ${usage.rb1_position} ${rb1} · ${usage.rb1_rushes} of ${usage.rushing_attempts} carries`);
    }
  }

  addTeamBlock(myTeam, 'Your team');
  addTeamBlock(oppTeam, 'Opponent');
}

function renderSuggestions(root, myTeam, oppTeam, leagueStats) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Select both teams to generate rule-based gameplan suggestions.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Choose two different teams to see matchup-specific suggestions.');
    return;
  }

  const suggestions = computeSuggestions(myTeam, oppTeam, leagueStats);
  if (!suggestions.length) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('No strong statistical edges detected — play a balanced, opponent-agnostic gameplan.');
    return;
  }

  const grouped = d3.group(suggestions, d => d.category);
  const order = ['Attack', 'Protect', 'Defend'];

  order.forEach(category => {
    const list = grouped.get(category);
    if (!list || !list.length) return;

    const section = root.append('div').style('margin-bottom', '8px');
    section.append('div')
      .style('font-weight', '600')
      .style('margin-bottom', '2px')
      .text(category === 'Attack' ? 'Attack their weaknesses' :
            category === 'Protect' ? 'Protect the ball & QB' :
            'Defensive priorities');

    const ul = section.append('ul').style('margin', '2px 0 4px 18px').style('padding', '0');
    list.forEach(s => {
      const li = ul.append('li');
      const sevLabel = s.severity === 'major' ? 'High priority: ' :
                       s.severity === 'moderate' ? 'Notable: ' : '';
      li.text(sevLabel + s.text);
    });
  });
}

function render() {
  const overviewRoot = d3.select('#matchup-overview');
  const mySelect = d3.select('#my-team-select');
  const oppSelect = d3.select('#opp-team-select');
  const swapBtn = d3.select('#swap-teams-btn');
  const windowModeInputs = d3.selectAll('input[name="window-mode"]');
  const offenseRoot = d3.select('#offense-vs-defense');
  const defenseRoot = d3.select('#defense-vs-offense');
  const tendenciesRoot = d3.select('#tendencies');
  const suggestionsRoot = d3.select('#suggestions');

  let windowMode = 'season';

  loadAllData().then(({ rankings, aggregated, usage, games }) => {
    const { profiles, byTeam } = buildTeamProfiles(rankings, aggregated, usage);
    const leagueStats = buildLeagueStats(profiles);
    if (games && games.length) {
      attachRecentForm(profiles, games, leagueStats, 4);
    }

    const options = profiles.map(p => ({
      value: p.team,
      label: (p.rankings.rank ? `#${p.rankings.rank} ` : '') + p.team
    }));

    function fillSelect(sel) {
      sel.selectAll('option.team-opt').remove();
      sel.selectAll('option.team-opt')
        .data(options)
        .enter()
        .append('option')
        .attr('class', 'team-opt')
        .attr('value', d => d.value)
        .text(d => d.label);
    }

    fillSelect(mySelect);
    fillSelect(oppSelect);

    function getSelectedProfiles() {
      const myTeamName = mySelect.property('value');
      const oppTeamName = oppSelect.property('value');
      const myTeam = byTeam.get(myTeamName) || null;
      const oppTeam = byTeam.get(oppTeamName) || null;
      return { myTeam, oppTeam };
    }

    function update() {
      const { myTeam, oppTeam } = getSelectedProfiles();
      renderMatchupOverview(overviewRoot, myTeam, oppTeam, leagueStats, windowMode);
      renderOffenseVsDefense(offenseRoot, myTeam, oppTeam, leagueStats, windowMode);
      renderDefenseVsOffense(defenseRoot, myTeam, oppTeam, leagueStats, windowMode);
      renderTendencies(tendenciesRoot, myTeam, oppTeam);
      renderSuggestions(suggestionsRoot, myTeam, oppTeam, leagueStats);
    }

    mySelect.on('change', update);
    oppSelect.on('change', update);

    swapBtn.on('click', () => {
      const myVal = mySelect.property('value');
      const oppVal = oppSelect.property('value');
      mySelect.property('value', oppVal);
      oppSelect.property('value', myVal);
      update();
    });

    windowModeInputs.on('change', function () {
      const val = this && this.value;
      if (val === 'recent4' || val === 'season') {
        windowMode = val;
        update();
      }
    });

    const params = new URLSearchParams(location.search);
    if (byTeam.has(params.get('team'))) mySelect.property('value', params.get('team'));
    if (byTeam.has(params.get('opponent'))) oppSelect.property('value', params.get('opponent'));
    update();
  }).catch(err => {
    console.error(err);
    overviewRoot.html('');
    overviewRoot.append('div')
      .attr('class', 'empty-state')
      .text('Error loading matchup data. Check that the active data manifest and its declared input files are available.');
  });
}

render();
