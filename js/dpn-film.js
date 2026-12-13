/* DPN film cover (Dec 2026).
   YouTube shows the source channel (Reelly, the developer), its title, a
   pause bar and an end screen over a film. We keep our own poster over the
   film whenever it is not playing, and for the first seconds after it starts,
   so no source brand name ever shows. Use: DPNFilm.attach(iframe, cover, opts)
   opts.loop  = restart just before the end (top film)
   opts.onEnd = called at the end instead (middle film end card)
   opts.delay = ms the cover stays after play starts (default 3500) */
(function(){
 var Q=[],asked=false;
 function api(f){
  if(window.YT&&YT.Player){f();return}
  Q.push(f);if(asked)return;asked=true;
  var prev=window.onYouTubeIframeAPIReady;
  window.onYouTubeIframeAPIReady=function(){if(prev)try{prev()}catch(e){}Q.splice(0).forEach(function(g){try{g()}catch(e){}})};
  var s=document.createElement('script');s.src='https://www.youtube.com/iframe_api';s.async=true;document.head.appendChild(s);
 }
 function attach(ifr,cov,o){
  o=o||{};var p=null,t=0,w=0,dead=false,up=false;
  function show(){clearTimeout(t);cov.classList.remove('off')}
  function hide(){clearTimeout(t);t=setTimeout(function(){if(!dead)cov.classList.add('off')},o.delay||3500)}
  function end(){show();clearInterval(w);if(o.onEnd)o.onEnd()}
  function watch(){clearInterval(w);w=setInterval(function(){if(dead||!p||!p.getDuration)return;try{var d=p.getDuration(),c=p.getCurrentTime();if(d>2&&c>d-1.1){if(o.loop){p.seekTo(0,true)}else{p.pauseVideo();end()}}}catch(e){}},300)}
  /* safety: if YouTube's helper never loads, show the film as before */
  var safe=setTimeout(function(){if(!up&&!dead)cov.classList.add('off')},9000);
  api(function(){if(dead)return;p=new YT.Player(ifr,{events:{
   onReady:function(){up=true;clearTimeout(safe)},
   onStateChange:function(e){up=true;clearTimeout(safe);var s=e.data;
    if(s===1){hide();watch()}
    else if(s===0){if(o.loop){show();try{p.seekTo(0,true);p.playVideo()}catch(x){}}else end()}
    else if(s===3){}
    else show();}}})});
  return{
   cmd:function(n){try{p&&p[n]&&p[n]()}catch(e){}},
   state:function(){try{return p&&p.getPlayerState?p.getPlayerState():-1}catch(e){return -1}},
   show:show,
   stop:function(){dead=true;clearTimeout(t);clearTimeout(safe);clearInterval(w)}
  };
 }
 window.DPNFilm={attach:attach,api:api};
})();
