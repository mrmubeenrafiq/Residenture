(function(){var L,F,I,C,list=[],idx=0,s=1,tx=0,ty=0,pts={},pinch=null,st=null,moved=0,last=null;
function el(t,c){var e=document.createElement(t);if(c)e.className=c;return e}
function btn(c,a){var b=el('button','dlbb '+c);b.type='button';b.setAttribute('aria-label',a);return b}
function build(){L=el('div','dlb');L.setAttribute('role','dialog');L.setAttribute('aria-modal','true');L.setAttribute('aria-label','Photo viewer');
var x=btn('dlbx','Close photo');x.innerHTML='&times;';var p=btn('dlbp','Previous photo'),n=btn('dlbn','Next photo');
F=el('div','pdph dlbf');I=el('img');I.draggable=false;F.appendChild(I);C=el('div','dlbc');
L.appendChild(F);L.appendChild(x);L.appendChild(p);L.appendChild(n);L.appendChild(C);document.body.appendChild(L);
x.onclick=close;p.onclick=function(){go(-1)};n.onclick=function(){go(1)};
L.addEventListener('click',function(e){if(e.target===L)close()});
F.addEventListener('pointerdown',down);F.addEventListener('pointermove',move);F.addEventListener('pointerup',up);F.addEventListener('pointercancel',up);
F.addEventListener('wheel',function(e){e.preventDefault();zoomAt(s*(e.deltaY<0?1.25:.8),e.clientX,e.clientY)},{passive:false})}
function apply(){var r=F.getBoundingClientRect(),mx=(s-1)*r.width/2,my=(s-1)*r.height/2;tx=Math.max(-mx,Math.min(mx,tx));ty=Math.max(-my,Math.min(my,ty));
I.style.transform='translate('+tx+'px,'+ty+'px) scale('+s+')';F.classList.toggle('zm',s>1)}
function zoomAt(ns,cx,cy){ns=Math.max(1,Math.min(4,ns));var r=F.getBoundingClientRect(),px=cx-(r.left+r.width/2),py=cy-(r.top+r.height/2);
tx=px-(px-tx)*ns/s;ty=py-(py-ty)*ns/s;s=ns;if(s<1.02){s=1;tx=ty=0}apply()}
function down(e){if(e.button>0)return;try{F.setPointerCapture(e.pointerId)}catch(_){}pts[e.pointerId]={x:e.clientX,y:e.clientY};var k=Object.keys(pts);L.classList.add('drag');
if(k.length===2){var a=pts[k[0]],b=pts[k[1]];pinch={d:Math.hypot(a.x-b.x,a.y-b.y)||1,s:s};st=null}
else if(k.length===1){st={x:e.clientX,y:e.clientY,tx:tx,ty:ty};moved=0}}
function move(e){if(!pts[e.pointerId])return;pts[e.pointerId]={x:e.clientX,y:e.clientY};var k=Object.keys(pts);
if(pinch&&k.length>1){var a=pts[k[0]],b=pts[k[1]];zoomAt(pinch.s*Math.hypot(a.x-b.x,a.y-b.y)/pinch.d,(a.x+b.x)/2,(a.y+b.y)/2);return}
if(!st)return;var dx=e.clientX-st.x,dy=e.clientY-st.y;if(Math.abs(dx)+Math.abs(dy)>8)moved=1;
if(s>1){tx=st.tx+dx;ty=st.ty+dy;apply()}else if(moved)I.style.transform='translateX('+dx+'px)'}
function up(e){if(!pts[e.pointerId])return;delete pts[e.pointerId];var left=Object.keys(pts).length;if(!left)L.classList.remove('drag');
if(pinch){if(left<2)pinch=null;st=null;return}if(!st)return;var dx=e.clientX-st.x;st=null;
if(!moved){zoomAt(s>1?1:2.5,e.clientX,e.clientY);return}
if(s===1){if(Math.abs(dx)>50&&list.length>1)go(dx<0?1:-1);else apply()}}
function show(i){idx=(i+list.length)%list.length;s=1;tx=ty=0;I.style.transform='';F.classList.remove('zm');I.src=list[idx].src;I.alt=list[idx].alt;
C.textContent=(idx+1)+' / '+list.length+'  ·  Tap photo to zoom';if(list.length>1){var nx=new Image();nx.src=list[(idx+1)%list.length].src}}
function go(d){show(idx+d)}
function open(sp){if(!L)build();var g=sp.closest('.pdp'),ps=g.querySelectorAll('.pdph');
list=[].map.call(ps,function(q){var m=q.querySelector('img');return{src:m.currentSrc||m.src,alt:m.alt}});
var w=F.querySelector('.wm');if(w)F.removeChild(w);var sw=sp.querySelector('.wm');if(sw)F.appendChild(sw.cloneNode(true));
var multi=list.length>1;L.querySelector('.dlbp').style.display=L.querySelector('.dlbn').style.display=multi?'':'none';
show([].indexOf.call(ps,sp));L.classList.add('on');document.documentElement.style.overflow='hidden';last=document.activeElement;L.querySelector('.dlbx').focus()}
function close(){L.classList.remove('on');document.documentElement.style.overflow='';pts={};pinch=null;st=null;if(last&&last.focus)last.focus()}
document.addEventListener('click',function(e){var sp=e.target.closest&&e.target.closest('.pdp .pdph');if(sp){e.preventDefault();open(sp)}});
document.addEventListener('keydown',function(e){if(L&&L.classList.contains('on')){if(e.key==='Escape')close();else if(e.key==='ArrowRight')go(1);else if(e.key==='ArrowLeft')go(-1);return}
var sp=e.target.closest&&e.target.closest('.pdp .pdph');if(sp&&(e.key==='Enter'||e.key===' ')){e.preventDefault();open(sp)}})})();