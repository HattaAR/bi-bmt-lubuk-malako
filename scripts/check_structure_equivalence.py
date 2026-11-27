"""Compare moved function/presentation AST with the captured pre-refactor source."""
import ast
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'docs/screenshots/role-structure'

def functions(source):return {n.name:n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)}
def dump(node):return ast.dump(node,include_attributes=False)

def main():
    original=json.loads((BASE/'source-before.json').read_text())
    prior=functions(original['src\\ui\\executive.py'])
    current={}
    for file in ('shared/formatters','executive/home','executive/layout'):
        current.update(functions((ROOT/f'src/ui/{file}.py').read_text(encoding='utf-8')))
    identical=[]
    for name in ('number','rupiah','compact_rupiah','percent','_card_icon','summary_cards','composition_rows','composition_chart','review_table','load_styles','reset_filters','dimension_filter','filters','header'):
        assert dump(prior[name])==dump(current[name]),name
        identical.append(name)
    for page,component,container in [('admin_upload','admin/upload','admin_page'),('executive_methodology','executive/methodology','executive_home')]:
        before=ast.parse(original['pages\\'+page+'.py'])
        node=next(n for n in before.body if isinstance(n,ast.With))
        render=functions((ROOT/f'src/ui/{component}.py').read_text(encoding='utf-8'))['render']
        now=next(n for n in render.body if isinstance(n,ast.With))
        assert dump(node)==dump(now),page+' presentation changed'
        identical.append(page+' presentation')
    result=dict(identical_ast=identical)
    (BASE/'equivalence.json').write_text(json.dumps(result,indent=2))
    print('Fourteen original functions and both moved presentation trees are AST-identical.')

if __name__=='__main__':main()
