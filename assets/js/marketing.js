// Referensi desain UI: local highlighting, version-bound native navigation trigger.
export default function({parentElement,data,setTriggerValue}) {
 const host=parentElement.querySelector('.mk-host');
 // Payload belongs to this session's host; never a global identity/data cache.
 if(host._marketingHTML!==data.html){host.innerHTML=data.html;host._marketingHTML=data.html;}
 let selected=host._selected??null;
 if(selected&&!host.querySelector('[data-pick="'+CSS.escape(selected)+'"]'))selected=null;
 const highlight=()=>{
  host._selected=selected;
  host.querySelectorAll('[data-pick]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.pick===selected)));
  host.querySelectorAll('tr[data-marketing]').forEach(e=>e.dataset.selected=String(e.dataset.marketing===selected));
  host.querySelector('.mk-clear').hidden=!selected;
 };
 const pick=id=>{selected=selected===id?null:id;highlight();};
 highlight();
 host.querySelectorAll('[data-pick]').forEach(e=>e.onclick=()=>pick(e.dataset.pick));
 host.querySelector('.mk-clear').onclick=()=>{selected=null;highlight();};
 host.querySelectorAll('button[data-metric]').forEach(e=>e.onclick=()=>setTriggerValue('metric',e.dataset.metric));
 host.querySelectorAll('button[data-open]').forEach(e=>e.onclick=()=>setTriggerValue('open',e.dataset.open));
}
