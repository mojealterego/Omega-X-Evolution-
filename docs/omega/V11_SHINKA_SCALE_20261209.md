# v11 — Shinka selector scale hardening (2026-12-09)

## Scope and status

This is a continuation of the active v11 comparative-benchmark item. It improves the vendored Shinka power-law parent selector and adds deterministic regression coverage. It does not close v11 and does not authorize v12.

## Production change on main

- Commit: `108f2598322a31096b19279081f5ad37c0634027`
- File: `shinka/database/parents.py`
- Previous production blob: `cbe62908de975395ff0542ad90a3fecfd6e13fe3`
- New production blob: `6b046c1d6c11a16c9671a33852ecab8f5dd4aff0`

The previous power-law archive path materialized every archived Program through `get_program` and performed an additional authoritative-row lookup for every candidate. This was an avoidable N+1 query pattern. The revised path fetches candidate IDs and their authoritative eligibility/score fields in one query, sorts the metadata rows, materializes only the selected Program, compares it with the row snapshot, and rechecks the selected parent against live SQLite state. If the callback is stale or the row changed, the candidate is removed and the remaining eligible candidates are sampled again. The all-correct fallback uses the same bounded materialization path. The final selector gate remains authoritative.

The modified `PowerLawSamplingStrategy` source block is 4,696 ASCII bytes and independently hashes as Git blob `359ea7173e681a5521a1cf4cb71989e6ea9a752a` in both the committed production file and the local test copy. The complete production module was not byte-for-byte recovered into the local checkout; this scoped block comparison is not a full repository source-recovery claim.

## Regression tests committed

- `35cbf39ee7d96f5b4031ac174c6d3a459893d1bf` — `tests/test_v11_shinka_adversarial_sim.py`, blob `39e398d4919701b3b40699458b03011c9093f51d`.
  - 100 deterministic seeds × five strategies = 500 two-island schedules.
  - Adversarial callbacks lie about correctness and island identity; assertions inspect the authoritative SQLite row.
  - Five additional strategy-specific scenarios mutate a program's stored correctness between object load and eligibility check.
- `220cbff29c5492f7425f0d3794995d88c877ace4` — `tests/test_v11_shinka_parent_scale.py`, blob `1f15cb97e4da7cdaa0153353828bf664efb4b8ee`.
  - A 2,048-row archive confirms that normal selection materializes only one candidate.
  - Stale callback score data is rejected and the sampler retries another candidate.
  - A live database change after candidate load is caught by the final authoritative check.

## Executed local verification

Environment: CPython 3.13.5, pytest 9.0.2, NumPy 2.3.5, SQLite 3.46.1, Linux x86_64.

Command:

```bash
python -m pytest -ra -v \
  tests/test_v11_checkout.py \
  tests/test_v11_shinka_parent_integrity.py \
  tests/test_v11_shinka_adversarial_sim.py \
  tests/test_v11_shinka_parent_scale.py
python -m compileall -q omega_x_evolution shinka tests
```

Result: **541 passed, 1 warning, 0.92 s**; compileall completed successfully. The warning is the expected duplicate ZIP-entry warning in the negative archive-tampering test; the test itself passed.

This execution occurred in the available partial local test workspace, not a byte-identical complete checkout of current `main`. The two newly committed test files match their remote Git blobs exactly, and the changed production class block was separately matched by Git blob hash. No claim is made that the entire 273+ test-file repository regression ran.

## Deterministic SQLite scale measurement

Workload: in-memory SQLite, one island, all programs correct and archived, seeded NumPy sampler, five warm-up selections, then repeated single selections. Times exclude database construction. p50/p95/p99 are computed from per-selection `perf_counter_ns` observations. Peak memory is Python allocation traced for one separate sample; it does not include SQLite C allocations or process RSS.

| Archive rows | Timed samples | p50 ms | p95 ms | p99 ms | Mean ms | Python peak KiB |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 40 | 0.150 | 0.186 | 0.191 | 0.155 | 19.1 |
| 1,000 | 40 | 1.374 | 2.401 | 2.894 | 1.514 | 199.5 |
| 5,000 | 30 | 7.372 | 8.077 | 8.152 | 7.437 | 1,212.6 |
| 10,000 | 30 | 15.080 | 15.868 | 16.128 | 15.166 | 2,567.7 |

An exploratory pre-change run on the prior local working mirror recorded mean per-sample times of 0.796 / 14.197 / 40.797 / 83.300 ms for 100 / 1,000 / 5,000 / 10,000 rows. The comparison is diagnostic rather than a production benchmark: the baseline was a single local run and the complete module mirror was not byte-identical to the remote file. The repeated post-change measurements show the current testbed scale and tail latency, not production throughput.

The implementation still fetches and sorts the candidate metadata set, so work and memory grow with archive size. It removes per-candidate Program materialization and repeated validation lookups; it does not make selection O(1).

## Composite-index trade-off

A second experiment evaluated a composite `(island_idx, correct, combined_score DESC, id)` index against the existing `idx_programs_island_idx`. The query planner used the composite index as a covering index. In the complete in-memory selector, p50 improved from 4.554 to 3.876 ms at 10,000 rows (14.9%) and from 23.405 to 19.823 ms at 50,000 rows (15.3%). In a separate file-backed 100,000-row write fixture, creating and maintaining that index increased initial bulk-load time from 230.5 to 270.3 ms (+17.3%) and database size from 6.97 to 9.46 MiB (+35.7%). The index was **not** added: the measured read gain did not justify the default write/storage cost for this release. The selector continues to use the existing schema and indexes.


## Security and correctness boundaries

- Normal evolution still requires a currently correct parent in the requested island.
- The explicit fix mode remains allowed to choose an incorrect Program only from the requested island.
- Candidate object fields are checked against the database row snapshot and the selected object is rechecked against current SQLite state.
- The new schedule tests cover deterministic callback forgery and state changes before final qualification.
- A transaction-wide serialization/TOCTOU guarantee under concurrent production writers is not claimed. Full ProgramDatabase/AsyncRunner load, concurrent writer stress on the complete application database, and large persistent-database benchmarking remain open.
- No evaluator, holdout, scoring, or promotion policy was changed.

## Remaining v11 obligations

1. Recover and verify the complete current `main` source snapshot.
2. Run the complete repository regression in that exact checkout, reporting collection errors and excluded live/secret-dependent tests.
3. Complete the remaining named-system comparisons required by v11. Existing DGM, minimal AlphaEvolve, Shinka selector, OpenEvolve weighting ablation and Optuna results remain bounded evidence; they do not prove full production-system parity or superiority.
4. Re-run the final evidence replay against the completed source snapshot and bind all outputs to its commit/tree.

External audit, paid CI, and production deployment are not required acceptance prerequisites. Deterministic infrastructure simulation remains acceptable only for faithfully modeled infrastructure contracts; it does not replace source recovery, algorithmic compatibility, full regression, or required named-system comparisons.

**Acceptance state: v11 IN_PROGRESS.** No later roadmap item was started.
