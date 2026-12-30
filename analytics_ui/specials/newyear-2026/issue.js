Magazine.renderHead()
if(MEGA.weeklyHistory.some(w=>w.weekIndex===6 && w.period.complete)){
 document.getElementById('annualPeriod').innerHTML='<a href="edition.html?week=6#scores">Неделя 7 · все 13 матчей ↗</a>'
}
document.addEventListener('click',event=>{
 const link=event.target.closest('#annual a[href^="#"]')
 if(!link||event.ctrlKey||event.metaKey||event.shiftKey)return
 event.preventDefault()
 location.hash=link.hash
})
const {teams,games,homeTeams,stats,board,fg}=snapshot
for(const t of Object.keys(teams))teams[t].img=MegaUI.src(t)
const el=id=>document.getElementById(id),all=s=>[...document.querySelectorAll(s)],fmt=x=>x.toLocaleString('ru-RU',{minimumFractionDigits:1,maximumFractionDigits:1}),sign=x=>(x>0?'+':'')+fmt(x);
const logo=t=>'<img alt="" class="logo" src="'+teams[t].img+'">';
{
 const gold='#ffda87',paper='#fff9ec',muted='#a9bed2',red='#ff8982'
 const label=(x,y,n,color=paper,size=15)=>`<text x="${x}" y="${y}" text-anchor="middle" fill="${color}" font-size="${size}">${n}</text>`
 const rect=(x,y,w,h,c=gold)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`
 const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('')
 const cells=(a,draw)=>a.map((v,i)=>draw(v,(i+.5)*320/a.length,320/a.length,i)).join('')
 const ball=(x,y,c)=>`<ellipse cx="${x}" cy="${y}" rx="7" ry="4" transform="rotate(-32 ${x} ${y})" fill="${c}"/>`
 const players=[
 ['49ers','#aa0000','Brock Purdy','555223173','51','INT','Почтальон года','Брок Пёрди доставил соперникам 38 мячей в первой регулярке и ещё 13 во второй. В декабре почта особенно загружена.',
 'Перехваты · золотым С1, белым С2',repeat(51,i=>ball(10+i%17*18.7,12+Math.floor(i/17)*18,i<38?gold:paper))],
 ['Colts','#124779','Alec Pierce','555223117','7','TD','Без тачдауна не ухожу','За первую регулярку Алек Пирс поймал 38 пасов и занёс трижды. В первом же матче нового сезона против Тампы занёс ещё три. Хватило четырёх приёмов. С тех пор добавляет ровно по одному TD за игру.',
 'С2 · приёмы по матчам, золотым отмечены TD',cells([4,2,3,3,5],(v,x,w,i)=>repeat(v,j=>{const td=j<(i?1:3),left=x-v*6+j*12;return rect(left,7,11,29,td?gold:'#37516a')+label(left+5.5,26,td?'TD':'·',td?'#092139':paper,7)})+label(x,55,['TB','NE','NYJ','CAR','LV'][i],muted,12))],
 ['Broncos','#d94d18','Jeremy Crawshaw','555221568','51','очко','Мне и трёх хватит','Денвер за первую регулярку набрал 248 очков. Джереми Кроушоу принёс 51 одними филд-голами. Каждый пятый балл — с его ноги.',
 'С1 · золотым отмечены 17 из 26 попыток',repeat(26,i=>{const x=9+i%13*25,y=5+Math.floor(i/13)*29;return `<path d="M${x-6} ${y}v12h12v-12m-6 12v9" fill="none" stroke="${i<17?gold:'#58718a'}" stroke-width="2"/>`})],
 ['Browns','#c5440f','Nick Taylor','555224124','40','выносов','Повторить за сорок','В первой регулярке Квиншон Джадкинс занёс за Кливленд шесть раз по земле. Ему понадобилось 210 выносов. Ник Тейлор уложился в 40. Два из шести — против чемпионов.',
 'Выносы · у обоих по 6 TD',rect(98,6,210,17,muted)+rect(98,34,40,17)+label(45,20,'Джадкинс')+label(45,48,'Тейлор')+label(282,20,210,'#092139')+label(155,48,40,gold)],
 ['Vikings','#512d84','Jake Golday','555221951','4+4','INT','Досрочная сдача','Первый перехват Джейка Голдея в прошлом сезоне случился в девятом туре. В этом до девятого ещё не дошли, а весь прошлогодний план уже выполнен.',
 'В каких турах Голдей ловил чужие пасы',[[9,11,16,18],[1,2,6,7]].map((a,i)=>label(14,20+i*28,'С'+(i+1))+repeat(18,j=>rect(33+16*j,5+i*28,14,20,a.includes(j+1)?gold:'#304b66')+(a.includes(j+1)?label(40+16*j,20+i*28,j+1,'#092139',11):''))).join('')],
 ['Saints','#947344','Travis Etienne Jr','555221784','−7','ярдов','Дайте лучше в руки','Против Аризоны Трэвис Этьенн поймал три мяча и потерял семь ярдов. Ещё четырнадцать раз мяч ему просто вложили в руки. Так получилось 122 ярда и тачдаун.',
 'С2 · неделя 6 · приём и вынос',rect(62,6,2,49,paper)+rect(51,21,11,18,red)+rect(64,21,198,18)+label(30,36,'−7',red,19)+label(288,36,'+122',gold,19)],
 ['Chargers','#0069a3','Tarheeb Still','555223547','100','ярдов','Обратная доставка','В первом туре Тархиб Стилл дважды перехватил мяч у Аризоны. На двух возвратах набрал ровно длину поля. В тот же день ещё и занёс.',
 'С1 · суммарная длина возвратов в первом туре',rect(10,8,300,42,'#275e55')+repeat(11,i=>rect(10+i*30,8,1,42,muted))+'<path d="M14 30H303l-12 -9m12 9-12 9" stroke="#ffda87" stroke-width="4" fill="none"/>'+label(160,24,'100',paper,14)],
 ['Panthers','#006d99','Isaiah Holliday','555221100','7/7','пик','Зачем мне первый раунд','Седьмой пик седьмого раунда, Айзея Холлидей, уже бросил 15 тачдаунов. В матче с Хьюстоном решил занести сам. Итог шести выносов — минус два ярда и один TD.',
 'С2 · пасовые TD по матчам',cells([4,0,1,3,3,2,2],(v,x,w)=>rect(x-17,56-v*9,34,v*9||1)+label(x,49-v*9,v))],
 ['Steelers','#846207','Jalen Ramsey','555223182','238','ярдов','Чужие пасы вкуснее','В Сиэтле Джейлен Рэмзи вернул два перехвата на 127 ярдов. У всего «Питтсбурга» на приёме — 117. А за сезон у Рэмзи уже 238 ярдов на возвратах.',
 'С2 · ярды на возвратах перехватов',cells([48,63,127],(v,x,w,i)=>label(x,15,['AZ','CLE','SEA'][i],muted,13)+rect(x-42,21,84*v/127,12)+label(x,52,v,gold,16))]
 ]
 const clubs=[
 ['Giants','#174786','9','побед','Ярды заканчиваются, победы остаются','Девять раз «Джайентс» уступали по ярдам и выигрывали матч. Суммарно недобрали 547 ярдов. Из них 201 — в финале NFC против Далласа. Счёт? 14:7.',
 'Дефицит ярдов в девяти победах',cells([39,14,11,52,138,11,201,46,35],(v,x,w)=>rect(x-11,2,22,v*.19,v===201?gold:muted)+label(x,56,v,v===201?gold:paper,13))],
 ['Vikings','#532e85','8','побед','Пас — это слабость','За год в лиге 38 раз побеждали без пасового тачдауна. Восемь таких побед у Миннесоты. У «Атланты» и «Чарджерс» — по три. Как-то раз без единого пасового TD набрали 35 очков.',
 'Победы без пасового TD · золотым Миннесота',repeat(38,i=>ball(10+(i%13)*25,10+Math.floor(i/13)*19,i<8?gold:'#65829c'))],
 ['Panthers','#006e9d','21','INT','Мы свою работу сделали','В шести поражениях Каролины защита перехватила минимум три мяча за матч. Против Вашингтона забрали четыре. И проиграли 0:33. Хорошо бы послушать, о чём говорили в раздевалке.',
 'Перехваты в этих шести поражениях',cells([3,5,3,3,4,3],(v,x,w,i)=>repeat(v,j=>ball(x,46-j*9,gold))+label(x,60,['GB','CIN','PIT','ATL','WAS','ATL'][i],muted,11))],
 ['Chiefs','#b8202d','×3','','Ctrl+C, Ctrl+V','Под конец регулярки — 28:23 с «Чарджерс». В финале AFC — 28:23 с «Пэтриотс». Новый сезон начали с Денвера. Вы уже знаете, чем всё закончилось.',
 'Единственная команда с тремя одинаковыми победами',cells(['LAC','NE','DEN'],(v,x)=>label(x,15,v,muted,13)+rect(x-48,20,96,39,'#06182a')+label(x,49,'28:23',gold,24))],
 ['49ers','#aa0000','6','очков','Стабильность — признак мастерства','Пятый тур — шесть очков. Шестой — шесть. Седьмой — шесть. Потом немного поэкспериментировали и ещё дважды вернулись к проверенной схеме. Общий счёт — 30:182.',
 'С1 · туры с шестью очками',cells([5,6,7,10,17],(v,x)=>label(x,36,'6',gold,36)+label(x,57,'Н'+v,muted,12))],
 ['Rams','#124e9a','2–5','','Валидол года','Семь матчей с разницей до трёх очков, больше всех в лиге. Пять проиграли. Обиднее всего — 27:28 с Вашингтоном и 6:7 с Грин-Беем.',
 'Разница в очках · синим отмечены победы',rect(0,29,320,1,muted)+cells([-3,-3,-1,-1,3,-3,3],(v,x)=>rect(x-14,v>0?30-v*5:30,28,Math.abs(v)*5,v>0?'#84c9ff':red)+label(x,v>0?12:59,v>0?'+3':v, paper,13))],
 ['Jaguars','#006778','5–0','','Экономия бюджета','Пять раз Джексонвилл обходился без единого панта. Пять побед с общим счётом 156:68. В трёх из этих матчей набрали ровно по 27 очков.',
 'Пять побед без пантов',cells(['41:6','27:7','27:23','27:10','34:22'],(v,x)=>label(x,25,v,gold,16)+label(x,48,'0 PNT',muted,12))],
 ['Commanders','#791e39','1 987','ярдов','А можно без «Джайентс»?','Пять раз Вашингтон набирал 350 ярдов и больше, но проигрывал. В трёх случаях на другой стороне поля были «Джайентс». В двух из них они положили по 49 очков.',
 'Ярды в поражениях · шкала от 300',cells([475,438,365,357,352],(v,x,w,i)=>label(x,15,v,paper,14)+rect(x-22,39-(v-300)/9,44,(v-300)/9,[0,1,4].includes(i)?gold:muted)+label(x,56,['NYG','NYG','ATL','AZ','NYG'][i],muted,12))],
 ['Chargers','#00669e','21','очко','Всё по инструкции','Шесть раз «Чарджерс» набирали ровно 21 очко. В Wild Card «Стилерс» не набрали в ответ ни одного. Дважды 21 очка не хватило. Оба раза — против Канзас-Сити.',
 'Сколько набрал соперник · черта на 21',cells([14,35,18,0,31,7],(v,x)=>rect(x-12,54-v,24,v||1,v>21?red:gold)+label(x,48-v,v,paper,13))+'<path d="M0 33h320" stroke="#fff" stroke-dasharray="4 4"/>'],
 ]
 // Each trophy engraving uses a 40 × 40 grid, with even-odd cutouts.
 const icons={
  555223173:['Письмо для чужого защитника','M2 14L20 2L38 14V34H2ZM6 15L20 24L34 15ZM6 19V31L15 25ZM34 19V31L25 25Z'],
  555223117:['Пять игр подряд с тачдауном','M7 3H33V10H15V16H24Q34 16 34 27Q34 38 20 38Q7 38 6 28H14Q15 32 20 32Q26 32 26 27Q26 22 20 22H7Z'],
  555221568:['Три очка в кармане','M3 4H8V24H32V4H37V29H23V38H17V29H3ZM13 7Q13 2 20 2Q27 2 27 8Q27 11 24 12Q27 13 27 16Q27 22 20 22Q13 22 13 16H18Q18 19 20 19Q22 19 22 16Q22 14 18 14V10Q22 10 22 8Q22 5 20 5Q18 5 18 7Z'],
  555224124:['Ускоренная перемотка','M1 7L19 20L1 33ZM20 7L38 20L20 33Z'],
  555221951:['План сдан досрочно','M3 7H9V2H14V7H26V2H31V7H37V36H3ZM7 14V32H33V14ZM10 23L13 20L18 25L27 16L30 19L18 31Z'],
  555221784:['Задняя передача','M3 7V22H18L13 17Q31 3 31 22V35H38V22Q38-7 8 12Z'],
  555223547:['Посылка с возвратом','M3 19L20 13L37 19L20 25ZM4 22L18 28V39L4 32ZM36 22L22 28V39L36 32ZM13 0L2 7L13 14V10Q29 5 37 15Q34 3 13 4Z'],
  555221100:['Седьмой раунд, седьмой пик','M1 8H39V16Q32 20 39 24V32H1V24Q8 20 1 16ZM7 12V16H13L8 28H12L17 15V12ZM23 12V16H29L24 28H28L33 15V12ZM20 11L16 29H19L23 11Z'],
  555223182:['Пас на обед','M8 24Q8 36 20 37Q32 36 32 24ZM10 21Q10 10 20 10Q30 10 30 21ZM17 7V1H23V7ZM2 9H5V16H7V9H9V19H7V32H4V19H2ZM37 9Q30 9 31 21H34V32H37Z'],
  Giants:['Сломанная линейка','M1 10H7V17H10V10H14V14H17V10H20L14 19L18 22L13 28H1ZM26 14H29V20H32V14H38V32H19L24 23L20 19ZM18 1H22L20 7H18ZM28 3L31 6L25 9H23Z'],
  Vikings:['Пас запрещён','M20 2a18 18 0 1 0 .1 0ZM12 9A14 14 0 0 1 31 28ZM9 12A14 14 0 0 0 28 31ZM11 28Q10 22 14 19L21 26Q17 29 11 28ZM29 12Q30 18 26 21L19 14Q23 11 29 12Z'],
  Panthers:['Защита поставила галочку','M20 2L36 7Q37 28 20 38Q3 28 4 7ZM9 19L13 15L18 20L27 10L31 14L18 28Z'],
  Chiefs:['Ксерокс на три копии','M8 3H32V11H38V28H33V36H7V28H2V11H8ZM12 7V11H28V7ZM11 23V32H29V23ZM28 14V17H34V14ZM14 26H26V29H14Z'],
  '49ers':['Однорукий бандит','M1 9H34V32H1ZM37 15a3 3 0 1 1 3 0V26H37ZM4 18q0-6 4-6q4 0 4 4H9v-1h-2v4q5-2 5 4v2q0 4-4 4t-4-4ZM7 22v4h2v-4ZM14 18q0-6 4-6q4 0 4 4H19v-1h-2v4q5-2 5 4v2q0 4-4 4t-4-4ZM17 22v4h2v-4ZM24 18q0-6 4-6q4 0 4 4H29v-1h-2v4q5-2 5 4v2q0 4-4 4t-4-4ZM27 22v4h2v-4Z'],
  Rams:['Сердце на последнем владении','M2 13Q5 -1 20 9Q35 -1 38 13Q42 22 20 37Q-2 22 2 13ZM3 20H12L16 11L21 23L24 16L28 20H37V22H27L25 20L21 30L16 18L14 22H3Z'],
  Jaguars:['Пантовый фонд','M4 22Q5 11 24 13L30 10V16L34 20H38V28H33L29 32V36H24V33H15V36H10V32L5 26H1V19H3V22ZM11 17H22V20H11ZM26 20H29V23H26ZM17 2a5 5 0 1 0 .1 0Z'],
  Commanders:['Три встречи с одним кошмаром','M5 36V17a15 15 0 0 1 30 0V36L29 31L24 36L20 31L16 36L11 31ZM14 12a3 4 0 1 0 .1 0ZM26 12a3 4 0 1 0 .1 0ZM20 21a3 4 0 1 0 .1 0Z'],
  Chargers:['Инструкция на 21 очко','M5 6H14V2H26V6H35V37H5ZM9 10V33H31V10H26V13H14V10ZM11 20Q11 15 16 15Q22 15 21 21Q21 23 16 27H21V30H11V27L17 21Q18 18 16 18Q15 18 15 20ZM22 17L26 15H29V30H25V20H22Z']
 }
 function medal(team,color,name,id,value,unit,title,copy,caption,art){
  const folder=['555221951','555223547'].includes(id)?'analytics_ui/specials/newyear-2026':'wrapped/portraits'
  const photo=id?'<img src="../../'+folder+'/'+id+'.png" alt="">':logo(team)
  const [hint,artwork]=icons[id||team]
  const badge=`<svg class="awardIcon" viewBox="0 0 100 100" role="img" aria-label="${hint}"><title>${hint}</title>
   <defs>
    <linearGradient id="cup-${id||team}">
     <stop stop-color="#df9527"/><stop offset=".18" stop-color="#fff5bf"/><stop offset=".42" stop-color="#ffdf81"/><stop offset=".74" stop-color="#f8be45"/><stop offset="1" stop-color="#b97012"/>
    </linearGradient>
   </defs>
   <g fill="url(#cup-${id||team})">
    <path d="M25 14H4Q4 44 31 48L29 41Q13 37 11 20H25ZM75 14H96Q96 44 69 48L71 41Q87 37 89 20H75Z"/>
    <path d="M43 58Q50 77 32 81V85H68V81Q50 77 57 58Z"/>
    <path d="M21 10H79L76 35Q73 56 50 65Q27 56 24 35Z"/>
    <path d="M18 4H82V10H18ZM28 86H72V95H28Z"/>
   </g>
   <path fill="#fff3ba" d="M18 4H82V6H18ZM28 86H72V88H28ZM24 13H29L31 34Q32 44 38 51Q28 43 27 34Z"/>
   <path fill="#ac5912" opacity=".58" d="M21 10H79L78.6 13H21.4ZM45 63L50 65L55 63V68H45ZM28 93H72V95H28Z"/>
   <path fill="#fffae6" d="M80 0Q81 9 89 10Q81 11 80 20Q79 11 71 10Q79 9 80 0Z"/>
   <g fill="#0a2238" fill-rule="evenodd" transform="translate(32 15) scale(.9)"><path d="${artwork}"/></g>
  </svg>`
  return `<article class="tile"><div class="pic" data-club="${team}" style="--c:${color}">${photo}${badge}<strong>${value} <small>${unit}</small></strong></div>
    <b class="cap">${name?logo(team):""}${name?name+' · ':''}${team}</b><h4>${title}</h4>
    <div class="prizeArt"><svg viewBox="0 0 320 64" aria-hidden="true">${art}</svg><small>${caption}</small></div>
    <p>${copy}</p></article>`
 }
 el('playerMedals').innerHTML=players.map(row=>medal(...row)).join('')
 el('clubMedals').innerHTML=clubs.map(([t,c,...row])=>medal(t,c,null,null,...row)).join('')
}
all('[data-logo]').forEach(x=>x.innerHTML=logo(x.dataset.logo));
for(let i=1;i<80;i++){let p=document.createElement('i');p.textContent=i%6?'•':'✦';p.style.cssText='left:'+(51+i*i*13.539%48)+'%;top:'+((i*67.32)%99)+'%;opacity:'+(i%5+1)*.14+';font-size:'+(i%6?7+i%7:12+i%14)+'px';document.querySelector('.snow').appendChild(p)}
const names=Object.keys(teams).sort(),eligible=names.filter(t=>teams[t].b[0]);
for(let t of names){let {a,b}=teams[t];if(!b[0])continue;
 teams[t].x=b[1]/b[0]-a[1]/a[0];teams[t].y=a[2]/a[0]-b[2]/b[0];
 for(let k of ['club','match']) el(k).add(new Option(t,t))}
el('match').insertBefore(new Option('Все матчи',''),el('match').firstChild);
const svg=(w,h,content)=>'<svg viewBox="0 0 '+w+' '+h+'">'+content+'</svg>';
function txt(x,y,str,size=14,color='#565247',anchor='middle'){return '<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" fill="'+color+'" font-size="'+size+'" font-weight="700">'+str+'</text>'}
function line(x,y,a,b,c='#cec7b8',width=1){return '<line x1="'+x+'" y1="'+y+'" x2="'+a+'" y2="'+b+'" stroke="'+c+'" stroke-width="'+width+'"/>'}
const mobile=()=>innerWidth<620;
function quad(){
 const w=mobile()?360:568,h=mobile()?363:465,m=mobile()?10:14,x=v=>w/2+v*(w-39)/38,y=v=>h/2-v*(h-70)/26;
 let s='<rect width="50%" height="50%" fill="#e1e9e6"/><rect x="50%" width="50%" height="50%" fill="#d2e3ed"/><rect y="50%" width="50%" height="50%" fill="#f3dbd4"/><rect x="50%" y="50%" width="50%" height="50%" fill="#efe4d4"/>';
 for(let a of [-15,-10,-5,0,5,10,15]){
 let f=a>0?'+'+a:a;
 s+=line(x(a),39,x(a),h-26,a?'#ffffff99':'#857d74',a?1:1.6)+txt(x(a),34,f,11);
 if(Math.abs(a)<=10)s+=line(20,y(a),w,y(a),a?'#fff':'#857d74',a?1:1.6)+txt(1,y(a)+4,f,10,'#565247','start')
}
 s+=txt(10,17,'ЛУЧШЕ В ЗАЩИТЕ',12,'#385950','start')+txt(w-10,17,'ПРИБАВИЛИ ВЕЗДЕ',12,'#104e7d','end')+txt(10,h-9,'СДАЛИ ВЕЗДЕ',12,'#9b3024','start')+txt(w-10,h-9,'ЛУЧШЕ В АТАКЕ',12,'#675336','end')
 const taken=[],pos=[];
 for(let t of [...eligible].sort((a,b)=>Math.hypot(teams[b].x,teams[b].y)-Math.hypot(teams[a].x,teams[a].y))){
  let a=x(teams[t].x),b=y(teams[t].y),u=a,v=b;
  for(let i=0;i<1000;i++){let r=2.7*Math.sqrt(i);u=a+r*Math.cos(i*2.4);v=b+r*Math.sin(i*2.4);if((u-w/2)*(a-w/2)<0||(v-h/2)*(b-h/2)<0)continue;if(u>m&&u<w-m&&v>m+36&&v<h-m-20&&taken.every(([X,Y])=>Math.hypot(u-X,v-Y)>2*m+2))break}
  taken.push([u,v]);pos.push({t,a,b,u,v});if(Math.hypot(u-a,v-b)>m-2)s+=line(a,b,u,v,'#766e62')+'<circle cx="'+a+'" cy="'+b+'" r="2" fill="#4a4941"/>'
 }
 el('quad').innerHTML=svg(w,h,s+pos.map(({t,u,v})=>'<g class="dot" role="button" aria-label="'+t+'" tabindex="0" data-name="'+t+'"><circle cx="'+u+'" cy="'+v+'" r="'+(m+1)+'" fill="#ffffff85" stroke="transparent" stroke-width="2"/><image href="'+teams[t].img+'" x="'+(u-m)+'" y="'+(v-m)+'" width="'+(2*m)+'" height="'+(2*m)+'"/></g>').join(''));
 for(let g of all('#quad g')){g.onclick=()=>pick(g.dataset.name);g.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();g.onclick()}}}
 pick(el('club').value)
}
function pick(t){el('club').value=t;el('club').dispatchEvent(new Event('focusclub'));const {a,b,x,y}=teams[t];all('#quad g').forEach(g=>g.firstChild.setAttribute('stroke',g.dataset.name===t?'#092139':'transparent'));el('clubInfo').innerHTML=logo(t)+'<span><b>'+t+' · '+sign(x+y)+' за игру</b><br>Набрано '+sign(x)+'　Пропущено '+sign(-y)+'<br>Матчей в сезонах — '+a[0]+' и '+b[0]+'</span><a href="index.html?team='+teams[t].code+'">Клуб ↗</a>'}
el('club').value='Dolphins';el('club').onchange=e=>pick(e.target.value);

const runClub=el('runClub'),fixedClubs=['Jets','Packers']
for(const t of names)if(!fixedClubs.includes(t))runClub.add(new Option(t,t))
runClub.onchange=slope
function slope(){
 const clubsToShow=[...fixedClubs,runClub.value,'Лига'].filter(Boolean)
 runClub.options[0].textContent=runClub.value?'Убрать команду':'Добавить команду'
 const rows=clubsToShow.map((team,i)=>{
  const seasons=['a','b'].map((key,j)=>{
   const clubs=team==='Лига'?names:[team]
   const sum=f=>clubs.reduce((s,t)=>s+f(teams[t]),0)
   const games=sum(t=>t[key][0])
   if(!games)return null
   const rush=sum(t=>t[key][3]),pass=sum(t=>t.pass[j]),plays=sum(t=>t[key][4])
   return {pct:100*rush/plays,avg:[rush,pass,plays-rush-pass].map(n=>n/games)}
  })
  return {team,seasons,color:team==='Лига'?'#625e56':['#036449','#a66000','#125d99'][i]}
 })
 const w=mobile()?350:532,x=mobile()?114:145,points=rows.flatMap(r=>r.seasons.filter(Boolean).map(s=>s.pct))
 const max=Math.max(48,...points),min=Math.min(36,...points)
 const y=p=>48+(max-p)*174/(max-min)
 let s=txt(x,15,'СЕЗОН 1',13)+txt(w-x,15,'СЕЗОН 2',13)
 for(const {team,seasons:[a,b],color} of [...rows].reverse()){
  if(a&&b)s+=team==='Лига'?'<path d="M'+x+' '+y(a.pct)+' L'+(w-x)+' '+y(b.pct)+'" stroke="'+color+'" stroke-width="2" stroke-dasharray="5 5"/>':line(x,y(a.pct),w-x,y(b.pct),color,3.5)
 }
 for(const j of [0,1]){
  const dir=j?1:-1,axis=j?w-x:x
  const side=rows.filter(r=>r.seasons[j]).map(r=>({...r,cy:y(r.seasons[j].pct)})).sort((a,b)=>a.cy-b.cy)
  let last=6
  for(const r of side)last=r.label=Math.max(last+32,r.cy)
  last=274
  for(const r of side.reverse()){
   const {team,color,cy}=r
   const label=last=Math.min(last-32,r.label)
   s+=line(axis,cy,axis+dir*11,label,color)+'<circle cx="'+axis+'" cy="'+cy+'" r="3.5" fill="'+color+'"/>'
   s+=txt(axis+dir*15,label+5,fmt(r.seasons[j].pct)+'%',13,color,j?'start':'end')
   const pos=axis+dir*79
   s+=team==='Лига'?txt(pos,label+4,team,12,color):'<image href="'+teams[team].img+'" width="30" height="27" x="'+(pos-15)+'" y="'+(label-13.5)+'"/>'
  }
 }
 el('slope').innerHTML=svg(w,264,s)
 el('snaps').innerHTML=rows.flatMap(({team,seasons})=>seasons.map((v,j)=>{
  const bars=v?v.avg.map((n,i)=>'<i style="width:'+n/56*100+'%;background:'+['#b32529','#136197','#807c74'][i]+'">'+(i===2?'':fmt(n))+'</i>').join(''):'Нет игр без форсов'
  return '<div class="snap"><span>'+(team==='Лига'?team:teams[team].code)+' · С'+(j+1)+'</span><div>'+bars+'</div></div>'
 })).join('')
}
slope()
















const rounds={19:'Wild Card',20:'Дивизионный раунд',21:'Финал конференции',23:'Супербоул'}
let idx=games.findIndex(g=>g[8]===31604456);
function dots(){
 const t=el('match').value,w=mobile()?360:575,h=mobile()?300:385,x=n=>34+(n+275)*(w-50)/650,y=n=>h-40-n*(h-68)/Math.max(50,...games.map(g=>g[5]));
 let s='<rect x="34" y="18" width="'+(x(0)-34)+'" height="'+(h-58)+'" fill="#f3ddd4"/><rect x="'+x(0)+'" y="18" width="'+(w-16-x(0))+'" height="'+(h-58)+'" fill="#dee8eb"/>';
 for(let n of [-200,-100,0,100,200,300])s+=line(x(n),18,x(n),h-40,n?'#fff':'#635f58')+txt(x(n),h-23,(n>0?'+':'')+n,12)
 for(let n=0;n<=Math.max(50,...games.map(g=>g[5]));n+=10)s+=line(34,y(n),w-16,y(n),'#fff')+txt(25,y(n)+4,n,12,'#666','end')
 s+=txt(34,12,'Запас победителя, очки',12,'#585247','start')+txt(w-14,h-3,'Разница в ярдах',12,'#585247','end')
 let visible=games.map((g,i)=>i).filter(i=>!t||games[i].slice(0,2).includes(t));
 if(!visible.includes(idx))idx=visible[0];
 for(let i of [...visible.filter(i=>i!==idx),idx]){
  const g=games[i];s+='<circle class="dot" data-i="'+i+'" cx="'+x(g[4])+'" cy="'+y(g[5])+'" fill="'+(g[4]<0?'#c8242c':'#1670aa')+'" fill-opacity="'+(i===idx||t?1:.63)+'" r="'+(i===idx?6:t?5:3.3)+'" stroke="'+(i===idx?'#092139':'#fff')+'" stroke-width="'+(i===idx?2:.5)+'"><title>'+g[0]+' '+g[2]+'–'+g[3]+' '+g[1]+'</title></circle>'
 }
 el('dots').innerHTML=svg(w,h,s)
 all('#dots .dot').forEach(p=>p.onclick=()=>{
  const hit=games[Number(p.dataset.i)]
  const same=visible.filter(i=>games[i][4]===hit[4]&&games[i][5]===hit[5])
  idx=same[(same.indexOf(idx)+1)%same.length]
  dots()
 })
 let [a,b,aa,bb,d,m,j,k,id,yd]=games[idx];
 el('matchInfo').innerHTML=logo(a)+'<span><b>'+a+' '+aa+'–'+bb+' '+b+'</b><br>Сезон '+j+' · '+(rounds[k]||'неделя '+k)+' · ярды '+yd+'–'+(yd-d)+'</span><a href="https://neonsportz.com/leagues/MEGA/games/'+id+'">Матч ↗</a>'
 const sel=el('games');sel.innerHTML='';for(let i of visible){let g=games[i];sel.add(new Option('С'+g[6]+' · '+(rounds[g[7]]||'Н'+g[7])+' · '+g[0]+' — '+g[1],String(i)))}sel.value=idx;
}
el('dots').insertAdjacentHTML('afterend','<select id="games" aria-label="Выберите матч" style="width:100%;margin-top:8px;font-size:15px"></select>');
el('games').onchange=e=>{idx=Number(e.target.value);dots()};el('match').value='';el('match').onchange=dots;
function draw(){quad();slope();dots()}draw();let narrow=mobile();window.addEventListener('resize',()=>{if(narrow!==mobile()){narrow=mobile();draw()}})
let page=0,slides=all('.slide');function go(i){page=(i+slides.length)%slides.length;slides.forEach((s,j)=>s.hidden=page!==j);all('.pips button').forEach((b,j)=>b.setAttribute('aria-pressed',j===page));el('pageNo').textContent=(page+1)+' / '+slides.length}
;['Ресиверы','Эндрюс','Защита Jets','Переходы'].forEach((label,i)=>{const a=document.createElement('button');a.innerHTML='<img alt="" src="'+slides[i].querySelector('img').src+'"><span>'+['Бутт и Адамс','Эндрюс','Защита Jets','Мэй и Дарт'][i]+'</span>';a.onclick=()=>go(i);document.querySelector('.pips').append(a)})
el('next').onclick=()=>go(page+1);el('prev').onclick=()=>go(page-1);go(0)
const history27=games.map(([winner,loser,pts,op,,,seasonNumber,week,id])=>{
 const homeTeam=homeTeams[id],won=homeTeam===winner
 return {homeTeam,awayTeam:won?loser:winner,homeScore:won?pts:op,awayScore:won?op:pts,
   seasonNumber,weekNumber:week,postseason:week>18,round:rounds[week]}
})
mountScorigami(el("scorigami"),history27,logo,null,scorigami26,true);
;{

const labels=['Очки за матч','Ярды за розыгрыш','Доля выноса','Перехваты за матч','Сэки за матч','Точность FG 50+','Разница до 8 очков','Победы андердогов']
const ru=n=>String(n).replace('.',',')
el('metrics').innerHTML=labels.map((l,i)=>{
 let [a,b]=stats.map(r=>r[i]),u=[2,5,6,7].includes(i)?'%':'',y=n=>28-24*n/Math.max(a,b)
 return '<div class="metric"><span>'+l+'</span><span>'+ru(a)+u+'</span>'+svg(60,32,line(4,y(a),56,y(b),'#ffda87',2)+[a,b].map((n,j)=>'<circle cx="'+(4+j*52)+'" cy="'+y(n)+'" r="3" fill="#ffda87"/>').join(''))+'<span class="num">'+ru(b)+u+'</span></div>'
}).join('')
const sample=['Dolphins','Rams','Saints','Raiders','Colts']
function note(t){
 const {x,y}=teams[t]
 el('take').innerHTML='<div>'+t+' · '+(x>0?'набирают больше':'набирают меньше')+', '+(y>0?'пропускают меньше':'пропускают больше')+'. Разница за игру '+(x+y>=0?'улучшилась':'ухудшилась')+' на '+fmt(Math.abs(x+y))+'.</div>'+sample.map(n=>'<button>'+n+'</button>').join('')
 all('#take button').forEach(b=>b.onclick=()=>pick(b.textContent))
}
el('club').addEventListener('focusclub',()=>note(el('club').value));note(el('club').value)
el('comparison').innerHTML='<div class="comp"><span>За матч</span><span>За</span><span>Против</span><span>Разница</span></div>'+sample.map(t=>{let {x,y}=teams[t];return '<div class="comp"><span>'+logo(t)+t+'</span><span>'+sign(x)+'</span><span>'+sign(-y)+'</span><span style="color:'+(x+y>0?'#145e95':'#ad2324')+'">'+sign(x+y)+'</span></div>'}).join('')
{
const modes=[
 ['Матчи',10,[0,1,2,3,4,5],'Матчи с действием · первые 5 игр'],
 ['Касания',9,[0,1,5,10,20,40,60,80],'Выносы и приёмы'],
 ['TD',5,[0,1,2,3,4,5,6,7],'Тачдауны'],
 ['INT',6,[0,1,2,3],'Перехваты'],
 ['SACK',8,[0,.5,1,1.5,2,3,4],'Сэки'],
 ['OVR',11,[0,65,68,71,74,77,80,83],'Рейтинг игрока']
]
const colors=['#e8e2d6','#ccdfec','#99c9db','#5ba8c7','#24799f','#114e78','#082c49','#f1b833']
const codes=Object.fromEntries(names.map(t=>[teams[t].code,t]))
let chosen=board.findIndex(v=>v[2]==='DeMarco Fowler')
const cells=[]
const filter=el('draftClub')
const player=el('draftPlayer')
player.onchange=()=>choose(Number(player.value))
for(const t of names){
 const code=teams[t].code,qty=board.filter(r=>r[3]===code).length
 if(qty)filter.add(new Option(t+' · '+qty,code))
}
function highlight(){
 cells.forEach((b,j)=>b.classList.toggle('dimmed',!!filter.value&&board[j][3]!==filter.value))
 player.replaceChildren()
 board.forEach(([rd,p,n,t],i)=>{
  if(!filter.value||filter.value===t)player.add(new Option(rd+'/'+p+' · '+t+' · '+n,i))
 })
 player.value=chosen
}
highlight()
filter.onchange=()=>{
 highlight()
 if(filter.value)choose(board.findIndex(r=>r[3]===filter.value))
}
function choose(i){
 chosen=i
 if(filter.value&&filter.value!==board[i][3]){filter.value="";highlight()}
 const [rd,p,n,t,pos,td,int,a,sack,touch,count,ovr,was,yd,tkl,pass,ptd,total]=board[i]
 player.value=i
 cells.forEach((c,j)=>{c.setAttribute('aria-pressed',j===i);c.tabIndex=j===i?0:-1})
 const parts=[[count,'матчей с действием'],[touch,'кас.'],[yd,'ярд. на выносе и приёме'],[td,'TD'],[pass,'ярд. пасом'],[ptd,'пас. TD'],[tkl,'TKL'],[int,'INT'],[sack,'SACK']]
 const extra=parts.filter(([num],j)=>num&&j!==0).map(([v,k])=>ru(v)+' '+k)
 el('rookInfo').innerHTML=logo(codes[t])+'<div><strong>'+n+' · '+pos+'</strong><small>'+t+'　/　Раунд '+rd+' · пик '+p+'　/　OVR '+was+' → '+ovr+'</small></div><div class="pickStats"><b>'+ (total?'Матчи с действием · '+count+' из '+total:'Нет игр без форсов')+'</b><small>'+ (extra.length?'За сезон · '+extra.join(' · '):'')+'</small></div>'
}
function paint(k){
 const [label,key,steps,caption]=modes[k]
 const shade=j=>colors[Math.round(j*7/(steps.length-1))]
 const range=j=>key===8&&j===4?"2–2,5":!j&&key===11?'до 64':ru(steps[j])+(j===steps.length-1&&key!==10?'+':steps[j+1]-steps[j]>1?'–'+(steps[j+1]-1):'')
 el('pickScale').innerHTML='<b>'+caption+'</b>'+steps.map((v,j)=>'<span><i style="background:'+shade(j)+'"></i>'+range(j)+'</span>').join('')
 all('#pickMode button').forEach((b,j)=>b.setAttribute('aria-pressed',j===k))
 cells.forEach((c,i)=>{
  const [rd,p,n,t,pos]=board[i],v=board[i][key],j=steps.findLastIndex(min=>v>=min)
  c.style.backgroundColor=shade(j);c.classList.toggle('empty',v===0)
  const sample=board[i][17]
  if(key===10&&!sample)c.style.background='repeating-linear-gradient(135deg,#eee9dd 0 3px,#c9c3b6 3px 4px)'
  else c.style.backgroundImage=''
  c.title=n+' · '+pos+' · '+t+' · '+rd+'/'+p+' · '+(key===10?(sample?'Матчи с действием: '+v+' из '+sample:'Нет игр без форсов'):label+' '+ru(v))
  c.setAttribute('aria-label',c.title)
 })
 choose(chosen)
}
for(const [i,[name]] of modes.entries()){
 const b=document.createElement('button');b.textContent=name;b.onclick=()=>paint(i);el('pickMode').append(b)
}
const axis=document.createElement('div')
axis.className='pickAxis';axis.innerHTML='<b></b>'+Array.from({length:32},(_,i)=>'<span>'+(i+1)+'</span>').join('')
el('board').append(axis)
for(let j=0;j<7;j++){
 const row=document.createElement('div');row.innerHTML='<b>Р'+(j+1)+'</b>';el('board').append(row)
 for(let i=32*j;i<32*j+32;i++){
  const c=document.createElement('button')
  c.innerHTML=logo(codes[board[i][3]]);c.onclick=()=>choose(i)
  c.onkeydown=e=>{
   const step=innerWidth<=980?16:32
   const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:-step,ArrowDown:step}[e.key]
   if(!delta)return
   e.preventDefault()
   if(cells[i+delta]){choose(i+delta);cells[chosen].focus()}
  }
  row.append(c);cells.push(c)
 }
}
paint(0)
}
const rookieRate=t=>(teams[t].groups.find(g=>g[0]==='Драфт')?.[1]||0)/teams[t].market[0][1]
el('rookRanking').innerHTML=[...eligible].sort((a,b)=>rookieRate(b)-rookieRate(a)).map(t=>'<div class="resc"><b>'+logo(t)+t+'</b><i style="width:'+100*rookieRate(t)+'%"></i><span>'+fmt(100*rookieRate(t))+'%</span></div>').join('')
let order=[...names].sort((a,b)=>teams[b].vs[0]-teams[a].vs[0])
el('escape').innerHTML=order.map((t,i)=>{let [w,n]=teams[t].vs;return '<div class="resc" '+(i>7?'style="display:none"':'')+'><b>'+logo(t)+t+'</b><i style="width:'+w/teams[order[0]].vs[0]*100+'%"></i><span>'+w+' из '+n+'</span></div>'}).join('')
el('escape').insertAdjacentHTML('afterend','<button id="ranking">Все 32 команды ↓</button>')
el('ranking').onclick=e=>{let more=e.target.textContent.startsWith('Все');all('#escape .resc').slice(8).forEach(d=>d.style.display=more?'grid':'none');e.target.textContent=more?'Свернуть ↑':'Все 32 команды ↓'}
{
 const metric=el('moveMetric'),picker=el('newTeam'),plot=el('marketPlot')
 for(const t of eligible)picker.add(new Option(t,t))
 picker.value='Dolphins'
 function market(){
  const key=metric.selectedIndex+2, selected=picker.value
  const rows=eligible.map(t=>{
   const sums={trade:0,fa:0}
   for(const player of teams[t].arrivals)sums[player[1]]+=player[key]
   return {t,...sums,total:sums.trade+sums.fa}
  }).sort((a,b)=>b.total-a.total)
  const max=Math.max(1,...rows.flatMap(r=>[r.trade,r.fa]))
  const side=value=>'<span><b>'+ru(value)+'</b><i style="--pct:'+100*Math.max(0,value)/max+'%"></i></span>'
  plot.innerHTML=rows.filter((r,i)=>(i<7&&r.total>0)||r.t===selected).map(({t,trade,fa})=>
   '<button data-team="'+t+'" aria-pressed="'+(t===selected)+'" aria-label="'+t+', трейды '+ru(trade)+', FA '+ru(fa)+'">'+side(trade)+'<strong>'+logo(t)+teams[t].code+'</strong>'+side(fa)+'</button>').join('')
  const info=el('newInfo')
  info.innerHTML=logo(selected)+' '+selected+' · '+metric.selectedOptions[0].text+' · матчей '+teams[selected].b[0]
  const players=teams[selected].arrivals.filter(p=>p[key]).sort((a,b)=>b[key]-a[key])
  for(const p of players){
   const line=document.createElement('div')
   line.className='newrow'
   const name=document.createElement('span')
   name.textContent=(p[1]==='trade'?'Трейд':'FA')+' · '+p[0]
   line.append(name,ru(p[key]))
   info.append(line)
  }
  if(!players.length)info.append(document.createElement('br'),'Никто из пришедших игроков не отметился по этому показателю.')
 }
 plot.onclick=e=>{
  const button=e.target.closest('button')
  if(!button)return
  picker.value=button.dataset.team
  market()
  plot.querySelector('[aria-pressed=true]').focus({preventScroll:true})
 }
 metric.onchange=picker.onchange=market
 market()
}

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
 Packers:'Грин-Бей|Грин-Бея|Грин-Бею|Грин-Бее|Грин-Беем|Пэкерс',Ravens:'Балтимор|Балтимора|Балтиморе|Балтимором|Рэйвенс',
 Vikings:'Миннесота|Миннесоты|Миннесоте|Вайкингс',Panthers:'Каролина|Каролине|Каролины|Пантерс',
 Chargers:'Чарджерс',Steelers:'Питтсбург|Питтсбурга|Питтсбурге|Стилерс',Patriots:'Пэтриотс|Патриоты',
 Cowboys:'Даллас|Далласа|Далласу|Далласе','49ers':'Сан-Франциско|Форти Найнерс'
}
const clubWords=new Map(names.flatMap(t=>[t,...aliasesByTeam[t].split('|')].map(w=>[w,t])))
const mention=new RegExp('(?<![\\p{L}\\d-])(?:«(?:'+[...clubWords.keys()].join('|')+')»|'+[...clubWords.keys()].join('|')+')(?![\\p{L}\\d-])','gu')
function linkClubs(root,seen=new Set()){
 const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[]
 while(walker.nextNode())if(!walker.currentNode.parentElement.closest('a,button,select,svg'))nodes.push(walker.currentNode)
 for(const node of nodes){
  const copy=node.data,frag=document.createDocumentFragment()
  let end=0
  for(const m of copy.matchAll(mention)){
   const word=m[0],t=clubWords.get(word.replace(/[«»]/g,''))
   if(!t)continue
   const club=teams[t],a=document.createElement('a')
   a.className='inlineClub';a.href='index.html?team='+club.code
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

const storyMarks=new WeakMap()
all('main p,main h2,main h3,main figcaption,.ticker span,.pull span').forEach(root=>{
 const story=root.closest('#style,#moves')||root.closest('article,.ticker>div,section')||root
 if(!storyMarks.has(story))storyMarks.set(story,new Set([...story.querySelectorAll('.pic [data-logo],.pic[data-club]')].map(e=>e.dataset.club||e.dataset.logo)))
 linkClubs(root,storyMarks.get(story))
})
document.querySelector('.yearnum').id='numbers'
function updateClubLink(){
 let pref=new URLSearchParams(location.search).get('my')
 try{pref=localStorage.getItem('mega.weekly.favorite.Madden 27')||pref}catch{}
 const t=names.find(n=>teams[n].code===pref)
 if(!t)return
 el('wrappedLink').search='?my='+teams[t].code
 el('wrappedLink').innerHTML=logo(t)+' Wrapped · '+t+' ↗'
 el('clubEnd').href='index.html?team='+teams[t].code
 el('clubEnd').textContent='Статистика '+t+' →'
}
addEventListener('pageshow',updateClubLink)
}
;(()=>{
 const sections=[['top','Обложка'],['style','Гиббс и Баркли'],['champions','Дело Азата'],['playcalling','Тренерская'],['year','Андердоги'],['map','Карта перемен'],['home-field','Своё поле'],['thirty','Цена 30 очков'],['draft','Драфт'],['draft-board','Все 224 пика'],['yards','Мадден меня ебёт'],['scorigami','Scorigami'],['numbers','Цифры года'],['moves','Межсезонье'],['market','Альбом переходов'],['gifts','Защита и FG'],['answer','Переобуваемся'],['awards','MEGA Awards'],['teamAwards','Командные награды'],['wrapped','MEGA Wrapped'],['cheers','От редакции']]
 const toc=el('toc'),nav=toc.querySelector('nav')
 const links=sections.map(([id,title],i)=>{
  let a=document.createElement('a')
  const tab=document.querySelector('.tabs a[href="#'+id+'"],.tabs a[href="'+id+'.html"]')
  a.href='#'+id;a.innerHTML='<b>'+(tab?.querySelector('b')?.textContent||'·')+'</b>'+title
  a.onclick=()=>toc.close()
  nav.append(a)
  return a
 })
 el('openToc').onclick=()=>{toc.showModal();nav.querySelector('[aria-current]')?.scrollIntoView({block:'nearest'})}
 el('closeToc').onclick=()=>toc.close()
 toc.onclick=e=>{if(e.target===toc)toc.close()}
 let active=-1,queued=false
 function update(){
  queued=false
  const p=Math.min(1,Math.max(0,scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight)))
  el('readLine').style.transform='scaleX('+p+')'
  el('percent').textContent=Math.round(100*p)+'%'
  const i=Math.max(0,sections.findLastIndex(([id])=>el(id).getBoundingClientRect().top<=innerHeight*.24))
  if(i===active)return
  links[active]?.removeAttribute('aria-current')
  active=i;links[i].setAttribute('aria-current','location')
  el('currentPart').textContent=sections[i][1]
 }
 function schedule(){if(!queued){queued=true;requestAnimationFrame(update)}}
 addEventListener('scroll',schedule,{passive:true})
 addEventListener('resize',schedule)
 new ResizeObserver(schedule).observe(document.body)
 update()
})()

;(()=>{
 const record=a=>[a.filter(g=>g[0]).length,a.filter(g=>!g[0]).length]
 const share=([w,l])=>w/(w+l)
 const data=names.map(t=>{
   const plays=games.filter(g=>g[0]===t||g[1]===t).map(g=>[g[0]===t,g[g[0]===t?2:3],g[7]===23?null:homeTeams[g[8]]===t])
   const h=record(plays.filter(g=>g[2])),a=record(plays.filter(g=>g[2]===false))
   return {t,h,a,d:share(h)-share(a),plays}
 })
 const club=t=>'<b>'+logo(t)+teams[t].code+'</b>'
 function list(id,rows){
   el(id).insertAdjacentHTML('beforeend',rows.slice(0,6).join('')+'<details><summary>Ещё 26 команд</summary>'+rows.slice(6).join('')+'</details>')
 }
 data.sort((a,b)=>Math.abs(b.d)-Math.abs(a.d))
 list('homeRows',data.map(({t,h,a})=>{
   const x=100*share(h),y=100*share(a)
   return '<div class="hostRow">'+club(t)+'<strong>'+h.join('–')+'</strong><div><i style="left:'+Math.min(x,y)+'%;width:'+Math.abs(x-y)+'%"></i><b style="left:'+x+'%"></b><em style="left:'+y+'%"></em></div><span>'+a.join('–')+'</span></div>'
 }))
 const head='<div class="heatRow"><b>Очки</b><b>0–9</b><b>10–19</b><b>20–29</b><b>30–39</b><b>40+</b></div>'
 const featured=['Cardinals','Giants','Patriots','Seahawks','Jaguars','Falcons']
 const heat=(name,plays)=>'<div class="heatRow">'+name+[0,1,2,3,4].map(i=>{
   const r=record(plays.filter(g=>Math.min(4,Math.floor(g[1]/10))===i))
   const z=share(r)*2-1
   return isNaN(z)?'<span>—</span>':'<span style="background:rgba('+(z>0?'30,102,168':'200,36,44')+','+Math.abs(z)*.36+')">'+r.join('–')+'</span>'
 }).join('')+'</div>'
 el('heatRows').innerHTML=head+heat('<b>Лига</b>',data.flatMap(r=>r.plays))
 const order=featured.concat(names.filter(t=>!featured.includes(t)))
 data.sort((a,b)=>order.indexOf(a.t)-order.indexOf(b.t))
 list('heatRows',data.map(r=>heat(club(r.t),r.plays)))
})()

{
const picker=el('fgClub')
for(const team of names) picker.add(new Option(team,team))
function updateKicks(){
 const team=picker.value
 for(const [id,totals] of Object.entries(fg[team])){
  const chart=el(id),cols=team?20:id==='kicks'?30:50
  chart.previousElementSibling.textContent=(id==='kicks'?'Филд-голы с 50+ ярдов':'Все филд-голы · включая 50+')+' · '+(team||'Вся лига')
  chart.innerHTML=totals.map(([made,att],i)=>{
   const label='Сезон '+(i+1)
   if(!att)return '<div class="row"><b>'+label+'</b><span>'+(teams[team][i?'b':'a'][0]?'Нет попыток':'Нет игр без форсов')+'</span></div>'
   return '<div class="row"><b>'+label+' · '+made+' из '+att+'</b><strong>'+fmt(made/att*100)+'%</strong></div>'+
    svg(cols*14,Math.ceil(att/cols)*12+6,Array.from({length:att},(_,n)=>
     '<ellipse rx="6" ry="3.6" transform="translate('+(7+n%cols*14)+' '+(7+Math.floor(n/cols)*12)+') rotate(-30)" fill="'+(n<made?'#ffda87':'#496076')+'"/>').join(''))
  }).join('')
 }
}
picker.onchange=updateKicks
updateKicks()
}

// Новогодний режим живёт только до перезагрузки страницы.
{
 const toggle=el('snowSwitch'),storm=el('blizzard'),flakes=el('flakes'),drift=el('drift')
 const snow=Array(161).fill(0)
 const thaw=el('thaw')
 let timer,lastX,attempts
 function drawSnow(){
  drift.setAttribute('d','M-2 105V'+(100-snow[0])+snow.map((h,i)=>'L'+i+' '+(100-h)).join('')+'H162V105Z')
 }
 function snowMore(){
  if(document.hidden)return
  for(let n=0;n<3;n++){
   const x=Math.random()*184-12
   for(let i=0;i<snow.length;i++)snow[i]=Math.min(102,snow[i]+Math.max(0,3-Math.abs(x-i)/4))
  }
  drawSnow()
 }
 function sweep(e){
  const x=160*e.clientX/storm.clientWidth
  const radius=Math.max(6,8000/storm.clientWidth)
  for(let i=0;i<snow.length;i++){
   const distance=Math.max(0,Math.min(lastX??x,x)-i,i-Math.max(lastX??x,x))
   snow[i]*=Math.min(1,distance/radius)
  }
  lastX=x
  drawSnow()
 }
 drift.onpointerdown=e=>{drift.setPointerCapture(e.pointerId);lastX=null;sweep(e)}
 drift.onpointermove=sweep
 drift.onpointerleave=drift.onlostpointercapture=()=>{lastX=null}
 el('shovel').onclick=()=>{snow.fill(0);drift.removeAttribute('d')}
 function setSnow(on){
  clearInterval(timer)
  flakes.replaceChildren()
  storm.hidden=!on
  toggle.setAttribute('aria-pressed',String(on))
  toggle.disabled=on
  toggle.textContent=on?'❄ Газета улучшена!':'❄ Улучшить газету'
  attempts=0
  delete thaw.dataset.jump
  if(!on)return
  const count=Math.min(42,Math.ceil(innerWidth/28))
  for(let i=0;i<count;i++){
   const flake=document.createElement('i')
   flake.textContent='❄❅❆'[i%3]
   flake.style.left=((i+Math.random())*100/count-10)+'%'
   flake.style.animationDuration=(4+Math.random()*6)+'s'
   flake.style.animationDelay=-Math.random()*9+'s'
   flakes.append(flake)
  }
  snow.fill(3)
  snowMore()
  timer=setInterval(snowMore,250)
 }
 toggle.onclick=()=>setSnow(true)
 thaw.onclick=e=>{
  // Мышью и пальцем ловим с третьего раза. С клавиатуры выключаем сразу.
  if(e.detail && ++attempts<3){
   thaw.dataset.jump=attempts
   return
  }
  setSnow(false)
  toggle.focus({preventScroll:true})
 }
}
