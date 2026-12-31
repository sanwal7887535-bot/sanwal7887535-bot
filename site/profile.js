const $=id=>document.getElementById(id), article=document.querySelector('article'), root=document.documentElement;
const motionQuery=matchMedia('(prefers-reduced-motion: reduce)'), narrow=matchMedia('(max-width: 640px)');
let paused=motionQuery.matches, phone=false;
const assets=[...article.querySelectorAll('source,img')].map(el=>{
  const key=el.tagName==='IMG'?'src':'srcset', src=el.getAttribute(key);
  return {el,src,key,still:null};
});
function layout(usePhone){
  phone=usePhone&&!narrow.matches;
  article.classList.toggle('phone',phone);
  $('mobile').setAttribute('aria-pressed',phone);
  $('desk').setAttribute('aria-pressed',!phone);
  for(const el of article.querySelectorAll('source'))el.media=phone?'all':narrow.media;
}
function motion(stop){
  paused=stop;
  root.classList.toggle("reduced",stop);
  document.querySelectorAll(".localplay").forEach(b=>b.disabled=stop);
  for(const item of assets){
    if(stop&&!item.still){
      const raw=atob(item.src.split(',')[1]);
      item.still='data:image/svg+xml;base64,'+btoa(raw.replace(/<animate[^>]*\/>/g,''));
    }
    const next=stop?item.still:item.src;
    if(item.el.getAttribute(item.key)!==next)item.el.setAttribute(item.key,next);
  }
  const txt=paused?'Play':'Pause';
  $('motion').querySelector('span').textContent=txt;
  $('motion').querySelector('path').setAttribute('d',paused?'M7 5L18 12L7 19Z':'M7 5v14M17 5v14');
  $('motion').setAttribute('aria-label',txt+' animations');
  $('motion').title=paused?'Restart animations':'Show still artwork';
}
$('desk').onclick=()=>layout(false);
$('mobile').onclick=()=>layout(true);
$('motion').onclick=()=>motion(!paused);
$('theme').onclick=()=>{
  const dark=root.dataset.theme!=='charcoal';
  root.dataset.theme=dark?'charcoal':'light';
  const desc=dark?'Use ivory theme':'Use charcoal theme';
  $('theme').title=desc;
  $('theme').setAttribute('aria-label',desc);
  $('theme').querySelector('path').setAttribute('d',dark?'M16 12a4 4 0 1 0-8 0 4 4 0 1 0 8 0M12 1v3M1 12h3M12 20v3M20 12h3M4.2 4.2l2.2 2.2M17.6 17.6l2.2 2.2M4.2 19.8l2.2-2.2M17.6 6.4l2.2-2.2':'M21 13a9.1 9.1 0 0 1-10-10 9.2 9.2 0 1 0 10 10Z');
};
narrow.addEventListener('change',()=>layout(phone));
motionQuery.addEventListener('change',()=>motion(motionQuery.matches));
const cards=Array.from(document.querySelectorAll('.show'));
function changeFrame(card,frame){
  card.dataset.frame=String(frame);
  card.querySelectorAll('[data-to]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.to===String(frame))));
}
function holdCard(card,hold){
  const btn=card.querySelector('.localplay');
  card.classList.toggle('hold',hold);
  btn.classList.toggle('stopped',hold);
  let label=(hold?'Play ':'Pause ')+card.dataset.id+' demo';
  btn.setAttribute('aria-label',label);
  btn.title=label;
}
const observer=new IntersectionObserver(entries=>{
  for(const item of entries){
    const c=item.target;
    c.classList.toggle('inactive',!item.isIntersecting);
    if(item.isIntersecting)c.until=performance.now()+3250;
  }
},{threshold:.12});
cards.forEach((c,i)=>{
  c.classList.add('inactive');
  c.until=performance.now()+3400;
  c.querySelectorAll('button[data-to]').forEach(b=>b.addEventListener('click',()=>{
    changeFrame(c,b.dataset.to);
    holdCard(c,true);
  }));
  c.querySelector('.localplay').addEventListener('click',()=>{
    holdCard(c,!c.classList.contains('hold'));
    c.until=performance.now()+2650;
  });
  observer.observe(c);
});
setInterval(()=>{
  if(document.hidden||paused)return;
  const now=performance.now();
  cards.forEach((c,i)=>{
    if(c.hidden||c.classList.contains('inactive')||c.classList.contains('hold')||now<c.until)return;
    changeFrame(c,(Number(c.dataset.frame)+1)%3);
    c.until=now+3400+(i%2)*320;
  })
},175);
const filters=document.querySelectorAll('.filterbar button');
filters.forEach(b=>b.addEventListener('click',()=>{
  filters.forEach(o=>o.setAttribute('aria-pressed',String(o===b)));
  cards.forEach(c=>{c.hidden=b.dataset.cat!=='all'&&b.dataset.cat!==c.dataset.filter});
}));

motion(paused);

function route() {
  const filter = location.hash.slice(1);
  const target = Array.from(filters).find(b=>b.dataset.cat===filter);
  const demo = cards.find(c=>c.dataset.id===filter);
  if (target || demo) {
    (target || filters[0]).click();
    requestAnimationFrame(()=>(demo || $('demos')).scrollIntoView({block:'start'}));
  }
}
window.addEventListener('hashchange',route);
window.addEventListener("load",route,{once:true});
