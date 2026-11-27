# Admin upload history implementation plan

User authorized direct implementation against paired referensi desain UI at
references/admin/riwayat_unggahan_admin/{screen.png,code.html}. Sequential
test-driven work; do not redesign shared upload/login/executive components.

- [x] Add read-only repository: one financing version per row, preaggregate
  main sources, exclude dictionary versions/links from upload counts. Search,
  kind/status filters, deterministic order/pagination and full-filter totals.
  Read current pointers and rows in one repeatable-read read-only snapshot.
- [x] Add guarded admin actions; detail reads stored metadata/findings/
  reconciliation/publications only on demand. Unknown stays unknown; no failed
  event fabricated, no Excel/ETL call, no write/download/rollback actions.
- [x] Implement scoped page/CSS following screenshot/HTML with existing admin
  sidebar/Inter/header style, compact filters, real detail actions and pagination.
  Reuse the established lightweight CCv2 table-action pattern and native dialog.
- [x] Test synthetic MySQL: filters, summaries, pagination ties, reference joins,
  ready/past/current statuses, missing metadata, detail/finding limits, empty,
  DB failure, read-only enforcement, snapshot consistency and executive denial.
- [x] Real app.py browser on 1366×768,1440×900,982×776 DPR1.25; compare local HTML,
  inspect actual font/sidebar/overflow; test detail, filter/reset/pagination,
  upload navigation and logout/login/executive. Regress only affected guards.
- [x] Document sources, grain, unavailable events/operations and visual limits;
  compile, verify production/raw/protected fingerprints, clean credentials,
  stop owned testing server only. No schema/data/dev.cmd changes in production.

Files: src/database/upload_history.py, new read actions in src/auth/admin_actions.py,
src/ui/admin/history.py, assets/css/admin_history.css, lightweight table action
asset, pages/admin/history.py; focused tests/browser fixtures/docs.

Verified 2026-10-28: 14 unique targeted tests passed across repository/UI/auth runs.
Real app.py normal-login browser checks and matched HTML captures completed on
all three requested viewports. Last pass was visual-only after scoped layout
changes; prior functional evidence retained in final/browser.json. Compilation
passed. Read-only production digest (14 tables), all seven raw Excel hashes,
and protected files match baseline. Both synthetic browser users retired;
private credential file removed and evidence text scanned. Owned port 8532
server stopped through its own marker; no user server was stopped.
See docs/ADMIN_HISTORY.md and docs/screenshots/admin-history/{final,cleanup.json,
integrity-before.json,integrity-after.json}. No remaining verification blocker.
