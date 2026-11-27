"""Guarded bookmark alias; quality is now part of the summary."""
import streamlit as st
from src.auth.ui import page_guard
from src.ui.shared.paths import ROOT

page_guard('executive')
st.switch_page(ROOT/'pages/executive/home.py')
