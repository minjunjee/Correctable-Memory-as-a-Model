(function(){
  'use strict';
  var stage=document.getElementById('stage');
  var slides=[].slice.call(document.querySelectorAll('.slide'));
  var notes=document.getElementById('notes'), nbody=document.getElementById('notes-body'), nmeta=document.getElementById('notes-meta');
  var pos=document.getElementById('pos'), ctl=document.getElementById('ctl');
  var cur=0, now=0, started=null, idleT=null, lastSwipe=0;
  function steps(i){return +(slides[i].getAttribute('data-steps')||0);}
  // the stage fills the viewport element, which is the whole window, or its upper part in the presenter view
  function fit(){var v=document.getElementById('viewport'), k=Math.min(v.clientWidth/1920, v.clientHeight/1080); stage.style.transform='scale('+k+')';}
  function fmt(s){s=Math.max(0,Math.round(s));var m=Math.floor(s/60), r=s%60;return m+':'+(r<10?'0':'')+r;}
  function count(el,show){
    var target=parseFloat(el.getAttribute('data-count')), dec=+(el.getAttribute('data-dec')||0), suf=el.getAttribute('data-suffix')||'';
    if(!show){ if(el._raf) cancelAnimationFrame(el._raf); el._done=false; el.textContent=(0).toFixed(dec)+suf; return; }
    if(el._done) return; el._done=true;
    if(window.__instant){ el.textContent=target.toFixed(dec)+suf; return; }
    var t0=performance.now(), dur=+(el.getAttribute('data-dur')||900), delay=+(el.getAttribute('data-delay')||0);
    (function tick(t){ var p=Math.min(1,Math.max(0,(t-t0-delay)/dur)), e=1-Math.pow(1-p,3);
      el.textContent=(target*e).toFixed(dec)+suf; if(p<1) el._raf=requestAnimationFrame(tick); })(t0);
  }
  function renderNotes(scroll){
    var s=slides[cur], a=s.querySelector('aside.notes');
    nbody.innerHTML=a?a.innerHTML:'';
    // one paragraph per click: mark the one being said
    var ps=nbody.querySelectorAll('p'), c=ps[Math.min(now,ps.length-1)];
    renderMeta();
    // keep the current paragraph just below the sticky line, also when that line wraps on a narrow window
    if(c){ c.classList.add('cur'); if(scroll){ try{ notes.scrollTop=Math.max(0,c.offsetTop-nmeta.offsetHeight-10); }catch(e){} } }
  }
  // planned time at the start and at the end of the paragraph being said: the slide's time, split by paragraph length
  function plan(){
    var s=slides[cur], cum=+s.getAttribute('data-cum')||0, sec=+s.getAttribute('data-sec')||0;
    var ps=s.querySelectorAll('aside.notes p'), tot=0, a=0, b=0, i, n, k=Math.min(now,ps.length-1);
    for(i=0;i<ps.length;i++){ n=ps[i].textContent.length; if(i<k) a+=n; if(i<=k) b+=n; tot+=n; }
    return tot?[cum+sec*a/tot, cum+sec*b/tot]:[cum,cum+sec];
  }
  // the line above the script: where we are, the planned span of this paragraph, the clock, and ahead / on time / behind
  function renderMeta(){
    var s=slides[cur], el=started===null?0:(Date.now()-started)/1000, pl=plan(), pace='';
    if(started!==null) pace = el<pl[0]-5 ? fmt(pl[0]-el)+' ahead' : (el>pl[1]+5 ? fmt(el-pl[1])+' behind' : 'on time');
    var a=document.createElement('span'), b=document.createElement('b');
    a.textContent='Slide '+(cur+1)+' / '+slides.length+'  ·  '+(s.getAttribute('data-title')||'')+'  ·  this slide '+fmt(+s.getAttribute('data-sec')||0)+'  ·  this part planned '+fmt(pl[0])+' to '+fmt(pl[1])+'  ·  ';
    b.textContent='elapsed '+fmt(el)+(pace?'  ·  '+pace:'');
    nmeta.textContent=''; nmeta.appendChild(a); nmeta.appendChild(b);
  }
  function apply(){
    slides.forEach(function(s,i){s.classList.toggle('active',i===cur);});
    var s=slides[cur], n=steps(cur), k;
    s.setAttribute('data-now',now);
    for(k=1;k<=n;k++) s.classList.toggle('ge'+k, now>=k);
    [].forEach.call(s.querySelectorAll('[data-step]'),function(el){
      var a=+el.getAttribute('data-step'), u=el.hasAttribute('data-until')?+el.getAttribute('data-until'):1e9;
      el.classList.toggle('on', now>=a && now<u);
    });
    [].forEach.call(s.querySelectorAll('[data-count]'),function(el){count(el, now>=+(el.getAttribute('data-at')||0));});
    pos.textContent=(cur+1)+' / '+slides.length+(n?'  ·  '+now+'/'+n:'');
    var h='#s'+(cur+1)+'-'+now;
    if(location.hash!==h){ try{history.replaceState(null,'',h);}catch(e){ try{location.hash=h;}catch(e2){} } }
    renderNotes(true);
    tell();
  }
  // Two windows of the same file follow each other: one on the projector, one for the presenter with the notes open (N).
  // Navigation in either window is sent to the other. A window that has just opened asks the other where it is.
  var chan=null, quiet=true, syncKey='deck-sync:'+location.pathname;
  function tell(){
    if(quiet) return;
    var msg={cur:cur,now:now,t:Date.now()};
    try{ if(chan) chan.postMessage(msg); }catch(e){}
    try{ localStorage.setItem(syncKey, JSON.stringify(msg)); }catch(e){}
  }
  function hear(d){
    if(!d) return;
    if(d.ask){ var q=quiet; quiet=false; tell(); quiet=q; return; }
    if(typeof d.cur!=='number' || (d.cur===cur && d.now===now)) return;
    var q2=quiet, first=(started===null); quiet=true; go(d.cur,d.now); quiet=q2; if(first) startClock();
  }
  try{ chan=new BroadcastChannel(syncKey); chan.onmessage=function(e){hear(e.data);}; }catch(e){}
  window.addEventListener('storage',function(e){ if(e.key===syncKey && e.newValue){ try{hear(JSON.parse(e.newValue));}catch(x){} } });
  function go(i,k){cur=Math.max(0,Math.min(slides.length-1,i)); now=Math.max(0,Math.min(steps(cur),k)); apply();}
  // The clock starts at the first click, set to the planned time of the paragraph that click opens,
  // so "elapsed" counts the words said before that click too (11 seconds on the title slide).
  function startClock(){ started=Date.now()-plan()[0]*1000; renderNotes(true); }
  function next(){ var first=(started===null); if(now<steps(cur)) go(cur,now+1); else if(cur<slides.length-1) go(cur+1,0); if(first) startClock(); }
  function prev(){ if(now>0) go(cur,now-1); else if(cur>0) go(cur-1,99); }
  function fromHash(){var m=/^#s(\d+)(?:-(\d+))?$/.exec(location.hash||''); if(m){go(+m[1]-1,+(m[2]||0)); return true;} return false;}
  function toggleNotes(){notes.classList.toggle('open'); renderNotes();}
  // presenter view (P): the slide small at the top, the script large below, the current paragraph marked
  function togglePresenter(){document.body.classList.toggle('presenter'); fit(); renderNotes(true);}
  function full(){ try{ if(document.fullscreenElement){document.exitFullscreen();} else { var p=document.documentElement.requestFullscreen(); if(p&&p.catch) p.catch(function(){}); } }catch(e){} }
  function wake(){ ctl.classList.remove('idle'); clearTimeout(idleT); idleT=setTimeout(function(){ctl.classList.add('idle');},2600); }

  window.addEventListener('resize',fit);
  window.addEventListener('hashchange',function(){ var m=/^#s(\d+)(?:-(\d+))?$/.exec(location.hash||''); if(m && (+m[1]-1!==cur || +(m[2]||0)!==now)) fromHash(); });
  document.addEventListener('keydown',function(e){
    if(e.metaKey||e.ctrlKey||e.altKey) return;
    var k=e.key;
    if(k==='ArrowRight'||k===' '||k==='PageDown'||k==='Enter'){e.preventDefault();next();}
    else if(k==='ArrowLeft'||k==='PageUp'||k==='Backspace'){e.preventDefault();prev();}
    else if(k==='ArrowDown'){e.preventDefault();go(cur+1,0);}
    else if(k==='ArrowUp'){e.preventDefault();go(cur-1,0);}
    else if(k==='Home'){go(0,0);} else if(k==='End'){go(slides.length-1,0);}
    else if(k==='n'||k==='N'){toggleNotes();}
    else if(k==='p'||k==='P'){togglePresenter();}
    else if(k==='f'||k==='F'){full();}
  });
  var vp=document.getElementById('viewport'), tx=0, ty=0;
  vp.addEventListener('click',function(e){
    if(Date.now()-lastSwipe<450) return;
    if(e.clientX < window.innerWidth*0.22) prev(); else next();
  });
  vp.addEventListener('touchstart',function(e){var t=e.changedTouches[0]; tx=t.clientX; ty=t.clientY; wake();},{passive:true});
  vp.addEventListener('touchend',function(e){var t=e.changedTouches[0], dx=t.clientX-tx, dy=t.clientY-ty;
    if(Math.abs(dx)>60 && Math.abs(dx)>Math.abs(dy)*1.3){ lastSwipe=Date.now(); if(dx<0) next(); else prev(); }},{passive:true});
  document.addEventListener('mousemove',wake);
  document.getElementById('b-prev').addEventListener('click',function(e){e.stopPropagation();prev();});
  document.getElementById('b-next').addEventListener('click',function(e){e.stopPropagation();next();});
  document.getElementById('b-notes').addEventListener('click',function(e){e.stopPropagation();toggleNotes();});
  var bp=document.getElementById('b-pres'); if(bp) bp.addEventListener('click',function(e){e.stopPropagation();togglePresenter();});
  document.getElementById('b-full').addEventListener('click',function(e){e.stopPropagation();full();});
  notes.addEventListener('click',function(e){e.stopPropagation();});
  setInterval(function(){ if(notes.classList.contains('open')||document.body.classList.contains('presenter')) renderMeta(); },1000);
  window.__deck={go:go,next:next,prev:prev,steps:steps,count:slides.length};
  var hadHash=fromHash(); fit(); if(!hadHash) go(0,0); wake();
  quiet=false;
  if(!hadHash){ try{ if(chan) chan.postMessage({ask:1}); }catch(e){} }
})();
