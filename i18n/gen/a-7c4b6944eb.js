
(function(){
 var WA='971565879150',EM='agent@dubaipropertynest.com';
 var base="Hi, I am interested in Burj Binghatti Jacob and Co Residences (Business Bay). Please send me the price list and floor plans.";
 function wa(t){return 'https://wa.me/'+WA+'?text='+encodeURIComponent(t)}
 document.querySelectorAll('.wa').forEach(function(a){a.href=wa(base);a.target='_blank';a.rel='noopener'});
 // Listings Vault: save every enquiry privately on our server (same format as the other off-plan pages).
 var K='dpnSrc';
 try{var o0=JSON.parse(sessionStorage.getItem(K)||'{}');if(!o0.c){var u=new URLSearchParams(location.search),t=['source','medium','campaign','term','content'].filter(function(k){return u.get('utm_'+k)}).map(function(k){return k+'='+u.get('utm_'+k).trim().slice(0,60)});if(u.has('fbclid'))t.push('click=facebook');if(u.has('gclid'))t.push('click=google');var r=document.referrer&&!/^https?:\/\/(www\.)?dubaipropertynest\.com/i.test(document.referrer)?new URL(document.referrer).hostname:'';if(!t.length&&r)t.push('from='+r);if(t.length||!o0.p)sessionStorage.setItem(K,JSON.stringify({c:t.join(', '),p:location.pathname}))}}catch(e){}
 function save(n,c,p,b){try{var o=JSON.parse(sessionStorage.getItem(K)||'{}'),a={'Name':n,'WhatsApp or mobile':(c==='other'?'':c+' ')+p,'Bedrooms':b,'Project':"Burj Binghatti Jacob and Co Residences",'Nationality':document.getElementById('nat').value.trim()};if(o.c){a['Campaign']=o.c;a['Landing page']=o.p}Object.keys(a).forEach(function(k){if(!a[k])delete a[k]});fetch('/api/vault.php',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:'olead',a:a})}).catch(function(){})}catch(e){}}
 function details(){
  var n=document.getElementById('nm').value.trim(),c=document.getElementById('cc').value,p=document.getElementById('ph').value.trim(),b=document.getElementById('br').value;
  if(!n||!p){document.getElementById('err').style.display='block';return null}
  document.getElementById('err').style.display='none';
  save(n,c,p,b);
  return base+'\n\nName: '+n+'\nMobile: '+(c==='other'?'':c+' ')+p+'\nInterested in: '+b;
 }
 document.getElementById('lead').addEventListener('submit',function(e){
  e.preventDefault();var t=details();if(!t)return;
  window.open(wa(t),'_blank','noopener');
 });
 document.getElementById('mail').addEventListener('click',function(e){
  e.preventDefault();var t=details();if(!t)return;
  var m='mailto:'+EM+'?subject='+encodeURIComponent("Burj Binghatti Jacob and Co Residences price list request")+'&body='+encodeURIComponent(t);location.href=window.DPNL&&DPNL.url?DPNL.url(m):m;
 });
 var v=document.getElementById('vid');
 var poster=v.innerHTML;
 function endCard(){
  var w=(document.querySelector('a[href^="https://wa.me"]')||{}).href||'https://wa.me/971565879150';
  v.classList.remove('on','pz');
  v.innerHTML='<div class="vend"><img src="https://dubaipropertynest.com/subscribe/logo-w.svg?v=7" alt="Dubai Property Nest"><p>Homes, Land and Beyond</p><a class="vwa" href="'+w+'" target="_blank" rel="noopener">Get the price list on WhatsApp</a><button type="button" class="vre">Watch again</button></div>';
  v.querySelector('.vre').onclick=function(e){e.stopPropagation();play()};
 }
 function play(){
  v.innerHTML='<iframe id="ytp" src="https://www.youtube-nocookie.com/embed/6OA8amI3YOg?autoplay=1&controls=0&disablekb=1&fs=0&rel=0&playsinline=1&iv_load_policy=3&cc_load_policy=0&enablejsapi=1&origin='+encodeURIComponent(location.origin)+'" title="Burj Binghatti Jacob and Co Residences" allow="autoplay; encrypted-media; picture-in-picture"></iframe><div class="fcov">'+poster+'</div>';
  v.classList.add('on');v.classList.remove('pz');
  var h=DPNFilm.attach(v.querySelector('iframe'),v.querySelector('.fcov'),{onEnd:function(){v.onclick=null;v.classList.remove('pz');endCard()}});
  v.onclick=function(){if(h.state()===1){h.cmd('pauseVideo');v.classList.add('pz')}else{h.cmd('playVideo');v.classList.remove('pz')}};
 }
 v.onclick=play;v.onkeydown=function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();play()}};
})();
