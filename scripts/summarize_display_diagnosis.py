"""Summarize diagnostic metadata without reading secrets or the database."""
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[1]/'docs/screenshots/display-diagnosis'


def median(rows,key):
    values=[r[key] for r in rows if r.get(key) is not None]
    return round(statistics.median(values),1) if values else None


def join(mode):
    browser=json.loads((ROOT/mode/'browser.json').read_text())
    server=[json.loads(x) for x in (ROOT/(mode+'-server.jsonl')).read_text().splitlines()]
    rows=[]
    for row in browser['samples']:
        row=dict(row)
        runs=[r for r in server if row['click_epoch_ms']<=r['started']<=row['finished_epoch_ms']]
        events=[e for run in runs for e in run['events']]
        selected=[e['at'] for e in events if e['kind'] in ('fetchall','fetchone') and e.get('select')]
        row['data_ms']=max(selected)-row['click_epoch_ms'] if selected else None
        row['script_end_ms']=max(r['ended'] for r in runs)-row['click_epoch_ms'] if runs else None
        row['last_enqueue_ms']=max(e['at'] for e in events if e['kind']=='enqueue')-row['click_epoch_ms']
        row['run_count']=len(runs)
        row['connections']=sum(e['kind']=='connection' for e in events)
        row['connection_ms']=sum(e['duration'] for e in events if e['kind']=='connection')
        row['query_ms']=sum(e['duration'] for e in events if e['kind']=='execute')
        row['selects']=sum(e['kind']=='execute' and e.get('verb')=='SELECT' for e in events)
        row['auth_selects']=sum(e['kind']=='execute' and e.get('auth',False) for e in events)
        row['query_signatures']=[e['signature'] for e in events if e['kind']=='execute']
        row['asset_misses']=sum(r['asset_cache_after']['misses']-r['asset_cache_before']['misses'] for r in runs)
        row['controls_ready_ms']=row['usable_ms']
        row['content_usable_ms']=max(row[k] for k in ('usable_ms','kpi_visible_ms','graph_visible_ms','table_visible_ms') if row.get(k) is not None)
        row['settled_ms']=row.get('settled_ms',row['animation_done_ms'])
        if not row['animation_seen']:row['animation_done_ms']=None
        rows.append(row)
    return rows


def main():
    summary={'viewport':{'width':982,'height':776,'dpr':1.25},'modes':{},'same_queries':{}}
    all_rows={mode:join(mode) for mode in ('on','off')}
    keys=('shell_ms','header_ms','data_ms','kpi_visible_ms','graph_visible_ms','table_visible_ms',
          'controls_ready_ms','content_usable_ms','animation_done_ms','settled_ms','script_end_ms',
          'last_enqueue_ms','query_ms','connection_ms','run_count','connections','auth_selects',
          'selects','asset_misses','observer_ms')
    for mode,rows in all_rows.items():
        summary['modes'][mode]={}
        for page in dict.fromkeys(r['page'] for r in rows):
            selected=[r for r in rows if r['page']==page]
            summary['modes'][mode][page]={label:{k:median(values,k) for k in keys}
                    for label,values in (('first',selected[:1]),('warm',selected[1:]))}
    for page in summary['modes']['on']:
        signatures=[r['query_signatures'] for rows in all_rows.values() for r in rows if r['page']==page]
        summary['same_queries'][page]=all(s==signatures[0] for s in signatures)
    assert all(summary['same_queries'].values()),'Animation modes changed query sequences'
    assert all(r['run_count']==1 and r['connections']==2 for rows in all_rows.values() for r in rows)
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2))
    (ROOT/'joined-samples.json').write_text(json.dumps(all_rows,indent=2))
    print('72 samples joined to server timing; one run/two physical connections each; query signatures identical across modes.')


if __name__=='__main__':main()
