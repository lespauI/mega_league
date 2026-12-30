/* Shared, manifest-backed browser data access for maintained dashboard pages. */
(function attachMegaData(global) {
  'use strict';

  const KNOWN_DATA_KEYS = new Set([
    'teams', 'players', 'games', 'team_stats', 'player_usage', 'rankings_stats',
    'stints', 'trades', 'player_moves', 'roster_rankings', 'rankings_sos', 'elo', 'elo_sos',
    'schedules', 'playoffs',
    'performance_teams', 'performance_games', 'performance_provenance',
  ]);
  const REQUIRED_CYCLE_FIELDS = [
    'edition', 'csvSeasonIndex', 'displaySeason', 'calendarYear',
    'completedThroughWeek', 'exportWeekIndex', 'eloSourceWeek',
  ];

  function validateManifest(manifest) {
    if (!manifest || typeof manifest !== 'object' || Array.isArray(manifest)) {
      throw new Error('Манифест данных должен быть объектом JSON.');
    }
    if (manifest.schemaVersion !== 1) {
      throw new Error(`Неподдерживаемая версия манифеста: ${String(manifest.schemaVersion)}.`);
    }
    if (typeof manifest.snapshotId !== 'string' || !manifest.snapshotId.trim()) {
      throw new Error('В манифесте нет идентификатора снимка.');
    }
    if (!manifest.cycle || typeof manifest.cycle !== 'object' || Array.isArray(manifest.cycle)) {
      throw new Error('В манифесте нет данных о сезоне.');
    }
    for (const field of REQUIRED_CYCLE_FIELDS) {
      const value = manifest.cycle[field];
      if (field === 'edition') {
        if (typeof value !== 'string' || !value.trim()) {
          throw new Error(`Поле cycle.${field} должно содержать непустую строку.`);
        }
      } else if (!Number.isInteger(value) || value < 0 || (field === 'displaySeason' && value < 1)) {
        throw new Error(`Поле cycle.${field} должно содержать целое неотрицательное число.`);
      }
    }
    if (!manifest.data || typeof manifest.data !== 'object' || Array.isArray(manifest.data)) {
      throw new Error('В манифесте нет списка файлов.');
    }
    for (const key of Object.keys(manifest.data)) {
      if (!KNOWN_DATA_KEYS.has(key)) throw new Error(`В манифесте обнаружен неизвестный ключ "${key}".`);
      const path = manifest.data[key];
      if (typeof path !== 'string' || !path.trim()) {
        throw new Error(`Запись манифеста "${key}" должна содержать относительную ссылку.`);
      }
      if (path.startsWith('/') || /^[a-z][a-z\d+.-]*:/i.test(path)) {
        throw new Error(`Запись манифеста "${key}" должна задавать путь относительно манифеста.`);
      }
    }
    return manifest;
  }

  function createDataLoader(options = {}) {
    const manifestUrl = new URL(options.manifestUrl || '../data/data_manifest.json', options.baseUrl || global.document?.baseURI || global.location?.href || 'http://localhost/');
    const fetchImpl = options.fetchImpl || global.fetch;
    let manifestPromise;
    const resourcePromises = new Map();

    async function getManifest() {
      if (!manifestPromise) {
        manifestPromise = (async () => {
          if (typeof fetchImpl !== 'function') throw new Error('Браузер не поддерживает загрузку данных через fetch.');
          let response;
          try {
            response = await fetchImpl(manifestUrl.href, { cache: 'no-store' });
          } catch (error) {
            throw new Error(`Не удалось загрузить манифест ${manifestUrl.href}: ${error.message || error}`);
          }
          if (!response?.ok) throw new Error(`Ошибка загрузки манифеста (${response?.status ?? 'нет ответа'}): ${manifestUrl.href}`);
          let value;
          try {
            value = await response.json();
          } catch (error) {
            throw new Error(`Некорректный JSON манифеста: ${error.message || error}`);
          }
          return validateManifest(value);
        })().catch((error) => {
          manifestPromise = null;
          throw error;
        });
      }
      return manifestPromise;
    }

    async function getDataUrl(key) {
      if (!KNOWN_DATA_KEYS.has(key)) throw new Error(`Неизвестный ключ данных "${String(key)}".`);
      const manifest = await getManifest();
      const path = manifest.data[key];
      if (typeof path !== 'string' || !path.trim()) {
        throw new Error(`В манифесте нет ссылки для "${key}".`);
      }
      return new URL(path, manifestUrl).href;
    }

    async function loadText(key) {
      if (!resourcePromises.has(`text:${key}`)) {
        resourcePromises.set(`text:${key}`, (async () => {
          const url = await getDataUrl(key);
          let response;
          try {
            response = await fetchImpl(url, { cache: 'no-store' });
          } catch (error) {
            throw new Error(`Не удалось загрузить данные «${key}» из ${url}: ${error.message || error}`);
          }
          if (!response?.ok) throw new Error(`Ошибка запроса данных "${key}" (${response?.status ?? 'нет ответа'}): ${url}`);
          return response.text();
        })().catch((error) => {
          resourcePromises.delete(`text:${key}`);
          throw error;
        }));
      }
      return resourcePromises.get(`text:${key}`);
    }

    async function loadCsv(key, parseCsv) {
      const text = await loadText(key);
      if (typeof parseCsv === 'function') return parseCsv(text);
      const parser = parseCsv || global.Papa;
      if (!parser || typeof parser.parse !== 'function') {
        throw new Error(`Нужен обработчик CSV для загрузки "${key}" data.`);
      }
      const result = parser.parse(text, { header: true, skipEmptyLines: true });
      if (result.errors?.length) {
        throw new Error(`Ошибка чтения CSV "${key}": ${result.errors.map((entry) => entry.message || entry.code || 'ошибка в строке').join('; ')}`);
      }
      return Array.isArray(result.data) ? result.data : [];
    }

    async function loadJson(key) {
      const text = await loadText(key);
      try {
        const value = JSON.parse(text);
        if (!value || typeof value !== 'object' || Array.isArray(value)) {
          throw new Error('ожидается объект JSON.');
        }
        return value;
      } catch (error) {
        throw new Error(`Повреждены данные JSON "${key}": ${error.message || error}`);
      }
    }

    async function assertCycle(expected = {}) {
      const manifest = await getManifest();
      for (const [field, value] of Object.entries(expected)) {
        if (!Object.hasOwn(manifest.cycle, field)) throw new Error(`Страница запрашивает неизвестное поле "${field}".`);
        if (manifest.cycle[field] !== value) {
          const actual = manifest.cycle[field];
          const isSeason = field === 'displaySeason';
          throw new Error(isSeason
            ? `Страница для сезона ${value}. Сейчас доступны данные ${manifest.cycle.edition} за сезон ${actual}.`
            : `Страница ожидает cycle.${field}=${value}, текущее значение — ${actual}.`);
        }
      }
      return manifest.cycle;
    }

    return { getManifest, getDataUrl, loadText, loadCsv, loadJson, assertCycle };
  }

  const scriptUrl = global.document?.currentScript?.src;
  const manifestUrl = scriptUrl ? new URL('../data/data_manifest.json', scriptUrl).href : undefined;
  function isNumeric(value) {
    return value !== null && value !== undefined && value !== '' && Number.isFinite(Number(value));
  }
  global.MegaData = Object.assign(createDataLoader({ manifestUrl }), { createDataLoader, validateManifest, isNumeric });
  async function showPerformanceSummary() {
    const node = global.document?.querySelector?.('[data-performance-summary]');
    if (!node) return;
    try {
      const manifest = await global.MegaData.getManifest();
      if (manifest.cycle.completedThroughWeek === 0) {
        node.textContent = 'Статистика появится после первого матча регулярного сезона.';
        return;
      }
      const provenance = await global.MegaData.loadJson('performance_provenance');
      const week = manifest.cycle.eloSourceWeek;
      const elo = week ? `неделя ${week}` : 'начало сезона';
      node.textContent = `Из статистики обеих команд исключены матчи с Force Win (${provenance.excludedGames}). Официальная таблица, тай-брейки и драфт их учитывают. ELO · ${elo}.`;
      if (provenance.sourceReconciliationNotes?.length) {
        const link = global.document.createElement('a');
        link.href = await global.MegaData.getDataUrl('performance_provenance');
        link.textContent = 'Примечания к данным';
        node.append(' ', link);
      }
    } catch (error) {
      node.textContent = `Не удалось проверить источник данных: ${error.message}`;
      node.setAttribute('role', 'alert');
    }
  }
  if (global.document?.readyState === 'loading') global.document.addEventListener('DOMContentLoaded', showPerformanceSummary, { once: true });
  else showPerformanceSummary();
})(globalThis);
