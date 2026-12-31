(() => {
  const panel = document.getElementById('activity');
  const $iy = selector => panel.querySelector(selector);
  const dataset=JSON.parse(document.getElementById('profile-data').textContent);
  const months=dataset.months.map(m=>new Date(Date.UTC(m.year,m.month-1,1)).toLocaleDateString('en-US',{month:'long',timeZone:'UTC'}));
  const days=dataset.months.map(m=>m.counts.map((v,i)=>[i+1,v]).filter(row=>row[1]>0));
  const totals = days.map(rows=>rows.reduce((sum,[d,n])=>sum+n,0));
  const peak=Math.max(...totals,1);
  const trend = $iy('#iy-trend'), monthView = $iy('#iy-calendar'), graph=$iy('.iy-chart'), svg=$iy('.iy-surface');
  const chips=$iy('.iy-spots'), tip=$iy('.iy-tooltip'), ruler=$iy('.iy-tracker');
  const switches = [...panel.querySelectorAll('[data-iy]')];
  let index=totals.indexOf(Math.max(...totals)), points=[], width=0, height=0;
  const pins=months.map((name,n)=>{
    const btn=document.createElement('button');
    btn.className='iy-month';btn.type='button';
    btn.setAttribute('aria-label',name+' · '+totals[n]+(totals[n]===1?' contribution':' contributions')+'. Open calendar.');
    btn.innerHTML='<span class="iy-short">'+name.slice(0,3)+'</span><span class="iy-number">'+totals[n]+'</span><i class="iy-node"></i>';
    btn.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')mark(n)});
    btn.addEventListener('focus',()=>mark(n));
    btn.addEventListener('click',()=>{mark(n);setView(true,true)});
    btn.addEventListener('keydown',e=>{
      let move=e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0;
      if(move){e.preventDefault();pins[(n+move+12)%12].focus({preventScroll:true})}
    });
    chips.append(btn);return btn;
  });
  const fixed=x=>Math.round(x*100)/100;
  function mark(n){
    index=n;
    if(!width||!points[index])return;
    const [x,y]=points[n];
    pins.forEach((b,j)=>{b.classList.toggle('current',j===n);b.tabIndex=j===n?0:-1});
    tip.querySelector('span').textContent=months[n].slice(0,3);
    tip.querySelector('b').textContent=totals[n];
    const inset=tip.offsetWidth/2+1;
    const pos=Math.max(inset,Math.min(width-inset,x));
    tip.style.left=pos+'px';tip.style.top=y+'px';tip.style.setProperty('--iy-x','calc(50% + '+(x-pos)+'px)');
    ruler.style.left=x+'px';ruler.style.top=y+'px';ruler.style.bottom=(width<505?38:43)+'px';
  }
  function draw(){
    width=graph.clientWidth;height=graph.clientHeight;
    if(!width||!height)return;
    const compact=width<505,base=height-(compact?38:43),up=base-(compact?56:59),dx=width/12;
    points=totals.map((v,n)=>[fixed((n+.5)*dx),fixed(base-up*v/peak)]);
    const end=points[11][0], start=points[0][0];
    function path(s,tilt=0){
      const pts=points.map(([x,y],i)=>[x+tilt*dx*(base-y)/up,base+(y-base)*s]);
      const slope=pts.map(([x,y],i)=>{
        if(i===0||i===pts.length-1)return 0;
        let a=(y-pts[i-1][1])/(x-pts[i-1][0]),b=(pts[i+1][1]-y)/(pts[i+1][0]-x);
        return a*b<=0?0:(2*a*b/(a+b));
      });
      let d='M'+fixed(pts[0][0])+' '+fixed(pts[0][1]);
      for(let i=1;i<12;i++){
        const [x,y]=pts[i-1],[u,v]=pts[i],r=(u-x)*.375;
        d+='C'+fixed(x+r)+' '+fixed(y+slope[i-1]*r)+' '+fixed(u-r)+' '+fixed(v-slope[i]*r)+' '+fixed(u)+' '+fixed(v);
      }
      return d;
    }
    const d=path(1), area=d+'L'+end+' '+base+'L'+start+' '+base+'Z';
    svg.setAttribute('viewBox','0 0 '+width+' '+height);
    let defs='<defs>';
    function gradient(name,colors,vertical=false){
      defs+='<linearGradient id="iy-'+name+'" x1="0" x2="'+(vertical?0:1)+'" y1="0" y2="'+(vertical?1:0)+'">';
      colors.forEach(([v,c,o])=>defs+='<stop offset="'+v+'%" stop-color="'+c+'" stop-opacity="'+(o??1)+'"/>');
      defs+='</linearGradient>';
    }
    gradient('heat',[[0,'#ff5103'],[28,'#ff6508'],[54,'#ff810d'],[80,'#ffac33'],[99,'#ffbd5e',.04]],true);
    gradient('edge',[[0,'#eb8732'],[18,'#e34900'],[29,'#fc9b1c'],[45,'#d23c00'],[53,'#f64802'],[68,'#ff9626'],[79,'#d43804'],[92,'#f75402'],[100,'#efae40']]);
    gradient('floor',[[0,'#ffb52a',.12],[25,'#fc5305',.85],[47,'#ffc14d'],[58,'#d94200'],[72,'#ffa218'],[95,'#ffb663',.32]]);
    gradient('glass',[[0,'#c43203',.05],[15,'#ff740e',.35],[31,'#ffb335',.42],[42,'#ff5a00',.26],[48,'#c33400',.69],[53,'#ff9100',.22],[56,'#fff8c1',.6],[59,'#dc3800',.53],[67,'#ff7f00',.09],[75,'#b73200',.61],[80,'#ff8305',.42],[83,'#fff980',.42],[90,'#ae2e0a',.55],[100,'#ff7905',.2]]);
    gradient('ray',[[0,'#fff6a9',0],[34,'#fff7bc',.08],[48,'#fffeba',.45],[60,'#ffffec',.07],[100,'#ffdc68',0]]);
    gradient('fade',[[0,'#ffd27d',0],[50,'#f9870a',.26],[100,'#f66006',0]],true);
    defs+='<clipPath id="iy-area"><path d="'+area+'"/></clipPath></defs>';
    let body='';
    for(let n=0;n<12;n++){
      const [x,y]=points[n];
      body+='<path d="M'+x+' '+(base-up-6)+'V'+base+'" stroke="#ca9b70" stroke-dasharray="2 5" opacity=".26"/>';
      pins[n].style.setProperty('--iy-y',y+'px');
    }
    for(const level of [peak*.25,peak*.5,peak*.75]){
      const yy=base-up*level/peak;
      body+='<path d="M'+start+' '+yy+'H'+end+'" stroke="#d7a563" opacity=".19" stroke-dasharray="3 5"/>';
    }
    body+='<rect x="'+start+'" y="'+(base-1)+'" width="'+(end-start)+'" height="1.2" fill="url(#iy-floor)"/>';
    body+='<path d="'+area+'" fill="url(#iy-heat)"/><g clip-path="url(#iy-area)">';
    body+='<path d="'+area+'" fill="url(#iy-glass)"/>';
    for(let q=0;q<3;q++){
      let z=.9-q*.17, p=path(z,.16+q*.21);
      body+='<path d="'+p+'L'+end+' '+base+'H'+start+'Z" fill="url(#iy-floor)" opacity=".2"/>';
    }
    let lines='';
    for(let i=1;i<=23;i++){
      const p=i/24;
      const r=path(1-p*.97,Math.sin(p*Math.PI)*.43);
      lines+='<path d="'+r+'" fill="none" stroke="'+(i%5===0?'#fff7b0':'#fff5ca')+'" stroke-width="'+(compact?.72:1.1)+'" opacity="'+fixed(.63-p*.46)+'"/>';
    }
    body+='<g class="iy-filaments">'+lines+'</g>';
    body+='<g class="iy-fillglow"><rect x="0" y="0" width="'+width*.30+'" height="'+height+'" fill="url(#iy-ray)" transform="skewX(-16)"/></g></g>';
    body+='<path d="'+d+'" stroke="url(#iy-edge)" stroke-width="'+(compact?2.6:3.6)+'" fill="none" stroke-linejoin="round" stroke-linecap="round"/>';
    body+='<path d="'+d+'" fill="none" stroke="#fff9b8" stroke-width="1.4" opacity=".82" transform="translate(0 2.4)"/>';
    body+='<path d="'+d+'" pathLength="1000" fill="none" stroke="#fff3a1" stroke-width="2.4" class="iy-glint" stroke-linecap="round"/>';
    body+='<path d="'+d+'" pathLength="1000" fill="none" stroke="#fff9c9" stroke-width="2" class="iy-glint delay" stroke-linecap="round"/>';
    svg.innerHTML=defs+body;
    mark(index);
  }
  const prev=$iy('.iy-prev'),next=$iy('.iy-next');
  function calendar(){
    const n=index,month=months[n],count=totals[n],entries=days[n];
    const data=dataset.months[n];
    const first=new Date(Date.UTC(data.year,data.month-1,1)).getUTCDay();
    const last=data.counts.length;
    $iy('#iy-label').textContent=month+' '+data.year;
    let grid=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].map(s=>'<span class="iy-dow">'+s+'</span>').join('');
    for(let i=1;i<=last;i++){
      const val=data.counts[i-1];
      let label=month+' '+i+', '+val+(val===1?' contribution':' contributions');
      grid+='<button type="button" class="iy-day" aria-pressed="false" '+(i===1?'style="grid-column:'+(first+1)+'" ':'')+(val?'data-level="'+(val>=10?3:val>=3?2:1)+'" ':'')+'title="'+label+'" aria-label="'+label+'">'+i+'</button>';
    }
    const box=$iy('.iy-days');
    box.innerHTML=grid+'<output aria-live="polite">Select a day for its contribution count.</output>';
    box.querySelectorAll('.iy-day').forEach(btn=>{
      btn.onclick=()=>{
        box.querySelectorAll('.iy-day').forEach(day=>day.setAttribute('aria-pressed',String(day===btn)));
        box.querySelector('output').textContent=btn.getAttribute('aria-label');
      };
    });
    $iy('.iy-totals').innerHTML='<b>'+count+'</b><span>'+(count===1?'contribution':'contributions')+' in '+month+'</span>';
    $iy('.iy-log').innerHTML=entries.length?entries.map(([day,v])=>'<div><span>'+month.slice(0,3)+' '+day+'</span><i style="--amount:'+fixed(100*v/count)+'%"></i><b>'+v+'</b></div>').join(''):'<p>No contributions recorded.</p>';
    prev.disabled=n<=0;next.disabled=n>=11;
  }
  function setView(showMonth,focus=false){
    trend.hidden=showMonth;monthView.hidden=!showMonth;
    switches.forEach(b=>b.setAttribute('aria-pressed',String((b.dataset.iy==='calendar')===showMonth)));
    if(showMonth){calendar();if(focus)switches[1].focus({preventScroll:true})}
    else draw();
  }
  switches.forEach(b=>b.addEventListener('click',()=>setView(b.dataset.iy==='calendar')));
  prev.addEventListener('click',()=>{if(index>0){index--;calendar();if(prev.disabled)next.focus({preventScroll:true})}});
  next.addEventListener('click',()=>{if(index<11){index++;calendar();if(next.disabled)prev.focus({preventScroll:true})}});
  const reflow=new ResizeObserver(()=>{if(!trend.hidden)draw()});
  reflow.observe(graph);
  const enter=new IntersectionObserver((items,observer)=>{
    if(items[0].isIntersecting){graph.classList.add('iy-in');observer.disconnect()}
  },{threshold:.15});
  enter.observe(graph);
  function openActivity(){
    if(location.hash==='#activity'||location.hash==='#calendar'){
      setView(location.hash==='#calendar');
      requestAnimationFrame(()=>panel.scrollIntoView({block:'start'}));
    }
  }
  window.addEventListener('hashchange',openActivity);
  window.addEventListener("load",openActivity,{once:true});
  draw();
})();
