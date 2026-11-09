// One-use grant is POSTed; the actual session cookie remains HttpOnly.
export default function ({data,setTriggerValue}) {
  const abort=new AbortController();let live=true;
  fetch('/bmt/session',{method:'POST',credentials:'same-origin',
    headers:{'X-BMT-Session-Grant':data.grant},signal:abort.signal})
    .then(r=>{if(live)setTriggerValue('ready',r.ok);})
    .catch(()=>{if(live)setTriggerValue('ready',false);});
  return ()=>{live=false;abort.abort();};
}
