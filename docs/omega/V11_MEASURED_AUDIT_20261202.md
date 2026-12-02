# v11 — independent measured-data winner audit (2026-12-02)

Base main 89769c92c9b3c0743bff8a8241512c22fb0d23e5. Current v11 only. The previous checkout recovery mechanism is preserved; its source-tree verification was already committed at this base. Direct git ls-remote still returns 128, DNS failure. Attempt to retrieve the pinned codeload ZIP through the available download interface also failed; Library ZIP search did not return usable archives. The full Shinka runner (271525 B) and database (123082 B) are present in the remote tree, but their complete runtime was not executed. No paid CI or external deployment.

## Implemented and executed

Independent reference evaluator uses the seven-node arithmetic genome, not the existing Expression implementation. Reconstructs Iris/Diabetes raw-column digests, coordinate grouping, frozen split and complete manifest directly from scikit-learn 1.8.0. Validates all historical method records, seed/task ordering, evaluator work counters, holdout accounting, counterbalanced timing structure, canonical expressions and both RMSE values; DGM resolved fractions additionally recomputed at its original 0.05 threshold. Independently re-evaluates every winner; does not execute candidate source text. Historical trajectories, timing measurements and search optimality are NOT verified by this procedure. Trace/archive/proposal digests checked for syntax; a retained trusted report SHA256 binds bytes, not a signature. No release authorization. No new dataset split, training or tuning, no external system superiority claim.

## Results and evidence

| Historical campaign | Winner records independently rescored | Observations recalculated | Historical runs checked structurally | Historical training node count checked arithmetically |
|---|---:|---:|---:|---:|
| Optuna | 18 | 4968 | 36 | 4995648 |
| DGM SIL | 12 | 3312 | 24 | 1699908 |
| AlphaEvolve SIL | 18 | 4968 | 36 | 2549862 |
| Total | 48 | 13248 | 96 | 9245418 |

All winner training/holdout RMSE values and DGM accuracy values exactly matched. Independent arithmetic equivalent to 92736 AST node visits for these winner evaluations; no claim that the historical 9245418 nodes were executed again. Historical budgets equal within each matched task. Different cohorts and ranking objectives prevent a pooled cross-system comparison.

CPython 3.13.5, scikit-learn 1.8.0, pytest 9.0.2. Isolated local workspace contains the new verifier, tests and three byte-identical historical reports; report Git blob IDs verified against the pinned remote tree: native a1668460a32fe65573df580560a961024c2111b9, DGM dd353b1cbcdb776f0368572c022bf6b2226b9e61, AlphaEvolve 2b8b347a9721b828ec283b92894f853e8407911e. No reconstructed engine slice needed: independent direct arithmetic and dataset implementation. Code blob c5a3f2aefa147ac1d6c5fa257781e7a1a0ddd676 SHA256 7582e4ba6bad7343c4ecc27f3aa97a061eb9bf2dec1f56f461a9bba3cf5c1dd1; test blob 756f5670291ee703a36779a057fe68e42a65c616 SHA256 5b7f7e9650600fc072584afb02e8d34f9507ce4e22a32d84a7a0dacfc9a2cc8e. Test IDs = pytest node IDs. RED python -m pytest -q tests/test_v11_measured_audit.py: collection error (module missing), [log](evidence/v11-measured-audit-20261202/red.log) SHA256 f0603d209919a3a32bc5cb4187d1c2328c5d1526ee6898b4fe8ecf5da1659bfb. GREEN same command: 19 passed in 1.35s, exit 0, [log](evidence/v11-measured-audit-20261202/green.log) SHA256 9885619ba41d51206a99a5da5ef5eb318f1e57c2618c30133d49468e489837a6. Compileall of isolated module/tests exit 0. Negative tests reject changed RMSE, accuracy, genome, expression, budget, split, holdout, timing order, missing/duplicate pair, release flag, malformed trace, seed, boolean-as-integer, upstream commit, duplicate JSON keys, NaN, oversized decompression and invalid pin. [Actual audit result](evidence/v11-measured-audit-20261202/measured-audit.json) SHA256 3bcbc56abd2f7edfb48441c76b9fac4adf7d0438bce734a265c62d34082c6287. 

Reproduce on complete checkout with benchmark-v11 extra: python -m pytest -q tests/test_v11_measured_audit.py ; CLI python -m omega_x_evolution.v11_measured_audit PATH --sha256 PIN. Pins in tests and result JSON. Scope independent winner audit PASS. Full source recovery/regression and remaining full-system comparisons not executed; v11 IN_PROGRESS, all later stages WAIT.
