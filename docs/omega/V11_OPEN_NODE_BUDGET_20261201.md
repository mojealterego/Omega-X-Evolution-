# v11 — OpenEvolve weighted-selection ablation and deterministic node budget (2026-12-01)

Base main 8f20a3f25ee2ef27e5ce380ef86e882b8bac983a. Scope: current v11 comparison only. No later roadmap item started. Upstream OpenEvolve commit c888f9b4c8505d3694a1ca8907b5fcbeb1e1bdb7, database.py blob 2c34b0754828e3a80f2d50023d6e0c7766e3e9d8, lines 1681–1737. Adapt the positive-fitness branch of ProgramDatabase._sample_from_island_weighted to the same top-12 pool as the OMEGA arm, preserving epsilon 0.001, normalization and weighted random choices. Combined score mapping 1/(1+RMSE) is an experimental choice. RNG is local. This is a selector ablation, NOT the full OpenEvolve database, island migration, LLM pipeline or AlphaEvolve. Original Apache-2.0 LICENSE preserved byte-for-byte in third_party/openevolve/LICENSE. [Pinned source](https://github.com/algorithmicsuperintelligence/openevolve/blob/c888f9b4c8505d3694a1ca8907b5fcbeb1e1bdb7/openevolve/database.py#L1681-L1737).

Four new synthetic tasks: cubic, rational, interaction and smooth-distance, seeds 20261204–20261207. The same grammar, startup, mutation and fixed RMSE objective are used in each arm. No holdout feedback into training, one final holdout evaluation. Both arms have 256 proposal attempts and a strict 25000 charged AST node limit per run. Charge full Expression.count * training row count for every admitted candidate before evaluation, including candidates that subsequently fail numerically. Duplicates and invalid ASTs consume attempts, not node units. Stop at first valid proposal that cannot fit remaining node budget. Charged nodes are a deterministic upper bound on interpreter node visits, NOT exact operations, FLOPs, equal CPU time, or total cost. No paid API or external actuation.

## Evidence

CPython 3.13.5, pytest 9.0.2, Linux 6.18.64 x86_64. git ls-remote exit 128 (DNS github.com). Exact local discovery.py blob d02b8cbdd17932e5d14c6e7265f0a7c8c0f339e9 and __init__.py 2912b656166f79fe631e6ab48f167429cad6ccea, reconstructed Expression/BIN/FUN slice ecfd862dc9f05ab6bc5a2af2ca4fe7ec5fbf02ad from engine.py blob 2263289332d78e835c85689daec8b1299c7027c9. All locally confirmed by git hash-object. Not a complete repository checkout. Source Git d9a553cf6b61aa7002533b47245760b111fa8ddd SHA256 1611d479f2819c6055eb4139218cfe571432e31eea977080f6a4393c891d512f. Tests Git 5a8cd43f30587189434c8368296e2a4ec2ce9545 SHA256 0d94dcf1c6454b2ff4750428d321a07e9feb6b823ab0bfd9501c38db3a07c59a.

- RED: python -m pytest -q tests, missing module, collection error; log SHA256 0e242f197cabd6559f5db185cc70de031041a16ea1cd06152385b59c07b2caaa.
- GREEN: python -m pytest -q tests, 11 passed in 0.14s; test IDs = pytest node IDs. Log SHA256 cb2be8180174791d3fd926cf068fccdf0bb2b82020cd65d52212cf7a17d10321. Tests cover selector distribution, holdout isolation, node cap, deterministic replay, counterbalanced ordering and invalid inputs.
- python -m compileall -q omega_x_evolution tests completed.
- python -m omega_x_evolution.v11_open_benchmark twice; 16 paired workloads × 4 runs ABBA/BAAB = 64 runs per campaign, 128 total, 15480 total attempted proposals. Identical manifests and all deterministic results across both campaigns, timings separately measured. Manifest SHA256 e4a12597de2014db6b5caa0607689e9e2df5d5f52b7d8f3a3d8e739b2410439b.
- [Raw report](evidence/v11-open-20261201/report.json.gz), 5876 B, SHA256 8f2fb745915839e5612ff240159f0569ead1f18f5918751060f78a367c23c4de, includes first complete campaign and second raw timing arrays (quality replay identical). Original uncompressed first and second SHA256 db92b66ed96fe53d6ca1ba86681605dd6a1dd1add5377c420db61a5a3e413344 and f110a24d8d15d4ad35c245cfa3d8130c39c5ec09c9da3a751699f67be3ede0bd.

| Metric, 16 distinct workloads per arm | OMEGA | OpenEvolve weighting |
|---|---:|---:|
| Mean holdout RMSE | 0.11675510153812414 | 0.12677395249821202 |
| Charged nodes (cap 400000) | 396576 | 395584 |
| Actual training calls | 57513 | 55990 |
| Attempted proposals | 1976 | 1894 |
| Stops due to node budget | 16 | 16 |
| Median CPU first campaign (ms) | 11.4099715 | 11.3550505 |
| Median CPU second campaign (ms) | 11.3267475 | 11.176779 |

OMEGA: 4 wins, 8 ties, 4 losses, tolerance 1e-12. Neither statistical significance nor full-system superiority established. Synthetic tasks are new relative to earlier campaigns but not independently sourced datasets. The full repo regression and external-system comparisons remain unexecuted. No promotion or modification of evaluator. v11 remains the single IN_PROGRESS item; keep later items WAIT.
