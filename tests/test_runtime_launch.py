import unittest
import os
from unittest.mock import patch
from pathlib import Path
from scripts.run_dashboard import command_args


class RuntimeLaunchTests(unittest.TestCase):
    def test_direct_script_bootstraps_imports_without_pythonpath(self):
        import subprocess
        import sys
        root=Path(__file__).resolve().parents[1]
        env=dict(os.environ)
        env.pop('PYTHONPATH',None)
        code=('import runpy,sys; '
              'sys.path[:]=[p for p in sys.path if p and p!='+repr(str(root))+']; '
              'ns=runpy.run_path('+repr(str(root/'scripts/run_dashboard.py'))+'); '
              'ns["create_app"](port=8559,development=True)')
        result=subprocess.run([sys.executable,'-c',code],cwd=root.parent,env=env,
                              capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_launch_anchors_configuration_to_project_root_from_another_directory(self):
        from scripts import run_dashboard
        original=Path.cwd()
        try:
            for flags in ([],['--dev']):
                with self.subTest(flags=flags):
                    os.chdir(run_dashboard.ROOT.parent)
                    seen=[]
                    with patch('sys.argv',['run_dashboard.py','--port','8522',*flags]), \
                         patch('scripts.run_dashboard.create_app') as factory, \
                         patch('builtins.print'):
                        factory.return_value.run.side_effect=lambda *a,**k:seen.append(Path.cwd())
                        run_dashboard.main()
                    self.assertEqual(seen,[run_dashboard.ROOT])
        finally:
            os.chdir(original)

    def test_runtime_uses_supported_watcher_flags_and_real_app(self):
        args=command_args(port=8522)
        self.assertEqual(args[:2],['streamlit','run'])
        self.assertEqual(Path(args[2]).resolve(),Path('app.py').resolve())
        self.assertEqual(args[args.index('--server.fileWatcherType')+1],'none')
        self.assertEqual(args[args.index('--server.runOnSave')+1],'false')
        self.assertFalse(any('Xsrf' in item or 'CORS' in item for item in args))

    def test_development_keeps_source_watching(self):
        args=command_args(development=True)
        self.assertEqual(args[args.index('--server.fileWatcherType')+1],'auto')
        self.assertEqual(args[args.index('--server.runOnSave')+1],'true')

    def test_development_queues_reruns_without_disabling_live_save(self):
        from scripts.run_dashboard import launch_options
        options=launch_options(development=True)
        self.assertIs(options['runner.fastReruns'],False)
        self.assertIs(options['server.runOnSave'],True)
        self.assertNotIn('runner.fastReruns',launch_options(development=False))

    def test_invalid_ports_are_rejected(self):
        for port in (0,-1,65536,True):
            with self.assertRaises(ValueError):command_args(port=port)
