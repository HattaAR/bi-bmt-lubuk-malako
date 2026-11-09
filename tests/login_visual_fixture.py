"""TEST ONLY: visual feedback harness; blocks DB and never accepts an account.

Run with Streamlit on a separate local port for browser inspection. Simulated
latency makes the native loading state observable without touching production.
"""

from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

import streamlit as st
from src.auth.service import LoginFailed
from src.auth.ui import login_form


def synthetic_failure(username, password):
    time.sleep(2)
    raise LoginFailed()


st.set_page_config(page_title="Login visual test fixture",layout="wide")
with patch("src.auth.service.get_connection",side_effect=AssertionError("DB blocked in visual fixture")), \
        patch("src.auth.ui.authenticate",side_effect=synthetic_failure):
    login_form()
