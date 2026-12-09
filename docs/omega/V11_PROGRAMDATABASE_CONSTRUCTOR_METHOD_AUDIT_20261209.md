# v11 — ProgramDatabase constructor and lifecycle method audit (2026-12-09)

## Scope

Continuation of the active v11 comparative-benchmark acceptance item, prompted by the skipped ProgramDatabase constructor/method analysis. This is a source-level audit of the current `main` blob, not an executed integration test and not v11 closure.

- Repository: `mojealterego/Omega-X-Evolution-`
- Branch: `main`
- Audited source: `shinka/database/dbase.py`
- Source blob at audit time: `a9fa19dbdb439a913dc7fd9f36918185084e0295`
- Audited source: 3,177 lines; `ProgramDatabase` constructor at 276–378.

## Constructor and lifecycle trace

1. Constructor initializes connection/state, resolves configured path, and chooses persistent or in-memory SQLite. Writable startup performs a zero-byte DB + WAL/SHM cleanup check, creates parent directories, opens SQLite with a 60-second timeout, sets row factory/cursor, creates schema and runs migrations, loads persisted metadata, creates the combined island manager and configured sampler, then counts rows.
2. Read-only startup requires the file to exist and opens SQLite with `mode=ro`; it skips schema creation and the write-side metadata initialization branches. A valid read-only fixture therefore must already contain the complete expected tables and compatible schema. Missing-table and legacy-schema behavior remains an explicit test requirement.
3. `_create_tables` configures WAL, busy timeout, checkpoint, synchronous/cache/temp/foreign-key pragmas; creates the program/archive/metadata/event tables and indexes; commits; then calls migrations.
4. `_run_migrations` uses four individually guarded migration groups. SQLite errors are logged and swallowed for compatibility. This makes post-migration schema verification essential; absence of an exception alone is not proof of a usable schema.
5. `add` rejects read-only use and missing connections, assigns an island, computes/falls back complexity, normalizes embedding and JSON fields, inserts program plus parent child-count update in one transaction, rolls back on failure, updates generation metadata, and optionally defers archive/best/island/embedding maintenance.
6. Deferred maintenance replays archive/best updates, island copies/migration scheduling/stagnation checks, annotates completion timings, and optionally recomputes embeddings. Failure/retry idempotency across partial maintenance is not established by this static read.
7. `_program_from_row` tolerates malformed JSON by replacing affected fields with empty defaults, normalizes nullable feedback and archive state, then delegates to `Program.from_dict`. The current row-decoder evidence is bounded and does not cover every malformed field or missing-column shape.
8. `get` and ancestry methods depend on the shared row decoder. `close` closes the connection but does not clear references or expose a context-manager contract in the inspected source.

## Risk register — requires executable confirmation

| ID | Boundary / scenario | Required verification |
|---|---|---|
| PDB-C01 | Read-only open of a valid current schema | Open, read, and verify no writes/PRAGMA mutation |
| PDB-C02 | Read-only open of missing/legacy metadata tables | Stable typed failure; no implicit schema mutation |
| PDB-C03 | Empty DB with stale WAL/SHM sidecars | Recovery branch behavior, file ownership and concurrent-open safety |
| PDB-C04 | Migration statement fails midway | Re-open and verify actual schema/version; ensure no false success |
| PDB-C05 | `add` duplicate ID or invalid parent FK | Atomic rollback includes parent child-count; DB and in-memory state remain coherent |
| PDB-C06 | Deferred maintenance fails and is replayed | Idempotent archive/best/copy effects and completion metadata |
| PDB-C07 | Close/reopen and repeated close | Deterministic lifecycle, surfaced closed-connection errors |
| PDB-C08 | Corrupt/NULL JSON across every decoded column | Decoder returns documented defaults without hiding required-field corruption |
| PDB-C09 | Concurrent writers / retry decorator | Bounded retries, no duplicate event/program effects, no lock starvation |
| PDB-C10 | Constructor factory failure after connection succeeds | Connection is closed or safely recoverable; no leaked handle |

## Evidence boundary and next acceptance action

This audit is based on the retrieved source blob and line-level control flow only. No constructor, migration, write, rollback, retry, deferred-maintenance, or concurrent-writer test was executed in a complete current checkout. These rows are **OPEN**, not PASS. Do not convert source inspection or simulated collaborator tests into production-lifecycle parity.

Next: recover the current `main` snapshot, implement the constructor/lifecycle regression matrix against the real `ProgramDatabase` and SQLite, run it plus the previously recorded v11 focused suite, capture logs tied to the final commit/tree, and continue the remaining named-system comparative execution. External/paid infrastructure remains unnecessary; faithful local fault and concurrency simulations are acceptable when explicitly scoped.

## 2026-12-09 follow-up — migration defect and regression tests

A concrete backward-compatibility defect was found in `ProgramDatabase._create_tables`: `idx_programs_system_prompt_id` was created before migration 2 added `system_prompt_id`. On a legacy table without that column, index creation raised `sqlite3.OperationalError` before the migration code could run.

Correction committed on `main`:
- Commit: `7065cac0cca222f322e99789e38b8f6d0d63a63a`
- File: `shinka/database/dbase.py`
- New production blob: `04c0ed99c558e030200fefd538180c60e187039d`
- Change: defer the dependent index until after `_run_migrations`, then commit the index.

New regression suite committed:
- Commit: `7637d133826f69c9533469ae02ec93dde3a89f5b`
- Follow-up commit adding real sync/async sampling cases: `741b87f9c362c237ec4c00a1b91e753cc976b59a`
- File: `tests/test_v11_programdatabase_lifecycle.py`
- Current test blob: `47dc92008d1d8ab0aedb5614b56d0bc71888da31`
- Seven cases cover legacy schema migration and preserved data, duplicate-insert rollback and parent child-count, read-only reads/write rejection, missing read-only database, repeated close, actual synchronous parent/context sampling, and actual asynchronous sampling via a persistent read-only worker connection.

Bounded local SQL simulation: the legacy schema migration order and duplicate-insert transaction rollback both passed using SQLite directly. This checks the relevant SQLite operations, but does **not** execute the repository's `ProgramDatabase` implementation.

Execution boundary: the seven new pytest cases have not yet been run against the complete current checkout. The current environment has no `shinka` checkout/import and cannot resolve or connect to GitHub; the GDP local executor is not authenticated. Therefore the production fix and test sources are verified as committed Git objects, but PDB-C01–PDB-C10 remain open pending execution of these tests and the remaining read-only, migration-failure, fault-injection, and concurrent-writer cases in a complete checkout. v11 remains IN_PROGRESS.



## 2026-12-09 follow-up — fail-closed handling of WAL/SHM sidecars

A second data-integrity defect was found in both Shinka database constructors. When the main SQLite file existed but had size zero while `-wal` or `-shm` remained, both constructors automatically unlinked those sidecars and then opened/created the database. That behavior could discard the remaining recovery material and allow a fresh empty schema to hide the failure.

Both constructors now fail closed before opening the database and preserve all files:
- `shinka/database/dbase.py`: commit `f5916307602e41a6cca2fc7fa0b5555a80123268`, blob `3479474596768bd13ad82a03ae843f607d6fbe3c`.
- `shinka/database/prompt_dbase.py`: commit `9f904996d36587a1964c12679c2fb8d14bf8328a`, blob `92caaa35af37c182e7e146e206fbb0385388c9e2`.
- Behavior: raise `sqlite3.DatabaseError` on an empty main file with either sidecar present; do not unlink WAL/SHM and do not silently initialize a fresh database.

Regression cases were added for both constructors in `tests/test_v11_programdatabase_lifecycle.py`:
- Abruptly terminate a child process after a committed WAL transaction with automatic checkpointing disabled.
- Preserve the resulting WAL/SHM sidecars, truncate the main file to simulate an interrupted/corrupt main-file write, then assert the constructor fails closed and leaves the sidecar bytes unchanged.
- Test file commit `dcd8b009179b25dfad5473397901cca27758de4f`; import correction commit `41820b46d4dec5190b7ca8a5945c226ab6bc5be3`; current test blob `93497226805b14b35d230c8bd18f8e44ff0eb1d7`.

A local SQLite fault simulation used an actual child-process exit with an uncheckpointed WAL: the resulting files were 0-byte main DB after explicit truncation, 20,632-byte WAL and 32,768-byte SHM. The exact fail-closed precondition preserved both sidecar byte sequences (PASS). A regular SQLite open could not reconstruct the truncated main database and reported `OperationalError`, which is why the safe behavior is to stop and retain evidence rather than claim automatic recovery.

The two new pytest constructor cases remain unexecuted against a complete current checkout. The SQL fault simulation is not a substitute for those tests. PDB-C03 implementation is corrected, but its integration acceptance remains OPEN until pytest runs against the real `ProgramDatabase` and `SystemPromptDatabase` classes. PDB-C01–C10 and v11 remain IN_PROGRESS.
