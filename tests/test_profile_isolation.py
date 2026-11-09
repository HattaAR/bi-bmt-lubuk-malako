"""The diagnostic launcher must not instrument a normal import/application."""
import importlib.util
import os
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

from streamlit.runtime.scriptrunner.script_runner import ScriptRunner


class ProfileIsolationTests(unittest.TestCase):
    def load(self):
        path = Path(__file__).resolve().parents[1] / 'scripts/profile_app.py'
        spec = importlib.util.spec_from_file_location('isolated_diagnostic_launcher', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_import_does_not_patch_runner_or_enable_profiler(self):
        runner, profile = ScriptRunner._run_script, threading.getprofile()
        with patch.dict(os.environ, {'DB_NAME': 'bi_bmt'}):
            self.load()
        self.assertIs(ScriptRunner._run_script, runner)
        self.assertIs(threading.getprofile(), profile)

    def test_invalid_or_production_database_is_rejected_before_connecting(self):
        module = self.load()
        for name in ('bi_bmt', '', 'bi_bmt_test_invalid-name'):
            with self.subTest(name=name), patch.dict(os.environ, {'DB_NAME': name}), \
                 patch('tests.mysql_support.get_test_connection') as connect:
                with self.assertRaises(SystemExit):
                    module.main()
                connect.assert_not_called()
