"""Separate local visual test entrypoint, never a production authentication bypass."""
import json
from pathlib import Path
from functools import partial
import runpy
import sys
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import streamlit as st
from tests.mysql_support import get_test_connection, test_database_name
from src.auth.session import SESSION_KEY, establish_session
from src.auth.service import read_principal
config = json.loads((ROOT / 'tests/executive_visual_config.json').read_text(encoding='utf-8'))
factory = partial(get_test_connection, database=test_database_name(config['database']))
with patch('src.auth.service.get_connection', factory), patch('src.auth.actions.get_connection', factory):
    if SESSION_KEY not in st.session_state and not st.session_state.get('_visual_logged_out'):
        establish_session(st.session_state, read_principal(config['user_id'], connection_factory=factory))
        st.session_state['_visual_logged_out'] = True
    runpy.run_path(str(ROOT / 'app.py'), run_name='__main__')
