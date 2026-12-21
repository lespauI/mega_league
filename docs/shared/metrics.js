/* Definitions for the statistics used by the league's charts and matchup view. */
(() => {
  const sources = {
    team: 'Статистика команд по сверенным выгрузкам NeonSportz',
    stint: 'Статистика игроков NeonSportz по командам с учётом обменов',
    rank: 'Рейтинг команд по игровым показателям',
    usage: 'Статистика игроков NeonSportz по командам с учётом обменов',
    sos: 'Сложность календаря по рейтингу команд',
    roster: 'Оценки состава по рейтингам игроков NeonSportz',
    elo: 'Снимок рейтинга ELO на указанную неделю',
    playoffs: 'Симуляция плей-офф',
  };
  const formats = {
    'fraction': new Intl.NumberFormat('ru', { style: 'percent', maximumFractionDigits: 2 }),
    '%': new Intl.NumberFormat('ru', { maximumFractionDigits: 2 }),
    'rank': new Intl.NumberFormat('ru', { maximumFractionDigits: 1 }),
    'decimal': new Intl.NumberFormat('ru', { maximumFractionDigits: 3 }),
  };
  function number(value) {
    if (typeof value !== 'number' && (typeof value !== 'string' || value.trim() === '')) return null;
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  const unitLabels = {
    fraction: '%',
    '%': '%',
    yards: 'ярды',
    rating: 'рейтинг',
    turnovers: 'потери',
    touchdowns: 'тачдауны',
    sacks: 'sacks',
    interceptions: 'перехваты',
    punts: 'punts',
    tackles: 'tackles',
    attempts: 'попытки',
    catches: 'приёмы',
    fumbles: 'fumbles',
    recoveries: 'recoveries',
    deflections: 'сбитые пасы',
    rushes: 'выносы',
    index: 'индекс',
    points: 'очки',
    'percentage points': 'п. п.',
    'rank positions': 'позиции в рейтинге',
    rank: 'место',
    strength: 'сложность',
    score: 'оценка',
  };
  const forceWinLabels = {
    Excluded: 'исключены',
    'External, unadjusted rating': 'внешний рейтинг без корректировки',
    'Official results included': 'официальные результаты учитываются',
    'Independent of game results': 'оценка не зависит от результатов игр',
  };
  // +1: higher is favorable, -1: lower is favorable, 0: descriptive only.
  // Unclassified metrics stay neutral until their interpretation is established.
  const higher = new Set([
    'win_pct', 'winPct', 'awayWinPct', 'pythOverUnder', 'ptsForPg', 'ptsFor', 'defYdsPerPt',
    'pass_yds_per_att', 'rush_yds_per_att', 'qb_rating', 'turnover_diff', 'td_per_play',
    'yds_per_play', 'def_sacks_per_game', 'def_ints_per_game', 'explosive_plays_per_game',
    'rush_broken_tackle_rate', 'pass_comp_pct', 'pass_td_pct', 'rush_td_pct', 'off_yds_per_game',
    'punt_avg', 'punt_net_avg', 'punts_in_20_pct', 'fg_pct', 'fg_50plus_pct', 'xp_pct',
    'rec_yds_per_catch', 'rush_explosive_rate', 'def_fum_rec', 'def_ints', 'rush_tds',
    'def_sacks', 'total_takeaways', 'elo',
  ]);
  const lower = new Set([
    'ptsAgainstPg', 'pass_int_pct', 'sack_rate', 'pass_ints_per_game', 'pass_ints',
    'sacks_allowed_per_game', 'punts_per_game', 'drop_rate', 'total_turnovers',
  ]);
  function trendDirection(key, unit) {
    if (unit === 'rank' || unit === 'strength' || lower.has(key)) return -1;
    if (unit === 'score' || higher.has(key)) return 1;
    return 0;
  }

  const definitions = {};
  function define(source, entries, forceWin = 'Excluded') {
    for (const [key, label, unit, denominator, countKey, numeratorKey] of entries) {
      definitions[key] = {
        label, unit, denominator, countKey, numeratorKey,
        direction: trendDirection(key, unit),
        unitLabel: unitLabels[unit],
        forceWinLabel: forceWinLabels[forceWin],
        source: sources[source],
        forceWin,
        missing: 'Показатель выводится при наличии данных.',
      };
    }
  }

  define('team', [
    ['win_pct', 'Процент побед в учтённых играх', 'fraction', 'Учтённые игры. Ничья считается за половину победы.', 'performance_games'],
    ['pass_yds_per_att', 'Ярды пасом за попытку', 'yards', 'Попытки паса', 'pass_att'],
    ['rush_yds_per_att', 'Ярды за вынос', 'yards', 'Попытки выноса', 'rush_att'],
    ['qb_rating', 'Средний Passer Rating', 'rating', 'Средний Passer Rating игроков с 20 и более попытками паса.'],
    ['pass_int_pct', 'Доля перехваченных пасов', '%', 'Попытки паса', 'pass_att', 'pass_ints'],
    ['sack_rate', 'Доля пропущенных sack', '%', 'Сумма попыток паса и пропущенных sacks', 'dropbacks', 'pass_sacks'],
    ['turnover_diff', 'Баланс потерь по статистике игроков', 'turnovers', 'Отборы мяча за сезон минус потери'],
    ['td_per_play', 'Тачдауны за розыгрыш в нападении', 'touchdowns', 'Сумма попыток паса и выноса', 'total_off_plays'],
    ['yds_per_play', 'Ярды за розыгрыш в нападении', 'yards', 'Сумма попыток паса и выноса', 'total_off_plays'],
    ['def_sacks_per_game', 'Sacks защиты за игру', 'sacks', 'Учтённые игры', 'performance_games'],
    ['def_ints_per_game', 'Перехваты защиты за игру', 'interceptions', 'Учтённые игры', 'performance_games'],
    ['pass_ints_per_game', 'Перехваченные пасы нападения за игру', 'interceptions', 'Учтённые игры', 'performance_games'],
    ['sacks_allowed_per_game', 'Пропущенные sacks за игру', 'sacks', 'Учтённые игры', 'performance_games'],
    ['punts_per_game', 'Punts за игру', 'punts', 'Учтённые игры', 'performance_games'],
    ['pass_comp_pct', 'Доля точных пасов', '%', 'Попытки паса', 'pass_att', 'pass_comp'],
    ['pass_td_pct', 'Доля пасов с тачдауном', '%', 'Попытки паса', 'pass_att', 'pass_tds'],
    ['rush_td_pct', 'Доля выносов с тачдауном', '%', 'Попытки выноса', 'rush_att', 'rush_tds'],
    ['rush_broken_tackle_rate', 'Broken tackles за вынос', 'tackles', 'Попытки выноса', 'rush_att', 'rush_broken_tackles'],
    ['rush_yac_pct', 'Доля ярдов после контакта на выносе', '%', 'Все ярды выносом', 'rush_yds', 'rush_yac'],
    ['rush_explosive_rate', 'Доля выносов на 20+ ярдов', '%', 'Попытки выноса', 'rush_att', 'rush_20plus'],
    ['drop_rate', 'Доля drops', '%', 'Сумма приёмов и drops у игроков с пятью и более такими розыгрышами'],
    ['rec_yac_pct', 'Доля ярдов после приёма', '%', 'Все ярды на приёме', 'rec_yds', 'rec_yac'],
    ['rec_yds_per_catch', 'Ярды за приём', 'yards', 'Приёмы', 'rec_catches'],
    ['off_yds_per_game', 'Ярды нападения за игру (по игрокам)', 'yards', 'Учтённые игры', 'performance_games'],
    ['pass_rush_ratio', 'Попытки паса на один вынос', 'attempts', 'Попытки выноса', 'rush_att', 'pass_att'],
    ['punt_avg', 'Средняя дальность punt', 'yards', 'Попытки punt', 'punts'],
    ['punt_net_avg', 'Средняя чистая дальность punt', 'yards', 'Попытки punt', 'punts'],
    ['punts_in_20_pct', 'Доля punts внутри 20 ярдов', '%', 'Попытки punt', 'punts', 'punts_in_20'],
    ['fg_pct', 'Точность field goal', '%', 'Попытки field goal', 'fg_att', 'fg_made'],
    ['fg_50plus_pct', 'Точность field goal с 50+ ярдов', '%', 'Попытки field goal с 50 ярдов и дальше', 'fg_50plus_att', 'fg_50plus_made'],
    ['xp_pct', 'Точность extra point', '%', 'Попытки extra point', 'xp_att', 'xp_made'],
    ['def_ints', 'Перехваты защиты за сезон', 'interceptions', 'Сумма с начала сезона'],
    ['pass_ints', 'Перехваченные пасы нападения за сезон', 'interceptions', 'Сумма с начала сезона'],
    ['pass_att_per_game', 'Попытки паса за игру', 'attempts', 'Учтённые игры', 'performance_games'],
    ['rush_att_per_game', 'Выносы за игру', 'attempts', 'Учтённые игры', 'performance_games'],
    ['total_off_tds', 'Тачдауны нападения за сезон', 'touchdowns', 'Сумма с начала сезона'],
    ['rec_catches', 'Приёмы за сезон', 'catches', 'Сумма с начала сезона'],
    ['def_forced_fum', 'Forced fumbles за сезон', 'fumbles', 'Сумма с начала сезона'],
    ['def_fum_rec', 'Fumble recoveries за сезон', 'recoveries', 'Сумма с начала сезона'],
    ['def_deflections', 'Сбитые пасы за сезон', 'deflections', 'Сумма с начала сезона'],
    ['rush_broken_tackles', 'Broken tackles на выносе за сезон', 'tackles', 'Сумма с начала сезона'],
    ['rush_tds', 'Тачдауны на выносе за сезон', 'touchdowns', 'Сумма с начала сезона'],
    ['def_tackles', 'Tackles защиты за сезон', 'tackles', 'Сумма с начала сезона'],
    ['def_sacks', 'Sacks защиты за сезон', 'sacks', 'Сумма с начала сезона'],
    ['total_turnovers', 'Потери мяча за сезон', 'turnovers', 'Сумма с начала сезона'],
    ['total_takeaways', 'Отборы мяча за сезон', 'turnovers', 'Сумма с начала сезона'],
  ]);
  define('stint', [
    ['rush_20plus', 'Выносы на 20+ ярдов за сезон', 'rushes', 'Сумма с начала сезона по счётчику выносов на 20+ ярдов'],
    ['explosive_plays_per_game', 'Выносы на 20+ ярдов за игру', 'rushes', 'Учтённые игры. Источник — счётчик выносов на 20+ ярдов.', 'performance_games', 'rush_20plus'],
  ]);
  define('usage', [
    ['wr_target_share', 'Доля приёмов WR', '%', 'Все приёмы команды', 'rec_catches'],
    ['te_target_share', 'Доля приёмов TE', '%', 'Все приёмы команды', 'rec_catches'],
    ['rb_target_share', 'Доля приёмов HB/FB', '%', 'Все приёмы команды', 'rec_catches'],
    ['wr1_share', 'Доля приёмов лидера', '%', 'Все приёмы команды. Лидер должен набрать минимум пять приёмов на любой позиции.', 'rec_catches', 'wr1_catches'],
    ['top3_share', 'Доля приёмов трёх лидеров', '%', 'Все приёмы команды. Каждый лидер должен набрать минимум пять приёмов.', 'rec_catches'],
    ['pass_concentration', 'Концентрация приёмов (HHI)', 'index', 'Сумма квадратов долей приёмов × 10 000. Учитываются игроки с пятью и более приёмами.', 'rec_catches'],
    ['rush_concentration', 'Концентрация выносов (HHI)', 'index', 'Сумма квадратов долей выносов × 10 000. Учитываются игроки с десятью и более попытками.', 'rush_att'],
    ['rb1_share', 'Доля выносов лидера', '%', 'Все попытки выноса команды. Лидер должен набрать минимум десять попыток на любой позиции.', 'rush_att', 'rb1_rushes'],
    ['rb2_share', 'Доля выносов второго игрока', '%', 'Все попытки выноса команды. У игрока должно быть минимум десять попыток.', 'rush_att', 'rb2_rushes'],
  ]);
  define('rank', [
    ['winPct', 'Процент побед в учтённых играх', 'fraction', 'Учтённые игры. Ничья считается за половину победы.', 'performance_games'],
    ['offTotalYdsPg', 'Ярды нападения за игру', 'yards', 'Учтённые игры', 'performance_games', 'offTotalYds'],
    ['defTotalYdsPg', 'Пропущенные ярды за игру', 'yards', 'Учтённые игры', 'performance_games', 'defTotalYds'],
    ['ptsForPg', 'Набранные очки за игру', 'points', 'Учтённые игры', 'performance_games', 'ptsFor'],
    ['ptsAgainstPg', 'Пропущенные очки за игру', 'points', 'Учтённые игры', 'performance_games', 'ptsAgainst'],
    ['netPtsPg', 'Разница очков за игру', 'points', 'Учтённые игры', 'performance_games', 'netPts'],
    ['tODiffPerGame', 'Баланс потерь за игру', 'turnovers', 'Учтённые игры', 'performance_games', 'tODiff'],
    ['tODiff', 'Баланс потерь по командным протоколам', 'turnovers', 'Отборы мяча за сезон минус потери'],
    ['pythExpWinPct', 'Ожидаемый процент побед по очкам', 'fraction', 'Набранные очки в степени 2,37 делятся на сумму набранных и пропущенных очков, каждое из которых возводится в степень 2,37.', 'totalPoints'],
    ['pythOverUnder', 'Отклонение от ожидаемого процента побед', 'percentage points', 'Фактический процент побед в учтённых играх минус ожидаемый по очкам.', 'totalPoints'],
    ['ptsPer100Yds', 'Очки на 100 ярдов нападения', 'points', 'Все ярды нападения', 'offTotalYds', 'ptsFor'],
    ['passShare', 'Доля пасовых ярдов в нападении', 'fraction', 'Все ярды нападения', 'offTotalYds', 'offPassYds'],
    ['teamStrengthIndex', 'Индекс результативности', 'index', 'Сумма стандартизированных показателей набранных и пропущенных очков за игру с обратным знаком для пропущенных.', 'performance_games'],
    ['offTotalYds', 'Ярды нападения за сезон', 'yards', 'Сумма с начала сезона'],
    ['ptsFor', 'Набранные очки за сезон', 'points', 'Сумма с начала сезона'],
    ['offYdsPerPt', 'Ярды нападения на набранное очко', 'yards', 'Набранные очки', 'ptsFor', 'offTotalYds'],
    ['defYdsPerPt', 'Пропущенные ярды на пропущенное очко', 'yards', 'Пропущенные очки', 'ptsAgainst', 'defTotalYds'],
    ['passRushRatio', 'Ярды пасом на ярд выносом', 'yards', 'Ярды выносом', 'offRushYds', 'offPassYds'],
    ['rankVolatility', 'Изменчивость места по неделям', 'rank positions', 'Стандартное отклонение места в общем рейтинге по неделям'],
    ['homeWinPct', 'Процент побед дома среди игр с победителем', 'fraction', 'Сумма домашних побед и поражений. Ничьи исключаются.', 'homeDecisions'],
    ['awayWinPct', 'Процент побед в гостях среди игр с победителем', 'fraction', 'Сумма гостевых побед и поражений. Ничьи исключаются.', 'awayDecisions'],
    ['offTotalYdsRank', 'Место по ярдам нападения', 'rank', 'Место в лиге по ярдам нападения за игру'],
    ['offPassYdsRank', 'Место по ярдам пасом', 'rank', 'Место в лиге по ярдам пасом за игру'],
    ['offRushYdsRank', 'Место по ярдам выносом', 'rank', 'Место в лиге по ярдам выносом за игру'],
    ['defTotalYdsRank', 'Место по пропущенным ярдам', 'rank', 'Место в лиге по пропущенным ярдам за игру'],
    ['defPassYdsRank', 'Место по пропущенным ярдам пасом', 'rank', 'Место в лиге по пропущенным ярдам пасом за игру'],
    ['defRushYdsRank', 'Место по пропущенным ярдам выносом', 'rank', 'Место в лиге по пропущенным ярдам выносом за игру'],
    ['ptsForRank', 'Место по набранным очкам', 'rank', 'Место в лиге по набранным очкам за игру'],
    ['combinedRank', 'Среднее место по ярдам нападения и защиты', 'rank', 'Среднее места по набранным и места по пропущенным ярдам'],
    ['win_rank', 'Место по проценту побед в учтённых играх', 'rank', 'Место среди команд с учтёнными результатами'],
    ['off_yds_rank', 'Место по ярдам нападения за игру', 'rank', 'Место среди команд с данными по ярдам нападения за игру'],
    ['yds_per_play_rank', 'Место по ярдам за розыгрыш в нападении', 'rank', 'Место среди команд с данными по ярдам за розыгрыш'],
    ['qb_rating_rank', 'Место по Passer Rating', 'rank', 'Место среди команд с доступным Passer Rating'],
    ['turnover_diff_rank', 'Место по балансу потерь', 'rank', 'Место среди команд с данными о потерях и отборах'],
  ]);
  define('elo', [
    ['elo', 'Рейтинг ELO', 'rating', 'Значение ELO на указанную неделю'],
    ['elo_rank', 'Место по ELO', 'rank', 'Место среди команд с рейтингом ELO'],
  ], 'External, unadjusted rating');
  define('sos', [
    ['ranked_sos_avg', 'Средняя сложность оставшегося календаря', 'strength', 'Оставшиеся учтённые матчи', 'remaining_games'],
    ['past_ranked_sos_avg', 'Средняя сложность сыгранных матчей', 'strength', 'Сыгранные учтённые матчи', 'performance_games'],
    ['total_ranked_sos', 'Суммарная сложность календаря', 'strength', 'Сумма рейтингов соперников в сыгранных и оставшихся матчах'],
    ['remaining_sos', 'Средняя сложность оставшегося календаря', 'strength', 'Оставшиеся учтённые матчи', 'remaining_games'],
  ]);
  define('playoffs', [['playoff_probability', 'Расчётная вероятность выхода в плей-офф', '%', 'Симуляции сезона']], 'Official results included');
  define('roster', [
    ['overall_score', 'Общая оценка состава', 'score', 'Сводная оценка состава'],
    ['offense_score', 'Оценка нападения', 'score', 'Среднее оценок пасового и выносного нападения'],
    ['defense_score', 'Оценка защиты', 'score', 'Среднее оценок coverage, pass rush и защиты против выноса'],
    ['off_pass_score', 'Оценка пасового нападения', 'score', 'Оценка игроков пасового нападения'],
    ['off_run_score', 'Оценка выносного нападения', 'score', 'Оценка игроков выносного нападения'],
    ['def_cover_score', 'Оценка coverage', 'score', 'Оценка игроков coverage'],
    ['def_pass_rush_score', 'Оценка pass rush', 'score', 'Оценка игроков pass rush'],
    ['def_run_score', 'Оценка защиты против выноса', 'score', 'Оценка игроков защиты против выноса'],
  ], 'Independent of game results');

  function missingReason(row, key) {
    const stat = definitions[key];
    const current = number(row[key]);
    const count = number(row[stat?.countKey]);
    if (stat?.countKey && count === 0) {
      if (key === 'fg_50plus_pct') return 'Нет попыток field goal с 50+ ярдов (0 попыток).';
      return 'Знаменатель равен нулю.';
    }
    if (stat?.countKey && count === null) return 'Нет данных для знаменателя.';
    if (key === 'wr1_share' && !row.wr1_name) return 'Никто не набрал пяти приёмов.';
    if (key === 'rb1_share' && !row.rb1_name) return 'Никто не набрал десяти попыток выноса.';
    if (key === 'rb2_share' && !row.rb2_name) return 'Десять попыток выноса набрали меньше двух игроков.';
    if (current === null || (stat?.unit === 'rank' && current === 0)) return 'Нет данных.';
    if (stat?.forceWin === 'Excluded' && number(row.performance_games) === 0) return 'Нет учтённых игр.';
    return null;
  }

  function value(row, key) {
    return missingReason(row, key) ? null : number(row[key]);
  }

  function format(key, raw) {
    const numeric = number(raw);
    if (numeric === null) return 'Нет данных';
    const unit = definitions[key]?.unit;
    if (unit === '%') return `${formats['%'].format(numeric)}%`;
    if (unit === 'percentage points') return `${formats.decimal.format(numeric * 100)} п. п.`;
    if (unit === 'rank') return `№${formats.rank.format(numeric)}`;
    return (formats[unit] || formats.decimal).format(numeric);
  }

  function catchLeader(row, rawTotal) {
    const total = number(rawTotal);
    const catches = number(row.wr1_catches);
    if (!total) return total === 0 ? 'У команды нет приёмов' : 'Нет данных о приёмах';
    if (!row.wr1_name || catches === null) return 'Никто не набрал пяти приёмов';
    const player = [row.wr1_position, row.wr1_name].filter(Boolean).join(' ');
    return `${player} · ${catches} из ${total} приёмов`;
  }

  function linearFit(points, direction) {
    if (points.length < 2) return { reason: 'Для линии тренда нужны данные минимум двух команд.' };
    const xConstant = points.every(point => point.x === points[0].x);
    const yConstant = points.every(point => point.y === points[0].y);
    if (xConstant && yConstant) return { reason: 'По обеим осям все значения одинаковы.' };
    if (xConstant || yConstant) return { reason: `По оси ${xConstant ? 'X' : 'Y'} все значения одинаковы.` };
    const meanX = d3.mean(points, point => point.x);
    const meanY = d3.mean(points, point => point.y);
    let xx = 0, yy = 0, xy = 0;
    for (const {x, y} of points) {
      const dx = x - meanX;
      const dy = y - meanY;
      xx += dx * dx;
      yy += dy * dy;
      xy += dx * dy;
    }
    const predict = x => meanY + (xy / xx) * (x - meanX);
    // Compare original metric values. Screen coordinates may be inverted.
    function outcome(x, y) {
      const expected = predict(x);
      const delta = y - expected;
      if (!direction || Math.abs(delta) <= 1e-10 * Math.max(1, Math.abs(y), Math.abs(expected))) return null;
      return delta * direction > 0 ? 'favorable' : 'unfavorable';
    }
    return {
      r2: Math.min(1, xy * xy / (xx * yy)),
      predict, outcome,
    };
  }

  globalThis.MegaMetrics = { linearFit, definitions, number, value, missingReason, format, catchLeader };
})();
