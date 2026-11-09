"""Structural contracts for the role split; no database writes."""
import ast
import importlib
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
ADMIN=('upload','history')
EXECUTIVE=('home','quality','monitoring','concentration','marketing','historical','simulation','history_trends','methodology')

class RoleStructureTests(unittest.TestCase):
    def test_all_page_entrypoints_and_guards_in_role_directories(self):
        for role,names,legacy in [('admin',ADMIN,'admin'),('executive',EXECUTIVE,'executive')]:
            for name in names:
                with self.subTest(role=role,page=name):
                    page=ROOT/f'pages/{role}/{name}.py'
                    self.assertTrue(page.is_file());self.assertFalse((ROOT/f'pages/{legacy}_{name}.py').exists())
                    tree=ast.parse(page.read_text(encoding='utf-8'))
                    self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='page_guard' and n.args[0].value==role for n in ast.walk(tree)))

    def test_explicit_urls_preserved_for_all_eleven_pages(self):
        expected={'admin/upload.py':'admin-validasi','admin/history.py':'admin-riwayat','executive/home.py':'pimpinan','executive/quality.py':'kualitas-portofolio','executive/monitoring.py':'pemantauan','executive/concentration.py':'konsentrasi','executive/marketing.py':'portofolio-marketing','executive/historical.py':'analisis-historis','executive/simulation.py':'simulasi-jadwal','executive/history_trends.py':'riwayat-tren','executive/methodology.py':'model-metodologi'}
        actual={}
        for n in ast.walk(ast.parse((ROOT/'app.py').read_text())):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Page':
                actual[n.args[0].right.value]=next(k.value.value for k in n.keywords if k.arg=='url_path')
        self.assertEqual(actual,expected)

    def test_import_every_ui_module_and_public_asset_root(self):
        for p in (ROOT/'src/ui').rglob('*.py'):
            importlib.import_module('.'.join(p.relative_to(ROOT).with_suffix('').parts))
        from src.ui.shared.paths import ROOT as shared_root,ASSETS
        from src.ui.shared.assets import asset_text
        self.assertEqual(shared_root,ROOT);self.assertEqual(ASSETS,ROOT/'assets')
        self.assertIn('adm-brand',asset_text(ASSETS/'css/admin.css'))

    def test_admin_and_shared_have_no_executive_dependency(self):
        for area in ('admin','shared'):
            for p in (ROOT/'src/ui'/area).glob('*.py'):
                tree=ast.parse(p.read_text(encoding='utf-8'))
                for n in ast.walk(tree):
                    if isinstance(n,ast.ImportFrom):self.assertFalse((n.module or '').startswith('src.ui.executive'),str(p))
        self.assertTrue((ROOT/'src/ui/executive/motion.py').exists())
        self.assertTrue((ROOT/'src/ui/executive/page_runtime.py').exists())
        self.assertFalse((ROOT/'src/ui/shared/motion.py').exists())
