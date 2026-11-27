# Role-based page and UI structure implementation plan

Goal: organize pages/UI by role without changing layout, explicit URLs, keys,
access, data queries or business rules. User authorized in-place refactor;
preserve uncommitted/untracked work, no commit/push, new dependency or design.
Architecture: st.navigation/st.Page; shared assets/root/formatters only.
Executive-only motion/loading/charts stay executive. Guarded page entrypoints
call existing presentation, with upload/methodology shortened mechanically.
Spec: latest user request, AGENTS.md, PRD.md, DESIGN.md.

- [x] Record git/dependency inventory and source/protected/production baseline;
  fresh synthetic DB, separate port, normal-login actual-app before captures.
- [x] Extract identical numeric formatters and root paths into shared; move
  assets there. No admin import of executive. Keep motion/runtime executive.
- [x] Move pages to admin/{upload,history}.py and executive/{home,quality,
  monitoring,concentration,marketing,historical,simulation,history_trends,
  methodology}.py. Move feature UI by role; split home from executive layout.
  Move existing upload/metodology presentation only, retain guards/data loading.
- [x] Update imports/navigation/fixtures/patch targets/docs, including dynamic
  path builders. Preserve URLs/keys and function bodies. No old-path wrappers.
- [x] Verify AST equivalence, import/compile/navigation/direct guards/login/
  logout/filter tests, admin workflow/history and executive regressions, test DBs.
- [x] Real app.py before/after browser at 1366×768,1440×900,982×776 DPR1.25:
  both roles/all routes/admin stages/filter/reset/details/sidebar/logout.
  Compare geometry, URL, data text and captures against original output.
- [x] Search stale paths, document mapping/results/limits; verify bi_bmt/raw/
  dev.cmd/CSS/JS/services unchanged; retire synthetic credentials, stop owned
  test server only. No user server stopped and no automatic git operations.

Map: assets→shared/assets.py; ROOT/ASSETS→shared/paths.py; formatters→shared/
formatters.py. admin.py→admin/layout.py; upload_history.py→admin/history.py;
executive.py→executive/layout.py + home.py. Other feature UI→executive/same.py.

Completed: 80 unique tests passed across targeted runs (68 database/UI plus 12
structure/motion/assets/login). The one sandbox-temp permission failure was
rerun with proper permissions and passed. Final import checks passed again after
import cleanup. 137 Python files compiled. Both moved presentation trees and 14
functions match the original AST. Before/after actual app.py browser: 39 views
per phase at all three viewports, identical recorded URLs/basic geometry/font;
additional history detail/search/reset/sidebar checks passed at all three sizes.
All writes stayed in fresh test databases. Production digest and protected
raw/dev.cmd/assets/database/services/ETL hashes unchanged; fixture credentials
retired and removed. Owned 8534 server stopped, no user server stopped.
Details/mapping/limitations: docs/PROJECT_STRUCTURE.md. Evidence is local under
docs/screenshots/role-structure/; no outstanding functional verification blocker.
