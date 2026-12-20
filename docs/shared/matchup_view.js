import { loadAllData, buildTeamProfiles, buildLeagueStats, attachRecentForm, computeSuggestions, formatRecord, safeNum, fmtOne } from './matchup.js';

function renderMatchupOverview(root, myTeam, oppTeam, leagueStats, windowMode) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите свою команду и соперника.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите две разные команды.');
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
    const subParts = [`Учтено игр: ${rec.wins + rec.losses + rec.ties}`];
    subParts.push(`Баланс: ${formatRecord(rec)}${Number.isFinite(rec.win_pct) ? ` (${d3.format('.1%')(rec.win_pct)})` : ''}`);
    if (Number.isFinite(rank.rank)) subParts.push(`Место: #${rank.rank}`);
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
        .text(`Сила команды: ${label}`);
    } else if (leagueStats && Number.isFinite(rec.win_pct)) {
      const label = leagueStats.strengthLabel(rec.win_pct, 'win_pct');
      tags.append('span')
        .attr('class', 'pill')
        .text(`Процент побед: ${label}`);
    }

    if (Number.isFinite(team.offense.pointsPerGame)) {
      tags.append('span')
        .attr('class', 'pill light')
        .text(`Очки за игру: ${d3.format('.1f')(team.offense.pointsPerGame)}`);
    }
    if (Number.isFinite(team.defense.pointsPerGame)) {
      tags.append('span')
        .attr('class', 'pill light red')
        .text(`Пропущено за игру: ${d3.format('.1f')(team.defense.pointsPerGame)}`);
    }

    if (windowMode === 'recent4' && recent && recent.games) {
      tags.append('span')
        .attr('class', 'pill light')
        .text(
          `За последние матчи (${recent.games}): ${formatRecentRecord(recent)}` +
          (Number.isFinite(recent.win_pct) ? ` (${d3.format('.1%')(recent.win_pct)})` : '')
        );

      if (recent.offTrend === 'up') {
        tags.append('span')
          .attr('class', 'pill')
          .text('Нападение прибавляет');
      } else if (recent.offTrend === 'down') {
        tags.append('span')
          .attr('class', 'pill red')
          .text('Нападение сдаёт');
      }

      if (recent.defTrend === 'up') {
        tags.append('span')
          .attr('class', 'pill')
          .text('Защита прибавляет');
      } else if (recent.defTrend === 'down') {
        tags.append('span')
          .attr('class', 'pill red')
          .text('Защита сдаёт');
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

  let headline = 'По статистике команды примерно равны.';
  let who = 'Равные силы';

  const comparable = [myWin, oppWin, myStrength, oppStrength].every(Number.isFinite);
  const combined = comparable ? (myWin - oppWin) * 3 + (myStrength - oppStrength) / 2 : null;

  if (!comparable) {
    who = 'Мало данных';
    headline = 'Для сравнения нужны процент побед и индекс силы обеих команд.';
  } else if (combined > 0.8) {
    headline = 'По сумме показателей вы заметно сильнее соперника.';
    who = 'Ваше преимущество';
  } else if (combined > 0.25) {
    headline = 'По статистике вы немного опережаете соперника.';
    who = 'Небольшой перевес у вас';
  } else if (combined < -0.8) {
    headline = 'У соперника заметное преимущество по сумме показателей.';
    who = 'Преимущество соперника';
  } else if (combined < -0.25) {
    headline = 'Показатели соперника немного лучше ваших.';
    who = 'Небольшой перевес у соперника';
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
    detail.push(`Процент побед за сезон: ${fmtWinPct(myWin)} vs ${fmtWinPct(oppWin)}`);
  }
  if (Number.isFinite(myStrength) && Number.isFinite(oppStrength)) {
    const labelMy = leagueStats ? leagueStats.strengthLabel(myStrength, 'teamStrengthIndex') : '';
    const labelOpp = leagueStats ? leagueStats.strengthLabel(oppStrength, 'teamStrengthIndex') : '';
    detail.push(`Индекс силы: ${d3.format('.2f')(myStrength)} (${labelMy}) vs ${d3.format('.2f')(oppStrength)} (${labelOpp})`);
  }
  if (Number.isFinite(myTeam.offense.pointsPerGame) && Number.isFinite(oppTeam.offense.pointsPerGame)) {
    detail.push(`Очки за игру: ${d3.format('.1f')(myTeam.offense.pointsPerGame)} vs ${d3.format('.1f')(oppTeam.offense.pointsPerGame)}`);
  }
  if (Number.isFinite(myTeam.defense.pointsPerGame) && Number.isFinite(oppTeam.defense.pointsPerGame)) {
    detail.push(`Пропущено за игру: ${d3.format('.1f')(myTeam.defense.pointsPerGame)} vs ${d3.format('.1f')(oppTeam.defense.pointsPerGame)}`);
  }

  const myRecent = myTeam.recentForm || null;
  const oppRecent = oppTeam.recentForm || null;
  if (windowMode === 'recent4' && myRecent && oppRecent && myRecent.games && oppRecent.games) {
    if (Number.isFinite(myRecent.win_pct) && Number.isFinite(oppRecent.win_pct)) {
      detail.push(
        `Процент побед за последние игры (${[myRecent.games, oppRecent.games].join(" / ")}): ` +
        `${fmtWinPct(myRecent.win_pct)} vs ${fmtWinPct(oppRecent.win_pct)}`
      );
    }
    if (Number.isFinite(myRecent.ptsForPerGame) && Number.isFinite(oppRecent.ptsForPerGame)) {
      detail.push(
        `Очки за игру (последние матчи: ${[myRecent.games, oppRecent.games].join(" / ")}): ` +
        `${d3.format('.1f')(myRecent.ptsForPerGame)} vs ${d3.format('.1f')(oppRecent.ptsForPerGame)}`
      );
    }
    if (Number.isFinite(myRecent.ptsAgainstPerGame) && Number.isFinite(oppRecent.ptsAgainstPerGame)) {
      detail.push(
        `Пропущено за игру (последние матчи: ${[myRecent.games, oppRecent.games].join(" / ")}): ` +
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
    let text = `Вы: ${base}`;
    if (leagueStats && myMetric) {
      const lbl = leagueStats.strengthLabel(myVal, myMetric);
      text += ` (${lbl})`;
    }
    parts.push(text);
  }

  if (Number.isFinite(oppVal)) {
    const base = opts.format ? opts.format(oppVal) : fmtOne(oppVal);
    let text = `Соперник: ${base}`;
    if (leagueStats && oppMetric) {
      const lbl = leagueStats.strengthLabel(oppVal, oppMetric);
      text += ` (${lbl})`;
    }
    parts.push(text);
  }

  right.text(parts.length ? parts.join(' • ') : 'нет данных');
}

function renderOffenseVsDefense(root, myTeam, oppTeam, leagueStats, windowMode) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите обе команды для сравнения нападения и защиты.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите две разные команды.');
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
  effCol.append('h4').text('Эффективность');

  const addRow = comparisonRow.bind(null, leagueStats);

  addRow(
    effCol,
    'Ярды за попытку паса',
    off.passYdsPerAtt,
    'pass_yds_per_att',
    null,
    null,
    { format: fmtOne }
  );
  addRow(
    effCol,
    'Ярды за вынос',
    off.rushYdsPerAtt,
    'rush_yds_per_att',
    null,
    null,
    { format: fmtOne }
  );
  addRow(
    effCol,
    'Нападение против защиты · ярды за игру',
    off.totalYdsPerGame,
    'offTotalYdsPg',
    oppDef.totalYdsPerGame,
    'defTotalYdsPg',
    { format: fmtOne }
  );

  const scoringCol = grid.append('div').attr('class', 'metric-col');
  scoringCol.append('h4').text('Очки и длинные выносы');

  addRow(
    scoringCol,
    'Набрано и пропущено очков за игру',
    off.pointsPerGame,
    'ptsForPg',
    oppDef.pointsPerGame,
    'ptsAgainstPg',
    { format: fmtOne }
  );
  if (windowMode === 'recent4' && myRecent && oppRecent) {
    addRow(
      scoringCol,
      'Набрано и пропущено за игру (последние 4)',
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
  turnoverCol.append('h4').text('Потери и давление');

  addRow(
    turnoverCol,
    'Баланс потерь по данным игроков',
    safeNum(myAgg.turnover_diff),
    null,
    safeNum(oppAgg.turnover_diff),
    null,
    { format: v => d3.format('+.1f')(v) }
  );
  addRow(
    turnoverCol,
    'INT нападения и защиты за игру',
    safeNum(myAgg.pass_ints_per_game),
    null,
    safeNum(oppAgg.def_ints_per_game),
    null,
    { format: fmtOne }
  );
  addRow(
    turnoverCol,
    'Допущенные и сделанные sacks за игру',
    safeNum(myAgg.sacks_allowed_per_game),
    null,
    safeNum(oppAgg.def_sacks_per_game),
    null,
    { format: fmtOne }
  );

  root.append('div')
    .attr('class', 'metric-note')
    .text('Оценки показывают, как команда выглядит на фоне лиги. Включите последние четыре игры, чтобы оценить динамику результативности.');
}

function renderDefenseVsOffense(root, myTeam, oppTeam, leagueStats, windowMode) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите обе команды для сравнения защиты и нападения.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите две разные команды.');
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
  effCol.append('h4').text('Эффективность');

  const addRow = comparisonRow.bind(null, leagueStats);

  addRow(
    effCol,
    'Защита против нападения · ярды за игру',
    myDef.totalYdsPerGame,
    'defTotalYdsPg',
    oppOff.totalYdsPerGame,
    'offTotalYdsPg',
    { format: fmtOne }
  );
  addRow(
    effCol,
    'Пропущено и набрано очков за игру',
    myDef.pointsPerGame,
    'ptsAgainstPg',
    oppOff.pointsPerGame,
    'ptsForPg',
    { format: fmtOne }
  );
  if (windowMode === 'recent4' && myRecent && oppRecent) {
    addRow(
      effCol,
      'Пропущено и набрано за игру (последние 4)',
      safeNum(myRecent.ptsAgainstPerGame),
      null,
      safeNum(oppRecent.ptsForPerGame),
      null,
      { format: fmtOne }
    );
  }

  const havocCol = grid.append('div').attr('class', 'metric-col');
  havocCol.append('h4').text('Давление и отборы');

  addRow(
    havocCol,
    'Сделанные и допущенные sacks за игру',
    safeNum(myAgg.def_sacks_per_game),
    null,
    safeNum(oppAgg.sacks_allowed_per_game),
    null,
    { format: fmtOne }
  );
  addRow(
    havocCol,
    'INT защиты и нападения за игру',
    safeNum(myAgg.def_ints_per_game),
    null,
    safeNum(oppAgg.pass_ints_per_game),
    null,
    { format: fmtOne }
  );
  addRow(
    havocCol,
    'Баланс потерь по данным игроков',
    safeNum(myAgg.turnover_diff),
    null,
    safeNum(oppAgg.turnover_diff),
    null,
    { format: v => d3.format('+.1f')(v) }
  );

  root.append('div')
    .attr('class', 'metric-note')
    .text('Сравните давление защиты с тем, как часто нападение теряет мяч и допускает sacks.');
}

function describePassStyle(usageRow) {
  if (!usageRow) return '';
  const ratio = safeNum(usageRow.pass_rush_ratio);
  if (!Number.isFinite(ratio)) return '';
  if (ratio >= 1.8) return 'явный упор на пас';
  if (ratio >= 1.4) return 'чаще пас';
  if (ratio <= 0.75) return 'явный упор на вынос';
  if (ratio <= 0.95) return 'чаще вынос';
  return 'баланс';
}

function renderTendencies(root, myTeam, oppTeam) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите команды, чтобы сравнить частоту пасов и выносов и увидеть лидеров.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите две разные команды.');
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
        .text(`Пас / вынос: ${fmtOne(ratio)} (${describePassStyle(usage)})`);
    }

    const wrShare = safeNum(usage.wr_target_share);
    const teShare = safeNum(usage.te_target_share);
    const rbShare = safeNum(usage.rb_target_share);
    if (Number.isFinite(wrShare) || Number.isFinite(teShare) || Number.isFinite(rbShare)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(
          'Доля приёмов · WR / TE / RB · ' +
          [wrShare, teShare, rbShare].map(v => Number.isFinite(v) ? fmtOne(v) + '%' : '—').join(' / ')
        );
    }

    const top3 = safeNum(usage.top3_share);
    const passConc = safeNum(usage.pass_concentration);
    const rushConc = safeNum(usage.rush_concentration);
    if (Number.isFinite(top3)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Доля трёх лидеров по приёмам: ${fmtOne(top3)}%`);
    }
    if (Number.isFinite(passConc)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Концентрация приёмов (от 5 приёмов) · ${fmtOne(passConc)}`);
    }
    if (Number.isFinite(rushConc)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Концентрация выносов (от 10 выносов) · ${fmtOne(rushConc)}`);
    }

    box.append('div').attr('class', 'tendencies-line')
      .text('Лидер по приёмам · ' + MegaMetrics.catchLeader(usage, usage.total_catches));

    const rb1 = usage.rb1_name;
    const rb1Share = safeNum(usage.rb1_share);
    if (rb1 && Number.isFinite(rb1Share)) {
      box.append('div')
        .attr('class', 'tendencies-line')
        .text(`Лидер по выносам · ${usage.rb1_position} ${rb1} · ${usage.rb1_rushes} из ${usage.rushing_attempts}`);
    }
  }

  addTeamBlock(myTeam, 'Ваша команда');
  addTeamBlock(oppTeam, 'Соперник');
}

function renderSuggestions(root, myTeam, oppTeam, leagueStats) {
  root.html('');
  if (!myTeam || !oppTeam) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите обе команды, чтобы получить рекомендации.');
    return;
  }
  if (myTeam.team === oppTeam.team) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Выберите две разные команды.');
    return;
  }

  const suggestions = computeSuggestions(myTeam, oppTeam, leagueStats);
  if (!suggestions.length) {
    root.append('div')
      .attr('class', 'empty-state')
      .text('Явного перевеса нет. Сохраняйте баланс паса и выноса.');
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
      .text(category === 'Attack' ? 'Как использовать слабые места соперника' :
            category === 'Protect' ? 'Как защитить QB и сохранить мяч' :
            'Главное в защите');

    const ul = section.append('ul').style('margin', '2px 0 4px 18px').style('padding', '0');
    list.forEach(s => {
      const li = ul.append('li');
      const sevLabel = s.severity === 'major' ? 'В первую очередь: ' :
                       s.severity === 'moderate' ? 'Обратите внимание: ' : '';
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
      .text('Не удалось загрузить данные команд. Проверьте доступность файлов статистики.');
  });
}

render();
