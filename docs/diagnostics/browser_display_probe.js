/* Browser-only, read-only timing. No input/form values, account data or network. */
(() => {
  window.BMTDisplayProbe?.stop();
  const definitions = {
    home: {kpi:'.bmt-kpi', graph:'.bmt-composition .bmt-track', table:'.bmt-review-table', primary:'.bmt-kpi'},
    quality: {kpi:'.qp-npf-value', graph:'.qp-stacked button', table:'.qp-detail-table', primary:'.qp-root'},
    concentration: {kpi:'.cn-hero', graph:'.cn-tile', table:'.cn-details table', primary:'.cn-hero'},
    marketing: {kpi:'.mk-summary', graph:'.mk-chart-row', table:'.mk-details table', primary:'.mk-root'},
    monitoring: {table:'.pm-table', primary:'.pm-table'},
    historical: {kpi:'.hi-kpis', graph:'.hi-bar', table:'.hi-duration table', primary:'.st-key-executive_historical_page'},
    simulation: {primary:'.st-key-sim_code'},
    history_trends: {table:'.rt-table-scroll table', primary:'.st-key-trend_empty'},
    methodology: {primary:'.st-key-methodology_usage'}
  };
  const records=[], visits=new Map();
  let job=null,raf=0;
  function motion(event){
    if(!job||!job.ran)return;
    const elapsed=performance.now()-job.start;
    const phase=event.detail?.phase;
    if(phase==='start'){
      job.motionSeen=true;
      if(job.row.animation_start_ms===undefined)job.row.animation_start_ms=elapsed;
      job.row.animation_end_observed_ms=null;
    }
    if(phase==='end'&&window.BMTMotion?.inspect().active===0)job.row.animation_end_observed_ms=elapsed;
  }
  window.addEventListener('bmt:motion',motion);
  const shown=e=>{
    if(!e||e.closest('[data-stale=true]'))return false;
    let r=e.getBoundingClientRect(),s=getComputedStyle(e);
    return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility==='visible'&&Number(s.opacity)>.05;
  };
  const visible=e=>{if(!shown(e))return false;let r=e.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth;};
  const docReady=()=>document.querySelector('[data-testid=stApp]')?.dataset.testScriptState==='notRunning';
  function begin(page,autoScroll=false){
    if(job){job.row.cancelled=true;job=null;cancelAnimationFrame(raf);}
    const definition=definitions[page];if(!definition)return;
    const row={page,visit:(visits.get(page)||0)+1,click_epoch_ms:performance.timeOrigin+performance.now(),viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},reduced_motion:matchMedia('(prefers-reduced-motion:reduce)').matches,auto_scroll:autoScroll,data_read_ms:null,data_read_note:'Browser cannot observe final database read; correlate test server timing separately.'};
    visits.set(page,row.visit);records.push(row);
    job={row,definition,start:performance.now(),ran:false,stage:0,stable:{},motionSeen:false};
    function tick(){
      const current=job;if(!current)return;
      const {row,definition}=current,elapsed=performance.now()-current.start;
      if(!docReady())current.ran=true;
      if(!current.ran){if(elapsed<12000){raf=requestAnimationFrame(tick);return;}row.timeout=true;job=null;return;}
      let skeleton=document.querySelector('.bmt-page-loading');
      if(row.shell_ms===undefined&&visible(skeleton))row.shell_ms=elapsed;
      const header=document.querySelector('.bmt-page-header h1');
      if(row.header_ms===undefined&&visible(header)&&!skeleton)row.header_ms=elapsed;
      if(row.runtime_ms===undefined&&window.BMTMotion)row.runtime_ms=elapsed;
      if(window.BMTMotion?.inspect().active>0)current.motionSeen=true;
      const kinds=['kpi','graph','table'].filter(k=>definition[k]);
      const primary=document.querySelector(definition.primary);
      for(const kind of ['kpi','graph','table']){
        if(!definition[kind])continue;
        const element=document.querySelector(definition[kind]);
        if(shown(element)&&!skeleton){
          if(row[kind+'_dom_ms']===undefined)row[kind+'_dom_ms']=elapsed;
          if(visible(element)&&(!autoScroll||kinds[current.stage]===kind)){
            current.stable[kind]=(current.stable[kind]||0)+1;
            if(current.stable[kind]>=2&&row[kind+'_visible_ms']===undefined)row[kind+'_visible_ms']=elapsed;
          }
        }
      }
      if(autoScroll&&!skeleton&&shown(primary)){
        const kind=kinds[current.stage];
        if(kind){
          const e=document.querySelector(definition[kind]);
          if(shown(e)&&!visible(e))e.scrollIntoView({block:'center',behavior:'instant'});
          if(row[kind+'_visible_ms']!==undefined)current.stage++;
          // Missing sections remain null instead of manufacturing timing.
          if(docReady()&&!e)current.stage++;
        }
      }
      const controls=[...document.querySelectorAll('.qp-stacked button,.cn-tile,.mk-chart-row')];
      const handlers=controls.every(e=>typeof e.onclick==='function');
      const native=[...document.querySelectorAll('[role=combobox]')].every(e=>e.getAttribute('aria-disabled')!=='true');
      if(shown(primary)&&!skeleton&&handlers&&native&&document.fonts.status==='loaded'&&row.usable_ms===undefined)row.usable_ms=elapsed;
      if(docReady()&&!skeleton&&row.python_not_running_ms===undefined)row.python_not_running_ms=elapsed;
      const requested=['kpi','graph','table'].filter(k=>definition[k]);
      const ready=docReady()&&!skeleton&&shown(primary)&&handlers&&native;
      const unseen=requested.filter(k=>row[k+'_visible_ms']===undefined&&document.querySelector(definition[k]));
      row.awaiting_scroll=unseen.length>0;
      row.unseen_components=unseen;
      // A ready page can still have charts/tables below the user's viewport.
      // Keep observing manual scrolling instead of ending the probe early.
      if(ready&&!(window.BMTMotion?.inspect().active>0)&&row.first_settled_ms===undefined)row.first_settled_ms=elapsed;
      const allMeasured=unseen.length===0;
      if(ready&&allMeasured&&!(window.BMTMotion?.inspect().active>0)){
        row.animation_seen=current.motionSeen;
        row.settled_ms=elapsed;
        row.animation_done_ms=current.motionSeen?(row.animation_end_observed_ms??null):null;
        row.runtime_version=window.BMTMotion?.version||null;
        row.finished_epoch_ms=performance.timeOrigin+performance.now();
        job=null;return;
      }
      if(elapsed>12000){
        if(ready&&unseen.length){row.visibility_wait_expired=true;row.finished_epoch_ms=performance.timeOrigin+performance.now();}
        else row.timeout=true;
        job=null;return;
      }
      raf=requestAnimationFrame(tick);
    }
    raf=requestAnimationFrame(tick);
  }
  function click(event){
    const anchor=event.target.closest?.('[data-testid=stPageLink] a');if(!anchor)return;
    for(const page of Object.keys(definitions))if(anchor.closest('.st-key-executive_'+page+'_link')){begin(page,window.BMTDisplayProbe.autoScroll);break;}
  }
  document.addEventListener('click',click,true);
  window.BMTDisplayProbe={
    begin,records,autoScroll:false,
    report(){return {environment:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale,visibility:document.visibilityState,focus:document.hasFocus(),runtime_version:window.BMTMotion?.version||null},records};},
    stop(){cancelAnimationFrame(raf);document.removeEventListener('click',click,true);window.removeEventListener('bmt:motion',motion);job=null;}
  };
})();
