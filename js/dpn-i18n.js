/* DPN languages and currencies (Dec 2026). One shared file for every page.
   - On English pages: opens the visitor's own language by country (France, Saudi Arabia, China, Russia) unless they chose a language before.
   - On /fr/ /ar/ /zh/ /ru/ pages: translates whatever the page scripts draw, from the dictionary /i18n/<lang>.js.
   - On every page: adds USD and the visitor's own currency after each AED price.
   The page builder (tools/build_pages.js) uses the same translator, so built pages and live pages always match.
   Dictionary keys: English text with numbers, prices and dates replaced by {n1} {m1} {d1} {q1} {p1}, and {a} {b} for a name in the middle. */
(function(W){
'use strict';
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
 MF={fr:['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'],ru:['янв.','февр.','марта','апр.','мая','июня','июля','авг.','сент.','окт.','нояб.','дек.'],
  ruN:['янв.','февр.','март','апр.','май','июнь','июль','авг.','сент.','окт.','нояб.','дек.'],ar:['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']},
 QA=['الأول','الثاني','الثالث','الرابع'],QZ=['一','二','三','四'],NB='\u00a0',A='\ue000',B='\ue001';
var TOK=/\+\d{1,3}(?: \d{2,4}){2,}|AED ?\d+(?:,\d{3})*(?:\.\d+)?(?:M|K| million| billion)?(?![\w])|\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)(?:uary|ruary|ch|il|e|y|ust|tember|ober|ember)? \d{4}|Q[1-4] \d{4}|\d+(?:,\d{3})*(?:\.\d+)?(?:M(?!\w)|K(?!\w)|%)?(?![A-Za-z\d])/g;
function num(s,l){
 var m=String(s).match(/^([\d,]+(?:\.\d+)?)(M|K|%)?$/);if(!m)return s;var x=m[1],u=m[2]||'';
 if(l==='fr'||l==='ru'){x=x.replace(/,/g,NB).replace('.',',');return x+(u==='%'?NB+'%':u==='M'?NB+(l==='fr'?'M':'млн'):u==='K'?NB+(l==='fr'?'k':'тыс.'):'')}
 if(l==='ar')return x+(u==='M'?NB+'مليون':u==='K'?NB+'ألف':u);
 if(l==='zh'&&(u==='M'||u==='K')){var v=parseFloat(x.replace(/,/g,''))*(u==='M'?100:.1);return v>=1e4?+(v/1e4).toFixed(4)+'亿':String(+v.toFixed(2)).replace(/\B(?=(\d{3})+(?!\d))/g,',')+'万'}
 return x+u}
function aedOf(s){var m=s.match(/([\d,]+(?:\.\d+)?)(M|K| million| billion)?/);return Math.round(parseFloat(m[1].replace(/,/g,''))*({M:1e6,K:1e3,' million':1e6,' billion':1e9}[m[2]]||1)*100)/100}
function fmt(t,s,l,mark){
 if(t==='p'){s=s.replace(/ /g,NB);return l==='ar'?'\u2066'+s+'\u2069':s}
 if(t==='m'){var n=s.replace(/^AED ?/,''),v0=aedOf(n);if(l!=='en')n=n.replace(' million','M').replace(/^([\d.]+) billion$/,function(_,x){return x*1000+'M'});var o=l==='ar'?num(n,l)+NB+'درهم':l==='zh'?num(n,l)+'迪拉姆':l==='en'?s:num(n,l)+NB+'AED';return mark?o+A+v0+(/[MK]$/.test(n)?'s':'f')+B:o}
 if(l==='en')return s;
 if(t==='q'){var q=+s[1],y=s.slice(3);return l==='fr'?'T'+q+NB+y:l==='ru'?q+NB+'кв.'+NB+y:l==='ar'?'الربع '+QA[q-1]+' '+y:y+'年第'+QZ[q-1]+'季度'}
 if(t==='d'){var p=s.split(' '),d=p.length===3?p[0]:'',mo=MON.indexOf(p[p.length-2].slice(0,3)),yr=p[p.length-1];
  if(l==='zh')return yr+'年'+(mo+1)+'月'+(d?d+'日':'');
  return (d?d+NB:'')+(l==='ru'&&!d?MF.ruN:MF[l])[mo]+NB+yr}
 return num(s,l)}
function kind(s){return s[0]==='+'?'p':s.slice(0,3)==='AED'?'m':/^Q\d/.test(s)?'q':/[A-Za-z]{3}/.test(s)?'d':'n'}
function lex(s){var T=[],k=s.replace(TOK,function(x,i){var c=i?s[i-1]:'';if(/[A-Za-z]/.test(c)&&!/^AED/.test(x))return x;var t=kind(x);T.push([t,x]);return '{'+t+T.length+'}'});return {k:k,t:T}}
function plural(l,n,f){var i,v=parseFloat(String(n).replace(/,/g,''))||0;
 if(l==='fr')i=v<2?0:1;
 else if(l==='ru'){var a=v%10,b=v%100;i=v%1?1:a===1&&b!==11?0:a>1&&a<5&&(b<12||b>14)?1:2}
 else if(l==='ar')i=v===1?0:v===2?1:v>2&&v<11?2:3;else i=0;
 return f[Math.min(i,f.length-1)]}
var BOT=/bot|crawl|spider|slurp|google|bing|yandex|baidu|lighthouse|facebookexternalhit|whatsapp|preview/i;
var ATT=['placeholder','aria-label','title','alt'],SKIP={SCRIPT:1,STYLE:1,NOSCRIPT:1,TEXTAREA:1,IFRAME:1};

/* translator for one language. D = dictionary, P = list of paths that exist in this language */
function make(l,D,P){
 var S={miss:{},pat:[]},paths={};(P||[]).forEach(function(p){paths[p]=1});D=D||{};
 var has=Object.prototype.hasOwnProperty;
 Object.keys(D).forEach(function(k){if(!/\{[a-cx]\}/.test(k))return;var n=[],e=k.replace(/[.*+?^$()|[\]\\]/g,'\\$&').replace(/\{([a-cx])\}|\{([nmdqp])(\d+)\}/g,function(m,x,t,i){n.push(x||+i);return x?'(.+?)':'\\{'+t+'(\\d+)\\}'});S.pat.push([new RegExp('^'+e+'$'),n,D[k],k.length])});
 S.pat.sort(function(a,b){return b[3]-a[3]});
 function put(tr,T,mark,slots){
  tr=tr.replace(/\{([nmdqp])(\d+)\|([^}]*)\}/g,function(_,t,i,f){var x=T[i-1];return plural(l,x[1],f.split('|')).replace(/#/g,fmt(x[0],x[1],l,mark))});
  tr=tr.replace(/\{([nmdqp])(\d+)\}/g,function(_,t,i){var x=T[i-1];return x?fmt(x[0],x[1],l,mark):_});
  return slots?tr.replace(/\{([a-cx])\}/g,function(_,x){return slots[x]}):tr}
 function look(s,mark,deep){
  if(!s)return s;
  if(has.call(D,s)&&!/\{/.test(s))return D[s]==='='?put(s,[],mark):put(D[s],[],mark);
  var ar=s.match(/^(.*?)(\s*→)$/);if(ar){var r0=look(ar[1],mark,deep);return r0===null?null:r0+(l==='ar'?' ←':ar[2])}
  var L=lex(s),k=L.k;
  if(has.call(D,k))return put(D[k]==='='?k:D[k],L.t,mark);
  if(!/[A-Za-z]{2,}/.test(k.replace(/\{[nmdqp]\d+\}/g,'')))return put(k,L.t,mark);
  if(deep>3)return null;
  for(var i=0;i<S.pat.length;i++){var p=S.pat[i],m=k.match(p[0]);if(!m)continue;var sl={},tk=[],ok=1;
   p[1].forEach(function(x,j){if(typeof x==='number'){tk[x-1]=L.t[m[j+1]-1];return}if(m[j+1].indexOf(' | ')>-1&&p[0].source.indexOf('\\|')<0)ok=0;var raw=m[j+1].replace(/\{([nmdqp])(\d+)\}/g,function(_,t,q){return L.t[q-1][1]}),r=x==='x'?raw:look(raw,mark,(deep||0)+1);if(r===null)ok=0;sl[x]=r});
   if(ok)return put(p[2],tk,mark,sl)}
  var pr=s.match(/^(.+) \(([^()]+)\)$/);if(pr){var p1=look(pr[1],mark,(deep||0)+1),p2=look(pr[2],mark,(deep||0)+1);if(p1!==null&&p2!==null)return l==='zh'?p1+'（'+p2+'）':p1+' ('+p2+')'}
  var seps=[' | ','  |  ',' · ','; ',', ',': '];
  for(i=0;i<seps.length;i++){var se=seps[i];if(s.indexOf(se)<0)continue;var parts=s.split(se);if(se===': ')parts=[parts[0],parts.slice(1).join(': ')];
   var o=parts.map(function(x){return look(x.trim(),mark,(deep||0)+1)});if(o.every(function(x){return x!==null}))return o.join(se===', '&&l==='ar'?'، ':se===', '&&l==='zh'?'，':se===': '&&l==='fr'?NB+': ':se===': '&&l==='zh'?'：':se)}
  var w=s.split(' '),q=[],c='';w.forEach(function(x,i){c+=(c?' ':'')+x;if(/[.?!]$/.test(x)&&w[i+1]&&/^[A-Z0-9]/.test(w[i+1])){q.push(c);c=''}});if(c)q.push(c);
  if(q.length>1){q=q.map(function(x){return look(x,mark,(deep||0)+1)});if(q.every(function(x){return x!==null}))return q.join(l==='zh'?'':' ')}
  return null}
 /* text -> translated text, spacing kept; unknown text stays English and is listed in S.miss */
 S.t=function(s,mark){var m=String(s).match(/^(\s*)([\s\S]*?)(\s*)$/),c=m[2].replace(/\s+/g,' ');if(!c)return s;
  if(l==='en'){if(!mark||c.indexOf('AED')<0)return s;return m[1]+m[2].replace(TOK,function(x){return /^AED/.test(x)?fmt('m',x,'en',1):x})+m[3]}
  var r=look(c,mark,0);if(r===null){if(/[A-Za-z]{2,}/.test(c))S.miss[lex(c).k]=(S.miss[lex(c).k]||0)+1;return s}
  if(l==='ar')r=r.replace(/(^|[\s(])(\+\d{1,3})(?=$|[\s)])/g,'$1\u2066$2\u2069'); /* keep the plus on the left of a dialling code */
  return m[1]+r+m[3]};
 S.link=function(h){if(l==='en'||h[0]!=='/'||h[1]==='/')return h;var m=h.match(/^([^?#]*)(.*)$/);return paths[m[1]]?'/'+l+m[1]+m[2]:h};
 /* WhatsApp and email text: the visitor's language first, then the same text in English for us */
 S.msg=function(t){if(l==='en'||t.indexOf('\n———\n')>-1)return t;var keep=S.miss;S.miss={};
  var o=t.split('\n').filter(function(x){return !/^https?:/.test(x)}).map(function(x){var r=/^[a-z ]*name: /i.test(x)?null:look(x.trim(),0,0);if(r===null){var i=x.indexOf(': ');if(i>0){var a=look(x.slice(0,i),0,0),b=/\bname$/i.test(x.slice(0,i))?null:look(x.slice(i+2).trim(),0,0);r=(a===null?x.slice(0,i):a)+(l==='zh'?'：':l==='fr'?NB+': ':': ')+(b===null?x.slice(i+2):b)}else r=x}return r}).join('\n').trim();
  S.miss=keep;return o+'\n\n———\n'+t};
 S.url=function(u){if(l==='en')return u;var m=u.match(/^(https:\/\/wa\.me\/\d+\?text=|mailto:[^?]*\?(?:.*&)?body=)([^&]*)(.*)$/);if(!m)return u;try{return m[1]+encodeURIComponent(S.msg(decodeURIComponent(m[2])))+m[3]}catch(e){return u}};
 S.lang=l;return S}

/* ---- page part ---- */
var USD=3.6725; /* official fixed rate, UAE Central Bank */
var LC={fr:'EUR',ar:'SAR',zh:'CNY',ru:'RUB'},LOC={en:'en-AE',fr:'fr-FR',ar:'ar-SA-u-nu-latn',zh:'zh-CN',ru:'ru-RU'};
function cash(v,cur,short,l){
 var loc=l==='en'&&cur==='INR'?'en-IN':LOC[l]||'en-AE',o={style:'currency',currency:cur};
 if(short&&v>=1e4){o.notation='compact';o.maximumFractionDigits=2}
 else if(v>=1e3){var p=Math.pow(10,Math.max(0,String(Math.floor(v)).length-4));v=Math.round(v/p)*p;o.maximumFractionDigits=0;o.minimumFractionDigits=0}
 else{o.maximumFractionDigits=v<100?2:0;o.minimumFractionDigits=0}
 var an=l==='ar'&&{USD:'دولار',SAR:'ريال'}[cur];if(an){delete o.style;delete o.currency}
 try{return new Intl.NumberFormat(loc,o).format(v)+(an?' '+an:'')}catch(e){delete o.notation;return new Intl.NumberFormat('en',o).format(v)}}
function Page(doc,T,opt){
 opt=opt||{};var l=T.lang,seen=new WeakMap(),orig=new WeakMap(),R={},cur='';
 function fill(s){var tl=s._w||s.closest('.tile'),v=+s.getAttribute('data-aed'),sh=s.getAttribute('data-s')==='1',b=[cash(v/USD,'USD',sh,l)];if(cur&&cur!=='USD'&&cur!=='AED'&&R[cur])b.push(cash(v*R[cur],cur,sh,l));
  var t='≈'+NB+b.map(function(x){return '\u2068'+x.replace(/[ \u00a0]/g,tl?' ':NB)+'\u2069'}).join(' · ');if(!s.classList.contains('fxb'))t='('+t+')';if(s.textContent!==t)s.textContent=t}
 function price(n,s){ /* put the converted price right after each AED price */
  var alone=s.replace(/\ue000[^\ue001]*\ue001/g,'').replace(/AED|درهم|迪拉姆|млн|тыс\.|مليون|[\d\s.,万亿MK]/g,'').length<=14&&(s.match(/\ue000/g)||[]).length===1,f=doc.createDocumentFragment(),end=null,tile=n.parentNode.closest('.tile');if(tile)s=s.replace(/\u00a0/g,' ');
  s.split(/(\ue000[^\ue001]*\ue001)/).forEach(function(x){if(x[0]===A){var e=doc.createElement('span');e.className='fx'+(alone?' fxb':'');e.setAttribute('data-aed',x.slice(1,-2));if(x.slice(-2,-1)==='s')e.setAttribute('data-s','1');e.dir=l==='ar'?'rtl':'ltr';e._w=tile;fill(e);if(alone)end=e;else{f.appendChild(doc.createTextNode(' '));f.appendChild(e)}}else if(x){var q=doc.createTextNode(x);seen.set(q,x);f.appendChild(q)}});if(end)f.appendChild(end);
  n.parentNode.replaceChild(f,n)}
 function text(n){var p=n.parentNode;if(!p||SKIP[p.nodeName]||p.closest&&p.closest('.fx,.lng,[translate=no]:not(html),script,style'))return;var s=n.data;if(!/\S/.test(s)||seen.get(n)===s)return;
  if(l!=='en'&&/^\s*(Homes,|Land|and Beyond)\s*$/.test(s)&&/^\s*Homes,\s*Land\s*and Beyond\s*$/.test(p.textContent))return; /* tagline stays as designed */
  if(l!=='en'&&/^\s*\[COMMUNITY GUIDE/.test(s)){var g=p.closest('section');if(g)g.hidden=true;return}
  var opt=p.nodeName==='OPTION';if(opt&&l!=='en'&&!p.hasAttribute('value'))p.setAttribute('value',s.trim());
  var mk=!opt&&p.nodeName!=='TITLE'&&!(n.nextSibling&&n.nextSibling.nodeType===1&&/\bfx\b/.test(n.nextSibling.className)),r=T.t(s,mk);
  if(r===s&&r.indexOf(A)<0){seen.set(n,s);return}
  if(r.indexOf(A)>-1)return price(n,r);
  orig.set(n,s);seen.set(n,r);n.data=r}
 function attr(e,a){var v=e.getAttribute(a);if(!v)return;var m=seen.get(e)||{};if(m[a]===v)return;var r=v;
  if(a==='href'){r=e.nodeName==='LINK'?v:v[0]==='/'?T.link(v):T.url(v)}
  else if(a==='data-ad')r=T.link(v);
  else if(a==='content'){if(e.nodeName==='META'&&/^(description|og:title|og:description|og:image:alt)$/.test(e.getAttribute('name')||e.getAttribute('property')||''))r=T.t(v);else return}
  else if(a==='label'){if(e.nodeName!=='OPTGROUP')return;r=T.t(v)}
  else r=T.t(v);
  m[a]=r;seen.set(e,m);if(r!==v)e.setAttribute(a,r)}
 function walk(n){
  if(n.nodeType===3)return text(n);if(n.nodeType!==1&&n.nodeType!==9)return;
  if(n.nodeType===1){if(l!=='en'&&n.nodeName==='IFRAME'&&n.title)attr(n,'title');
   if(SKIP[n.nodeName]||n.nodeName!=='HTML'&&n.getAttribute('translate')==='no'||/\b(lng|fx)\b/.test(n.getAttribute('class')||''))return;
   if(l!=='en'){for(var i=0;i<ATT.length;i++)if(n.hasAttribute(ATT[i]))attr(n,ATT[i]);['href','data-ad','content','label'].forEach(function(a){if(n.hasAttribute(a))attr(n,a)})}}
  for(var c=n.firstChild,x;c;c=x){x=c.nextSibling;walk(c)}}
 var api={walk:walk,en:function(o){var n=o.firstChild;return n&&orig.get(n)||o.text},
  rates:function(c,r){cur=c;if(r)R[c]=r;[].forEach.call(doc.querySelectorAll('.fx'),fill);api.note()},
  note:function(d){if(d)api.d=d;var f=doc.querySelector('.fx');if(!f)return;var x=doc.querySelector('.fxn');if(!x){var h=f.closest('.pdpr,.fact,table,.tiles,section')||f.parentNode;x=doc.createElement('small');x.className='fxn';x.setAttribute('translate','no');if(/pdpr/.test(h.className))h.appendChild(x);else h.parentNode.insertBefore(x,h.nextSibling)}
   var t=T.t('Converted prices are approximate. The AED price applies.'),own=cur&&cur!=='USD'&&cur!=='AED'&&R[cur],h2=t+(own?' <bdi><a href="https://www.exchangerate-api.com" target="_blank" rel="noopener nofollow">Rates By Exchange Rate API</a></bdi>'+(api.d?(l==='ar'?'، ':', ')+'<bdi>'+fmt('d',api.d,l)+'</bdi>':''):'');if(x._h!==h2){x._h=h2;x.innerHTML=h2}}};
 return api}
W.DPNL={make:make,Page:Page,lex:lex};
if(W.DPN_BUILD||typeof document==='undefined')return;

/* live page */
var Q=[],up=0;function ready(f){up?f():Q.push(f)}
var H=document.documentElement,l=H.getAttribute('data-l')||'en',G=W.DPN_DICT||{},T=make(l,G.d,G.p),pg=Page(document,T);
function get(k){try{return localStorage.getItem(k)}catch(e){return null}}function set(k,v){try{localStorage.setItem(k,v)}catch(e){}}
DPNL.url=T.url;DPNL.en=pg.en;DPNL.T=T;
/* tab title and search text: the first page keeps the translated ones it was sent with, later pages are translated */
var ds=document.querySelector('meta[name=description]'),t0=document.title,d0=ds&&ds.content;
function heads(first){if(l==='en')return;var k=first&&location.hash.indexOf('#/')!==0,t=k?t0:T.t(document.title),d=ds&&(k?d0:T.t(ds.content));if(t!==document.title)document.title=t;if(ds&&d!==ds.content)ds.content=d}
var bot=BOT.test(navigator.userAgent),tz='';try{tz=Intl.DateTimeFormat().resolvedOptions().timeZone||''}catch(e){}
var RUZ=/^(Europe\/(Moscow|Kaliningrad|Samara|Saratov|Ulyanovsk|Volgograd|Astrakhan|Kirov)|Asia\/(Yekaterinburg|Omsk|Novosibirsk|Barnaul|Tomsk|Novokuznetsk|Krasnoyarsk|Irkutsk|Chita|Yakutsk|Khandyga|Vladivostok|Ust-Nera|Magadan|Sakhalin|Srednekolymsk|Kamchatka|Anadyr))$/;
var TZC={'Europe/Paris':'FR','Asia/Riyadh':'SA','Asia/Shanghai':'CN','Asia/Urumqi':'CN','Asia/Chongqing':'CN','Asia/Harbin':'CN','Asia/Dubai':'AE','Asia/Kolkata':'IN','Asia/Calcutta':'IN','Asia/Karachi':'PK','Europe/London':'GB','Asia/Kuwait':'KW','Asia/Qatar':'QA','Asia/Bahrain':'BH','Asia/Muscat':'OM','Europe/Berlin':'DE','Europe/Rome':'IT','Europe/Madrid':'ES','Europe/Zurich':'CH','Europe/Istanbul':'TR','Africa/Cairo':'EG','Asia/Singapore':'SG','Asia/Tokyo':'JP'};
var tc=RUZ.test(tz)?'RU':TZC[tz]||'',CL={FR:'fr',MC:'fr',RE:'fr',GP:'fr',MQ:'fr',GF:'fr',YT:'fr',SA:'ar',CN:'zh',RU:'ru'};
var EU='AT BE CY DE EE ES FI FR GR HR IE IT LT LU LV MC MT NL PT SI SK RE GP MQ GF YT AD SM VA ME XK',CC={US:'USD',SA:'SAR',CN:'CNY',RU:'RUB',IN:'INR',PK:'PKR',GB:'GBP',KW:'KWD',QA:'QAR',BH:'BHD',OM:'OMR',CH:'CHF',LI:'CHF',TR:'TRY',EG:'EGP',JO:'JOD',MA:'MAD',DZ:'DZD',TN:'TND',NG:'NGN',KE:'KES',ZA:'ZAR',GH:'GHS',ET:'ETB',CA:'CAD',AU:'AUD',NZ:'NZD',JP:'JPY',KR:'KRW',HK:'HKD',TW:'TWD',SG:'SGD',MY:'MYR',ID:'IDR',TH:'THB',PH:'PHP',VN:'VND',BD:'BDT',LK:'LKR',NP:'NPR',KZ:'KZT',UZ:'UZS',AZ:'AZN',AM:'AMD',GE:'GEL',UA:'UAH',BY:'BYN',PL:'PLN',CZ:'CZK',HU:'HUF',RO:'RON',BG:'EUR',SE:'SEK',NO:'NOK',DK:'DKK',IL:'ILS',BR:'BRL',MX:'MXN',AR:'ARS',CO:'COP',CL:'CLP',AE:'AED'};
EU.split(' ').forEach(function(c){CC[c]='EUR'});
function src(){ /* keep the campaign and landing page before we change address (same format as the page scripts) */
 try{var K='dpnSrc',o=JSON.parse(sessionStorage.getItem(K)||'{}');if(o.c)return;var u=new URLSearchParams(location.search+'&'+(location.hash.split('?')[1]||'')),t=['source','medium','campaign','term','content'].filter(function(k){return u.get('utm_'+k)}).map(function(k){return k+'='+u.get('utm_'+k).trim().slice(0,60)});if(u.has('fbclid'))t.push('click=facebook');if(u.has('gclid'))t.push('click=google');var r=document.referrer&&!/^https?:\/\/(www\.)?dubaipropertynest\.com/i.test(document.referrer)?new URL(document.referrer).hostname:'';if(!t.length&&r)t.push('from='+r);if(t.length||!o.p)sessionStorage.setItem(K,JSON.stringify({c:t.join(', '),p:location.pathname}))}catch(e){}}
function alt(x){return document.querySelector('link[rel=alternate][hreflang="'+x+'"],link[rel=alternate][hreflang^="'+x+'-"]')}
function go(x){var a=alt(x);var to=a&&new URL(a.href).pathname;if(!a||to===location.pathname)return false;src();location.replace(to+location.search+location.hash);return true}
var ch=get('dpnLang'),auto=l==='en'&&!ch&&!bot&&get('dpnAgent')!=='on',hid=0;
function shown(){if(hid){clearTimeout(hid);hid=0;H.style.visibility=''}}
if(l==='en'&&ch&&ch!=='en'&&!bot&&go(ch))return;
if(auto&&CL[tc]&&alt(CL[tc])){H.style.visibility='hidden';hid=setTimeout(function(){if(!go(CL[tc]))shown()},900)}
function country(cb){var c=null;try{c=JSON.parse(get('dpnGeo')||'null')}catch(e){}
 if(c&&Date.now()-c.t<432e5)return cb(c.c);if(bot||!W.fetch)return cb('');
 fetch('/geo/',{credentials:'omit'}).then(function(r){return r.ok?r.json():{}}).then(function(j){var x=/^[A-Z]{2}$/.test(j.c||'')?j.c:'';if(x)set('dpnGeo',JSON.stringify({c:x,t:Date.now()}));cb(x)}).catch(function(){cb('')})}
function rate(c){var k='dpnFx'+c,o=null;try{o=JSON.parse(get(k)||'null')}catch(e){}
 function use(o){pg.note(o.d);pg.rates(c,o.r)}
 if(o&&Date.now()-o.t<432e5)return use(o);
 fetch('/api/rates.php?c='+c,{credentials:'omit'}).then(function(r){return r.ok?r.json():{}}).then(function(j){if(j.r>0){set(k,JSON.stringify({r:j.r,d:j.d,t:Date.now()}));use(j)}}).catch(function(){})}
country(function(ip){var c=ip||tc,x=CL[ip]||(/^(AE|IN|PK)$/.test(ip)?'':CL[tc]);if(auto&&x&&go(x))return;shown();
 var m=CC[c]||'';if((!m||m==='AED'||m==='USD')&&LC[l])m=LC[l];if(m&&m!=='AED'&&m!=='USD')ready(function(){rate(m)})});
/* translate and price everything the page draws, before it is painted */
var mo=new MutationObserver(function(L){for(var i=0;i<L.length;i++){var r=L[i];if(r.type==='childList'){if(r.target.nodeName==='TITLE'){if(up)heads();continue}if(!up&&!(r.target.closest&&r.target.closest('#v,#nav')))continue;for(var j=0;j<r.addedNodes.length;j++)if(r.addedNodes[j].isConnected)pg.walk(r.addedNodes[j])}else if(r.type==='characterData')pg.walk(r.target);else if(l!=='en')pg.walk(r.target)}if(up)pg.note()});
var ob={childList:true,subtree:true,characterData:true};if(l!=='en'){ob.attributes=true;ob.attributeFilter=ATT.concat(['href','data-ad'])}
mo.observe(H,ob);
if(l!=='en'){var cv=HTMLInputElement.prototype.setCustomValidity;HTMLInputElement.prototype.setCustomValidity=function(m){cv.call(this,m?T.t(m):m)};
 var wo=W.open;W.open=function(u){arguments[0]=typeof u==='string'?T.url(u):u;return wo.apply(W,arguments)}}
document.addEventListener('DOMContentLoaded',function(){up=1;heads(1);pg.walk(document.body);pg.note();Q.forEach(function(f){f()});
 document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('.lng a');if(a){set('dpnLang',a.getAttribute('data-l'));if(location.hash.indexOf('#/')===0||location.search)a.href=a.getAttribute('href').split(/[?#]/)[0]+location.search+(location.hash.indexOf('#/')===0?location.hash:'')}
  else{var o=document.querySelector('.lng[open]');if(o&&!o.contains(e.target))o.open=false}},true)});
addEventListener('pageshow',function(e){if(e.persisted)shown()});
})(typeof window!=='undefined'?window:globalThis);
