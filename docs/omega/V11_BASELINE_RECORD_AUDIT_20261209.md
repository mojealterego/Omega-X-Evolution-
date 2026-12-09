# v11 — audit of the committed comparative benchmark record (2026-12-09)

## Scope

This is a structural and arithmetic audit of the committed baseline artifact, not a fresh benchmark campaign or a replacement for full RSI comparisons.

- Repository: `mojealterego/Omega-X-Evolution-`
- Branch: `main`
- Artifact: `docs/omega/comparative-benchmark-v11.json`
- Artifact Git blob: `1ed5fbdaeeeeba552715a0835a3602467279fa8a`
- Schema: `omega-benchmark-v1`

## Record-level checks

The retained artifact contains 5 tasks × 4 seeds × 3 strategies = 60 unique task/seed/strategy records. Every record has the declared 256 proposal attempts, one holdout evaluation, and a dataset digest shared by the three strategy arms for the same task and seed. All 60 workload keys are unique and complete.

| Strategy | Runs | Exact holdout matches | Mean holdout RMSE |
|---|---:|---:|---:|
| enumeration | 20 | 16 | 0.028375418452453772 |
| random | 20 | 9 | 0.1427489322594222 |
| evolution | 20 | 16 | 0.03434343852634901 |

Paired outcomes recomputed directly from the 20 task/seed records:

| Comparison | Wins for evolution | Ties | Losses for evolution |
|---|---:|---:|---:|
| evolution vs random | 8 | 12 | 0 |
| evolution vs enumeration | 0 | 18 | 2 |

The artifact explicitly records `external_systems_compared=[]`. It must not be presented as a full external RSI comparison or evidence of superiority to ShinkaEvolve, DGM, AlphaEvolve or OpenEvolve.

## Regression protection added

- Test file: `tests/test_v11_benchmark_record_contract.py`
- Git blob: `d3c5b43a173284c8bca21103f967b7a91b352259`
- Test cases: 3
- Coverage: unique/completely paired workload matrix; equal per-run attempt budget and single holdout evaluation; per-arm dataset digest consistency; exact-match and mean RMSE summary consistency; recomputed paired wins/ties/losses; explicit empty external-system comparison field.

These are committed test sources. They have **not** been executed in a complete current checkout in this session. The audit values above were recomputed from the fetched JSON record; they are not results of a new campaign.

## Acceptance

Record integrity audit: PASS for the stated JSON structural and arithmetic checks.
Fresh benchmark execution, the missing full named-system RSI comparisons, complete current-main source recovery and full repository regression remain separate v11 acceptance work. **v11 remains IN_PROGRESS.**
