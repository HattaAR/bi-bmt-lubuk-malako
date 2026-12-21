// Shared local presentation only. No network requests, SQL, timers or rerun triggers.
function installMotion() {
  const version = '__BMT_MOTION_VERSION__';
  if (window.BMTMotion?.version === version) return;
  window.BMTMotion?.dispose();
  const main = document.querySelector('[data-testid="stMain"]');
  const app = document.querySelector('[data-testid="stApp"]');
  if (!main || !app) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const duration = 480, easing = 'cubic-bezier(0.16,1,0.3,1)';
  const instance=crypto.randomUUID();
  const records = new Map(), rootScopes = new Map(), active = new Set(), pending = new Map();
  const homeStates = new Map(), homeNumbers = new Map();
  let seenNodes = new WeakSet(), page = null, visit = 0, enabled = false;
  let scheduled = 0, completed = 0, cancelled = 0, started = 0;
  const roots = new Set();
  const rules = [
    ['state', '[data-bmt-stage]'],
    ['card', '.bmt-kpi,.qp-npf,.cn-hero,.mk-summary,.hi-summary,.sm-result,[data-bmt-stage-card]'],
    ['number', '[data-bmt-count]'],
    ['horizontal', '.bmt-track>div,.mk-bar,.sm-relative i>b:not([data-bmt-static]),[data-bmt-stage-bar]'],
    ['horizontal-rtl', '[data-bmt-stage-bar-rtl]'],
    ['vertical', '.hi-bar,[data-bmt-stage-col]'],
    ['composition', '.qp-stacked:has(button)'],
    ['composition', '[data-bmt-history-stack]'],
    ['treemap', '.cn-treemap:has(.cn-tile)'],
    ['panel', '.cn-summary,.cn-distribution'],
    ['dot', '.mk-point>i'],
    ['chart', '[data-bmt-marketing-plot]'],
    // Opt-in pilot targets share this controller; other pages keep their rules.
    ['vertical', '[data-bmt-home-bar]'],
    ['reveal', '[data-bmt-home-reveal]'],
    ['reveal', '[data-bmt-simulation-step]'],
    ['panel', '.home-category-panel'],
    ['panel', '.home-plot'],
    ['horizontal', '[data-bmt-quality-bar]'],
    ['donut', '[data-bmt-quality-donut]'],
    ['panel', '.qp-composition'],
    ['panel', '[data-bmt-monitor-enter]'],
    ['detail', '[data-bmt-monitor-detail]'],
    ['panel', '[data-bmt-history-enter]'],
    ['detail', '[data-bmt-history-detail]'],
    ['panel', '[data-bmt-methodology-enter]'],
    ['detail', '[data-bmt-methodology-detail]'],
    ['panel', '[data-bmt-stage-enter]'],
    ['result', '[data-bmt-result-enter]'],
  ];
  try { CSS.registerProperty({name:'--bmt-composition-progress',syntax:'<percentage>',inherits:true,initialValue:'100%'}); } catch (_) {}
  try { CSS.registerProperty({name:'--bmt-donut-progress',syntax:'<angle>',inherits:true,initialValue:'360deg'}); } catch (_) {}
  const hash = text => { let h=2166136261;for(let i=0;i<text.length;i++) h=Math.imul(h^text.charCodeAt(i),16777619);return (h>>>0).toString(16); };
  const emit = (phase,kind) => window.dispatchEvent(new CustomEvent('bmt:motion',{detail:{phase,kind,at:performance.now()}}));
  const visible = el => { const r=el.getBoundingClientRect();return r.width>0&&r.height>0&&r.bottom>0&&r.top<innerHeight&&getComputedStyle(el).visibility!=='hidden'; };
  const currentRoute=route=>{
    if(route===undefined||route===null)return true;
    const path=decodeURIComponent(location.pathname).replace(/\/+$/,'');
    return route===''?path==='':path.endsWith('/'+route);
  };
  function changePage(next){
    enabled=!!next;
    if(page!==next){cancelAll();records.clear();rootScopes.clear();homeStates.clear();homeNumbers.clear();seenNodes=new WeakSet();visit++;page=next;}
  }
  const cancelAll = () => {
    for (const job of [...active]) job.finish(true);
    for (const el of pending.keys()) intersection.unobserve(el);
    pending.clear();
  };
  function start(job) {
    const {el,kind,key,signature,token}=job;
    intersection.unobserve(el);pending.delete(el);
    if (!el.isConnected || !enabled || job.visit!==visit || job.sourceRoot.dataset.bmtSnapshot!==token) return;
    if (records.get(key)===signature) return;
    records.set(key,signature);
    if(job.numberSource!==undefined)homeNumbers.set(key,job.numberSource);
    if (records.size>512) records.delete(records.keys().next().value);
    if (reduced.matches) return;
    let animation=null,raf=0,done=false;
    const final=el.dataset.bmtFinal;
    const visual=kind==='number'?el.querySelector('[aria-hidden="true"]'):null;
    const mutedDec=kind==='number'&&el.dataset.bmtDecMuted==='1';
    const setNumberVisual=(node,text)=>{
      if(!mutedDec){node.textContent=text;return;}
      const idx=text.lastIndexOf(',');
      if(idx===-1){node.textContent=text;return;}
      const dec=document.createElement('span');
      dec.className='bmt-kpi-dec';
      dec.textContent=text.slice(idx);
      node.replaceChildren(document.createTextNode(text.slice(0,idx)),dec);
    };
    job.finish=(wasCancelled=false) => {
      if(done)return;done=true;
      cancelAnimationFrame(raf);animation?.cancel();
      if(visual&&el.isConnected&&el.dataset.bmtFinal===final&&
         (!['home','quality'].includes(job.sourceRoot.dataset.bmtMotion)||job.sourceRoot.dataset.bmtSnapshot===token)) setNumberVisual(visual,final);
      active.delete(job);
      if(wasCancelled)cancelled++;else completed++;
      emit(wasCancelled?'cancel':'end',kind);
    };
    active.add(job);started++;
    const home=job.sourceRoot.dataset.bmtMotion==='home';
    const monitor=job.sourceRoot.dataset.bmtMotion==='monitor';
    const concentration=job.sourceRoot.dataset.bmtMotion==='concentration';
    const marketing=job.sourceRoot.dataset.bmtMotion==='marketing';
    const historical=job.sourceRoot.dataset.bmtMotion==='historical';
    const simulation=job.sourceRoot.dataset.bmtMotion==='simulation';
    const history=job.sourceRoot.dataset.bmtMotion==='history'||job.sourceRoot.dataset.bmtMotion==='methodology';
    const stage=job.sourceRoot.hasAttribute('data-bmt-stage');
    const quality=job.sourceRoot.dataset.bmtMotion==='quality',modern=stage||home||quality||concentration||monitor||marketing||historical||simulation||history;
    const panel=kind==='card'||kind==='panel'||kind==='detail'||kind==='result';
    const runDuration=stage?(kind==='number'?540:panel?240:kind==='donut'?540:480):history?220:simulation?(panel?220:400):historical?(panel?240:kind==='number'?520:500):marketing?(kind==='horizontal'||kind==='horizontal-rtl'?480:kind==='dot'?300:240):concentration?(panel?260:kind==='number'?540:480):monitor?(kind==='detail'?200:180):modern?(panel?260:540):duration;
    const runDelay=stage?(kind==='card'?45*Math.min(job.index,3):0):history||simulation||marketing||monitor?0:historical?(kind==='card'?45*Math.min(job.index,3):0):modern?(panel?50*Math.min(job.index,2):50+50*Math.min(job.index,2)):0;
    if (kind==='number') {
      const value=Number(el.dataset.bmtCount);
      if(!visual||!Number.isFinite(value)){job.finish();return;}
      visual.style.minWidth=visual.getBoundingClientRect().width+'px';
      visual.style.display='inline-block';visual.style.fontVariantNumeric='tabular-nums';
      const places=modern?Number(el.dataset.bmtPlaces??2):2;
      const prefix=modern?(el.dataset.bmtPrefix??''):'';
      const rawSuffix=modern?(el.dataset.bmtSuffix??'%'):'%';
      const suffix=modern&&el.hasAttribute('data-bmt-suffix')&&rawSuffix&&!rawSuffix.startsWith(' ')?' '+rawSuffix:rawSuffix;
      const format=new Intl.NumberFormat('id-ID',{minimumFractionDigits:places,maximumFractionDigits:places});
      const began=performance.now()+runDelay;setNumberVisual(visual,prefix+format.format(0)+suffix);
      emit('start',kind);
      const tick=now=>{
        if(!el.isConnected||job.visit!==visit||job.sourceRoot.dataset.bmtSnapshot!==token||el.dataset.bmtFinal!==final){job.finish(true);return;}
        if(now<began){raf=requestAnimationFrame(tick);return;}
        const p=Math.min(1,(now-began)/runDuration), eased=1-Math.pow(1-p,3);
        if(p===1){job.finish();return;}
        setNumberVisual(visual,prefix+format.format(value*eased)+suffix);raf=requestAnimationFrame(tick);
      };raf=requestAnimationFrame(tick);
    } else {
      emit('start',kind);
      let frames;
      if(kind==='horizontal'||kind==='horizontal-rtl'||kind==='vertical') {
        if(kind==='vertical') el.style.transformOrigin='center bottom';
        else if(kind==='horizontal-rtl') {
          const parentRight=el.parentElement?getComputedStyle(el.parentElement).right:'auto';
          el.style.transformOrigin=parentRight==='0px'?'right center':'left center';
        } else el.style.transformOrigin='left center';
        const start=home?0.08:kind==='vertical'?0.04:0;
        frames={transform:kind==='vertical'?[`scaleY(${start})`,'scaleY(1)']:[`scaleX(${start})`,'scaleX(1)']};
      } else if(kind==='composition') {
        el.classList.add('bmt-motion-composition');
        frames={'--bmt-composition-progress':['0%','100%']};
      } else if(kind==='donut')frames={'--bmt-donut-progress':['0deg','360deg']};
      else if(kind==='reveal')frames={clipPath:['inset(0 92% 0 0)','inset(0 0% 0 0)']};
      else if(kind==='chart')frames={opacity:[.86,1]};
      else if((modern||stage)&&panel)frames={opacity:stage?[.65,1]:[.45,1],transform:['translateY(8px)','translateY(0)']};
      else if(kind==='treemap')frames={opacity:[.55,1],transform:['translateY(5px)','translateY(0)']};
      else frames={opacity:(kind==='card'||kind==='treemap')?[0.85,1]:[0.12,1]};
      const target=kind==='detail'?(el.closest('.st-key-monitor_detail_body')||el):el;
      animation=target.animate(frames,{duration:runDuration,easing,...(modern?{delay:runDelay,fill:'backwards'}:{})});
      animation.onfinish=()=>job.finish();animation.oncancel=()=>{if(!done)job.finish(true);};
    }
  }
  const intersection=new IntersectionObserver(entries=>{
    for(const entry of entries) if(entry.isIntersecting&&pending.has(entry.target)) start(pending.get(entry.target));
  },{threshold:0.01});
  function register(el,kind,selector) {
    const sourceRoot=el.closest('[data-bmt-snapshot]');
    if(!sourceRoot||!currentRoute(sourceRoot.dataset.bmtRoute)||el.closest('[data-stale="true"]'))return;
    changePage(sourceRoot.dataset.bmtPage);
    const nextScope=sourceRoot.dataset.bmtSnapshot;
    const rootKey=sourceRoot.dataset.bmtPage+'|'+(sourceRoot.dataset.bmtRootId||sourceRoot.className)+'|';
    if(kind==='state'&&sourceRoot.hasAttribute('data-bmt-stage-empty')){
      if(rootScopes.get(rootKey)!==nextScope){
        // Whole chart roots can disappear in an empty scope. Remember their
        // absence, using the same bounded caches/observer as ordinary reruns.
        const prefix=sourceRoot.dataset.bmtPage+'|';
        for(const map of [records,rootScopes,homeStates,homeNumbers])
          for(const key of [...map.keys()])if(key.startsWith(prefix))map.delete(key);
        rootScopes.set(rootKey,nextScope);
      }
      return;
    }
    const home=sourceRoot.dataset.bmtMotion==='home';
    const monitor=sourceRoot.dataset.bmtMotion==='monitor';
    const historical=sourceRoot.dataset.bmtMotion==='historical';
    const simulation=sourceRoot.dataset.bmtMotion==='simulation';
    const history=sourceRoot.dataset.bmtMotion==='history'||sourceRoot.dataset.bmtMotion==='methodology';
    const stage=sourceRoot.hasAttribute('data-bmt-stage');
    const modern=stage||home||sourceRoot.dataset.bmtMotion==='quality'||sourceRoot.dataset.bmtMotion==='concentration'||sourceRoot.dataset.bmtMotion==='marketing'||simulation||historical||monitor||history;
    let trigger=null;
    if(modern){
      const context=sourceRoot.dataset.bmtContext||nextScope,previous=homeStates.get(rootKey);
      if(!previous||previous.token!==nextScope){
        trigger=!previous?'entry':previous.context!==context?'data':'metric';
        homeStates.set(rootKey,{token:nextScope,context,trigger});
      }else trigger=previous.trigger;
    }
    if(rootScopes.get(rootKey)!==nextScope){
      for(const key of [...records.keys()])if(key.startsWith(rootKey))records.delete(key);
      if(stage){
        // Remember absence as absence: a group removed by a filter must reveal
        // when it returns, even if its last nonempty value was the same.
        const ids=new Set([...sourceRoot.querySelectorAll('[data-bmt-stage-bar],[data-bmt-stage-bar-rtl],[data-bmt-stage-col]')].map(e=>e.dataset.bmtVisualKey));
        for(const key of [...homeNumbers.keys()]) {
          for(const prefix of [rootKey+'horizontal:',rootKey+'horizontal-rtl:',rootKey+'vertical:'])
            if(key.startsWith(prefix)&&!ids.has(key.slice(prefix.length)))homeNumbers.delete(key);
        }
      }
      rootScopes.set(rootKey,nextScope);
    }
    if(kind==='state')return; // Presence bookkeeping, never a visual animation.
    if(seenNodes.has(el))return;
    seenNodes.add(el);
    const siblings=[...(sourceRoot.matches(selector)?[sourceRoot]:[]),...sourceRoot.querySelectorAll(selector)];
    const index=siblings.indexOf(el);
    const stageChart=stage&&(kind==='horizontal'||kind==='horizontal-rtl'||kind==='vertical');
    const key=monitor&&kind==='panel'?'monitor-entry:'+visit:rootKey+kind+':'+(stage&&el.dataset.bmtVisualKey?el.dataset.bmtVisualKey:historical&&kind==='composition'?el.dataset.group:index);
    const source=stageChart?el.dataset.bmtGeometry:historical&&kind==='composition'?el.dataset.bmtGeometry:kind==='treemap'&&sourceRoot.dataset.bmtMotion==='concentration'?nextScope:kind==='number'?el.dataset.bmtCount+'|'+el.dataset.bmtFinal:
      el.getAttribute('style')+'|'+el.textContent+'|'+(kind==='composition'||kind==='treemap'?el.innerHTML:'');
    const signature=monitor&&kind==='panel'?'entry':nextScope+'|'+hash(source);
    if(modern){
      // Only entry fades panels. Data/metric reruns animate current data, not the shell.
      if((kind==='card'||kind==='panel')&&trigger!=='entry'&&!simulation)return;
      if(stageChart){
        const previous=homeNumbers.get(key);homeNumbers.set(key,source);
        if(homeNumbers.size>1024)homeNumbers.delete(homeNumbers.keys().next().value);
        if(parseFloat(el.dataset.bmtGeometry)<=0||el.style.width==='0%'||(trigger!=='entry'&&previous===source))return;
      }
      if(kind==='number'){
        if((trigger!=='metric'&&homeNumbers.get(key)===source)||Number(el.dataset.bmtCount)===0){homeNumbers.set(key,source);return;}
      }
      if(historical&&kind==='composition'){
        const unchanged=homeNumbers.get(key)===source;
        homeNumbers.set(key,source);
        if(Number(el.dataset.denominator)===0||(trigger!=='entry'&&unchanged))return;
      }
    }
    const job={el,kind,key,signature,token:nextScope,sourceRoot,visit,index,trigger,
      ...(modern&&kind==='number'?{numberSource:source}:{})};
    if(visible(el))start(job);
    else {pending.set(el,job);intersection.observe(el);}
  }
  function scan() {
    scheduled=0;
    if(!enabled){roots.clear();return;}
    for(const root of roots){
      if(!root.isConnected)continue;
      for(const [kind,selector] of rules){
        if(root.matches?.(selector))register(root,kind,selector);
        root.querySelectorAll?.(selector).forEach(el=>register(el,kind,selector));
      }
    }roots.clear();
    for(const job of [...active])if(!job.el.isConnected)job.finish(true);
    for(const el of [...pending.keys()])if(!el.isConnected){intersection.unobserve(el);pending.delete(el);}
  }
  const observer=new MutationObserver(mutations=>{
    for(const m of mutations)for(const node of m.addedNodes){
      if(node.nodeType!==1||node.closest?.('[data-bmt-count]'))continue;
      if(node.matches?.('.st-key-bmt_login')||node.querySelector?.('.st-key-bmt_login'))api.begin(null);
      roots.add(node);
    }
    // MutationObserver runs before paint: initialize new counters at zero now,
    // rather than painting the final value once and restarting on a later RAF.
    scan();
  });
  observer.observe(main,{subtree:true,childList:true});
  const stateObserver=new MutationObserver(()=>{
    if(app.dataset.testScriptState==='running')cancelAll();
  });
  stateObserver.observe(app,{attributes:true,attributeFilter:['data-test-script-state']});
  const reduceChanged=()=>{if(reduced.matches)cancelAll();};
  reduced.addEventListener('change',reduceChanged);
  const api={version,
    begin(next,route){
      if(!currentRoute(route))return;
      changePage(next);
      roots.add(main);scan();
    },
    present(root){
      // st.dialog uses a body portal: only explicit, version-bound Monitoring
      // detail roots may register outside the existing stMain observer.
      if(page!=='Pemantauan Pembiayaan'||!root?.isConnected)return;
      if(!root.matches('[data-bmt-monitor-detail]')&&!(root.matches('.st-key-monitor_detail_body')&&root.querySelector('[data-bmt-monitor-detail]')))return;
      roots.add(root);scan();
    },
    inspect(){return {instance,active:active.size,pending:pending.size,started,completed,cancelled,reduced:reduced.matches};},
    dispose(){cancelAll();observer.disconnect();stateObserver.disconnect();intersection.disconnect();cancelAnimationFrame(scheduled);reduced.removeEventListener('change',reduceChanged);}
  };
  window.BMTMotion=api;
}

export default function({data,parentElement}) {
  if(data.present==='monitor'){
    // A portal render signal owns no controller, listener, observer or cleanup.
    // Identical st.html scripts are not re-executed on a dialog fragment rerun.
    window.BMTMotion?.present(parentElement.closest('.st-key-monitor_detail_body'));
    return;
  }
  installMotion();
  const controller=window.BMTMotion;
  if(!controller)return;
  controller.domBoundary={
    sameDocument:parentElement.ownerDocument===document,
    rootType:parentElement.getRootNode().nodeType,
    mainReachable:!!document.querySelector('[data-testid="stMain"]'),
    framed:window.frameElement!==null
  };
  controller.begin(data.page,data.route);
  return ()=>{
    controller.dispose();
    if(window.BMTMotion===controller)delete window.BMTMotion;
  };
}
