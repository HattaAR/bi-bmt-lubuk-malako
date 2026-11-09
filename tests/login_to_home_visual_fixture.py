"""Isolated real-login browser entrypoint, test database only."""
import json
from pathlib import Path
from functools import partial
import runpy
import sys
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tests.mysql_support import get_test_connection,test_database_name
config=json.loads((ROOT/'tests/executive_visual_config.json').read_text())
factory=partial(get_test_connection,database=test_database_name(config['database']))
with patch('src.auth.service.get_connection',factory),patch('src.auth.actions.get_connection',factory):
    runpy.run_path(str(ROOT/'app.py'),run_name='__main__')
