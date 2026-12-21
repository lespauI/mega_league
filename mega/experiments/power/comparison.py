"""Generate an offline, sortable comparison for the audited Week 4 snapshot."""
from pathlib import Path
import json
from .backtest import predictions

LABELS = dict(current="Сейчас", cap_elo="Очки + Elo", cap_roster="Очки + состав",
              srs="SRS", srs28="SRS ±28", live="Elo в динамике", hybrid="Гибрид")


def build():
    scores = {}
    games = list(predictions(0,"1d73e12")) + list(predictions(1,"22196f2",scores))
    common = [(s,r) for s,w,r in games if "elo" in r]
    assert len(common)==127 and len(scores["current"])==32
    ranks = {t:[1+sum(v > scores[k][t]+1e-8 for v in scores[k].values())
                for k in LABELS] for t in scores["current"]}
    accuracy = [[round(100*sum(r[k] for s,r in common if s in group)/
                       sum(s in group for s,r in common),1) for k in LABELS]
                for group in [(1,),(2,),(1,2)]]
    payload = json.dumps([list(LABELS.values()),ranks,accuracy],ensure_ascii=False)
    return TEMPLATE.replace("DATA_HERE",payload)


TEMPLATE = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MEGA · Сравнение рейтингов</title>
<style>
*{box-sizing:border-box}body{margin:3vw auto;padding:0 16px;max-width:1180px;background:#faf7ef;color:#191917;font:16px/1.5 system-ui}
h1{font-size:clamp(28px,5vw,56px);letter-spacing:-.05em;line-height:1;margin:20px 0}
b{color:#ae251e}div{overflow:auto;max-height:73vh;border-bottom:2px solid}
table{width:100%;border-spacing:0;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{padding:9px;text-align:center;border-bottom:1px solid #d5d0c4;background:#faf7ef}
th{position:sticky;left:0;text-align:left}thead th{top:0;background:#212120;color:white;z-index:2;text-align:center}
thead th:first-child{z-index:3}button{background:none;color:inherit;font:inherit;border:0;cursor:pointer}
.up{color:#144f89;background:#e4edf5}.down{color:#a12920;background:#fae6e1}
tr:hover td,tr:hover th{background:#ffedbb;color:#191917}p{max-width:86ch}
</style>
<b>MEGA WEEKLY　 /　 СЕЗОН 2　 /　 НЕДЕЛЯ 4</b>
<h1>Кто сильнее после четырёх туров?</h1>
<p>Точность прогноза победителя до начала тура. В первой неделе у команд ещё нет результатов. Force Win исключены. При равном рейтинге начисляем полбалла.</p>
<div id="summary"></div>
<h2>Все 32 команды</h2>
<p>Выберите заголовок для сортировки. Синим отмечен подъём минимум на три места относительно текущего рейтинга, красным — падение. Места указаны по всей лиге.</p>
<div id="grid"></div>
<h2>Что сравниваем</h2>
<p>В двух простых моделях средняя разница очков ограничена на уровне каждого матча до ±28. К ней добавляется стартовый Elo с весом 25% либо сила состава с весом 15%. Показатели приведены к общей шкале.</p>
<p>SRS корректирует разницу очков на силу соперников. Вариант ±28 ограничивает разницу до поправки. Динамический Elo обновляется после каждого тура с коэффициентом 32, без преимущества своего поля.</p>
<p>Гибрид начинает с Elo (65%) и состава (35%). Этот стартовый прогноз имеет вес трёх игр. Каждое выступление добавляет разницу очков в пределах ±28 с поправкой на силу соперника.</p>
<p>В сезоне 1 использованы снимки после 12-й и во время 16-й недели, начиная с туров 13 и 17 соответственно. В сезоне 2 использованы стартовые данные. Рейтинг отражает историю клуба, включая матчи до смены менеджера.</p>
<script>
const [labels,ranks,accuracy]=DATA_HERE;
function table(first,rows,sort=-1){
return '<table><thead><tr><th>'+first+'</th>'+labels.map((l,i)=>'<th>'+(sort<0?l:
'<button onclick="draw('+i+')">'+l+(i===sort?' ↑':'')+'</button>')+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table>'}
document.querySelector('#summary').innerHTML=table('Выборка',accuracy.map((a,i)=>'<tr><th>'+['С1 · 79 игр','С2 · 48 игр','Всего · 127'][i]+'</th>'+a.map(x=>'<td>'+(x===Math.max(...a)?'<b>'+x+'%</b>':x+'%')+'</td>').join('')+'</tr>').join(''));
function draw(i){
const grid=document.querySelector('#grid');
grid.innerHTML=table('Клуб',Object.entries(ranks).sort((a,b)=>a[1][i]-b[1][i]).map(([t,r])=>'<tr><th>'+t+'</th>'+r.map(n=>'<td class="'+(n<=r[0]-3?'up':n>=r[0]+3?'down':'')+'">'+n+'</td>').join('')+'</tr>').join(''),i);
grid.scrollTop=0}
draw(1)
</script></html>"""

if __name__ == "__main__":
    path = Path(".cache/portal/power-comparison.html")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(build(),encoding="utf-8")
