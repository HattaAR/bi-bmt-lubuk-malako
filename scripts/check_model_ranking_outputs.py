"""Check aggregate ranking exports without reading private evidence or a database."""
import hashlib
import json
import math
import re
from pathlib import Path

from scripts.analyze_lightgbm_ranking import ROOT, OUT, PRIVATE, protected_state, table


def check():
    result = json.loads((OUT / 'results.json').read_text(encoding='utf8'))
    assert set(result) == set('test_records late_total on_time_total baseline results curve calculation_checks identity protocol environment integrity'.split())
    forbidden = {'no_rekening', 'account_number', 'raw', 'labels', 'index', 'indices',
                 'predicted_class', 'positive_class_score', 'customer', 'record_id',
                 'customdata', 'hovertext', 'ids'}

    def visit(value):
        if isinstance(value, dict):
            assert not forbidden.intersection(value), 'Unexpected individual-data field'
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            # Only the 101-point cumulative aggregate is longer than metadata.
            assert len(value) <= 101, 'Unexpected long array'
            for child in value:
                visit(child)
        elif isinstance(value, str):
            assert '\\Users\\' not in value and '/Users/' not in value
            assert not re.search(r'[A-Z]:[\\/]', value), 'Local path exported'

    visit(result)
    rows = result['results']
    assert [r['coverage_percent'] for r in rows] == [5, 10, 20]
    row_keys = set('coverage_percent k actual_coverage late_selected on_time_selected precision recall random_baseline random_expected_late lift late_not_selected tie'.split())
    tie_keys = set('crosses_boundary above_count group_count slots group_late late_min late_max sensitive precision_min precision_max recall_min recall_max lift_min lift_max'.split())
    n, total = result['test_records'], result['late_total']
    assert n == total + result['on_time_total']
    for r in rows:
        assert set(r) == row_keys and set(r['tie']) == tie_keys
        k, late = r['k'], r['late_selected']
        assert k == math.ceil(r['coverage_percent'] * n / 100)
        assert late + r['on_time_selected'] == k
        assert late + r['late_not_selected'] == total
        for name, expected in {
            'precision': late / k, 'recall': late / total,
            'random_baseline': total / n, 'random_expected_late': k * total / n,
            'lift': (late / k) / (total / n),
        }.items():
            assert math.isclose(r[name], expected, rel_tol=0, abs_tol=1e-12)
        t = r['tie']
        assert t['late_min'] <= late <= t['late_max']
        assert t['sensitive'] == (t['late_min'] != t['late_max'])
        fixed_low = t['late_min'] - max(0, t['slots'] - (t['group_count'] - t['group_late']))
        fixed_high = t['late_max'] - min(t['slots'], t['group_late'])
        assert fixed_low == fixed_high and 0 <= fixed_low <= t['above_count']
        for suffix in ('min', 'max'):
            bound = t['late_' + suffix]
            for key, expected in (
                ('precision_', bound / k), ('recall_', bound / total),
                ('lift_', (bound / k) / (total / n)),
            ):
                assert math.isclose(t[key + suffix], expected, rel_tol=0, abs_tol=1e-12)
    assert len(result['curve']) == 101
    assert all(set(p) == {'inspected_fraction', 'gain_fraction'} for p in result['curve'])

    # Parse only chart payload; bundled Plotly library is not analysis data.
    html = (OUT / 'cumulative-gains.html').read_text(encoding='utf8')
    call = html[html.rfind('Plotly.newPlot(') + len('Plotly.newPlot('):].lstrip()
    decoder = json.JSONDecoder()
    chart_id, pos = decoder.raw_decode(call)
    assert chart_id == 'gains-chart'
    call = call[pos:].lstrip().removeprefix(',').lstrip()
    traces, pos = decoder.raw_decode(call)
    layout, _ = decoder.raw_decode(call[pos:].lstrip().removeprefix(',').lstrip())
    assert len(traces) == 3
    visit(traces)
    visit(layout)
    allowed_trace = {'hovertemplate', 'line', 'mode', 'name', 'x', 'y', 'type',
                     'marker', 'text', 'textposition'}
    assert all(set(t) <= allowed_trace for t in traces)
    assert traces[0]['x'] == [p['inspected_fraction'] * 100 for p in result['curve']]
    assert traces[0]['y'] == [p['gain_fraction'] * 100 for p in result['curve']]
    assert traces[1]['x'] == traces[1]['y'] == [0, 100]
    assert traces[2]['x'] == [r['actual_coverage'] * 100 for r in rows]
    assert traces[2]['y'] == [r['recall'] * 100 for r in rows]
    assert traces[2]['text'] == [f"{r['coverage_percent']}%: {r['late_selected']}/{total}" for r in rows]
    assert not re.search(r'<script[^>]+src=', html, re.I), 'External chart script'

    report = (OUT / 'report.md').read_text(encoding='utf8')
    documentation = (ROOT / 'docs/MODEL_RANKING_EXPLORATION.md').read_text(encoding='utf8')
    assert table(result) in report
    assert all(line in documentation for line in table(result).splitlines()[2:])
    for text in (report, documentation):
        assert not re.search(r'[A-Z]:[\\/]|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', text)
        assert not re.search(r'(?<![\w])\d{10,}(?![\w])', text), 'Unexpected long numeric identifier'
        assert not re.search(r'(?im)^\s*(no_rekening|record_id|positive_class_score|raw)\s*[:=]', text)
    # PNG content inspected visually separately. Reject embedded text/data chunks.
    png = (OUT / 'cumulative-gains.png').read_bytes()
    assert png[:8] == b'\x89PNG\r\n\x1a\n'
    pos = 8
    while pos < len(png):
        length = int.from_bytes(png[pos:pos + 4], 'big')
        kind = png[pos + 4:pos + 8]
        assert kind not in (b'tEXt', b'zTXt', b'iTXt', b'eXIf'), 'Unexpected PNG metadata'
        pos += length + 12
    assert pos == len(png)

    baseline = json.loads((PRIVATE / 'integrity-before.json').read_text())
    assert protected_state() == baseline, 'Protected files or staging changed'
    summary = {
        'privacy_structure_passed': True, 'aggregate_values_and_chart_match': True,
        'reports_reviewed_for_private_content': True,
        'png_no_embedded_text_or_exif': True,
        'protected_files_unchanged': len(baseline['files']), 'staging_unchanged': True,
        'database_accessed': False, 'analysis_rerun': False,
        'output_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in OUT.iterdir() if p.is_file()},
    }
    (PRIVATE / 'closure-check.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf8')
    print('PASS: aggregate exports, chart payload, report metrics, PNG metadata, protected baseline and staging.')


if __name__ == '__main__':
    check()
