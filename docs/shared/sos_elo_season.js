    // This file is a classic script. Capture its URL while currentScript is
    // available so the dynamic module remains anchored under project subpaths.
    const ELO_SOS_MODULE_URL = new URL('./elo_sos.js', document.currentScript.src).href;

    function chartWidth(holder) {
      return Math.max(220, Math.min(1080, holder.node().clientWidth - 16));
    }

    function bindTooltip(marks, describe) {
      const tip = d3.select('body').selectAll('.tooltip').data([0]).join('div')
        .attr('class', 'tooltip').attr('role', 'tooltip').style('display', 'none');
      function show(event, row) {
        const box = event.currentTarget.getBoundingClientRect();
        tip.text(describe(row)).style('display', 'block');
        const rect = tip.node().getBoundingClientRect();
        tip.style('left', Math.max(6, Math.min(box.left, innerWidth - rect.width - 6)) + 'px')
          .style('top', Math.max(6, box.top - rect.height - 8) + 'px');
      }
      const close = () => tip.style('display', 'none');
      marks.attr('tabindex', 0).attr('aria-label', describe)
        .on('mouseenter focus click', show).on('mouseleave blur', close)
        .on('keydown', (event, row) => {
          if (event.key === 'Escape') close();
          if (event.key === 'Enter') show(event, row);
        });
    }

    // Shared helpers
    function fmt3(x) { return d3.format('.3f')(x); }
    function fmt1(x) { return d3.format('.1f')(x); }

    // Simple least-squares regression y = m*x + b
    function regression(points) {
      let n = 0, sx = 0, sy = 0, sxy = 0, sxx = 0, syy = 0;
      for (const [x0, y0] of points) {
        const x = +x0, y = +y0;
        if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
        n++; sx += x; sy += y; sxy += x*y; sxx += x*x; syy += y*y;
      }
      if (n < 2) return { m: 0, b: sy / (n || 1), r2: 0 };
      const denom = n * sxx - sx * sx;
      const m = denom !== 0 ? (n * sxy - sx * sy) / denom : 0;
      const b = (sy - m * sx) / n;
      const ssTot = syy - (sy*sy)/n;
      const ssRes = points.reduce((acc, [x0,y0]) => {
        const x = +x0, y = +y0; if (!Number.isFinite(x) || !Number.isFinite(y)) return acc;
        const yHat = m*x + b; return acc + (y - yHat) * (y - yHat);
      }, 0);
      const r2 = ssTot !== 0 ? 1 - (ssRes/ssTot) : 0;
      return { m, b, r2 };
    }

    function paddedRatingDomain(rows, rating) {
      const [min, max] = d3.extent(rows, rating);
      const padding = (max - min) * 0.05 || 1;
      return [min - padding, max + padding];
    }

    async function loadData() {
      const { loadEloSosData } = await import(ELO_SOS_MODULE_URL);
      return loadEloSosData(Number(document.body.dataset.displaySeason), text => d3.csvParse(text, d3.autoType));
    }

    // TABLE RENDERING
    function applyFilters(rows, confSel, divSel) {
      const conf = confSel.value;
      const div = divSel.value;
      return rows.filter(r => {
        const okConf = conf === 'ALL' || (String(r.conference||'').toUpperCase() === conf);
        const okDiv = div === 'ALL' || (String(r.division||'') === div);
        return okConf && okDiv;
      });
    }

    function renderTable(tbody, rows) {
      const tr = tbody.selectAll('tr').data(rows, d => d.team).join('tr');
      tr.html('');
      tr.each(function(d){
        const row = d3.select(this);
        const teamCell = row.append('td');
        const cell = teamCell.append('div').attr('class','team-cell');
        if (d.logoUrl) cell.append('img').attr('class','logo').attr('src', d.logoUrl).attr('alt', d.team);
        cell.append('span').text(d.team);

        row.append('td').attr('class','num').style('text-align','right').text(d.games);
        row.append('td').attr('class','num').style('text-align','right').text(fmt3(+d.avg_opp_elo));
        row.append('td').attr('class','num').style('text-align','right').text((+d.plus_minus_vs_avg>=0?'+':'') + fmt3(+d.plus_minus_vs_avg));
        row.append('td').attr('class','num').style('text-align','right').text(fmt3(+d.sos_index));
        row.append('td').attr('class','num').style('text-align','right').text(d.rank);
      });
    }

    // BARS RENDERING
    function drawBars(holder, rows, cfg) {
      const data = rows.slice().sort((a,b) => (+a.rank) - (+b.rank));
      if (!data.length) return;
      const width = chartWidth(holder);
      const margin = { top: 28, right: 22, bottom: 10, left: width < 500 ? 124 : 180 };
      const rowH = 26;
      const height = margin.top + margin.bottom + rowH * data.length + 10;
      const innerW = width - margin.left - margin.right;

      const svg = holder.append('svg').attr('width', width).attr('height', height);
      const g = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);

      const xDomain = d3.extent(data, d => +d.avg_opp_elo);
      const x = d3.scaleLinear().domain(xDomain).nice().range([0, innerW]);
      const y = d3.scaleBand().domain(data.map(d => d.team)).range([0, rowH * data.length]).padding(0.25);

      g.append('g')
        .attr('transform', `translate(0,0)`) 
        .call(d3.axisTop(x).ticks(width < 500 ? 2 : 6).tickSize(-rowH * data.length).tickPadding(6))
        .call(s => s.selectAll('.tick line').attr('stroke', '#efefef'))
        .call(s => s.select('.domain').attr('stroke', '#dcdcdc'));

      const leagueAvg = +data[0].league_avg_opp_elo;
      const avgX = x(leagueAvg);
      g.append('line').attr('x1', avgX).attr('x2', avgX).attr('y1', 0).attr('y2', rowH * data.length)
        .attr('stroke', '#999').attr('stroke-dasharray', '6,4').attr('stroke-width', 1.5);
      holder.append('p').text('Среднее по лиге · ' + fmt3(leagueAvg));


      const bar = g.selectAll('.bar').data(data, d => d.team).join('g').attr('class','bar')
        .attr('transform', d => `translate(0,${y(d.team)})`);

      bar.append('rect')
        .attr('x', 0)
        .attr('y', 0)
        .attr('width', d => x(+d.avg_opp_elo))
        .attr('height', y.bandwidth())
        .attr('fill', d => (+d.plus_minus_vs_avg >= 0) ? 'var(--red)' : 'var(--blue)')
        .attr('opacity', 0.75);
      bindTooltip(bar, d => `${d.team} · #${d.rank} · Игр: ${d.games} · Средний ELO соперников ${fmt3(d.avg_opp_elo)} · Δ ${fmt3(d.plus_minus_vs_avg)}`);

      const labels = svg.append('g').attr('transform', `translate(3,${margin.top})`);
      const lab = labels.selectAll('.label').data(data, d => d.team).join('g').attr('class','label')
        .attr('transform', d => `translate(0,${y(d.team) + (y.bandwidth()/2)})`);
      lab.append('image')
        .attr('href', d => d.logoUrl || null)
        .attr('x', 0)
        .attr('y', -10)
        .attr('width', 20)
        .attr('height', 20)
        .attr('opacity', .95);
      lab.append('text')
        .attr('x', 26)
        .attr('y', 4)
        .attr('fill', '#333')
        .attr('font-size', width < 500 ? 11 : 13)
        .text(d => `#${d.rank}  ${d.team}`);

      if (cfg && cfg.title) {
        holder.append('div').style('color', '#555').style('font-size', '12px').style('margin','6px 0 0 0')
          .text(cfg.title);
      }
    }

    function setup() {
      // Tabs behavior
      function activate(tabId) {
        document.querySelectorAll('.tab').forEach(t => {
          t.classList.toggle('active', t.dataset.tab === tabId);
          t.setAttribute('aria-pressed', String(t.dataset.tab === tabId));
        });
        document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id===tabId));
      }

      document.addEventListener('click', (e) => {
        const t = e.target.closest('.tab');
        if (!t) return;
        activate(t.dataset.tab);
      });

      loadData().then(({ rows: allRows, conferences, divisionsByConf, allDivisions, scheduleMap, sourceWeek, cycle }) => {
        document.getElementById('elo-source-label').textContent =
          `${cycle.edition} · Сезон ${cycle.displaySeason} · ELO: ${sourceWeek === 0 ? 'на начало сезона' : `неделя ${sourceWeek}+`}.`;
        // Default active tab
        activate('table-view');

        // TABLE INIT
        const confSel = d3.select('#t_conf');
        const divSel = d3.select('#t_div');
        confSel.append('option').attr('value','ALL').text('Все конференции');
        conferences.forEach(c => confSel.append('option').attr('value', c).text(c));
        function refreshDivisions() {
          const conf = confSel.property('value');
          divSel.selectAll('option').remove();
          divSel.append('option').attr('value','ALL').text('Все дивизионы');
          const divs = conf==='ALL' ? Array.from(new Set([].concat(...Array.from(divisionsByConf.values())))).sort()
                                    : (divisionsByConf.get(conf) || []);
          divs.forEach(d => divSel.append('option').attr('value', d).text(d));
        }
        refreshDivisions();
        const tbody = d3.select('#tbody');
        const sortState = { key: 'rank', dir: 'asc' };
        function sortRows(rows) {
          const key = sortState.key, dir = sortState.dir;
          const sign = dir === 'asc' ? 1 : -1;
          return rows.slice().sort((a,b) => {
            const av = a[key], bv = b[key];
            if (typeof av === 'number' && typeof bv === 'number') return sign * (av - bv);
            const an = +av, bn = +bv;
            if (!Number.isNaN(an) && !Number.isNaN(bn)) return sign * (an - bn);
            return sign * String(av).localeCompare(String(bv));
          });
        }
        function setSort(key, defaultDir='desc') {
          if (sortState.key === key) {
            sortState.dir = (sortState.dir === 'asc') ? 'desc' : 'asc';
          } else {
            sortState.key = key;
            sortState.dir = defaultDir;
          }
          updateSortIndicators();
          redrawTable();
        }
        function updateSortIndicators() {
          d3.selectAll('th .sort-ind').remove();
          d3.select(`th[data-key='${sortState.key}']`).append('span').attr('class','sort-ind').text(sortState.dir==='asc' ? '▲' : '▼');
        }
        function redrawTable() {
          let rows = applyFilters(allRows, confSel.node(), divSel.node());
          rows = sortRows(rows);
          renderTable(tbody, rows);
          d3.select('#rowcount').text(rows.length);
        }
        d3.select("th[data-key='team']").on('click', () => setSort('team','asc'));
        d3.select("th[data-key='games']").on('click', () => setSort('games','desc'));
        d3.select("th[data-key='avg_opp_elo']").on('click', () => setSort('avg_opp_elo','desc'));
        d3.select("th[data-key='plus_minus_vs_avg']").on('click', () => setSort('plus_minus_vs_avg','desc'));
        d3.select("th[data-key='sos_index']").on('click', () => setSort('sos_index','desc'));
        d3.select("th[data-key='rank']").on('click', () => setSort('rank','asc'));
        updateSortIndicators();
        confSel.on('change', () => { refreshDivisions(); redrawTable(); });
        divSel.on('change', () => redrawTable());
        redrawTable();

        // BARS INIT
        const viewSel = d3.select('#b_view');
        const bConfSel = d3.select('#b_conf');
        const bDivSel = d3.select('#b_div');
        viewSel.selectAll('option').remove();
        viewSel.append('option').attr('value','LEAGUE').text('Вся лига');
        viewSel.append('option').attr('value','CONF').text('По конференциям');
        viewSel.append('option').attr('value','DIV').text('По дивизионам');
        bConfSel.selectAll('option').remove();
        conferences.forEach(c => bConfSel.append('option').attr('value', c).text(c));
        bDivSel.selectAll('option').remove();
        allDivisions.forEach(d => bDivSel.append('option').attr('value', d).text(d));

        function updateBarsVisibility() {
          const v = viewSel.property('value');
          d3.select('#b_conf_wrap').style('display', v==='CONF' ? 'inline-flex' : 'none');
          d3.select('#b_div_wrap').style('display', v==='DIV' ? 'inline-flex' : 'none');
        }
        function redrawBars() {
          const root = d3.select('#bars-root');
          root.html('');
          const panel = root.append('div').attr('class','panel');
          panel.append('div').attr('class','header').text(`Сезон ${cycle.displaySeason} · сложность расписания по ELO соперников`);
          const chart = panel.append('div').attr('class','chart-wrap');
          const v = viewSel.property('value');
          if (v === 'LEAGUE') {
            drawBars(chart, allRows, { title: 'Вся лига (по месту в рейтинге)' });
          } else if (v === 'CONF') {
            const c = bConfSel.property('value');
            const rows = allRows.filter(r => String(r.conference||'').toUpperCase() === c);
            drawBars(chart, rows, { title: `${c} (по месту в рейтинге)` });
          } else {
            const d = bDivSel.property('value');
            const rows = allRows.filter(r => String(r.division||'') === d);
            drawBars(chart, rows, { title: `${d} (по месту в рейтинге)` });
          }
        }
        viewSel.on('change', () => { updateBarsVisibility(); redrawBars(); });
        bConfSel.on('change', () => redrawBars());
        bDivSel.on('change', () => redrawBars());
        updateBarsVisibility();
        redrawBars();

        // OPPONENTS INIT
        const eloDomain = d3.extent(allRows, row => row.own_elo);
        const colors = eloDomain[0] === eloDomain[1] ? ['#CCCC00'] :
          ['#00AA00', '#66CC00', '#CCCC00', '#FF9900', '#FF4400', '#CC0000'];
        const opponentColor = d3.scaleQuantize().domain(eloDomain).range(colors).unknown('#e5e7eb');
        const legendFormat = d3.format('.2~f');
        const legendBands = d3.select('#opps-view .opp-legend').selectAll('span.opp-band')
          .data(colors).join('span').attr('class', 'opp-band');
        legendBands.text('').append('span').attr('class', 'opp-swatch').style('background', color => color);
        legendBands.append('span')
          .text(color => opponentColor.invertExtent(color).map(legendFormat).join('–'));

        const oTeam = d3.select('#o_team');
        oTeam.append('option').attr('value','').text('Все команды');
        allRows.map(row => row.team).sort().forEach(name => oTeam.append('option').text(name));
        const oConfSel = d3.select('#o_conf');
        const oDivSel = d3.select('#o_div');
        oConfSel.append('option').attr('value','ALL').text('Все конференции');
        conferences.forEach(c => oConfSel.append('option').attr('value', c).text(c));
        function refreshODivisions() {
          const conf = oConfSel.property('value');
          oDivSel.selectAll('option').remove();
          oDivSel.append('option').attr('value','ALL').text('Все дивизионы');
          const divs = conf==='ALL' ? Array.from(new Set([].concat(...Array.from(divisionsByConf.values())))).sort()
                                    : (divisionsByConf.get(conf) || []);
          divs.forEach(d => oDivSel.append('option').attr('value', d).text(d));
        }
        refreshODivisions();
        const oTbody = d3.select('#opp-tbody');
        function renderOppTable(rows) {
          const tr = oTbody.selectAll('tr').data(rows, d => d.team).join('tr');
          tr.html('');
          tr.each(function(d){
            const row = d3.select(this);
            const cell = row.append('td');
            const teamCell = cell.append('div').attr('class','team-cell');
            if (d.logoUrl) teamCell.append('img').attr('class','logo').attr('src', d.logoUrl).attr('alt', d.team);
            teamCell.append('span').text(d.team);

            const opps = scheduleMap.get(d.team) || [];
            const oppCell = row.append('td');
            const wrap = oppCell.append('div').attr('class','opp-row');
            opps.forEach(g => {
              const badge = wrap.append('div').attr('class','opp-badge').style('border-color', 'rgba(0,0,0,.12)');
              badge.style('background', d3.interpolateRgb(opponentColor(g.elo), '#fff')(0.7));
              badge.append('b').text(`W${g.week + 1} ${g.homeAway === 'away' ? '@' : 'vs'}`);
              if (g.logoUrl) badge.append('img').attr('class','opp-logo').attr('src', g.logoUrl).attr('alt', g.opponent);
              badge.append('span').text(g.opponent);
              badge.append('span').attr('class','opp-elo').text((g.elo != null && isFinite(+g.elo) && +g.elo !== 0) ? fmt1(+g.elo) : '—');
            });
          });
        }
        function redrawOppTable() {
          let rows = applyFilters(allRows, oConfSel.node(), oDivSel.node());
          const team = oTeam.property('value');
          if (team) rows = rows.filter(row => row.team === team);
          renderOppTable(rows);
          d3.select('#opp-rowcount').text(rows.length);
        }
        oTeam.on('change', () => {
          oConfSel.property('value', 'ALL');
          refreshODivisions();
          redrawOppTable();
        });
        oConfSel.on('change', () => { oTeam.property('value',''); refreshODivisions(); redrawOppTable(); });
        oDivSel.on('change', () => { oTeam.property('value',''); redrawOppTable(); });
        const requestedTeam = new URLSearchParams(location.search).get('team');
        if (allRows.some(row => row.team === requestedTeam)) {
          oTeam.property('value', requestedTeam);
          activate('opps-view');
        }
        redrawOppTable();

        // SCATTER INIT (ELO команды vs SoS)
        const sConfSel = d3.select('#s_conf');
        const sDivSel = d3.select('#s_div');
        sConfSel.append('option').attr('value','ALL').text('Все конференции');
        conferences.forEach(c => sConfSel.append('option').attr('value', c).text(c));
        function refreshSDivisions() {
          const conf = sConfSel.property('value');
          sDivSel.selectAll('option').remove();
          sDivSel.append('option').attr('value','ALL').text('Все дивизионы');
          const divs = conf==='ALL' ? Array.from(new Set([].concat(...Array.from(divisionsByConf.values())))).sort()
                                    : (divisionsByConf.get(conf) || []);
          divs.forEach(d => sDivSel.append('option').attr('value', d).text(d));
        }
        refreshSDivisions();

        function drawScatter(holder, rows) {
          const data = rows.filter(d => Number.isFinite(d.own_elo) && Number.isFinite(d.avg_opp_elo));
          if (!data.length) return;
          const margin = { top: 24, right: 32, bottom: 48, left: 60 };
          const width = chartWidth(holder);
          const height = width < 500 ? 350 : 600;
          const innerW = width - margin.left - margin.right;
          const innerH = height - margin.top - margin.bottom;

          const xDomain = paddedRatingDomain(data, d => d.own_elo);
          const yDomain = paddedRatingDomain(data, d => d.avg_opp_elo);
          const x = d3.scaleLinear().domain(xDomain).nice().range([0, innerW]);
          const y = d3.scaleLinear().domain(yDomain).nice().range([innerH, 0]);

          const svg = holder.append('svg').attr('width', width).attr('height', height);
          const g = svg.append('g').attr('transform', `translate(${margin.left},${margin.top})`);

          // Grid
          g.append('g')
            .attr('transform', `translate(0,${innerH})`)
            .call(d3.axisBottom(x).ticks(width < 500 ? 3 : 6).tickSize(-innerH).tickPadding(6))
            .call(s => s.selectAll('.tick line').attr('stroke', '#efefef'))
            .call(s => s.select('.domain').attr('stroke', '#dcdcdc'));
          g.append('g')
            .call(d3.axisLeft(y).ticks(6).tickSize(-innerW).tickPadding(6))
            .call(s => s.selectAll('.tick line').attr('stroke', '#efefef'))
            .call(s => s.select('.domain').attr('stroke', '#dcdcdc'));

          // Axis labels
          svg.append('text').attr('x', margin.left + innerW/2).attr('y', height - 6)
            .attr('text-anchor','middle').attr('fill','#555').attr('font-size',12)
            .text('ELO команды');
          svg.append('text').attr('transform', `translate(14,${margin.top + innerH/2}) rotate(-90)`) 
            .attr('text-anchor','middle').attr('fill','#555').attr('font-size',12)
            .text('SoS (средний ELO соперников)');

          // Averages
          const xAvg = d3.mean(data, d => +d.own_elo);
          const yAvg = d3.mean(data, d => +d.avg_opp_elo);
          g.append('line')
            .attr('x1', 0).attr('x2', innerW)
            .attr('y1', y(yAvg)).attr('y2', y(yAvg))
            .attr('stroke', '#9aa0a6').attr('stroke-dasharray', '6,4').attr('stroke-width', 1.5);
          g.append('line')
            .attr('x1', x(xAvg)).attr('x2', x(xAvg))
            .attr('y1', 0).attr('y2', innerH)
            .attr('stroke', '#9aa0a6').attr('stroke-dasharray', '6,4').attr('stroke-width', 1.5);
          g.append('text').attr('class','avgLineLabel').attr('x', 6).attr('y', y(yAvg)-6).text('Среднее Y ' + fmt1(yAvg));
          g.append('text').attr('class','avgLineLabel').attr('x', x(xAvg)+6).attr('y', 12).text('Среднее X ' + fmt1(xAvg));

          // Parity line: schedule vs team ELO (slope 1 through averages)
          // Equation in data space: y = (x - xAvg) + yAvg
          const x0 = x.domain()[0], x1 = x.domain()[1];
          const y0 = y.domain()[0], y1 = y.domain()[1];
          const c = yAvg - xAvg; // y = x + c
          const segPts = [];
          const yAtLeft = x0 + c; if (yAtLeft >= y0 && yAtLeft <= y1) segPts.push([x0, yAtLeft]);
          const yAtRight = x1 + c; if (yAtRight >= y0 && yAtRight <= y1) segPts.push([x1, yAtRight]);
          const xAtBottom = y0 - c; if (xAtBottom >= x0 && xAtBottom <= x1) segPts.push([xAtBottom, y0]);
          const xAtTop = y1 - c; if (xAtTop >= x0 && xAtTop <= x1) segPts.push([xAtTop, y1]);
          // Deduplicate and keep at most two points
          const unique = [];
          for (const p of segPts) {
            if (!unique.some(q => Math.abs(q[0]-p[0])<1e-6 && Math.abs(q[1]-p[1])<1e-6)) unique.push(p);
          }
          if (unique.length >= 2) {
            const [p0, p1] = unique.slice(0,2);
            g.append('line')
              .attr('x1', x(p0[0])).attr('y1', y(p0[1]))
              .attr('x2', x(p1[0])).attr('y2', y(p1[1]))
              .attr('stroke', '#8b5cf6')
              .attr('stroke-width', 1.8)
              .attr('stroke-dasharray', '5,4')
              .attr('opacity', 0.95);
          }

          // Trend line (linear regression)
          const { m, b } = regression(data.map(d => [+d.own_elo, +d.avg_opp_elo]));
          const xL = x.domain()[0], xR = x.domain()[1];
          g.append('line')
            .attr('x1', x(xL)).attr('y1', y(m*xL + b))
            .attr('x2', x(xR)).attr('y2', y(m*xR + b))
            .attr('stroke', '#777').attr('stroke-width', 2).attr('opacity', .95);


          const node = g.selectAll('.pt').data(data, d => d.team).join('g').attr('class','pt')
            .attr('transform', d => `translate(${x(+d.own_elo)},${y(+d.avg_opp_elo)})`);

          node.append('rect')
            .attr('x', -16).attr('y', -16).attr('width', 32).attr('height', 32).attr('rx', 4)
            .attr('fill', d => {
              const dy = y(+d.avg_opp_elo) - y(m * +d.own_elo + b);
              return Math.abs(dy) < 1e-6 ? '#f4f7fb' : dy < 0 ? '#dbeafe' : '#fee2e2';
            });

          node.append('image')
            .attr('href', d => d.logoUrl || null)
            .attr('x', -14)
            .attr('y', -14)
            .attr('width', 28)
            .attr('height', 28)
            .attr('opacity', 0.95);
          bindTooltip(node, d => `${d.team} · ELO ${fmt1(d.own_elo)} · Средний ELO соперников ${fmt1(d.avg_opp_elo)} · Δ к тренду ${fmt1(d.avg_opp_elo - (m*d.own_elo + b))}`);

          const legend = d3.select('#scatter-legend');
          legend.html('');
          legend.append('span').html(`<span class="swatch" style="background: repeating-linear-gradient(90deg, #bbb, #bbb 2px, transparent 2px, transparent 6px); border: 1px solid #bbb;"></span>Средние по X и Y`);
          legend.append('span').html(`<span class="swatch" style="background: #dbeafe"></span>Выше тренда (сложнее)`);
          legend.append('span').html(`<span class="swatch" style="background: #fee2e2"></span>Ниже тренда (легче)`);
          legend.append('span').style('margin-left','16px').text('Серая линия — тренд');
          legend.append('span').style('margin-left','16px').text('Фиолетовая линия — паритет');
        }

        function redrawScatter() {
          const root = d3.select('#scatter-root');
          root.html('');
          let rows = applyFilters(allRows, sConfSel.node(), sDivSel.node());
          const panel = root.append('div').attr('class','panel');
          panel.append('div').attr('class','header').text('ELO команды и сложность расписания');
          const chart = panel.append('div').attr('class','chart-wrap');
          drawScatter(chart, rows);
          d3.select('#scatter-rowcount').text(rows.length);
        }

        sConfSel.on('change', () => { refreshSDivisions(); redrawScatter(); });
        sDivSel.on('change', () => redrawScatter());
        redrawScatter();
        // Recompute axes when a hidden tab becomes visible or its container changes width.
        const sizes = new WeakMap();
        const observer = new ResizeObserver(entries => {
          for (const {target, contentRect} of entries) {
            const width = Math.floor(contentRect.width);
            if (!width || sizes.get(target) === width) continue;
            sizes.set(target, width);
            if (target.id === 'bars-root') redrawBars();
            else redrawScatter();
          }
        });
        observer.observe(document.querySelector('#bars-root'));
        observer.observe(document.querySelector('#scatter-root'));
        document.querySelectorAll('th[data-key]').forEach(th => {
          th.tabIndex = 0;
          th.addEventListener('keydown', event => {
            if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); th.click(); }
          });
        });
        document.addEventListener('pointerdown', event => {
          if (!event.target.closest('.pt,.bar')) d3.select('.tooltip').style('display', 'none');
        });
        window.addEventListener('scroll', () => d3.select('.tooltip').style('display','none'), true);
      }).catch(err => {
        console.error(err);
        d3.select('#error').text('Ошибка загрузки данных: ' + err);
      });
    }

    window.addEventListener('DOMContentLoaded', setup);
