// Runs inside the offline reports.
(() => {
  const params=new URLSearchParams(location.search);
  const links=document.querySelectorAll('a[href*="/report.html"]');
  function sync(){
    const team=document.getElementById('team-select')?.value || params.get('team');
    for(const a of links){
      const u=new URL(a.href);
      for(const key of ['my','issue']){if(params.has(key))u.searchParams.set(key,params.get(key));else u.searchParams.delete(key)}
      if((document.getElementById('team-select') || !u.searchParams.has('club')) && team)u.searchParams.set('club',team);
      a.href=u.href;
      a.target='_top';
    }
  }
  sync();
  document.getElementById('team-select')?.addEventListener('change',event=>{
    const team=event.target.value;
    if(!team)return;
    params.delete('my');
    params.set('team',team);
    sync();
    if(parent!==window)parent.postMessage({type:'weekly:scenario',team},window.origin==='null'?'*':window.origin);
  });
  const target=params.get('pair');
  if(!target)return;
  const root=document.getElementById('root');
  if(!root)return;
  function reveal(){
    const panel=[...root.querySelectorAll('[data-pair]')].find(el=>el.dataset.pair===target);
    if(!panel)return false;
    requestAnimationFrame(()=>panel.scrollIntoView({block:'start'}));
    return true;
  }
  if(!reveal()){
    const observer=new MutationObserver(()=>{if(reveal())observer.disconnect()});
    observer.observe(root,{childList:true});
  }
})();
