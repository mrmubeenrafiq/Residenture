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
