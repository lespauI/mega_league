// Prepare a NeonSportz announcement from the deployed issue. Posting is done in Yab.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const meta = require('../docs/data/import_metadata.json');
const {issueState} = require('./weekly_pitch.cjs');
const root = path.resolve(__dirname,'..');
const base = 'https://lespaui.github.io/mega_league/';
const prepare = process.argv.includes('--prepare');
const preview = prepare || process.argv.includes('--local');

async function main(){
  if(!require('../docs/data/build_manifest.json').taskIds.includes('weekly')) return;
  global.window={};
  require('../docs/weekly/data.js');
  require('../analytics_ui/article.js');
  const data=window.MEGA;
  const state=issueState(data,meta,window.weeklyArticle.hasIssue);
  if(state==='special') return console.log('Новогодний №7 уже опубликован в NeonSportz. Повторный анонс не нужен.');
  if(state==='waiting') return console.log('Нет полной недели.');
  assert.equal(state,'ready','Сначала подготовь статьи.');
  const {seasonNumber,weekIndex}=data.weekly;
  const key=`MEGA WEEKLY · Сезон ${seasonNumber} · Выпуск №${String(weekIndex+1).padStart(2,'0')}`;
  const link=base+'?week='+weekIndex;
  const browser=await chromium.launch(process.env.CHROME_CHANNEL?{channel:process.env.CHROME_CHANNEL}:{});
  try {
    const page=await browser.newPage({viewport:{width:1280,height:800}});
    const local=pathToFileURL(path.join(root,'index.html')).href+'?week='+weekIndex;
    async function read(url){
      await page.goto(url,{waitUntil:'load'});
      await page.locator('.front .lead-story h1').waitFor({timeout:10000});
      assert.equal(await page.inputValue('#issue'),String(weekIndex));
      assert.equal(await page.evaluate(()=>window.MEGA.weekly.snapshotId),meta.snapshotId);
      assert.equal(await page.evaluate(()=>window.MEGA.weekly.seasonNumber),seasonNumber);
      return {
        headline:await page.innerText('.lead-story h1'),
        summary:await page.innerText('.lead-story > p:first-of-type'),
        stories:await page.locator('.briefs h2').allInnerTexts()
      };
    }
    const content=await read(local);
    if(!preview){
      const response=await page.request.get(base+'docs/data/import_metadata.json?v='+meta.snapshotId);
      assert.equal((await response.json()).snapshotId,meta.snapshotId);
      assert.deepEqual(await read(link),content,'На сайте другой выпуск.');
    }
    await page.evaluate(async()=>{
      await document.fonts.ready;
      await Promise.all([...document.querySelectorAll('header img,.front img')].map(img=>img.decode()));
    });
    const bottom=Math.floor((await page.locator('.front .mw-links, .front .column-chart').first().boundingBox()).y);
    const cover=await page.screenshot({clip:{x:0,y:0,width:1280,height:bottom-1},type:'jpeg',quality:94});
    assert(cover.length<2000000,'Обложка превышает лимит NeonSportz.');
    const asset=`analytics_ui/covers/s${seasonNumber}-w${weekIndex+1}.jpg`;
    const image=path.join(root,prepare || !preview ? asset : '.cache/neon/preview/'+path.basename(asset));
    if (preview) {
      await fs.mkdir(path.dirname(image),{recursive:true});
      await fs.writeFile(image,cover,{flag:prepare?'wx':'w'});
    } else {
      const response=await page.request.get(base+asset);
      assert(response.ok(),'Обложка не доступна на сайте.');
      assert((await response.body()).equals(await fs.readFile(image)),'На сайте другая обложка.');
    }
    const title=key+' — '+content.headline;
    assert(title.length<=200 && content.summary.length<=4096);
    const extra=content.stories.length?'Ещё в выпуске\n\n'+content.stories.map(t=>'- '+t).join('\n')+'\n\n':'';
    const markdown=content.summary+'\n\n'+extra+`[Читать выпуск №${weekIndex+1} на MEGA WEEKLY →](${link})`;
    console.log(JSON.stringify({preview,key,title,summary:content.summary,markdown,link,image:preview?image:base+asset},null,2));
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
