// Read-only console diagnostic for the authenticated Beranda. No identities or data values.
(() => {
 const probe = selector => {
  const e = document.querySelector(selector);
  if (!e) return {present:false};
  const r=e.getBoundingClientRect(), s=getComputedStyle(e);
  const parents=[];
  for(let p=e;p;p=p.parentElement){const c=getComputedStyle(p);if(c.display==='none'||c.visibility==='hidden'||c.opacity==='0')parents.push({tag:p.tagName,testid:p.dataset.testid,display:c.display,visibility:c.visibility,opacity:c.opacity});}
  const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
  return {present:true,x:r.x,y:r.y,width:r.width,height:r.height,display:s.display,visibility:s.visibility,opacity:s.opacity,hiddenParents:parents,covered:!!hit&&!e.contains(hit)&&!hit.contains(e)};
 };
 return {
  viewport:{width:innerWidth,height:innerHeight,dpr:devicePixelRatio,scale:visualViewport.scale},
  loginPresent:!!document.querySelector('.st-key-bmt_login'),
  sidebar:probe('[data-testid=stSidebar]'),content:probe('.st-key-executive_sidebar'),
  logo:probe('.bmt-brand img'),home:probe('.st-key-executive_home_link a'),
  menuCount:document.querySelectorAll('.st-key-executive_sidebar [data-testid=stButton]').length,
  kpi:probe('.bmt-kpi'),filter:probe('.st-key-executive_filters')
 };
})()
