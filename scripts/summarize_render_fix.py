"""Join focused before/after evidence; no database or secret access."""
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[1]/'docs/screenshots/render-fix'


def samples(phase):
    rows=json.loads((ROOT/phase/'browser.json').read_text())['samples']
    server=[json.loads(x) for x in (ROOT/(phase+'-server.jsonl')).read_text().splitlines()]
    finish=[json.loads(x) for x in (ROOT/(phase+'-finish.jsonl')).read_text().splitlines()]
    previous='home'
    for row in rows:
        row['previous_page']=previous;previous=row['page']
        start,end=row['click_epoch_ms'],row['finished_epoch_ms']
        runs=[r for r in server if start<=r['started']<=end]
        events=[e for r in runs for e in r['events']]
        selected=[e['at'] for e in events if e['kind'] in ('fetchone','fetchall') and e.get('select')]
        row['data_ms']=max(selected)-start
        row['worker_ms']=max(r['ended'] for r in runs)-start
        row['watch_ms']=sum(e['ended']-e['started'] for e in finish if start<=e['started']<=end and e['kind']=='watch_modules')
        row['signature']=[e['signature'] for e in events if e['kind']=='execute']
        row['connections']=sum(e['kind']=='connection' for e in events)
        row['auth_selects']=sum(e['kind']=='execute' and e.get('auth') for e in events)
        row['dataframe_calls']=sum(e['kind']=='dataframe' for e in events)
    return rows


def medians(rows):
    keys=('shell_ms','data_ms','worker_ms','watch_ms','kpi_visible_ms','graph_visible_ms',
          'table_visible_ms','python_not_running_ms','animation_done_ms','settled_ms')
    return {key:round(statistics.median(r[key] for r in rows if r.get(key) is not None),1)
            if any(r.get(key) is not None for r in rows) else None for key in keys}


def main():
    baseline=samples('baseline-final');original=samples('before');after=samples('after')
    result={'viewport':{'width':982,'height':776,'dpr':1.25},'pages':{}}
    for page in ('quality','home','history_trends'):
        before=original if page=='history_trends' else baseline
        # Same-page menu reruns are not repeat navigations and correctly have
        # no fresh animation. Match Quality returns from Home in both phases.
        a=[r for r in before if r['page']==page and (page!='quality' or r['previous_page']=='home')]
        b=[r for r in after if r['page']==page and (page!='quality' or r['previous_page']=='home')]
        assert all(r['signature']==a[0]['signature'] for r in a+b)
        result['pages'][page]={'first':{'before':medians(a[:1]),'after':medians(b[:1])},
                               'repeat':{'before':medians(a[1:]),'after':medians(b[1:]),'n_before':len(a)-1,'n_after':len(b)-1}}
    result['same_queries']=True
    result['interactions']=json.loads((ROOT/'interactions/interactions.json').read_text())
    (ROOT/'comparison.json').write_text(json.dumps(result,indent=2))
    (ROOT/'joined.json').write_text(json.dumps({'baseline':baseline,'original':original,'after':after},indent=2))
    print(json.dumps(result['pages']))


if __name__=='__main__':main()
