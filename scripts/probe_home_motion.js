// Test-only observation, injected via Chrome/CDP. Never loaded by the app.
(()=>{
 const logs=[],native=Element.prototype.animate,ids=new WeakMap();let next=0,current=null;
 const identify=e=>{if(!e)return null;if(!ids.has(e))ids.set(e,++next);return ids.get(e)};
 Element.prototype.animate=function(frames,options){
   if(this.closest('[data-bmt-motion="home"]'))logs.push({at:performance.now(),id:identify(this),class:this.className,options,frames});
   return native.call(this,frames,options);
 };
 const listener=e=>{if(current)current.events.push({...e.detail,relative:e.detail.at-current.start})};
 addEventListener('bmt:motion',listener);
 const sample=()=>{
   if(!current)return;
   let plot=document.querySelector('.home-plot'),kpis=document.querySelector('.home-kpis');
   let row={at:performance.now()-current.start,state:document.querySelector('[data-testid=stApp]')?.dataset.testScriptState,
     plot:identify(plot),scope:plot?.dataset.bmtSnapshot,metric:document.querySelector('.home-plot-total span')?.textContent,
     kpis:identify(kpis),kpiScope:kpis?.dataset.bmtSnapshot,
     stale:!!plot?.closest('[data-stale=true]'),runtime:window.BMTMotion?.inspect(),
     numbers:[...document.querySelectorAll('.st-key-home_redesign [data-bmt-count]')].map(e=>({id:identify(e),value:e.querySelector('[aria-hidden=true]')?.textContent,final:e.dataset.bmtFinal,owner:e.closest('[data-bmt-snapshot]')?.className})),
     bars:[...document.querySelectorAll('[data-bmt-home-bar]')].map(e=>({id:identify(e),height:e.style.height,transform:getComputedStyle(e).transform,opacity:getComputedStyle(e).opacity}))};
   current.samples.push(row);
   let changed=(plot&&(!current.oldPlot||row.scope!==current.oldScope||row.plot!==current.oldPlot));
   if(!current.ready&&changed&&kpis&&!row.stale&&row.state==='notRunning')current.ready=row.at;
   current.raf=requestAnimationFrame(sample);
 };
 window.HomeMotionProbe={begin(label){this.end();current={label,start:performance.now(),events:[],samples:[],logStart:logs.length,
   oldPlot:identify(document.querySelector('.home-plot')),oldScope:document.querySelector('.home-plot')?.dataset.bmtSnapshot};sample()},
   end(){if(!current)return null;cancelAnimationFrame(current.raf);let r=current;current=null;r.animations=logs.slice(r.logStart).map(e=>({...e,relative:e.at-r.start}));delete r.raf;return r},
   dispose(){this.end();removeEventListener('bmt:motion',listener);Element.prototype.animate=native;delete window.HomeMotionProbe}};
})();
