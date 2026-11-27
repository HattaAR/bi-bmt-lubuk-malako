# Admin upload, validation and publication implementation plan

User-approved scope: implement the supplied three-stage referensi desain UI
directly; do not stop at a proposal. Execute sequentially, test first, using
the existing ETL/publication transaction services. No production writes, DDL,
real publication, dev.cmd changes or user-server shutdown.

- [x] Extend existing Excel reader for XLSX without changing XLS semantics;
  bound uploads/ZIP expansion and reject formulas/macros. Reuse all ETL rules.
- [x] Support explicit report metadata in candidate identity and existing
  version columns/JSON, including publication revalidation. Preserve legacy
  CLI identity/default unknown position. No schema additions.
- [x] Add session-owned upload workflow with safe immutable file storage,
  input fingerprint invalidation, real findings, explicit load/preview/publish,
  fresh admin guards and transaction admin checks. Prevent stale publication
  confirmation if the active pointer changed since preview.
- [x] Implement scoped admin shell and native controls for the three stages,
  following all three paired references. Reuse Inter/assets/logout and official
  navigation; retain login/executive presentation. History is separate scope.
- [x] Run targeted synthetic file/unit/MySQL tests: success/warnings/blocking,
  input changes, duplicate actions, rollback, role denial/revocation, metadata,
  and legacy ETL/publication regressions affected by reader changes.
- [x] Browser via real app.py + synthetic admin/test DB on 1366×768,1440×900,
  982×776 DPR1.25; verify all three stages/functions, compare paired HTML,
  inspect font/overflow/sidebar; save screenshots. No mobile/full-suite audit.
- [x] Document behavior/limits, verify production/raw/dev.cmd fingerprints,
  clean temporary credentials and stop only owned testing processes.

Files: src/etl/excel_reader.py, src/etl/validate_active.py,
src/etl/active_candidate.py, src/database/active_candidates.py,
src/database/publication_checks.py, src/database/publications.py,
src/services/admin_upload.py, src/auth/admin_actions.py, src/ui/admin/layout.py,
assets/css/admin.css, pages/admin/upload.py, app.py, src/auth/ui.py,
targeted tests/scripts and docs/ADMIN_UPLOAD.md.

Existing gaps established from source: active reader only supports XLS;
loader always stores unknown position/generated report_name and has no
report-input metadata identity. Existing version columns already hold dates,
report name, export period, scope and lineage; extend services without DDL.
Historical upload is disabled in this UI until an equivalent validated
metadata/publication workflow is integrated, even though separate historical
CLI foundations exist. Transactions/mapping uploads are not this workflow.

Completed 28 October 2026. Six MySQL workflow integrations passed and were
retained on continuation; 48 affected regressions passed, plus five legacy CLI
tests and a real synthetic BIFF8/XLS parser test. Metadata lower DATE boundary
and actual validation-button role revocation were verified separately. No
full-project suite or six-integration rerun after their successful result.

Real app.py Chrome workflow completed with normal Argon2id login on dedicated
DB, including synthetic publication and idempotent repeat. Nine final stage/
viewport checks pass with local Inter, no page overflow; paired target HTML
captures saved. Scoped CSS fixes: eliminate sidebar double padding/gutter,
white card surfaces, native tab is role=tab DIV (not button), green selected
indicator, target title sizes/radii and right-aligned actions. Native uploader
and shared Inter are documented intentional differences from HTML.

Additional real browser checks: collapsed main x=0 with available opener,
reopened logo/menu visible; upload replacement invalidates preview; duplicate
source blocks load. Legacy XLS reads stored values without executing code;
XLSX formulas/VBA/external package content are rejected, not a malware scan.

Production 14-table digest and seven raw files unchanged. dev.cmd, connection,
login CSS and motion JS unchanged. Temporary credentials removed, synthetic
accounts disabled and owned port-8531 fixture stopped gracefully. User server
not stopped. See docs/ADMIN_UPLOAD.md and screenshots/admin-upload/{final,
visual-final,edges,integrity-final.json}. No pending required verification;
historical/transacted upload and full upload-history UI remain separate scope.
