/* Definitions for the statistics used by the league's charts and matchup view. */
(() => {
  const sources = {
    team: 'Team statistics from reconciled NeonSportz exports',
    stint: 'Trade-adjusted NeonSportz player stints',
    rank: 'Team performance rankings',
    usage: 'Trade-adjusted NeonSportz player stints',
    sos: 'Rankings strength of schedule',
    roster: 'Roster rankings from NeonSportz player ratings',
    elo: 'Declared ELO snapshot',
    playoffs: 'Playoff simulation',
  };
  const formats = {
    'fraction': new Intl.NumberFormat('en', { style: 'percent', maximumFractionDigits: 2 }),
    '%': new Intl.NumberFormat('en', { maximumFractionDigits: 2 }),
    'rank': new Intl.NumberFormat('en', { maximumFractionDigits: 1 }),
    'decimal': new Intl.NumberFormat('en', { maximumFractionDigits: 3 }),
  };
  function number(value) {
    if (typeof value !== 'number' && (typeof value !== 'string' || value.trim() === '')) return null;
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  const definitions = {};
  function define(source, entries, forceWin = 'Excluded') {
    for (const [key, label, unit, denominator, countKey, numeratorKey] of entries) {
      definitions[key] = {
        label, unit, denominator, countKey, numeratorKey,
        source: sources[source],
        forceWin,
        missing: 'Unavailable values are omitted.',
      };
    }
  }

  define('team', [
    ['win_pct', 'Performance Win %', 'fraction', 'Eligible games. A tie counts as half a win.', 'performance_games'],
    ['pass_yds_per_att', 'Passing Yards per Attempt', 'yards', 'Pass attempts', 'pass_att'],
    ['rush_yds_per_att', 'Rushing Yards per Attempt', 'yards', 'Rush attempts', 'rush_att'],
    ['qb_rating', 'Average Passer Rating', 'rating', 'Mean of individual passer ratings for players with at least 20 attempts.'],
    ['pass_int_pct', 'Pass Interception Rate', '%', 'Pass attempts', 'pass_att', 'pass_ints'],
    ['sack_rate', 'Sack Rate Allowed', '%', 'Pass attempts plus sacks allowed', 'dropbacks', 'pass_sacks'],
    ['turnover_diff', 'Turnover Differential (Total)', 'turnovers', 'Season-to-date takeaways minus giveaways'],
    ['td_per_play', 'Touchdowns per Offensive Play', 'touchdowns', 'Pass attempts plus rush attempts', 'total_off_plays'],
    ['yds_per_play', 'Yards per Offensive Play', 'yards', 'Pass attempts plus rush attempts', 'total_off_plays'],
    ['def_sacks_per_game', 'Defensive Sacks per Game', 'sacks', 'Eligible games', 'performance_games'],
    ['def_ints_per_game', 'Defensive Interceptions per Game', 'interceptions', 'Eligible games', 'performance_games'],
    ['pass_ints_per_game', 'Interceptions Thrown per Game', 'interceptions', 'Eligible games', 'performance_games'],
    ['sacks_allowed_per_game', 'Sacks Allowed per Game', 'sacks', 'Eligible games', 'performance_games'],
    ['punts_per_game', 'Punts per Game', 'punts', 'Eligible games', 'performance_games'],
    ['pass_comp_pct', 'Pass Completion Rate', '%', 'Pass attempts', 'pass_att', 'pass_comp'],
    ['pass_td_pct', 'Passing Touchdown Rate', '%', 'Pass attempts', 'pass_att', 'pass_tds'],
    ['rush_td_pct', 'Rushing Touchdown Rate', '%', 'Rush attempts', 'rush_att', 'rush_tds'],
    ['rush_broken_tackle_rate', 'Broken Tackles per Rush', 'tackles', 'Rush attempts', 'rush_att', 'rush_broken_tackles'],
    ['rush_yac_pct', 'Rushing Yards After Contact Share', '%', 'Total rushing yards', 'rush_yds', 'rush_yac'],
    ['rush_explosive_rate', '20+ Yard Rush Rate', '%', 'Rush attempts', 'rush_att', 'rush_20plus'],
    ['drop_rate', 'Receiving Drop Rate', '%', 'Catches plus drops for players with at least five combined'],
    ['rec_yac_pct', 'Receiving Yards After Catch Share', '%', 'Receiving yards', 'rec_yds', 'rec_yac'],
    ['rec_yds_per_catch', 'Receiving Yards per Catch', 'yards', 'Catches', 'rec_catches'],
    ['off_yds_per_game', 'Offensive Yards per Game (Player Totals)', 'yards', 'Eligible games', 'performance_games'],
    ['pass_rush_ratio', 'Pass Attempts per Rush Attempt', 'attempts', 'Rush attempts', 'rush_att', 'pass_att'],
    ['punt_avg', 'Average Punt Yards', 'yards', 'Punts', 'punts'],
    ['punt_net_avg', 'Average Net Punt Yards', 'yards', 'Punts', 'punts'],
    ['punts_in_20_pct', 'Punts Inside the 20', '%', 'Punts', 'punts', 'punts_in_20'],
    ['fg_pct', 'Field Goal Rate', '%', 'Field goal attempts', 'fg_att', 'fg_made'],
    ['fg_50plus_pct', '50+ Yard Field Goal Rate', '%', 'Field goal attempts from 50 yards or longer', 'fg_50plus_att', 'fg_50plus_made'],
    ['xp_pct', 'Extra Point Rate', '%', 'Extra point attempts', 'xp_att', 'xp_made'],
    ['def_ints', 'Defensive Interceptions (Total)', 'interceptions', 'Season-to-date total'],
    ['pass_ints', 'Interceptions Thrown (Total)', 'interceptions', 'Season-to-date total'],
    ['pass_att_per_game', 'Pass Attempts per Game', 'attempts', 'Eligible games', 'performance_games'],
    ['rush_att_per_game', 'Rush Attempts per Game', 'attempts', 'Eligible games', 'performance_games'],
    ['total_off_tds', 'Offensive Touchdowns (Total)', 'touchdowns', 'Season-to-date total'],
    ['rec_catches', 'Catches (Total)', 'catches', 'Season-to-date total'],
    ['def_forced_fum', 'Forced Fumbles (Total)', 'fumbles', 'Season-to-date total'],
    ['def_fum_rec', 'Fumble Recoveries (Total)', 'recoveries', 'Season-to-date total'],
    ['def_deflections', 'Pass Deflections (Total)', 'deflections', 'Season-to-date total'],
    ['rush_broken_tackles', 'Broken Tackles on Rushes (Total)', 'tackles', 'Season-to-date total'],
    ['rush_tds', 'Rushing Touchdowns (Total)', 'touchdowns', 'Season-to-date total'],
    ['def_tackles', 'Defensive Tackles (Total)', 'tackles', 'Season-to-date total'],
    ['def_sacks', 'Defensive Sacks (Total)', 'sacks', 'Season-to-date total'],
    ['total_turnovers', 'Giveaways (Total)', 'turnovers', 'Season-to-date total'],
    ['total_takeaways', 'Takeaways (Total)', 'turnovers', 'Season-to-date total'],
  ]);
  define('stint', [
    ['rush_20plus', '20+ Yard Rushes (Total)', 'rushes', 'Season-to-date total from the 20+ yard rush counter'],
    ['explosive_plays_per_game', '20+ Yard Rushes per Game', 'rushes', 'Eligible games. Uses the 20+ yard rush counter.', 'performance_games', 'rush_20plus'],
  ]);
  define('usage', [
    ['wr_target_share', 'WR Catch Share', '%', 'All team catches', 'rec_catches'],
    ['te_target_share', 'TE Catch Share', '%', 'All team catches', 'rec_catches'],
    ['rb_target_share', 'HB/FB Catch Share', '%', 'All team catches', 'rec_catches'],
    ['wr1_share', 'Catch Leader Share', '%', 'All team catches. Leader needs at least five catches at any position.', 'rec_catches', 'wr1_catches'],
    ['top3_share', 'Top Three Catch Share', '%', 'All team catches. Each displayed leader needs at least five catches.', 'rec_catches'],
    ['pass_concentration', 'Catch Concentration (HHI)', 'index', 'Sum of squared catch shares × 10,000. Players need at least five catches.', 'rec_catches'],
    ['rush_concentration', 'Rush Concentration (HHI)', 'index', 'Sum of squared rush shares × 10,000. Players need at least ten attempts.', 'rush_att'],
    ['rb1_share', 'Rush Leader Share', '%', 'All team rush attempts. Leader needs at least ten attempts at any position.', 'rush_att', 'rb1_rushes'],
    ['rb2_share', 'Second Rush Leader Share', '%', 'All team rush attempts. Player needs at least ten attempts.', 'rush_att', 'rb2_rushes'],
  ]);
  define('rank', [
    ['winPct', 'Performance Win %', 'fraction', 'Eligible games. A tie counts as half a win.', 'performance_games'],
    ['offTotalYdsPg', 'Offensive Yards per Game', 'yards', 'Eligible games', 'performance_games', 'offTotalYds'],
    ['defTotalYdsPg', 'Yards Allowed per Game', 'yards', 'Eligible games', 'performance_games', 'defTotalYds'],
    ['ptsForPg', 'Points Scored per Game', 'points', 'Eligible games', 'performance_games', 'ptsFor'],
    ['ptsAgainstPg', 'Points Allowed per Game', 'points', 'Eligible games', 'performance_games', 'ptsAgainst'],
    ['netPtsPg', 'Point Differential per Game', 'points', 'Eligible games', 'performance_games', 'netPts'],
    ['tODiffPerGame', 'Turnover Differential per Game', 'turnovers', 'Eligible games', 'performance_games', 'tODiff'],
    ['tODiff', 'Turnover Differential (Total)', 'turnovers', 'Season-to-date takeaways minus giveaways'],
    ['pythExpWinPct', 'Expected Win % from Points', 'fraction', 'Points scored raised to 2.37, divided by the sum of points scored and allowed each raised to 2.37.', 'totalPoints'],
    ['pythOverUnder', 'Actual Minus Expected Win %', 'percentage points', 'Difference between performance win % and the scoring-based estimate.', 'totalPoints'],
    ['ptsPer100Yds', 'Points per 100 Offensive Yards', 'points', 'Total offensive yards', 'offTotalYds', 'ptsFor'],
    ['passShare', 'Passing Share of Offensive Yards', 'fraction', 'Total offensive yards', 'offTotalYds', 'offPassYds'],
    ['teamStrengthIndex', 'Scoring Strength Index', 'index', 'Sum of standardized points scored and inverted points allowed per game.', 'performance_games'],
    ['offTotalYds', 'Offensive Yards (Total)', 'yards', 'Season-to-date total'],
    ['ptsFor', 'Points Scored (Total)', 'points', 'Season-to-date total'],
    ['offYdsPerPt', 'Offensive Yards per Point', 'yards', 'Points scored', 'ptsFor', 'offTotalYds'],
    ['defYdsPerPt', 'Yards Allowed per Point Allowed', 'yards', 'Points allowed', 'ptsAgainst', 'defTotalYds'],
    ['passRushRatio', 'Passing Yards per Rushing Yard', 'yards', 'Rushing yards', 'offRushYds', 'offPassYds'],
    ['rankVolatility', 'Week-to-Week Rank Volatility', 'rank positions', 'Standard deviation of weekly overall rankings'],
    ['homeWinPct', 'Home Win % (Decisions)', 'fraction', 'Home wins plus losses. Ties are left out.', 'homeDecisions'],
    ['awayWinPct', 'Away Win % (Decisions)', 'fraction', 'Away wins plus losses. Ties are left out.', 'awayDecisions'],
    ['offTotalYdsRank', 'Offensive Yardage Rank', 'rank', 'League rank in offensive yards per game'],
    ['offPassYdsRank', 'Passing Yardage Rank', 'rank', 'League rank in passing yards per game'],
    ['offRushYdsRank', 'Rushing Yardage Rank', 'rank', 'League rank in rushing yards per game'],
    ['defTotalYdsRank', 'Yards Allowed Rank', 'rank', 'League rank in yards allowed per game'],
    ['defPassYdsRank', 'Passing Yards Allowed Rank', 'rank', 'League rank in passing yards allowed per game'],
    ['defRushYdsRank', 'Rushing Yards Allowed Rank', 'rank', 'League rank in rushing yards allowed per game'],
    ['ptsForRank', 'Points Scored Rank', 'rank', 'League rank in points scored per game'],
    ['combinedRank', 'Combined Yardage Rank', 'rank', 'Average of offensive yardage rank and yards allowed rank'],
    ['win_rank', 'Performance Win % Rank', 'rank', 'League rank among teams with an eligible record'],
    ['off_yds_rank', 'Offensive Yards per Game Rank', 'rank', 'League rank among teams with eligible offensive yards per game'],
    ['yds_per_play_rank', 'Yards per Offensive Play Rank', 'rank', 'League rank among teams with eligible yards per play'],
    ['qb_rating_rank', 'Passer Rating Rank', 'rank', 'League rank among teams with a passer rating'],
    ['turnover_diff_rank', 'Turnover Differential Rank', 'rank', 'League rank among teams with eligible turnover data'],
  ]);
  define('elo', [
    ['elo', 'ELO Rating', 'rating', 'League ELO reference at the declared source week'],
    ['elo_rank', 'ELO Rank', 'rank', 'League rank among rated teams'],
  ], 'External, unadjusted rating');
  define('sos', [
    ['ranked_sos_avg', 'Remaining Schedule Strength (Average)', 'strength', 'Remaining eligible games', 'remaining_games'],
    ['past_ranked_sos_avg', 'Completed Schedule Strength (Average)', 'strength', 'Completed eligible games', 'performance_games'],
    ['total_ranked_sos', 'Season Schedule Strength (Sum)', 'strength', 'Sum of completed and remaining opponent strengths'],
    ['remaining_sos', 'Remaining Schedule Strength (Average)', 'strength', 'Remaining eligible games', 'remaining_games'],
  ]);
  define('playoffs', [['playoff_probability', 'Estimated Playoff Probability', '%', 'Simulated seasons']], 'Official results included');
  define('roster', [
    ['overall_score', 'Overall Roster Score', 'score', 'Composite roster score'],
    ['offense_score', 'Offense Score', 'score', 'Mean of passing and rushing roster scores'],
    ['defense_score', 'Defense Score', 'score', 'Mean of coverage, pass rush, and run defense roster scores'],
    ['off_pass_score', 'Passing Offense Score', 'score', 'Passing unit roster score'],
    ['off_run_score', 'Rushing Offense Score', 'score', 'Rushing unit roster score'],
    ['def_cover_score', 'Coverage Score', 'score', 'Coverage unit roster score'],
    ['def_pass_rush_score', 'Pass Rush Score', 'score', 'Pass rush unit roster score'],
    ['def_run_score', 'Run Defense Score', 'score', 'Run defense unit roster score'],
  ], 'Independent of game results');

  function missingReason(row, key) {
    const stat = definitions[key];
    const current = number(row[key]);
    const count = number(row[stat?.countKey]);
    if (stat?.countKey && count === 0) {
      if (key === 'fg_50plus_pct') return 'No 50+ yard field goal attempts (0 attempts).';
      return `No observations for the denominator (${stat.denominator.toLowerCase()}).`;
    }
    if (stat?.countKey && count === null) return 'Denominator unavailable.';
    if (key === 'wr1_share' && !row.wr1_name) return 'No player reached five catches.';
    if (key === 'rb1_share' && !row.rb1_name) return 'No player reached ten rush attempts.';
    if (key === 'rb2_share' && !row.rb2_name) return 'Fewer than two players reached ten rush attempts.';
    if (current === null || (stat?.unit === 'rank' && current === 0)) return 'Value unavailable.';
    if (stat?.forceWin === 'Excluded' && number(row.performance_games) === 0) return 'No eligible games.';
    return null;
  }

  function value(row, key) {
    return missingReason(row, key) ? null : number(row[key]);
  }

  function format(key, raw) {
    const numeric = number(raw);
    if (numeric === null) return 'Unavailable';
    const unit = definitions[key]?.unit;
    if (unit === '%') return `${formats['%'].format(numeric)}%`;
    if (unit === 'percentage points') return `${formats.decimal.format(numeric * 100)} pp`;
    if (unit === 'rank') return `#${formats.rank.format(numeric)}`;
    return (formats[unit] || formats.decimal).format(numeric);
  }

  function catchLeader(row, rawTotal) {
    const total = number(rawTotal);
    const catches = number(row.wr1_catches);
    if (!total) return total === 0 ? 'No team catches' : 'Catch totals unavailable';
    if (!row.wr1_name || catches === null) return 'No player reached five catches';
    const player = [row.wr1_position, row.wr1_name].filter(Boolean).join(' ');
    return `${player} · ${catches} of ${total} catches`;
  }

  globalThis.MegaMetrics = { definitions, number, value, missingReason, format, catchLeader };
})();
