"""Verify the polish changed presentation only against this task's baseline."""
import ast
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/screenshots/ui-polish'

def keys(source):
    return [ast.dump(k.value) for n in ast.walk(ast.parse(source)) if isinstance(n,ast.Call) for k in n.keywords if k.arg=='key']

def main():
    before=json.loads((BASE/'source-before.json').read_text())
    allowed={'src/ui/admin/layout.py','src/ui/admin/upload.py','src/ui/executive/layout.py','src/ui/executive/home.py'}
    unchanged=[]
    for raw,source in before.items():
        path=raw.replace('\\','/')
        current=(ROOT/path).read_text(encoding='utf-8-sig')
        assert keys(current)==keys(source),'Widget key changed: '+path
        if path not in allowed:
            assert current==source,'Unexpected source change: '+path
            unchanged.append(path)
    before_views=json.loads((BASE/'before/browser.json').read_text())['pages']
    after_views=json.loads((BASE/'after/browser.json').read_text())['pages']
    compare=('page','url','width','height','dpr','links')
    assert [{k:v[k] for k in compare} for v in before_views]==[{k:v[k] for k in compare} for v in after_views],'Route/viewport mismatch'
    # Snapshot-backed home calculations/markup remain byte-for-byte AST identical.
    old=ast.parse(before['src\\ui\\executive\\home.py'])
    now=ast.parse((ROOT/'src/ui/executive/home.py').read_text(encoding='utf-8'))
    funcs=lambda tree:{n.name:ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef)}
    original,current=funcs(old),funcs(now)
    for name in ('summary_cards','composition_rows','composition_chart','review_table'):assert original[name]==current[name],name
    result=dict(widget_keys_unchanged=True,unchanged_sources=unchanged,home_data_rendering_unchanged=True,urls_links_viewports_unchanged=True)
    (BASE/'contracts.json').write_text(json.dumps(result,indent=2))
    print('All original widget keys, URLs, links and data renderers unchanged; only four authorized presentation modules changed.')

if __name__=='__main__':main()
