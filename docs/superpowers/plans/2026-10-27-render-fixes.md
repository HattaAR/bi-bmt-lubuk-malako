# Targeted render fixes implementation plan

Use executing-plans and verification-before-completion; implement directly
under the user's authorization. Do not repeat the nine-page audit or alter
production data, security, KPI, login, or animation design.

- [x] Extend the existing test-only launcher to time finish-event handling,
  source-watcher updates, cleanup and outgoing finish/status messages. Reuse
  the 427-contract test fixture with a new synthetic login; do not overwrite
  old evidence or credentials. Measure only Quality, Home and History at
  982×776 DPR 1.25, including real clicks during the finishing interval.
- [x] Add a failing regression for closed History avoiding row construction
  and dataframe rendering; enable supported expander state and verify opening
  renders current read-only inventory with guards intact.
- [x] Make the smallest further optimization only if finish timing proves
  its cause. Preserve development workflow or explicitly document any opt-in
  runtime setting; do not patch Streamlit/library code or hide loading state.
- [x] Repeat only affected before/after navigation and interactions, compile,
  verify production/raw fingerprints, clean temporary credentials, and report
  measured stages separately from animation and user-session uncertainty.

Source-watcher updates measured 794–982 ms on cold Quality and near-zero on
repeat. Runtime launcher uses supported none/false watcher/run-on-save flags;
--dev and the existing config remain unchanged. History uses supported .open
and reruns on expansion. Three launcher tests, three History tests and six
browser interaction checks passed. Before/after timing complete; final
integrity/cleanup and compilation completed; see RENDER_FIXES.md and
docs/screenshots/render-fix/integrity-final.json. Quality warm comparisons
exclude same-page reruns and match returns from Home. Runtime needs an
explicit new launch; the user's 8501 process is not restarted.

Continuation verified: launcher now anchors cwd to ROOT before CLI startup;
new regression failed first on runtime/dev and then passed. All four launcher
tests passed; previous History/browser checks retained because their source
did not change. A focused Home comparison (three visits per mode, same fixture,
queries, viewport and motion) did not reproduce the 647-ms KPI outlier:
KPI medians 280/246 ms, table 346/335 ms, overlapping ranges; runtime server
and completion status were slightly slower. No universal speedup claim.
Python compilation, probe JS syntax, production 14-table/raw-seven digests
checked again. New temporary test credentials removed and new test login
disabled; prior fixture configurations preserved. Both owned test servers
stopped gracefully; user server untouched. Details in RENDER_FIXES.md.
