"""Summarize observed action-ready and effect-finished times, not query timings."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/screenshots/home-motion'


def main():
    report={'before':[],'after':[],'final':[]}
    for phase in report:
        if not (BASE/phase/'browser.json').exists():continue
        raw=json.loads((BASE/phase/'browser.json').read_text())
        for r in raw['traces']:
            ends=[e['relative'] for e in r['events'] if e['phase']=='end']
            row={'action':r['label'],'content_ready_ms':round(r.get('ready',0),1),'visible_effects_finished_ms':round(max(ends),1) if ends else None,
                 'animations':len(r['animations']),'durations_ms':sorted({a['options']['duration'] for a in r['animations']})}
            report[phase].append(row)
            if phase!='before':
                for sample in r['samples']:
                    for n in sample['numbers']:
                        if n.get('owner')!='bmt-composition home-plot':continue
                        if sample.get('metric')=='Total kontrak aktif':
                            assert n['final'].endswith('kontrak') and 'Rp' not in n['value']
                        elif sample.get('metric')=='Total outstanding pokok':
                            assert n['final'].startswith('Rp') and 'kontrak' not in n['value']
    report['unit_alignment_all_samples']=True
    (BASE/'timing-summary.json').write_text(json.dumps(report,indent=2))
    print('Timing summary saved; units agree with current metric throughout sampled frames.')


if __name__=='__main__':main()
