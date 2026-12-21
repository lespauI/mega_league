(() => {
  const selector = document.querySelector('#team');
  if (!selector) return;
  const links = Array.from(document.querySelectorAll('#actions a'), link => [link, link.getAttribute('href')]);
  const query = new URLSearchParams(location.search);
  const preference='mega.weekly.favorite.'+selector.dataset.edition;
  if (query.has('team')) selector.value = query.get('team');
  else {
    try {
      const code=localStorage.getItem(preference);
      const saved=code && [...selector.options].find(option=>option.dataset.code===code);
      if(saved)selector.value=saved.value;
    } catch {}
  }
  if (selector.selectedIndex < 0) selector.selectedIndex = 0;
  function showTeam() {
    const team = selector.value;
    const { opponent, venue, week } = selector.selectedOptions[0].dataset;
    const label = opponent ? `Неделя ${week} · ${team} ${venue} ${opponent}` : 'Регулярный сезон завершён.';
    document.querySelector('#next').textContent = team ? label : 'Выберите команду, чтобы увидеть соперника.';
    for (const [link, path] of links) {
      const params = new URLSearchParams();
      if (team) params.set('team', team);
      if (opponent && path.endsWith('matchup_gameplan.html')) params.set('opponent', opponent);
      link.setAttribute('href', params.size ? `${path}?${params}` : path);
    }
    const url = new URL(location.href);
    if (team) url.searchParams.set('team', team);
    else url.searchParams.delete('team');
    history.replaceState(null, '', url);
  }
  selector.addEventListener('change', () => {
    const code=selector.selectedOptions[0].dataset.code;
    try {
      if(code)localStorage.setItem(preference,code);
      else localStorage.removeItem(preference);
    } catch {}
    showTeam();
  });
  showTeam();
})();
