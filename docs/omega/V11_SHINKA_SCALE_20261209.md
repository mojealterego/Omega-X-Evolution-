# v11 — Shinka selector scale hardening (2026-12-09)

## Scope and status

This is a continuation of the active v11 comparative-benchmark item. It improves the vendored Shinka power-law parent selector and adds deterministic regression coverage. It does not close v11 and does not authorize v12.

## Production change on main

- Optimization commit: `108f2598322a31096b19279081f5ad37c0634027`
- Identity-hardening commit: `08fcf35b5ef6ee8ae549dabb6a071dc260cc0214`
- File: `shinka/database/parents.py`
- Pre-optimization blob: `cbe62908de975395ff0542ad90a3fecfd6e13fe3`
- Intermediate optimized blob: `6b046c1d6c11a16c9671a33852ecab8f5dd4aff0`
- Current production blob after expected-ID hardening: `7b847d3d57c0516035ef91efacf54af7bd68b5f9`

The previous power-law archive path materialized every archived Program through `get_program` and performed an additional authoritative-row lookup for every candidate. This was an avoidable N+1 query pattern. The revised path fetches candidate IDs and their authoritative eligibility/score fields in one query, sorts the metadata rows, materializes only the selected Program, compares it with the row snapshot, and rechecks the selected parent against live SQLite state. If the callback is stale or the row changed, the candidate is removed and the remaining eligible candidates are sampled again. The all-correct fallback uses the same bounded materialization path. The final selector gate remains authoritative.

The optimized `PowerLawSamplingStrategy` block before identity hardening had blob `359ea7173e681a5521a1cf4cb71989e6ea9a752a`. After expected-ID hardening, the final production block is `aa5065c5304fd1be19297f5a8fe7c9e1f3d67e2e`. The entire production module was not byte-for-byte recovered into the local checkout; the evidence is limited to the exact production blocks listed later in this report.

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
python -m pytest -q -o addopts='' \\
  tests/test_v11_checkout.py \\
  tests/test_v11_shinka_parent_integrity.py \\
  tests/test_v11_shinka_adversarial_sim.py \\
  tests/test_v11_shinka_parent_scale.py \\
  tests/test_v11_shinka_expected_identity.py \\
  tests/test_v11_shinka_programdb_contract.py \\
  tests/test_v11_shinka_programdb_exact_source.py \\
  tests/test_v11_shinka_context_async_source_replay.py
python -m compileall -q omega_x_evolution shinka tests
```

Final selected v11 suite after ProgramDatabase caller, context, async and row-decoder source-replay integration: **572 passed, 1 warning, 1.04 s**; compileall completed successfully. The suite includes checkout recovery, Shinka parent integrity, 500 seeded adversarial schedules, scale/race, expected-ID substitution, six ProgramDatabase SQLite-contract cases, eight exact-source ProgramDatabase method-replay cases, nine context/async source-derived replay cases and two exact `_program_from_row` replay cases. The only warning is the expected duplicate ZIP-entry warning in the negative archive-tampering test; the test itself passed.

This execution occurred in the available partial local test workspace, not a byte-identical complete checkout of current `main`. The final paired A/B and index measurements were re-run after expected-ID hardening (production module commit `08fcf35b5ef6ee8ae549dabb6a071dc260cc0214`); the retained JSON reflects this final code state.

The committed adversarial, scale and expected-identity test files were checked against their remote Git blobs. The helper and all six production blocks exercised by the tests (power-law, weighted, beam, best-of-N, sequential and CombinedParentSelector) were each matched by their Git blob hashes. The changed production class blocks were separately matched by Git blob hash. No claim is made that the entire 273+ test-file repository regression ran.

## Paired A/B SQLite scale benchmark

The primary comparison uses the pre-optimization Shinka power-law archive algorithm (load every archived Program through `get_program`, qualify it against SQLite, sort and sample) versus the current batched selector. The A/B harness is committed at [`scripts/benchmark_v11_shinka_parent_selection.py`](../../scripts/benchmark_v11_shinka_parent_selection.py); machine-readable results are retained in [`scale-benchmark.json`](evidence/v11-shinka-scale-20261209/scale-benchmark.json).

Workload: in-memory SQLite, four islands, exactly 90% correct and 50% archived within each island, sampling island 0. Each case has five warm-ups. Old and new arms receive the same NumPy seed for every pair; **every timed pair selected the same Program ID**. The timed-sample counts are 30 / 30 / 30 / 15. p50/p95/p99 use per-selection `perf_counter_ns`; Python allocation peak is measured separately for one sample with `tracemalloc`.

| Total programs | Correct in island 0 | Correct archived in island 0 | Samples | Old p50 / p95 / p99 ms | New p50 / p95 / p99 ms | Mean reduction |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 225 | 117 | 30 | 0.893 / 1.136 / 1.183 | 0.240 / 0.329 / 0.381 | 72.8% |
| 10,000 | 2,250 | 1,125 | 30 | 8.423 / 9.150 / 9.661 | 2.125 / 2.520 / 2.577 | 74.4% |
| 50,000 | 11,250 | 5,625 | 30 | 46.488 / 72.989 / 101.891 | 12.617 / 14.681 / 17.399 | 74.1% |
| 100,000 | 22,500 | 11,250 | 15 | 98.175 / 116.265 / 133.768 | 27.091 / 28.235 / 28.623 | 73.1% |

| Total programs | Old mean ms | New mean ms | Old Python peak KiB | New Python peak KiB | Memory reduction |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.939 | 0.255 | 102.0 | 22.4 | 78.0% |
| 10,000 | 8.549 | 2.188 | 952.7 | 225.8 | 76.3% |
| 50,000 | 50.263 | 13.009 | 4,873.1 | 1,387.1 | 71.5% |
| 100,000 | 101.013 | 27.143 | 9,825.4 | 2,917.6 | 70.3% |

The changed `PowerLawSamplingStrategy` block in this local comparison was separately checked to have the same Git blob as the committed production block (`359ea7173e681a5521a1cf4cb71989e6ea9a752a`). The **whole** local production module and the **whole** current repository checkout were not byte-identically recovered. The old arm is a test harness implementing the previous algorithm, not a second checked-out historical repository. SQLite C allocations and process RSS are not included. These are engineering microbenchmark results, not production throughput or fleet-wide performance claims.

## Composite-index read/write trade-off

A separate reproducible experiment compares the existing `idx_programs_island_idx` with an optional covering index `(island_idx, correct, combined_score DESC, id)`. Script: [`scripts/benchmark_v11_shinka_index_tradeoff.py`](../../scripts/benchmark_v11_shinka_index_tradeoff.py). Both query and write tests use the same four-island, 90%-correct, 50%-archived fixture. The query planner confirms the covering index is used when present.

| Programs | p50 without index ms | p50 with index ms | Read p50 gain |
|---:|---:|---:|---:|
| 1,000 | 0.238 | 0.199 | 16.4% |
| 10,000 | 2.070 | 1.838 | 11.2% |
| 50,000 | 11.540 | 9.587 | 16.9% |
| 100,000 | 25.463 | 20.339 | 20.1% |

The 100,000-row p99 was 68.440 ms without the index and 56.883 ms with it; high-tail variability remains visible in this testbed and is not hidden by reporting only the median.

File-backed inserts were measured across three trials, with `journal_mode=DELETE`, `synchronous=FULL`, and one explicit transaction:

| Programs | Median insert without / with index ms | DB size without / with index MiB | Insert overhead | Storage overhead |
|---:|---:|---:|---:|---:|
| 10,000 | 23.430 / 26.771 | 0.715 / 0.969 | 14.3% | 35.5% |
| 100,000 | 218.281 / 279.210 | 7.273 / 9.867 | 27.9% | 35.7% |

The compound index was **not added**. Its measured p50 read gain (about 11–20% in these fixtures) did not justify the repeated 14–28% insert cost and 35–36% storage increase. Production `ProgramDatabase` remains on its existing indexes. No schema migration was made.

## Expected-ID integrity hardening

A further review found that checking only `correct` and `island_idx` allowed a faulty callback to return a *different but otherwise valid* Program from the same island. The selector now accepts `expected_id` in the eligibility guard and checks the loaded object's ID against the ID selected from SQLite. This is applied to power-law candidates and fallbacks, weighted archive and fallback selections, cached best IDs, beam parent IDs, best-of-N and sequential query results, the combined selector's explicit fallback, and the selected incorrect record in FIX mode. The beam's `get_best_program_func` returns the intended object directly; it is checked against its own authoritative row because there is no separate selected ID argument to compare.

New tests: `tests/test_v11_shinka_expected_identity.py` — five strategy-specific same-island/correct object-substitution cases and one same-island FIX-mode substitution case. All six pass.

The relevant production blocks in the local test workspace match the current remote Git blobs individually:

| Production block | Git blob |
|---|---|
| `_eligible_parent` | `d71f6c5ef811b69680bed48eafb4398d88e7d9b0` |
| `PowerLawSamplingStrategy` | `aa5065c5304fd1be19297f5a8fe7c9e1f3d67e2e` |
| `WeightedSamplingStrategy` | `8e3ca8bb05b3c98a1c5f6d9ca8616f6c9b0fb527` |
| `BeamSearchSamplingStrategy` | `7a07ed5b2cd878cac4c9664e1a2f6c53264ffa1a` |
| `BestOfNSamplingStrategy` | `f44d3ba1f165d1f8152526a44524dc650fe548b3` |
| `SequentialSamplingStrategy` | `a71831ff60b5cbc15949b777a3154447141b8fca` |
| `CombinedParentSelector` | `c7353d30f187c9f975f374f27411e08f7851e4b3` |

The entire `parents.py` module was not restored into the local workspace byte-for-byte; the exact-byte claim is limited to the seven production blocks above and the tests were run in a partial checkout. The current remote module blob is `7b847d3d57c0516035ef91efacf54af7bd68b5f9`.

## ProgramDatabase caller integration

The production `shinka/database/dbase.py` blob on `main` is `a9fa19dbdb439a913dc7fd9f36918185084e0295`. Two exact source slices were retrieved from this blob, independently hashed as Git blobs, and executed in the local test workspace:

| ProgramDatabase method | Source lines | Exact method blob |
|---|---:|---|
| `ProgramDatabase.sample` | 1194–1307 | `ae4f94fdbac9d99bc954c4007a9e18f4d6df5671` |
| `ProgramDatabase.sample_with_fix_mode` | 1309–1512 | `affb19efa8e4375488273524dc7cb88356409e25` |

The exact source method bodies were compiled and executed from pinned text in `tests/test_v11_shinka_programdb_exact_source.py` (local file Git blob `fc55d2d3518ab84eda31031b14dd07e171b3fbca`). This exercised the actual ProgramDatabase-to-CombinedParentSelector handoff and FIX-mode path against in-memory SQLite. The real production `CombinedParentSelector` and all five strategies were used. ProgramDatabase construction, island manager/sampler and `CombinedContextSelector` were deterministic test collaborators; context sampling was stubbed to empty lists.

A re-runnable contract subset was committed to `tests/test_v11_shinka_programdb_contract.py` (blob `d92753ca9de5cd64159888c3a09f7e5a52f530d0`): five strategy cases ensure that a foreign-island and incorrect high-score record cannot be selected, and one FIX-mode case confirms an incorrect record is selected only from the requested island. This is a focused caller-contract integration, not a full ProgramDatabase lifecycle, `AsyncProgramDatabase`, or `AsyncRunner` execution.

Machine-readable evidence: [`programdb-contract.json`](evidence/v11-shinka-scale-20261209/programdb-contract.json). Local exact-source and contract execution is in addition to the previously recorded selector tests; neither is a full repository regression.

## Inspiration context and asynchronous database hardening

A review of the production Shinka context path identified a parallel trust-boundary issue: archive and Top-K queries constrained SQLite rows to correct programs, but object callbacks were not checked against the exact selected row. A stale or faulty callback could substitute a different valid-looking program, cross islands, or change fields used to rank Top-K inspirations.

Production fix in `shinka/database/inspirations.py`:

- Added `_eligible_inspiration`, which binds object ID, correctness and island to the selected SQLite row.
- Where available, it also compares generation, combined_score and decoded public_metrics with the authoritative row.
- Applies the guard to the cached best-program path, island elites, island random sampling, global random fallback and Top-K row materialization.
- Malformed public_metrics JSON fails closed for the candidate rather than aborting the entire sampling operation.
- Retains the existing rule that global fallback is unavailable when island separation is enforced.

Current production source on main: blob `169c18e3d8daf34067e3292cc39b406bd15ddff7` (16,564 bytes). The async wrapper source remains blob `b0092566d390e9ffdcfb29e64c6c6ee36f2b858c`.

A direct-import test file was committed for execution on a complete checkout: `tests/test_v11_shinka_context_async.py`, blob `2ecc9334999bce4a6257c6895ff570f65c00f59a`, eleven cases. It covers context uniqueness, island separation, controlled global fallback, read-only worker cleanup, async error propagation, callback substitution, forged identity/rank metadata, malformed JSON, and the production ProgramDatabase row decoder. These direct package imports were **not** executed in the current partial local checkout.

Instead, nine source-derived local replay tests compile and run reconstructed context-selector logic and source-derived async method bodies against in-memory SQLite and a deterministic read-only ProgramDatabase adapter. Harness file Git blob `1aaf6be33fc8adb42ca03720b63470df86beeafe`, SHA-256 `fd4f99eebe57549ac0bd1ee694860f1344ee6941af7f1fd75f3cf05e48f0f8c9`. The context implementation is derived from the current `inspirations.py` blob but is not byte-identical to the production module; these are source-derived simulations, not actual imports or full lifecycle runs.

Machine-readable evidence: [`context-async.json`](evidence/v11-shinka-scale-20261209/context-async.json). The combined 572-test local run and compileall result are recorded there with their explicit limitations.

The production `ProgramDatabase._program_from_row` body was also replayed from `shinka/database/dbase.py` lines 1021–1142 (source-file blob `a9fa19dbdb439a913dc7fd9f36918185084e0295`, method Git blob `ba957ebfbdbdeb1918c473240a0ae7d9f9d62314`). Two local tests use a SQLite Row, the exact source method body and a minimal Program dataclass adapter implementing the source `Program.from_dict` normalization contract. The harness is `tests/test_v11_shinka_programdb_decoder_source_replay.py`, blob `4bf9e0cbe266d5aeb71b76e1e01a177b5520a491`, SHA-256 `8f33df551de910947f721cbc3dfdf589f0f5e7ba804aa5e63db7aec37adaeb73`; result **2 passed**. It confirms the decoder returns JSON metrics in dictionary form and that malformed persisted metrics are rejected by the new SQLite-bound inspiration guard. It does not import the full ProgramDatabase class.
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
