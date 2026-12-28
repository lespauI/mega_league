const portraitSrc=id=>'portraits/'+id+'.png'
const names=Object.keys(teams).sort(),el=id=>document.getElementById(id)
const fmt=x=>x.toLocaleString('ru-RU',{minimumFractionDigits:1,maximumFractionDigits:1}),sign=x=>(x>0?'+':'')+fmt(x)
// Editorial copy only. Resolve shared cities by story, never by guessing a club.
const aliasesByTeam={
 Jaguars:'Джексонвилл|Джексонвилла|Джексонвилле',Saints:'Новый Орлеан|Нового Орлеана|Новом Орлеане|Сэйнтс',
 Falcons:'Атланта|Атланте|Атланты|Атланту|Фэлконс',Buccaneers:'Тампа|Тампы|Тампу|Тампе|Бакс',
 Colts:'Индианаполис|Индианаполиса|Индианаполисе|Кольтс',Titans:'Теннесси|Тайтенс',
 Broncos:'Денвер|Денвера|Денверу|Денвере|Бронкос',Bengals:'Цинциннати|Бенгалс',
 Dolphins:'Майами|Долфинс',Rams:'Рэмс',Eagles:'Иглз|Филадельфия|Филадельфии|Филадельфию',
 Lions:'Детройт|Детройте|Детройта|Лайонс',Bears:'Чикаго|Беарс',Jets:'Джетс',Giants:'Джайентс',
 Raiders:'Лас-Вегас|Лас-Вегасу|Лас-Вегаса|Вегасе|Рэйдерс',Chiefs:'Канзас-Сити|Чифс',
 Bills:'Баффало|Биллс',Seahawks:'Сиэтл|Сиэтле|Сиэтла|Сиэтлу|Сихокс',
 Texans:'Хьюстон|Хьюстона|Хьюстоне|Тексанс',Cardinals:'Аризона|Аризоне|Аризоны|Кардиналс',
 Browns:'Кливленд|Кливленда|Кливленде|Браунс',Commanders:'Вашингтон|Вашингтона|Вашингтоне',
 Packers:'Грин-Бей|Грин-Бея|Грин-Бее|Грин-Беем|Пэкерс',Ravens:'Балтимор|Балтимора|Балтиморе|Балтимором|Рэйвенс',
 Vikings:'Миннесота|Миннесоты|Миннесоте|Вайкингс',Panthers:'Каролина|Каролине|Каролины|Пантерс',
 Chargers:'Чарджерс',Steelers:'Питтсбург|Питтсбурга|Питтсбурге|Стилерс',Patriots:'Пэтриотс|Патриоты',
 Cowboys:'Даллас|Далласа|Далласу|Далласе','49ers':'Сан-Франциско|Форти Найнерс'
}
const clubWords=new Map(names.flatMap(t=>[t,...aliasesByTeam[t].split('|')].map(w=>[w,t])))
const mention=new RegExp('(?<![\\p{L}\\d-])(?:«(?:'+[...clubWords.keys()].join('|')+')»|'+[...clubWords.keys()].join('|')+'|Нью-Йорк[ае]?)(?![\\p{L}\\d-])','gu')
function linkClubs(root,seen=new Set()){
 const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[]
 while(walker.nextNode())if(!walker.currentNode.parentElement.closest('a,button,select,svg'))nodes.push(walker.currentNode)
 for(const node of nodes){
  const copy=node.data,frag=document.createDocumentFragment()
  let end=0
  for(const m of copy.matchAll(mention)){
   const word=m[0],t=clubWords.get(word.replace(/[«»]/g,''))||(root.closest('#moves')?'Jets':null)
   if(!t)continue
   const club=teams[t],a=document.createElement('a')
   a.className='inlineClub';a.href='https://lespaui.github.io/mega_league/docs/weekly/index.html?team='+club.code
   a.title='Открыть команду · '+t;a.setAttribute('aria-label',word+' · '+t)
   a.append(word)
   if(!seen.has(t)){
    const img=new Image()
    img.src=club.img;img.alt='';a.append(img);seen.add(t)
   }
   frag.append(copy.slice(end,m.index),a);end=m.index+word.length
  }
  if(end){frag.append(copy.slice(end));node.replaceWith(frag)}
 }
}

const canvas=el('post'),ctx=canvas.getContext('2d'),key='mega.weekly.favorite.Madden 27'
const yearbook={
 '49ers':'С «Кардиналс» сначала не хватило очка, потом девяти. С третьей попытки забрали своё — 28:20. За три встречи разница всего минус два.',
 Bears:'В первой регулярке против «Лайонс» не хватило шести очков. На реванш хватило одного. За неделю до финиша вы обыграли Детройт 28:27.',
 Bengals:'Последние три встречи с Балтимором выдали три разных сценария. От 14:7 через 25:44 к 24:21. По очкам впереди «Рэйвенс», по победам — вы.',
 Bills:'Майами пришлось дважды за сезон подбирать ключ к вашей защите. Сначала «Долфинс» набрали 47 очков. Во второй раз — семь. Ваших тринадцати хватило.',
 Broncos:'В первой регулярке вы ни разу не набрали больше 33 очков. Во второй вышли на 34 и всё равно уступили Лас-Вегасу. Одно очко!',
 Browns:'Девять побед подряд до плей-офф. В уайлд-кард вас остановила Новая Англия — 21:28. Второй сезон вы начали ещё с четырёх побед.',
 Buccaneers:'Новый Орлеан за сезон прибавил против вас восемь очков. Вы тоже. Так и выиграли оба матча с одной разницей — 24:17 и 32:25.',
 Cardinals:'Кливленд начал второй сезон с четырёх побед. Вы остановили его со счётом 38:30. В следующей игре «Браунс» набрали полсотни против чемпионов.',
 Chargers:'В двух матчах с «Джетс» на табло набежало 190 очков. В первом вы выиграли 56:48. Во втором и 42 не хватило.',
 Chiefs:'Три победы и 114 очков в плей-офф. Сначала «Джетс», потом Новая Англия. В Супербоуле вы обыграли «Джайентс» 36:26 и забрали кубок.',
 Colts:'В двух стартовых матчах второй регулярки вы набрали 93 очка. В первой с третьей недели по восьмую за шесть матчей набралось всего 88.',
 Commanders:'«Джайентс» пропустили от вас 31 очко. В следующий раз вы добавили ещё одиннадцать. А они как набирали 49, так и набрали.',
 Cowboys:'«Иглз» за два матча первой регулярки набрали против вас три очка. Зато во второй уже вы дважды уступили ровно три — «Джетс» и «Пэкерс».',
 Dolphins:'Хьюстон и Филадельфия могут сверить часы. Сначала вы выиграли 38:10, затем прибавили по семь с каждой стороны — 45:17.',
 Eagles:'За первые семь игр первой регулярки вы набрали 67 очков. За первые две игры второй — 68.',
 Falcons:'В четвёртом туре вы набрали против «Рэмс» 63 очка. Это ровно столько, сколько в трёх предыдущих матчах вместе.',
 Giants:'Три победы на пути в Супербоул. В финале вы уступили «Чифс» 26:36. С тех пор выиграли все семь матчей второго сезона.',
 Jaguars:'В конце первой регулярки вы выиграли семь матчей подряд. В уайлд-кард уступили «Джетс» 33:38. В новом сезоне снова четыре победы из четырёх.',
 Jets:'В первой регулярке «Пэтриотс» взяли у вас два матча, «Чарджерс» ещё один. Теперь вы обыграли их на соседних неделях. Общий запас — пять очков.',
 Lions:'Дважды уступили 27:28. Сначала Чикаго, потом Цинциннати. А на 28 очках «Вайкингс» вы уже не остановились и ответили шестью сверху.',
 Packers:'Последний соперник в регулярке и первый в плей-офф — Детройт. За неделю вы сократили разрыв с 35 очков до шести. Третьей попытки не было.',
 Panthers:'В конце первой регулярки «Фэлконс» обыграли вас в 13 очков. Во второй вы сократили разрыв до семи. А первый матч этой пары остался за вами — 21:17.',
 Patriots:'Баффало дважды пропустил от вас по 37 очков. Своё нападение «Биллс» во второй раз тоже решили поберечь. Вместо двенадцати очков набрали шесть.',
 Raiders:'В первой регулярке вы обыграли Денвер 37:12. Во второй «Бронкос» прибавили 22 очка, вы потеряли два. Запаса хватило ровно на одно.',
 Rams:'У «Чифс» за всю первую регулярку было одно поражение. Ваши 38:35. Через два тура вы ещё и выписали Далласу 34:3.',
 Ravens:'Дважды за три недели вы выиграли 14:13. Первый раз у Кливленда, второй у Баффало. Между этими матчами и сами уступили с четырнадцатью у соперника.',
 Saints:'В первом туре вы уступили Филадельфии 28:30. В третьем забрали у Детройта ровно те два очка, которых не хватило на старте. Итог — 21:19.',
 Seahawks:'Чтобы обыграть «Рэмс», вам сначала потребовалось 27 очков, потом всего 13. Отрыв оба раза один и тот же — ровно три.',
 Steelers:'За два матча первой регулярки Цинциннати набрал против вас девять очков. Вы оба раза остановились на 35. Даже если сложить их очки, вторая попытка вам бы не понадобилась.',
 Texans:'Вы набрали против Тампы 38, а через два тура получили 38 от Майами. В обоих матчах у проигравшего осталось меньше пятнадцати.',
 Titans:'Самым близким оказался второй матч с «Кольтс». В первом вы уступили 12:30, во втором набрали на восемь больше и пропустили на два меньше. До ничьей осталось одно владение.',
 Vikings:'Три встречи с Грин-Беем, три победы. В первой регулярке вы дважды пропускали больше, чем набрали в третьем матче. На этот раз десяти хватило. Защита оставила «Пэкерс» на нуле.'
}
const rounds={"19": "Уайлд-кард", "20": "Дивизионный раунд", "21": "Финал конференции", "23": "Супербоул"}
const stageName=(year,week)=>'С'+year+' '+(rounds[week]||'Н'+week)
const order=['Сезоны','Матч года',0,'Стиль',1,'Герой',2,3,'Нервы',4,5,'Итоги']
const pageNo=n=>String(n+1).padStart(2,'0')
let active,index=0,draw,version=0
const paper='#fff6df',ink='#09162b',gold='#ffd050',red='#ff544e',blue='#89ceff'
function rect(x,y,w,h,c){ctx.fillStyle=c;ctx.fillRect(x,y,w,h)}
function text(s,x,y,size,c=paper,w=960,font='Oswald',align='left'){
 ctx.fillStyle=c;ctx.font=(font==='Anton'?'400 ':'700 ')+size+'px '+font;ctx.textAlign=align;ctx.fillText(String(s),x,y,w)
}
function mid(s,y,size,c,w,font){text(s,540,y,size,c,w,font,'center')}
function tilt(x,y,r,fn){ctx.save();ctx.translate(x,y);ctx.rotate(r);fn();ctx.restore()}
function disk(x,y,r,c){ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()}
function rays(x,y,color){for(let j=0;j<36;j++)tilt(x,y,j*Math.PI/18,()=>{ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(1700,-45);ctx.lineTo(1700,45);ctx.fill()})}
function badge(im,x,y,r){disk(x,y,r,paper);ctx.drawImage(im,x-r*.92,y-r*.92,r*1.84,r*1.84)}
function stripe(s,x,y,w,c,fg,r=-.07){tilt(x,y,r,()=>{rect(0,0,w,88,c);text(s,w/2,61,44,fg,w-36,'Golos','center')})}
const tracks=order.map((_,i)=>{
 const b=document.createElement('button')
 b.innerHTML='<span><i></i></span>'
 b.onclick=()=>showSlide(i)
 el('tracks').append(b)
 return b
})
let timer,paused=false
const music=el('music'),sound=el('sound'),soundKey='mega.wrapped.2026.music'
music.volume=.55
function setSound(on){
 sound.setAttribute('aria-pressed',String(on))
 sound.title=on?'Выключить музыку':'Включить музыку'
}
try{setSound(localStorage.getItem(soundKey)!=='off')}catch{setSound(true)}
function playMusic(){
 if(document.hidden||sound.getAttribute('aria-pressed')==='false'||!music.paused)return
 music.play().catch(error=>{
  if(error.name!=='AbortError')setSound(false)
 })
}
sound.onclick=()=>{
 const on=sound.getAttribute('aria-pressed')==='false'
 setSound(on)
 try{localStorage.setItem(soundKey,on?'on':'off')}catch{}
 if(!on)music.pause()
 else if(timer?.playState==='running')playMusic()
}
function playback(){
 if(!timer)return
 const done=timer.playState==='finished'
 if(done||paused||document.hidden){
  if(!done)timer.pause()
  music.pause()
  if(done)music.currentTime=0
 }else{
  timer.play()
  playMusic()
 }
 const state=done?2:paused?1:0
 el('play').querySelectorAll('svg').forEach((icon,i)=>icon.style.display=i===state?'':'none')
 el('play').querySelector('span').textContent=['Пауза','Продолжить','Сначала'][state]
}
el('play').onclick=()=>{
 if(timer.playState==='finished')showSlide(0)
 else{paused=!paused;playback()}
}
document.addEventListener('visibilitychange',playback)
function showSlide(n){
 if(!draw||n<0||n>=order.length)return
 timer?.cancel()
 index=n
 const [heading,body,split,tag]=draw(index)
 const story=teams[active].stories[order[index]]
 const facts=story?[story]:index===order.length-1?teams[active].stories:[]
 const figures=facts.map(s=>s.focus+' · '+s.label+' — '+s.value)
 canvas.setAttribute('aria-label',[active+' · '+heading,body,...split.flat(),...figures].join('. '))
 const copy=el('wrapText')
 copy.innerHTML='<div class="tag"></div><h2></h2><p></p><div class="seasonRows"></div>'
 copy.firstChild.textContent=pageNo(index)+' / '+order.length+'　·　'+(tag||order[index])
 copy.querySelector('h2').textContent=heading
 copy.querySelector('p').textContent=body
 split.forEach((item,i)=>{
  const [label,detail]=Array.isArray(item)?item:['С'+(i+1),item]
  const row=document.createElement('div')
  if(label){
   const b=document.createElement('strong')
   b.textContent=label;row.append(b,' ')
  }
  row.append(detail)
  copy.lastChild.append(row)
 })
 linkClubs(el('wrapText'))
 tracks.forEach((b,j)=>{
  b.classList.toggle('past',j<index)
  b.setAttribute('aria-current',j===index?'step':'false')
 })
 el('backSlide').disabled=index===0
 el('forthSlide').disabled=index===order.length-1
 timer=tracks[index].querySelector('i').animate({transform:['scaleX(0)','scaleX(1)']},{duration:15000,fill:'forwards'})
 timer.onfinish=e=>{
  if(e.target!==timer)return
  if(index===order.length-1)playback()
  else showSlide(index+1)
 }
 playback()
}
function paragraph(s,y,color,w=950){
 let size=49,lines
 do{
  ctx.font='700 '+size+'px Golos'
  lines=['']
  for(const word of s.split(' ')){
   const line=(lines.at(-1)+' '+word).trim()
   if(ctx.measureText(line).width>w)lines.push(word)
   else lines[lines.length-1]=line
  }
  if(lines.length<=4)break
  size-=1
 }while(size>28)
 lines.forEach((v,j)=>mid(v,y+(j-(lines.length-1)/2)*size*1.22,size,color,w,'Golos'))
}
function feature(s,mark,image,rival,accent){
 const {game,meetings,run,title,value,label,focus,body}=s
 const score=game&&game[2]+':'+game[3],club=active.toUpperCase()
 const player=game&&focus!==active+' — '+s.opp
 const when=game?stageName(game[0],game[1]).toUpperCase():s.playoffs?'ПЛЕЙ-ОФФ':'ЗА ГОД'
 const context=game?when+'    ·    '+teams[active].code+'  '+score+'  '+teams[s.opp].code:focus
 const rows=[]
 if(player||!game&&!meetings)rows.push([game?'Игрок':'',focus])
 if(game){
  rows.push([stageName(game[0],game[1]),active+' '+score+' '+s.opp])
  rows.push(['Ярды атаки',game[4]+' : '+game[5]])
 }
 if(meetings)for(const [year,week,us,them] of meetings)rows.push([stageName(year,week),active+' '+us+':'+them+' '+s.opp])
 if(meetings){
  rect(0,0,1080,1350,paper)
  mid(title.toUpperCase(),249,108,ink,970)
  rect(0,305,540,355,accent);rect(540,305,540,355,teams[s.opp].color)
  rect(0,305,1080,355,'#09162b66')
  for(const [logo,x,t] of [[mark,270,club],[rival,810,s.opp.toUpperCase()]]){
   badge(logo,x,452,117);text(t,x,632,50,paper,470,'Oswald','center')
  }
  mid(value,855,207,ink,960,'Anton')
  mid('СУММА ОЧКОВ ЗА ВСЕ ВСТРЕЧИ',918,43,ink)
  const w=988/meetings.length
  meetings.forEach(([year,week,a,b],j)=>{
   const x=46+w*j
   rect(x+4,950,w-8,154,ink)
   text(stageName(year,week),x+w/2,995,36,paper,w-14,'Oswald','center')
   text(a+':'+b,x+w/2,1082,80,a>b?gold:blue,w-20,'Anton','center')
  })
  paragraph(body,1238,ink)
 }else if(run){
  rect(0,0,1080,1350,ink)
  rect(0,100,1080,605,accent);rays(795,420,'#ffffff1d');rect(0,100,1080,605,'#09162b77')
  text(title.toUpperCase(),54,255,124,paper,965)
  text(value,52,606,318,gold,610,'Anton');badge(mark,827,474,158)
  stripe(label.toUpperCase(),45,675,975,paper,ink,-.04)
  text(focus,60,851,57)
  const w=962/run.length
  run.forEach((n,j)=>{
   rect(59+j*w,906,w-6,99,n>0?gold:blue)
   text(n>0?'В':'П',59+(j+.5)*w-3,978,56,ink,w-12,'Oswald','center')
  })
  mid('В — ПОБЕДА     /     П — ПОРАЖЕНИЕ',1068,34,blue)
  paragraph(body,1218,paper)
 }else if(player||!game){
  rect(0,0,1080,1350,ink)
  disk(885,581,570,accent);rays(813,570,'#ffffff10');rect(0,100,1080,864,'#09162b70')
  text(title.toUpperCase(),53,260,122,paper,972)
  if(image)ctx.drawImage(image,389,192,753,753)
  else badge(mark,830,554,180)
  text(value,50,612,318,gold,563,'Anton')
  text(label.toUpperCase(),58,707,61,paper,560)
  stripe(focus.toUpperCase(),42,827,995,paper,ink,-.06)
  rect(0,940,1080,410,ink)
  mid(game?context:club+'    ·    '+when,1021,52,gold)
  paragraph(body,1199,paper)
 }else{
  rect(0,0,1080,1350,paper)
  mid(title.toUpperCase(),253,116,ink,965)
  tilt(-48,351,-.055,()=>{
   rect(0,0,1200,460,accent)
   rect(0,0,1200,460,'#09162b88')
   text(value,426,342,315,gold,670,'Anton','center')
   badge(mark,878,155,116);badge(rival,974,316,97)
  })
  mid(label.toUpperCase(),914,87,ink,962)
  stripe(context,117,973,846,ink,paper,-.025)
  paragraph(body,1209,ink)
 }
 return [title,body,rows,s.playoffs?'Плей-офф':game&&rounds[game[1]]?rounds[game[1]]:meetings?'Личные встречи':run?'Серия':player?'Игрок матча':game?'Из протокола':'За год']
}
async function render(t){
 let request=++version
 // Start on the club click, before image decoding consumes the user gesture.
 playMusic()
 el('error').textContent=''
 const o=teams[t],{a,b,card,color,leader}=o
 const rows=games.filter(g=>g.slice(0,2).includes(t)).sort((a,b)=>a[6]-b[6]||a[7]-b[7])
 const win=g=>g[0]===t,diff=g=>g[5]*(win(g)?1:-1),won=list=>list.filter(win).length,record=list=>won(list)+'–'+(list.length-won(list))
 const best=rows.reduce((a,b)=>diff(a)>=diff(b)?a:b),other=best[win(best)?1:0],close=rows.filter(g=>g[5]<=8)
 const player=card[4].split(' · ')[0],total=leader[0]+leader[1],second=b[0]>0
 const unit={one:'КАСАНИЕ',few:'КАСАНИЯ',many:'КАСАНИЙ'}[new Intl.PluralRules('ru').select(total)]
 const pct=r=>fmt(100*r[3]/r[4])+'%',base=second?b:a,season=second?'СЕЗОН 2':'СЕЗОН 1'
 const load=async src=>{let im=new Image();im.src=src;await im.decode();return im}
 const art=await Promise.all(o.stories.map(s=>Promise.all([s.photo&&load(portraitSrc(s.photo)),s.opp&&load(teams[s.opp].img)])))
 const [portrait,mark,opp]=await Promise.all([load(portraitSrc(o.face)),load(o.img),load(teams[other].img),
  document.fonts.load('400 50px Anton','MEGA'),document.fonts.load('700 50px Oswald','СЕЗОН TD'),document.fonts.load('700 50px Golos','СЕЗОН TD')])
 if(request!==version)return
 active=t
 tracks.forEach((button,j)=>{
  const topic=order[j]
  button.title=typeof topic==='number'?o.stories[topic].title:topic
  button.setAttribute('aria-label',button.title)
 })
 const score=win(best)?best[2]+':'+best[3]:best[3]+':'+best[2]
 const playoff=rows.filter(g=>rounds[g[7]])
 const hasPost=playoff.length>0
 const superBowl=playoff.find(g=>g[7]===23)
 const distinction=superBowl?(win(superBowl)?'ЧЕМПИОН С1':'ФИНАЛИСТ СУПЕРБОУЛА'):''
 const league=hasPost?'С1 + ПЛЕЙ-ОФФ + С2':second?'С1 + С2':'С1',accent=color.toLowerCase()===ink?red:color
 const tight=close.length?record(close):'—',net=a[1]+b[1]-a[2]-b[2]
 const gap=second?100*(b[3]/b[4]-a[3]/a[4]):0
 const name=t.toUpperCase(),share=fmt(100*total/leader[4])+'%'
 const years=[a,b].map((r,j)=>rows.filter(g=>g[6]===j+1))
 const slices=f=>years.map((l,j)=>[j===0&&hasPost?'С1 с плей-офф':'С'+(j+1),l.length?f(l,[a,b][j],j):'Нет матчей без форсов'])
 const [peak,yards,times,td]=o.peak,[successor,now,sum]=o.change
 const splitHero=([n,y,d])=>n?n+' кас. · '+y+' ярд. · '+d+' TD':'Без касаний за '+t
 const regular=years[0].filter(g=>!rounds[g[7]])
 const recordLine=(label,list)=>[label,list.length?record(list)+' · очки '+[0,1].map(side=>list.reduce((sum,g)=>sum+g[win(g)?2+side:3-side],0)).join(':'):'Нет матчей без форсов']
 const splitRecord=[recordLine('С1',regular),...(hasPost?[recordLine('Плей-офф',playoff)]:[]),recordLine('С2',years[1])]
 const rivals=card.slice(2,4).filter(s=>s!=='Нет такой пары').join(', ')
 const one=close.filter(g=>g[5]===1)
 const behind=rows.filter(g=>g[4]*(win(g)?1:-1)<0)
 const notes={
 'Сезоны':[t+' · '+record(rows),yearbook[t]+(rivals?' Личные встречи — '+rivals+'.':''),splitRecord],
 'Матч года':[win(best)?'Самая крупная победа':'Ближе всего к победе',t+' — '+other+' · '+score+'. '+(win(best)?'Запас':'Отставание')+' в очках — '+best[5]+'. '+(card[1]!=='Без поражений'&&win(best)?'Минимальное поражение — '+card[1]+'.':''),slices(l=>{
 const g=l.reduce((a,b)=>diff(a)>=diff(b)?a:b)
 return (win(g)?'Лучшая победа':'Ближе всего')+' · '+g[win(g)?1:0]+' '+(win(g)?g[2]+':'+g[3]:g[3]+':'+g[2])+' · '+(rounds[g[7]]||'Н'+g[7])
 })],
 'Стиль':[second?(gap>0?'Чаще выносим':'Чаще бросаем'):'Так играли в первом сезоне','Доля выноса среди всех пасов, выносов и сэков — '+pct(a)+(second?' → '+pct(b)+'. Изменение за сезон '+sign(gap)+' п. п.':'.')+' В матчах, где уступили по ярдам атаки, ваш баланс — '+record(behind)+'.',slices((l,r,j)=>'За игру · вынос '+fmt(r[3]/r[0])+' · пас '+fmt(o.pass[j]/r[0])+' · сэки '+fmt((r[4]-r[3]-o.pass[j])/r[0]))],
 'Герой':[player,total+' из '+leader[4]+' касаний клуба ('+share+'). Лучший матч по ярдам — '+peak+'. За '+times+' кас. набрал '+yards+' ярд.'+(td?' и '+td+' TD.':'.')+(successor?' Во второй регулярке лидирует '+successor+' ('+now+' кас., за год '+sum+').':''),slices((l,r,j)=>splitHero(o.splits[j]))],
 'Нервы':['В одно владение · '+tight,close.length?'Матчей с разницей до восьми очков — '+close.length+' из '+rows.length+'. '+(one.length?'С разницей в одно очко — '+record(one)+'.':'Матчей с разницей в одно очко не было.'):'Во всех играх разница превысила восемь очков.',slices(l=>{
 let c=l.filter(g=>g[5]<=8)
 return c.length?record(c)+' · очки в этих играх '+c.reduce((n,g)=>n+g[win(g)?2:3],0)+':'+c.reduce((n,g)=>n+g[win(g)?3:2],0):'Без близких матчей'
 })],
 'Итоги':['Ваш постер · '+t,o.record+' в лиге. '+(card[5]!=='Нет данных'?'Новичок второго сезона — '+card[5]+'.':''),splitRecord]}
 draw=i=>{
 const topic=order[i]
 let note=notes[topic]
 rect(0,0,1080,1350,topic==='Матч года'||topic==='Нервы'?paper:ink)
 if(typeof topic==='number'){
  note=feature(o.stories[topic],mark,...art[topic],accent)
 }else if(topic==='Сезоны'){
 rect(0,0,1080,1350,accent);rays(550,563,'#ffffff25')
 rect(0,0,1080,1350,'#07132366')
 mid(name,325,212,paper,982,'Anton')
 mid('2026',839,505,'#ffffff30',1070,'Anton')
 ctx.save()
 ctx.shadowColor=paper
 for(const [x,y] of [[-5,0],[5,0],[0,-5],[0,5]]){
  ctx.shadowOffsetX=x;ctx.shadowOffsetY=y
  ctx.drawImage(mark,288,318,504,504)
 }
 ctx.restore()
 tilt(-35,861,-.08,()=>{rect(0,0,1200,316,ink);text(record(rows),80,261,236,gold,610,'Anton');text('ПОБЕДЫ',746,126,69);text('ПОРАЖЕНИЯ',746,206,62,paper,330)})
 const records='С1   '+record(regular)+(hasPost?'    /    ПЛЕЙ-ОФФ   '+record(playoff):'')+'    /    С2   '+(second?record(years[1]):'БЕЗ ИГР')
 stripe(records,hasPost?61:193,1164,hasPost?958:716,paper,ink,-.045)
 if(distinction)mid(distinction,1300,52,gold)
 }else if(topic==='Матч года'){
 mid(win(best)?'ПОБЕДА ГОДА':'ПОЧТИ ВЗЯЛИ',264,143,ink)
 tilt(-90,356,-.06,()=>{rect(0,0,1320,499,ink);rect(0,0,640,499,accent);rect(0,0,640,499,'#07132340');rect(640,0,700,499,teams[other].color);rect(640,0,700,499,'#07132344')})
 badge(mark,274,542,175);badge(opp,806,542,175)
 text(name,270,768,48,paper,460,'Oswald','center');text(other.toUpperCase(),800,768,48,paper,460,'Oswald','center')
 mid(score,1110,307,ink,970,'Anton')
 stripe('СЕЗОН '+best[6]+'   /   '+(rounds[best[7]]?.toUpperCase()||'НЕДЕЛЯ '+best[7]),236,1173,612,gold,ink,-.04)
 }else if(topic==='Стиль'){
 rect(0,0,1080,1350,'#102d44')
 for(let y=130;y<1300;y+=105){rect(0,y,1080,3,'#ffffff25');for(let x of [70,995])for(let n=1;n<5;n++)rect(x,y+n*21,18,3,'#ffffff61')}
 text('ПО ЗЕМЛЕ',58,296,161);text(pct(base),52,608,280,gold,968,'Anton')
 text('Доля выноса   /   '+season,64,693,47,paper,950,'Golos')
 ;[a,b].forEach((r,j)=>{if(!r[0])return
 let y=801+j*163,w=945*r[3]/r[4]
 text('СЕЗОН '+(j+1)+(j===0&&hasPost?' С ПЛЕЙ-ОФФ':'')+'    '+pct(r),65,y,44)
 rect(65,y+22,945,74,blue);rect(65,y+22,w,74,gold)
 for(let x=1;x<20;x++)rect(65+x*47.25,y+22,4,74,ink)
 })
 text('Вынос',65,1136,41,gold);text('Пас и сэки',1010,1136,41,blue,460,'Oswald','right')
 text(second?sign(gap)+' п. п. за сезон':'Без игр во втором сезоне',64,1240,66)
 }else if(topic==='Герой'){
 disk(755,712,590,accent);disk(755,712,590,'#09162b66');rays(725,709,'#ffffff12')
 text('КОМУ МЯЧ?',56,257,142)
 text(total,46,646,350,gold,568,'Anton');text(unit,60,733,68)
 ctx.drawImage(portrait,186,280,970,970)
 stripe(player.toUpperCase(),40,990,999,paper,ink,-.07)
 rect(0,1090,1080,260,ink)
 mid(leader[0]+' ATT     /     '+leader[1]+' REC     /     '+leader[3]+' TD',1203,72)
 mid((hasPost?'С1 С ПЛЕЙ-ОФФ   ':'С1   ')+o.splits[0][0]+'     /     С2   '+(second?o.splits[1][0]:'—')+'     ·     '+share+' КАСАНИЙ КЛУБА',1284,39,gold)
 }else if(topic==='Нервы'){
 mid('НА ТОНЕНЬКОГО',269,120,ink);mid(tight,602,293,ink,960,'Anton')
 mid('ПОБЕДЫ И ПОРАЖЕНИЯ В ОДНО ВЛАДЕНИЕ',685,41,ink)
 rect(0,761,1080,370,ink)
 const w=940/Math.max(1,close.length)
 close.forEach((g,j)=>{let h=17*g[5];rect(70+j*w+w*.14,win(g)?941-h:950,w*.72,h,win(g)?gold:red)})
 rect(65,943,950,5,paper)
 text('ПОБЕДЫ',60,1203,44,ink);text('ПОРАЖЕНИЯ',1020,1203,44,ink,500,'Oswald','right')
 rect(60,1225,183,17,gold);rect(760,1225,260,17,red)
 mid('Каждый столбик — разница в очках. Слева ранние матчи.',1305,34,ink,970,'Golos')
 }else{
 rect(0,0,1080,1350,ink)
 rect(0,100,1080,478,accent);rays(821,358,'#ffffff20');rect(0,100,1080,478,'#09162b77')
 badge(mark,111,205,70)
 text(name,208,253,139,paper,447,'Anton')
 text(record(rows),42,461,190,gold,534,'Anton')
 text('РАЗНИЦА ОЧКОВ   '+(net>0?'+':'')+net,53,531,44,paper,512)
 ctx.drawImage(portrait,495,44,632,632)
 tilt(-14,587,-.038,()=>{
  rect(0,0,1130,237,ink);rect(0,0,1130,9,gold)
  text(player.toUpperCase(),64,85,66,paper,975)
  text(total+' '+unit+'    /    '+leader[2]+' ЯРД.    /    '+leader[3]+' TD',65,143,41,gold,972)
 })
 rect(0,755,1080,595,ink)
 ;[[score,'МАТЧ С '+teams[other].code],[tight,'В ОДНО ВЛАДЕНИЕ'],[fmt(100*(a[3]+b[3])/(a[4]+b[4]))+'%','ВЫНОС ЗА ГОД']].forEach(([v,l],j)=>{
  const x=180+j*360
  text(v,x,832,84,paper,315,'Anton','center')
  text(l,x,881,34,blue,330,'Oswald','center')
 })
 rect(0,912,1080,438,paper)
 rect(538,930,3,402,'#09162b44')
 o.stories.forEach((s,j)=>{
  const x=35+(j%2)*535,y=920+Math.floor(j/2)*139
  const side=s.game&&s.focus===active+' — '+s.opp
  let sub=s.focus
  if(side){
   const code=teams[s.opp].code
   const ref=rounds[s.game[1]]||(s.label.includes(code)?stageName(s.game[0],s.game[1]):code)
   sub=ref+'  ·  '+s.game[2]+':'+s.game[3]
  }
  if(j>1)rect(x,y,475,2,'#09162b44')
  text(s.value,x+80,y+100,77,ink,162,'Anton','center')
  text(s.label.toUpperCase(),x+185,y+62,37,ink,293)
  text(sub,x+185,y+109,33,'#285573',294,'Golos')
 })
 }
 rect(0,0,1080,100,ink);text('MEGA WRAPPED',50,70,53,paper,330,'Anton');text(o.code+'  /  '+(topic==='Итоги'&&distinction?distinction:league)+'  /  2026',630,65,35,gold,448,'Oswald','center');text(pageNo(i)+'   /   '+order.length,1028,65,37,paper,205,'Oswald','right')
 return note
 }
 paused=false
 el('save').before(sound)
 el('picker').hidden=true
 el('story').hidden=false
 showSlide(0)
 window.scrollTo(0,0)
 canvas.focus({preventScroll:true})
 document.querySelector('#clubs .favorite')?.classList.remove('favorite')
 el(o.code).classList.add('favorite')
 try{localStorage.setItem(key,o.code)}catch{}
}
el('choose').onclick=()=>{
 timer.cancel()
 timer=draw=null
 music.pause()
 music.currentTime=0
 document.querySelector('#picker h1').before(sound)
 el('story').hidden=true
 el('picker').hidden=false
 el(teams[active].code).focus()
}
el('backSlide').onclick=()=>showSlide(index-1)
el('forthSlide').onclick=()=>showSlide(index+1)
let start=null,swiped=false
canvas.onpointerdown=e=>{start=e.clientX;swiped=false;if(canvas.hasPointerCapture(e.pointerId)===false&&e.isTrusted)canvas.setPointerCapture(e.pointerId)}
canvas.onpointercancel=()=>{start=null}
canvas.onpointerup=e=>{if(start!==null&&Math.abs(start-e.clientX)>40){swiped=true;showSlide(index+(start>e.clientX?1:-1))}start=null}
canvas.onclick=e=>{if(!swiped)showSlide(index+(e.offsetX<canvas.clientWidth*.35?-1:1))}
document.addEventListener('keydown',e=>{
 if(!draw||e.altKey||e.ctrlKey||e.metaKey)return
 if(e.key==='ArrowLeft'||e.key==='ArrowRight')showSlide(index+(e.key==='ArrowLeft'?-1:1))
 else if(e.key==='Escape')el('choose').click()
 else if(e.key===' '&&!e.target.closest('button,a'))el('play').click()
 else if(e.key==='Enter'&&e.target===canvas)showSlide(index+1)
 else return
 e.preventDefault()
})
let pref=new URLSearchParams(location.search).get('my')
try{pref=pref||localStorage.getItem(key)}catch{}
for(const img of document.querySelectorAll('.lineup img'))img.src=portraitSrc(teams[img.dataset.team].face)
for(const t of names){
 const b=document.createElement('button'),img=new Image()
 b.id=teams[t].code
 if(pref===b.id)b.classList.add('favorite')
 img.src=teams[t].img;img.alt=''
 b.append(img,t)
 b.onclick=()=>render(t).catch(error=>{
  music.pause()
  console.error(error)
  el('error').textContent='Не удалось загрузить карточки. Попробуйте выбрать команду ещё раз.'
 })
 el('clubs').append(b)
}
el('save').onclick=()=>{let a=document.createElement('a');a.href=canvas.toDataURL();a.download='MEGA-2026-'+active+'-'+pageNo(index)+'.png';a.click()}
