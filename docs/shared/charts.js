/* Shared responsive scatter plot for team comparisons. */
(() => {
  const { definitions, value, number, missingReason, format } = MegaMetrics;
  const observed = new WeakMap();
  const resizeObserver = new ResizeObserver(entries => {
    for (const entry of entries) observed.get(entry.target)?.(Math.floor(entry.contentRect.width));
  });
  let active;
  let tip;

  function closeTooltip() {
    active?.removeAttribute('aria-describedby');
    active = null;
    if (tip) tip.hidden = true;
  }

  function showTooltip(target, lines) {
    closeTooltip();
    if (!tip) {
      tip = document.createElement('div');
      tip.id = 'chart-tooltip';
      tip.setAttribute('role', 'tooltip');
      document.body.append(tip);
    }
    active = target;
    tip.replaceChildren(...lines.map((line, index) => {
      const element = document.createElement(index ? 'div' : 'strong');
      element.textContent = line;
      return element;
    }));
    tip.hidden = false;
    target.setAttribute('aria-describedby', tip.id);
    positionTooltip();
  }

  function positionTooltip() {
    if (!active) return;
    const anchor = active.getBoundingClientRect();
    if (anchor.top >= innerHeight || anchor.bottom <= 0) {
      closeTooltip();
      return;
    }
    const box = tip.getBoundingClientRect();
    const left = Math.max(8, Math.min(anchor.left, innerWidth - box.width - 8));
    const above = anchor.top - box.height - 8;
    const top = above >= 8 ? above : Math.min(anchor.bottom + 8, innerHeight - box.height - 8);
    tip.style.left = `${left}px`;
    tip.style.top = `${Math.max(8, top)}px`;
  }

  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeTooltip(); });
  document.addEventListener('pointerdown', event => {
    if (!event.target.closest('.chart-point')) closeTooltip();
  });
  window.addEventListener('scroll', () => {
    if (active && active === document.activeElement) positionTooltip();
    else closeTooltip();
  }, true);
  window.addEventListener('resize', closeTooltip);

  function linearFit(points) {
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
    return {
      r2: Math.min(1, xy * xy / (xx * yy)),
      predict: x => meanY + (xy / xx) * (x - meanX),
    };
  }

  function clear(holder) {
    if (holder.node().contains(active)) closeTooltip();
    for (const area of holder.node().querySelectorAll('.chart-area')) resizeObserver.unobserve(area);
    holder.selectAll('*').remove();
  }

  function metricLine(row, key, tableValue) {
    const { label, countKey, numeratorKey } = definitions[key];
    const count = number(row[countKey]);
    const numerator = number(row[numeratorKey]);
    const sample = count === null || countKey === 'performance_games'
      ? ''
      : numerator === null ? ` (выборка: ${format('', count)})`
      : ` (${format('', numerator)} из ${format('', count)})`;
    return `${label}: ${format(key, tableValue)}${sample}`;
  }

  function addHelp(panel, xKey, yKey) {
    const help = panel.append('details').attr('class', 'chart-help');
    help.append('summary').text('Как считаются показатели');
    const list = help.append('dl');
    for (const [axis, key] of [['X', xKey], ['Y', yKey]]) {
      const { label, unitLabel, denominator, source, forceWinLabel } = definitions[key];
      list.append('dt').text(`${axis} · ${label}`);
      list.append('dd').text(`${unitLabel} · ${denominator} · ${source} · Force Wins: ${forceWinLabel}.`);
    }
  }

  function drawScatter(holder, rows, { xKey, yKey, title, inverted, extra, period }) {
    const xLabel = definitions[xKey].label;
    const yLabel = definitions[yKey].label;
    const points = rows.map(row => ({row, x: value(row, xKey), y: value(row, yKey)}));
    const data = points.filter(({x, y}) => x !== null && y !== null);
    const trend = linearFit(data);
    const panel = holder.append('details').attr('class', 'panel').property('open', true);
    const summary = panel.append('summary');
    summary.append('span').text(title || `${xLabel} vs ${yLabel}`);
    summary.append('span').attr('class', 'chart-sample').text(`Команд на графике: ${data.length} из ${rows.length}`);
    if (trend.r2 !== undefined) summary.append('span').attr('class', 'correlation-badge').text(`R² = ${trend.r2.toFixed(3)}`);

    const wrap = panel.append('div').attr('class', 'chart-wrap');
    if (period) wrap.append('p').attr('class', 'chart-note').text(period);
    if (trend.reason) wrap.append('p').attr('class', 'chart-note').text(trend.reason);

    if (data.length) {
      // HTML axis titles wrap independently of the responsive SVG.
      wrap.append('p').attr('class', 'chart-axis-name').text(`Y · ${yLabel}`);
      const area = wrap.append('div').attr('class', 'chart-area').node();
      wrap.append('p').attr('class', 'chart-axis-name chart-x-name').text(`X · ${xLabel}`);
      const legend = wrap.append('p').attr('class', 'chart-note')
        .text(`Пунктиром показаны средние значения.${trend.predict ? ' Выше сплошной линии тренда — голубой фон, ниже — красный.' : ''}`);
      legend.append('span').text(' Наведите курсор, выберите команду клавишей Tab или коснитесь логотипа.');
      let previousWidth;
      const draw = width => {
        if (width <= 0 || width === previousWidth) return;
        previousWidth = width;
        const focused = document.activeElement;
        const focusedTeam = area.contains(focused) ? focused.dataset.team : null;
        if (area.contains(active)) closeTooltip();
        d3.select(area).selectAll('*').remove();
        drawPlot(area, width, data, { xKey, yKey, xLabel, yLabel, inverted, extra, trend });
        if (focusedTeam) area.querySelector(`[data-team="${CSS.escape(focusedTeam)}"]`)?.focus({ preventScroll: true });
      };
      observed.set(area, draw);
      resizeObserver.observe(area);
      panel.on('toggle', function() {
        if (!this.open && this.contains(active)) closeTooltip();
        // Render after the browser gives newly opened content its width.
        if (this.open && !area.firstChild) draw(area.clientWidth);
      });
    } else {
      wrap.append('p').attr('class', 'chart-note').text('Ни у одной команды нет обоих показателей для сравнения.');
    }

    const excluded = points.filter(({x, y}) => x === null || y === null);
    if (excluded.length) {
      const exclusions = wrap.append('details').attr('class', 'chart-help');
      exclusions.append('summary').text(`Нет данных (команд: ${excluded.length})`);
      const list = exclusions.append('ul');
      for (const {row, x, y} of excluded) {
        const reasons = [];
        if (x === null) reasons.push(`${xLabel}: ${missingReason(row, xKey)}`);
        if (y === null) reasons.push(`${yLabel}: ${missingReason(row, yKey)}`);
        list.append('li').text(`${row.team} — ${reasons.join(' ')}`);
      }
    }
    addHelp(wrap, xKey, yKey);
  }

  function drawPlot(area, width, data, { xKey, yKey, xLabel, yLabel, inverted, extra, trend }) {
    const compact = width < 500;
    const height = compact ? 285 : 415;
    const margin = { top: 16, right: compact ? 20 : 32, bottom: 30, left: 60 };
    const w = width - margin.left - margin.right;
    const h = height - margin.top - margin.bottom;
    const svg = d3.select(area).append('svg').attr('width', width).attr('height', height)
      .attr('role', 'group').attr('aria-label', `${xLabel} vs ${yLabel}`);
    const plot = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);
    const xExtent = d3.extent(data, point => point.x);
    const yExtent = d3.extent(data, point => point.y);

    function scale(extent, range, inverse, key) {
      const unit = definitions[key].unit;
      const padding = (extent[1] - extent[0]) * 0.13
        || (unit === 'fraction' ? 0.05 : Math.max(0.1, Math.abs(extent[0]) * 0.05));
      const domain = [extent[0] - padding, extent[1] + padding];
      return d3.scaleLinear().domain(inverse ? domain.reverse() : domain).range(range);
    }

    const x = scale(xExtent, [0, w], inverted === 'x' || inverted === 'both', xKey);
    const y = scale(yExtent, [h, 0], inverted === 'y' || inverted === 'both', yKey);

    function ticks(axisScale, extent, key, count) {
      if (extent[0] === extent[1]) return [extent[0]];
      const values = axisScale.ticks(count);
      if (definitions[key].unit === 'rank') return values.filter(Number.isInteger);
      return values.filter(tick => definitions[key].unit !== 'fraction' || (tick >= 0 && tick <= 1))
        .filter(tick => definitions[key].unit !== '%' || (tick >= 0 && tick <= 100));
    }

    const tickFormat = key => tick => format(key, tick);
    plot.append('g').attr('class', 'chart-axis chart-axis-x').attr('transform', `translate(0,${h})`)
      .call(d3.axisBottom(x).tickValues(ticks(x, xExtent, xKey, compact ? 4 : 9)).tickFormat(tickFormat(xKey)).tickSize(-h).tickPadding(8));
    plot.append('g').attr('class', 'chart-axis chart-axis-y')
      .call(d3.axisLeft(y).tickValues(ticks(y, yExtent, yKey, compact ? 5 : 8)).tickFormat(tickFormat(yKey)).tickSize(-w).tickPadding(7));

    const avgX = x(d3.mean(data, point => point.x));
    const avgY = y(d3.mean(data, point => point.y));
    plot.append('line').attr('class', 'chart-mean').attr('x2', w).attr('y1', avgY).attr('y2', avgY);
    plot.append('line').attr('class', 'chart-mean').attr('x1', avgX).attr('x2', avgX).attr('y2', h);
    if (trend.predict) {
      // Clip the fitted segment when it projects beyond the visible Y domain.
      const id = `chart-fit-${++drawPlot.id}`;
      plot.append('clipPath').attr('id', id).append('rect').attr('width', w).attr('height', h);
      plot.append('line').attr('class', 'chart-fit').attr('clip-path', `url(#${id})`)
        .attr('x1', x(xExtent[0])).attr('x2', x(xExtent[1]))
        .attr('y1', y(trend.predict(xExtent[0]))).attr('y2', y(trend.predict(xExtent[1])));
    }

    const size = compact ? 20 : 27;
    const marks = plot.selectAll('.team').data(data).join('g')
      .attr('class', 'team chart-point').attr('tabindex', 0).attr('role', 'button')
      .attr('data-team', ({row}) => row.team)
      .attr('aria-label', ({row, x, y}) => `${row.team}. ${metricLine(row, xKey, x)}. ${metricLine(row, yKey, y)}.`)
      .attr('transform', point => `translate(${x(point.x)},${y(point.y)})`);

    const reveal = (event, {row, x, y}) => {
      const lines = [row.team, metricLine(row, xKey, x), metricLine(row, yKey, y)];
      const games = number(row.performance_games);
      if (games !== null) lines.push(`Учтено игр: ${games}`);
      if (extra) lines.push(...extra(row));
      showTooltip(event.currentTarget, lines);
    };
    marks.on('pointerenter', (event, point) => {
      if (event.pointerType === 'mouse') reveal(event, point);
    }).on('pointerleave', event => {
      if (active === event.currentTarget && document.activeElement !== active) closeTooltip();
    }).on('focus', reveal).on('blur', event => {
      if (active === event.currentTarget) closeTooltip();
    }).on('click', reveal).on('keydown', (event, point) => {
      if (['Enter', ' '].includes(event.key)) {
        event.preventDefault();
        reveal(event, point);
      }
    });
    marks.attr('data-trend', point => {
      if (!trend.predict) return null;
      // Compare screen positions so inverted axes follow the same visual rule.
      const dy = y(point.y) - y(trend.predict(point.x));
      return Math.abs(dy) < 1e-6 ? null : dy < 0 ? 'above' : 'below';
    });
    marks.append('rect').attr('x', -size / 2 - 2).attr('y', -size / 2 - 2)
      .attr('width', size + 4).attr('height', size + 4).attr('rx', 4);
    marks.filter(point => point.row.logoUrl).append('image').attr('href', point => point.row.logoUrl)
      .attr('x', -size / 2).attr('y', -size / 2).attr('width', size).attr('height', size)
      .on('error', function() {
        const mark = d3.select(this.parentNode);
        d3.select(this).remove();
        mark.append('text').text(({row}) => (row.team_abbrev || row.team).slice(0, 3));
      });
    marks.filter(point => !point.row.logoUrl).append('text')
      .text(({row}) => (row.team_abbrev || row.team).slice(0, 3));
  }
  drawPlot.id = 0;

  async function loadCsv(key) {
    const rows = await MegaData.loadCsv(key, text => d3.csvParse(text, d3.autoType));
    for (const row of rows) {
      row.logoUrl = number(row.logoId) === null ? null : `https://cdn.neonsportz.com/teamlogos/256/${row.logoId}.png`;
      if ([row.pass_att, row.pass_sacks].every(item => number(item) !== null)) row.dropbacks = row.pass_att + row.pass_sacks;
    }
    return rows;
  }

  async function period() {
    const { cycle } = await MegaData.getManifest();
    const week = cycle.completedThroughWeek;
    if (!week) return `${cycle.edition} · Сезон ${cycle.displaySeason} · До первых матчей регулярки`;
    return `${cycle.edition} · Сезон ${cycle.displaySeason} · Регулярный сезон · неделя ${week}`;
  }

  globalThis.MegaCharts = { clear, drawScatter, loadCsv, period };
})();
