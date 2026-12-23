window.weeklyHeroes = index => {
  const groups = MEGA.performances[index].heroes;
  const plural=new Intl.PluralRules('ru');
  const units={
    rush:{one:'вынос',few:'выноса',many:'выносов'},
    rec:{one:'приём',few:'приёма',many:'приёмов'}
  };
  function stats(p) {
    const s=MEGA.performances[index].lines[p.id];
    const value=(n,label)=>Number.isFinite(n)
      ? `<span><strong>${Magazine.textNum(n)}</strong> ${label}</span>` : '';
    const rows=[];
    for(const [key,attempts] of [['pass','passAtt'],['rush','rushAtt'],['rec','recCatches']]){
      const yards=s[key+'Yds'],td=s[key+'TDs'];
      if(!s[attempts] && !yards && !td && !(key==='rec' && s.recDrops))continue;
      const count=key==='pass'?`Пас ${Magazine.textNum(s.passComp)}/${Magazine.textNum(s.passAtt)}`:
        `${Magazine.textNum(s[attempts])} ${units[key][plural.select(s[attempts])]||units[key].many}`;
      rows.push(`<div class="hero-play"><span>${count}</span>${value(yards,'ярд.') || '<span>—</span>'}${td?value(td,'TD'):''}</div>`);
    }
    const defense=[['defSacks','SACK'],['defInts','INT'],['defTDs','TD'],['defSafeties','SAF'],
      ['defForcedFum','FF'],['defFumRec','FR'],['defTotalTackles','TKL'],['defDeflections','PD']];
    const hits=defense.filter(([k])=>s[k]);
    if(hits.length)rows.push(`<div class="hero-defense">${hits.map(([k,label])=>value(s[k],label)).join('')}</div>`);
    const notes=[['passInts','INT'],['passSacks','SACK'],['rushFum','FUM'],['recDrops','DROP'],['defIntReturnYds','ярд. возврата']]
      .filter(([k])=>s[k] || (k==='passInts' && s.passAtt && s[k]===0))
      .map(([k,label])=>Magazine.textNum(s[k])+' '+label);
    if(s.passAtt && s.passTDs===0)notes.unshift('0 TD пасом');
    if(notes.length)rows.push(`<div class="hero-note">${notes.join(' · ')}</div>`);
    return rows.join('');
  }
  const panel = (key, title) => {
    const {mvp, rookie, others} = groups[key];
    const cards = players => players.map(p => Magazine.performance(index, p, stats(p))).join('');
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
