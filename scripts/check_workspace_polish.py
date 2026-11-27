"""Reuse real-app routes/controls; independent fixture and evidence paths."""
import os
import json
import re
from pathlib import Path
import check_role_structure_browser as browser

ROOT=Path(__file__).resolve().parents[1]
browser.BASE=ROOT/'docs/screenshots/ui-polish'


def rgba(value):
    parts=[float(x) for x in re.findall(r'[\d.]+',value)]
    return parts[:3]+[parts[3] if len(parts)>3 else 1]


def blend(front,back):
    a=front[3]
    return [front[i]*a+back[i]*(1-a) for i in range(3)]+[1]


def luminance(rgb):
    values=[v/255 for v in rgb[:3]]
    return sum(w*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for w,v in zip((.2126,.7152,.0722),values))


async def audit(c,name,report,output):
    if os.getenv('BI_BMT_POLISH_CAPTION')=='1':
        captions=await c.evaluate("[...document.querySelectorAll('[data-testid=stCaptionContainer]')].slice(0,5).map(e=>{let n=e,chain=[];while(n){let s=getComputedStyle(n);if(Number(s.opacity)<1)chain.push({testid:n.dataset.testid,opacity:s.opacity});n=n.parentElement}return {color:getComputedStyle(e).color,pColor:getComputedStyle(e.querySelector('p')||e).color,pOpacity:getComputedStyle(e.querySelector('p')||e).opacity,chain}})")
        (output/'caption-inspect.json').write_text(json.dumps(captions,indent=2))
        print(json.dumps(captions));raise SystemExit(0)
    data=await c.evaluate("""(()=>{
      const selectors=['.bmt-page-header h1','.bmt-page-header p','.bmt-kpi-value','.bmt-kpi p','.bmt-pill','.bmt-source-badge','.adm-header h1','.adm-header p','.adm-step strong','.adm-step small','.adm-section-title h2','.qp-npf-value','.qp-root p','.cn-root p','.mk-root p','.ah-source p','.ah-chip','.pm-table th','.pm-table td','.ah-table th','.adm-table th','.bmt-review-table th','[role=combobox]','[data-testid=stCaptionContainer] p','.sm-warning','.mm-muted'];
      let samples=[];
      for(let selector of selectors)for(let e of [...document.querySelectorAll(selector)].slice(0,12)){
        if(!e.getClientRects().length||e.matches(':disabled'))continue;
        let s=getComputedStyle(e),chain=[],n=e,opacity=1,gradient=false;
        while(n){let a=getComputedStyle(n);chain.unshift(a.backgroundColor);opacity*=Number(a.opacity);gradient ||= a.backgroundImage!=='none';n=n.parentElement}
        if(opacity<.99||gradient)continue;
        let placeholder=e.placeholder&&!e.value;
        samples.push({selector:selector+(placeholder?'::placeholder':''),color:placeholder?getComputedStyle(e,'::placeholder').color:s.color,backgrounds:chain,fontSize:parseFloat(s.fontSize),weight:Number(s.fontWeight)||400});
      }
      let h=document.querySelector('h1');return {width:innerWidth,dpr:devicePixelRatio,samples,font:getComputedStyle(h).fontFamily,hero:document.querySelector('.bmt-kpi-hero')?{gradient:getComputedStyle(document.querySelector('.bmt-kpi-hero')).backgroundImage,shadow:getComputedStyle(document.querySelector('.bmt-kpi-hero')).boxShadow,iconWidth:document.querySelector('.bmt-kpi-label i').getBoundingClientRect().width}:null,locked:[...document.querySelectorAll('.adm-step.locked')].map(e=>({disabled:e.getAttribute('aria-disabled'),interactive:e.matches('button,a,[tabindex]')}))};
    })()""")
    checked=[]
    for sample in data.pop('samples'):
        bg=[255,255,255,1]
        for color in sample.pop('backgrounds'):bg=blend(rgba(color),bg)
        fg=blend(rgba(sample['color']),bg)
        bright,dark=sorted((luminance(bg),luminance(fg)),reverse=True)
        ratio=(bright+.05)/(dark+.05)
        required=3 if sample['fontSize']>=24 or (sample['fontSize']>=18.66 and sample['weight']>=700) else 4.5
        checked.append(dict(**sample,ratio=round(ratio,2),required=required,passes=ratio>=required))
    data['contrast']=checked;data['page']=name
    assert all(x['passes'] for x in checked),'Text contrast: '+json.dumps([x for x in checked if not x['passes']])
    assert all(x['disabled']=='true' and not x['interactive'] for x in data['locked'])
    if data['hero']:assert data['hero']['gradient']=='none' and data['hero']['shadow']=='none' and data['hero']['iconWidth']==16
    document=await c.call('DOM.getDocument');node=await c.call('DOM.querySelector',nodeId=document['root']['nodeId'],selector='h1')
    data['platformFonts']=(await c.call('CSS.getPlatformFontsForNode',nodeId=node['nodeId']))['fonts']
    assert any('Inter' in f['familyName'] and f['isCustomFont'] for f in data['platformFonts'])
    if name in ('home','admin-upload-1'):
        await c.evaluate("document.querySelector('.st-key-admin_shell a,.st-key-executive_sidebar a').focus()")
        for kind in ('keyDown','keyUp'):await c.call('Input.dispatchKeyEvent',type=kind,key='Tab',code='Tab',windowsVirtualKeyCode=9)
        focus=await c.evaluate("(()=>{let e=document.activeElement,s=getComputedStyle(e),r=e.getBoundingClientRect();return {tag:e.tagName,visible:r.width>0&&r.height>0&&r.x>=0,outline:s.outlineStyle,width:s.outlineWidth,color:s.outlineColor,keyboard:e.matches(':focus-visible')}})()")
        assert focus['visible'] and focus['keyboard'] and focus['outline']=='solid' and float(focus['width'][:-2])>=2
        data['keyboardFocus']=focus
        await c.evaluate('document.activeElement.blur()')
    report.setdefault('visual_audit',[]).append(data)
    (output/'visual-audit-progress.json').write_text(json.dumps(report['visual_audit'],indent=2))

if __name__=='__main__':
    os.environ['BI_BMT_STRUCTURE_PHASE']=os.getenv('BI_BMT_POLISH_PHASE','before')
    # The runner has no auth bypass: only the path to this task's private secret changes.
    browser.SECRET=ROOT/'tests/.ui-polish-secret.json'
    if os.getenv('BI_BMT_POLISH_PHASE')=='polish':browser.CAPTURE_AUDIT=audit
    browser.driver.check=browser.check
    browser.driver.main()
