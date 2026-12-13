"""Build a self-contained report from the paired simulation outputs."""
from pathlib import Path
import csv,json,argparse
from two_hop import METRICS
parser=argparse.ArgumentParser()
parser.add_argument('--data',type=Path,default=Path('data/two-hop'))
parser.add_argument('--output',type=Path,default=Path('Two-Hop-Cameras.html'))
args=parser.parse_args()
def read(name):
    with (args.data/name).open() as f:return list(csv.DictReader(f))
rows=read('summary.csv')
def key(r): return '|'.join(r[k] for k in ['initialization','path','cameras','load_mbps','policy','phase'])
db={key(r):[round(float(r[m]),5) for m in METRICS] for r in rows}
pairs={key(r):[round(float(r[m]),5) for m in ['median_delta','lo95','hi95']] for r in read('paired.csv') if r['metric']=='delivered_mbps' and r['path']=='shared5' and r['ref_path']=='dual24'}
assert len(db)==1512 and len(pairs)==72
html="""<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>أين تختنق شبكة الكاميرات؟ | Sionna</title>
<style>
*{box-sizing:border-box}body{background:#091625;color:#eaf4ff;font:16px/1.75 Tahoma,Arial,sans-serif;margin:0;--blue:#70b1ff;--mint:#53e1c4;--gold:#ffba6c;--edge:#28415a}
main{max-width:1070px;padding:22px;margin:auto}header,.line,nav,.legend{display:flex;gap:12px;align-items:center;flex-wrap:wrap}header,.line{justify-content:space-between}
header{font:600 13px Arial;letter-spacing:1px;border-bottom:1px solid var(--edge);padding:8px 0 18px;color:var(--mint)}
h1{font-size:clamp(27px,5vw,43px);margin:22px 0 0;line-height:1.4}h2{font-size:21px;margin:4px 0 9px}p{margin:5px 0 15px}article,details{padding:20px;background:#102338;border:1px solid var(--edge);border-radius:15px;margin:15px 0}
nav{padding:13px 0}label{flex:1;min-width:145px;color:#c6d9ec;font-size:14px}select,button{font:inherit;color:white;background:#152d47;border:1px solid #415d77;border-radius:8px;padding:10px;cursor:pointer}select{margin-top:5px;width:100%}button{font-size:14px}button:hover,select:hover{border-color:var(--mint)}button:focus-visible,summary:focus-visible,select:focus-visible{outline:3px solid var(--gold)}
small,.muted,footer{font-size:14px;color:#aac1d9}strong,summary{color:var(--mint)}summary{cursor:pointer;font-weight:bold}summary+*{margin-top:14px}
.eyebrow{font-size:14px;color:var(--gold)}.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right;font-size:15px;font-variant-numeric:tabular-nums}th{color:#adcae7;font-weight:400}th,td{padding:10px 8px;border-bottom:1px solid var(--edge)}td:not(:first-child){direction:ltr;text-align:center}th:not(:first-child){text-align:center}
td:nth-child(2){font-weight:bold;color:var(--mint)}.legend{font-size:14px;margin:12px 0;color:#c6d9ec}.legend span:before{content:'';display:inline-block;margin-left:7px;width:10px;height:10px;background:var(--c);border-radius:2px}
.track{direction:ltr;display:flex;height:16px;border-radius:5px;background:#21384e;overflow:hidden;margin:6px 0 15px}.track i{display:block}bdi{font-variant-numeric:tabular-nums}#ci{margin:10px 0 0;font-size:14px;color:#b5cde2}.notes{border-inline-start:3px solid var(--gold);padding:0 14px;margin:18px 0}.flow{display:flex;align-items:center;justify-content:center;gap:14px;color:#c3d9ee;padding:13px 0;flex-wrap:wrap}.flow b{color:var(--blue)}.flow span{color:var(--mint)}footer{padding:14px 0}
@media(max-width:600px){main{padding:13px}article,details{padding:14px}label{min-width:128px}.flow{gap:6px;font-size:13px}.line{gap:4px}header{font-size:11px}td,th{padding:9px 5px}}
@media print{body,body *{background:white;color:black!important}main{padding:0}button,details{display:none}article{break-inside:avoid}.track{print-color-adjust:exact}.scroll{overflow:visible}th,td{font-size:11px}}
</style></head><body><main>
<header><span dir="ltr">WIRELESS NETWORKS &nbsp; / &nbsp; SIONNA</span><span>دراسة الكاميرات &nbsp; • &nbsp; مسار من وصلتين</span></header>
<h1>أين تختنق شبكة الكاميرات؟</h1>
<p class="muted">قارن ما يصل إلى المسجّل وما يُفقد في كل وصلة. النتائج محفوظة من المحاكاة، وكل قيمة وسيط 100 تشغيل متطابق الظروف بين السياسات.</p>
<div class="flow">الكاميرات <b>← وصول</b> وحدة فرعية <span>← ربط لاسلكي 5 GHz</span> وحدة رئيسية ← مسجّل</div>
<nav aria-label="تحديد التجربة">
<label>عدد الكاميرات<select id="n"><option>4</option><option>8</option><option>16</option><option selected>24</option></select></label>
<label>الحمل المنافس (Mbps)<select id="l"><option>0</option><option>50</option><option selected>100</option></select></label>
<label>سياسة الإرسال<select id="p" dir="ltr"><option value="calibrated">Fixed</option><option value="adaptive">AIMD</option><option>goodput-following</option></select></label>
<label>فترة القياس<select id="t"><option value="before">قبل الحمل · 0–48 ث</option><option selected value="during">الوسط · 48–96 ث</option><option value="after">بعد الحمل · 96–144 ث</option></select></label>
<label>تحديد معدل البداية<select id="m"><option value="common">معايرة الربط فقط</option><option value="path">معايرة الوصلتين</option></select></label>
</nav>
<div class="line"><small id="desc"></small><button id="reset">إرجاع المثال الأساسي</button></div>
<article aria-live="polite"><div class="eyebrow">01 &nbsp; / &nbsp; التوصيل والفقد بوحدة Mbps</div><h2>كم وصل من الطلب؟</h2>
<div class="legend"><span style="--c:var(--mint)">وصل للمسجّل</span><span style="--c:var(--gold)">فقد الوصول</span><span style="--c:#ed808e">فقد الربط</span><span style="--c:#7386a2">حجب المصدر</span></div>
<div id="bars"></div>
<p class="muted">الأشرطة تعرض معدلات مستقلة على مقياس واحد. قد يختلف مجموع الوسائط قليلًا عن الطلب بسبب اختلاف الترتيب الإحصائي وتغيّر مخزون الطوابير.</p>
<div class="scroll"><table><thead><tr><th>وصول الكاميرات</th><th>وصل</th><th>فقد الوصول</th><th>فقد الربط</th><th>الفقد الكلي</th><th>حجب المصدر</th></tr></thead><tbody id="mainRows"></tbody></table></div>
<p id="ci"></p><p id="explain" class="notes"></p></article>
<article><div class="line"><h2>كيف يغيّر المتحكّم النتيجة؟</h2><select aria-label="وصلة مقارنة السياسات" id="focus" style="width:auto"><option value="dual24">وصول 2.4 GHz</option><option value="shared5">وصول 5 GHz مشترك</option><option value="wired">وصول سلكي</option></select></div>
<div class="scroll"><table><thead><tr><th>السياسة</th><th>وصل (Mbps)</th><th>أُرسل (Mbps)</th><th>فقد الشبكة</th><th>حجب المصدر</th></tr></thead><tbody id="polRows"></tbody></table></div>
<p class="muted">الحجب نسبة من الطلب قبل الإرسال. فقد الشبكة نسبة من المرسل. انخفاض الفقد وحده لا يضمن وصول بيانات أكثر. تقيس الدراسة نقل البيانات فقط، ولا تقيس جودة الصورة أو التقطّع.</p></article>
<article id="controls"><div class="eyebrow">02 &nbsp; / &nbsp; اختبارات الحساسية</div><h2>ماذا يتغيّر إذا غيّرنا الافتراضات؟</h2>
<p class="muted">التردد وعرض القناة وتقسيم وقت البث عوامل منفصلة. قارن صفّي 20 MHz لعزل التردّد، وصفّي 80 MHz لاختبار أثر مشاركة القناة. كل الصفوف هنا تبدأ بمعايرة الربط وحده.</p>
<div class="scroll"><table><thead><tr><th>نموذج الوصول</th><th>وصل (Mbps)</th><th>فقد الوصول (Mbps)</th><th>فقد الربط (Mbps)</th></tr></thead><tbody id="sens"></tbody></table></div>
<p class="muted">الفصل بين قناتَي 5 GHz حالة مرجعية تفترض إمكان البث المتزامن على راديوين مستقلين. لم نتحقق من دعم الجهاز المنزلي لهذا الإعداد.</p></article>
<details><summary>كيف حسبنا الخدمة والتنافس؟</summary>
<p>حُسبت وصلة وصول افتراضية مباشرة بطول 5 م وقدرة 15 dBm ببرنامج Sionna RT وPHY 2.2.1. اختُبرت 8 توليفات لكل إعداد و1,024 كلمة لكل توليفة. قدّر النموذج الخدمة قبل التنافس عند 66.67 Mbps لكلا تردّدي 20 MHz و266.67 Mbps لقناة 80 MHz. الربط الخلفي من الدراسة السابقة عبر حائط على 9 م وبعرض 80 MHz وقدرة 20 dBm وخدمة اسمية 199.41 Mbps. لا تمثّل هذه القيم قياسات الراوتر.</p>
<p>تحاكي كل كاميرا طلبًا يتناوب عشوائيًا بين 3 و7 Mbps كل ثانيتين، بمتوسط 5 على 144 ثانية. يحدّ المرسل الطلب المجمّع. يُحسب أثر تزاحم المصادر بمعامل تحليلي يفترض محاولات مستقلة باحتمال 4% لكل مصدر في فرصة إرسال. تُحسب فرصة النجاح عندما يحاول مصدر واحد فقط. مدة الخمول 2% من مدة محاولة ناجحة أو متصادمة. اختبرنا أيضًا احتمالات 2% و8% وحالة بلا عقوبة تنافس.</p>
<p>لكل وصلة طابور مجمّع بسعة 4 ميجابت وخطوة 50 ملي ثانية. ينال الحمل المنافس أولوية على الربط في الثواني 48–96. في القناة المشتركة يُحجز نصف الوقت المتبقي للوصول، ويأخذ الربط الوقت غير المستعمل من حصة الوصول. الوصول السلكي مُفترض بسرعة 1 Gbps، ويظل الربط بين الوحدتين لاسلكيًا.</p>
<p>التنافس وتقسيم الوقت والطوابير نموذج بايثون تقريبي. لا توجد محاكاة كاملة لبروتوكول Wi-Fi أو تصادمات الحزم الفعلية أو إعادة الإرسال. لا يمثّل عدد الكاميرات حدًا مضمونًا لأي جهاز. اختلاف عرض القناة وتقسيم الوقت قد يغيّر ترتيب الخيارات.</p></details>
<details><summary>كيف أقرأ المقارنة والإحصاءات؟</summary>
<p>المقارنة الأساسية تحافظ على معدل البداية من تجربة الربط القديمة. خيار معايرة الوصلتين يختبر المسار الهادئ كاملًا ببحث ثنائي من أربع خطوات وخدمة متوسطة لكل تشغيل، لذلك يتغيّر أيضًا أسلوب التقدير. يتخذ المتحكّم قرارًا كل أربع ثوانٍ باستخدام تقارير مثالية عن الفقد والتوصيل.</p>
<p>الفقد الكلي خلال الفترة يساوي مجموع ما فاض من الطابورين مقسومًا على المرسل خلال الفترة. يشمل التوصيل ما خرج فعليًا منها. قد تعبر البيانات حدود الفترة. نقارن الفروق داخل كل بذرة قبل أخذ الوسيط، ونُعيد سحب 100 زوج ألفَي مرة لبناء فاصل ثقة مئيني 95% لكل مقارنة وسطية. الفاصل يعبّر عن تغيّر البذور ضمن النموذج فقط.</p>
<p>لدينا 10,800 تشغيل أساسي و39,600 لاختبارات الحساسية، تستخدم البذور والطلب من دراسة الكاميرات السابقة. يعيد صفّ الوصول السلكي الأساسي إنتاج 324 وسيطًا سابقًا. هذه المقارنات مترابطة، ولا تُجمع كعينات ميدانية مستقلة.</p></details>
<footer>عمر السعيد &nbsp; · &nbsp; الشبكات اللاسلكية &nbsp; · &nbsp; يعمل الملف محليًا دون اتصال بالإنترنت.</footer>
<script>
const db=__DB__,pairs=__PAIRS__,el=id=>document.getElementById(id),v=id=>el(id).value;
const paths=['dual24','shared5','wired'],names=['2.4 GHz مستقلة','5 GHz مشتركة','Ethernet'],pol=['calibrated','adaptive','goodput-following'];
const sense=[['dual24','2.4 GHz · 20 MHz مستقلة'],['split5_20','5 GHz · 20 MHz مستقلة'],['split5','5 GHz · 80 MHz مستقلة'],['shared5','5 GHz · 80 MHz مشتركة · حصة 50%'],['share40','5 GHz مشتركة · حصة 40%'],['share60','5 GHz مشتركة · حصة 60%'],['ideal5','5 GHz مشتركة · بلا عقوبة تنافس'],['ideal24','2.4 GHz · بلا عقوبة تنافس'],['low24','2.4 GHz · محاولة 2%'],['high24','2.4 GHz · محاولة 8%']];
function key(path,policy=v('p'),mode=v('m')){return [mode,path,v('n'),v('l'),policy,v('t')].join('|')}
const f=x=>x.toFixed(2),row=(name,vals)=>'<tr><td><bdi>'+name+'</bdi></td>'+vals.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
function draw(){
const a=paths.map(h=>db[key(h)]),peak=Math.max(...a.map(x=>Math.max(x[0],x[9]+x[4]+x[5]+x[0]-x[2])));
el('desc').textContent='وسيط الطلب '+f(a[0][0])+' Mbps خلال الفترة المختارة. الحمل المنافس مفعّل في الفترة الوسطى فقط.';
el('bars').innerHTML=a.map((x,i)=>'<div class="line"><bdi>'+names[i]+'</bdi><strong dir="ltr">'+f(x[9])+' Mbps</strong></div><div class="track">'+[x[9],x[4],x[5],Math.max(0,x[0]-x[2])].map((z,j)=>'<i style="background:'+['#53e1c4','#ffba6c','#ed808e','#7386a2'][j]+';width:'+z/peak*100+'%"></i>').join('')+'</div>').join('');
el('mainRows').innerHTML=a.map((x,i)=>row(names[i],[f(x[9]),f(x[4]),f(x[5]),f(x[8])+'%',f(x[3])+'%'])).join('');
let ci=pairs[key('shared5')];
el('ci').innerHTML=ci?'وسيط فرق التوصيل بين 5 المشتركة و2.4 المستقلة (الأولى ناقص الثانية) <bdi dir="ltr">'+f(ci[0])+' Mbps</bdi>، وفاصل الثقة 95% <bdi dir="ltr">['+f(ci[1])+', '+f(ci[2])+']</bdi>.'+(ci[1]<0&&ci[2]>0?' يشمل الفاصل الصفر، فلا يظهر تفوّق واضح.':''):'';
el('explain').innerHTML=a.map((x,i)=>'<bdi>'+names[i]+'</bdi> '+(x[4]+x[5]<.005?'لم يظهر فقد يُذكر في وسيط أي طابور':x[4]>x[5]?'الفقد الأكبر عند وصول الكاميرات':'الفقد الأكبر في الربط بين الوحدتين')+'.').join('<br>');
el('polRows').innerHTML=pol.map((p,i)=>{const x=db[key(v('focus'),p)];return row(['Fixed','AIMD','Goodput-following'][i],[f(x[9]),f(x[2]),f(x[8])+'%',f(x[3])+'%'])}).join('');
el('sens').innerHTML=sense.map(([h,name])=>{let x=db[key(h,v('p'),'common')];return row(name,[f(x[9]),f(x[4]),f(x[5])])}).join('');
}
['n','l','p','m','t','focus'].forEach(id=>el(id).onchange=draw);
el('reset').onclick=()=>{Object.entries({n:'24',l:'100',p:'calibrated',m:'common',t:'during',focus:'dual24'}).forEach(([id,x])=>el(id).value=x);draw()};draw()
</script></main></body></html>"""
args.output.write_text(html.replace('__DB__',json.dumps(db,separators=(',',':'))).replace('__PAIRS__',json.dumps(pairs,separators=(',',':'))),encoding='utf8')
