window.weeklyHeroes = index => {
  const groups = MEGA.performances[index].heroes;
  const panel = (key, title) => {
    const {mvp, rookie, others} = groups[key];
    const cards = players => players.map(p => Magazine.performance(index, p)).join('');
    return `<div class="weekly-side">
      <div class="weekly-stars">
        <h3>MVP ${title}</h3>${cards(mvp)}
        ${rookie.length ? '<h3>Новичок недели</h3>' + cards(rookie) : ''}
      </div>
      <div class="weekly-others"><h3>${key==='offense'?'Лучшие в нападении':'Лучшие в защите'}</h3>${cards(others)}</div>
    </div>`;
  };
  return `<div class="weekly-heroes">${panel('offense','нападения')}${panel('defense','защиты')}</div>`;
};
