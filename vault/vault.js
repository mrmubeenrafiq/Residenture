// Instant search and filter chips on the board. Works without a page reload.
(function(){
  var q=document.getElementById('q'),list=document.getElementById('list');if(!q||!list)return;
  var key='all',cards=[].slice.call(list.querySelectorAll('.card'));
  function run(){var s=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    cards.forEach(function(c){var ok=s.every(function(w){return c.dataset.s.indexOf(w)>-1});
      if(key==='missing')ok=ok&&c.dataset.mis==='1';else if(key!=='all')ok=ok&&(c.dataset.goal===key||c.dataset.seg===key);
      c.hidden=!ok;});}
  q.addEventListener('input',run);
  [].forEach.call(document.querySelectorAll('.flt .chip'),function(b){b.addEventListener('click',function(){
    document.querySelectorAll('.flt .chip').forEach(function(x){x.classList.remove('on')});b.classList.add('on');key=b.dataset.k;run();});});
})();

// WhatsApp Business first: some in-app browsers cannot open intent:// links. If the page is still in front after 2.5 s
// (no app switch), open the plain wa.me fallback that is carried inside the link.
(function(){
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a[href^="intent://"]');if(!a)return;
    var m=/S\.browser_fallback_url=([^;]+)/.exec(a.getAttribute('href'));if(!m)return;
    var web=decodeURIComponent(m[1]),left=false;function gone(){left=true}
    window.addEventListener('blur',gone,{once:true});window.addEventListener('pagehide',gone,{once:true});document.addEventListener('visibilitychange',gone,{once:true});
    setTimeout(function(){if(!left&&!document.hidden)window.open(web,'_blank','noopener');},2500);
  },true);
})();
