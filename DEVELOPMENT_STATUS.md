# LedgerLens — Development Status

## Milestone 1: Extraction engine

### Implemented in this commit
- [x] Local Flask application shell
- [x] Shared Pydantic transaction model
- [x] Paytm and PhonePe PDF parser entry points
- [x] CSV parser with header detection and manual mapping
- [x] Provider detection with explicit unknown/ambiguous errors
- [x] Strict handling of dates without a reliable year
- [x] Row-level extraction issues
- [x] Classification safeguards for income, refunds, transfers and investments
- [x] Duplicate detection within and across imports in the current process
- [x] Validation report and minimal import preview
- [x] Upload size, extension, PDF signature and temporary-file controls
- [x] Anonymised unit and web tests added
- [x] README and Windows setup instructions

### Verification not yet performed
- [ ] Execute pytest in a clean Python environment
- [ ] Verify Paytm and PhonePe parsers against anonymised provider fixtures
- [ ] Validate multi-page parsing against representative statements
- [ ] Verify the November 2026 Paytm reference statement transaction-by-transaction
- [ ] Reconcile the printed summary and explain legitimate scope differences

### Known blockers
- No original Paytm reference statement or anonymised Paytm/PhonePe PDF fixture was available in the source repository at implementation time.
- PDF extraction is layout-sensitive and cannot be considered accepted until representative real exports are tested.
- Cross-import duplicate state is process-local until SQLite is introduced.

Do not mark Milestone 1 complete until verification is executed and extraction limitations are resolved or documented with evidence.
