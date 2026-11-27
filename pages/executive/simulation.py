"""Guarded old bookmark: choose a contract in monitoring, then simulate in detail."""
import streamlit as st
from src.auth.ui import page_guard
from src.ui.shared.paths import ROOT
from src.ui.executive.detail_simulation import reset

page_guard('executive')
st.session_state.pop('_simulation_monitor_return',None)
st.session_state['monitor_detail']=None
reset()
st.switch_page(ROOT/'pages/executive/monitoring.py')
