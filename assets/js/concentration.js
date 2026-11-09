// Referensi desain UI: scoped, session-specific CCv2 events and visual highlighting.
export default function ({ parentElement, data, setTriggerValue }) {
  const host=parentElement.querySelector('.cn-host');
  // Keep local DOM on unrelated reruns, including highlighting. Never cache
  // authenticated data globally; this host belongs to one Streamlit session.
  if(host._concentrationHTML!==data.html){
    const grouping=host.querySelector('.cn-root')?.dataset.groupBy;
    host.innerHTML=data.html; // All source labels are escaped in Python.
    if(grouping!==host.querySelector('.cn-root')?.dataset.groupBy)host._selected=null;
    host._concentrationHTML=data.html;
  }
  let selected=host._selected??null;
  if(selected&&!host.querySelector('[data-pick="'+CSS.escape(selected)+'"]'))selected=null;
  const highlight=()=>{
    host._selected=selected;
    host.querySelectorAll('[data-pick]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.pick===selected)));
    host.querySelectorAll('tr[data-group]').forEach(e=>e.dataset.selected=String(e.dataset.group===selected));
    host.querySelector('.cn-clear').hidden=!selected;
  };
  const pick=id=>{
    selected=selected===id?null:id;
    highlight();
  };
  highlight();
  host.querySelectorAll('[data-pick]').forEach(e=>e.onclick=()=>pick(e.dataset.pick));
  host.querySelector('.cn-clear').onclick=()=>{selected=null;highlight();};
  host.querySelectorAll('button[data-metric]').forEach(e=>e.onclick=()=>setTriggerValue('metric',e.dataset.metric));
  host.querySelectorAll('[data-open]').forEach(e=>e.onclick=()=>setTriggerValue('open',e.dataset.open));
  const resize=new ResizeObserver(entries=>{
    for(const {target,contentRect:r} of entries){target.dataset.size=r.width>=180&&r.height>=175?'large':r.width>=130&&r.height>=28?'small':'tiny';}
  });
  host.querySelectorAll('.cn-tile').forEach(e=>resize.observe(e));
  return ()=>resize.disconnect();
}
