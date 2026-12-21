(() => {
  const base = new URL('../../../docs/data/',location.href);
  const files = new Map(Object.entries(window.weeklyFiles).map(([key,text])=>[new URL(key,base).href,text]));
  delete window.weeklyFiles;
  Object.assign(MegaData, MegaData.createDataLoader({
    manifestUrl:new URL('data_manifest.json',base).href,
    fetchImpl:async url=>files.has(url)?new Response(files.get(url)):new Response(null,{status:404})
  }));
})();
