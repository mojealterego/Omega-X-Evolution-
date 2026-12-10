# v11 — OpenEvolve runtime integration SIL (2026-12-10)

## Scope

This increment adds a reproducible integration test around the pinned upstream OpenEvolve source tree. It does not modify any file under `third_party/openevolve/upstream/`.

## Source integrity

Repository: `mojealterego/Omega-X-Evolution-`  
Branch: `main`  
Source commit: `57db52931e9409f38226eba319e9667e5ab0899e`  
Root tree: `f7f30f931837bd5b2fd9a3660a782efdfb7ff2f3`  
Pinned upstream commit: `c888f9b4c8505d3694a1ca8907b5fcbeb1e1bdb7`

An independent recursive tree comparison against `third_party/openevolve/UPSTREAM.json` returned:

| Check | Result |
|---|---:|
| Manifest source files | 64 |
| Mirrored upstream source files | 64 |
| Exact Git blob SHA matches | 64/64 |
| Exact file-size matches | 64/64 |
| Missing/mismatched source entries | 0 |
| Upstream source bytes in manifest | 619,634 |

This verifies the pinned mirror's Git object identity and size metadata at the source commit.

## New runtime integration test

Added `tests/test_v11_openevolve_full_loop.py`, `tests/test_v11_openevolve_vendor_integrity.py`, and the `openevolve-v11` optional dependency extra.

The independent vendor-integrity test requires only Python's standard library plus pytest; the `openevolve-v11` extra now includes pytest so both test commands are reproducible after installing that extra. It checks manifest path safety, exact Git blob SHA-1 values, sizes, complete source-directory membership, aggregate byte count, and license identity. The runtime loop test is designed to execute the real upstream:
- `OpenEvolve` controller and one-iteration run lifecycle;
- prompt sampling and response parsing;
- `LLMEnsemble` through the upstream `init_client` model-factory contract;
- `ProcessParallelController` with an actual worker process;
- evaluator function loading and execution;
- `ProgramDatabase` admission, best-program tracking, and best-program persistence.

A top-level pickleable deterministic model factory returns a single valid SEARCH/REPLACE diff. The local evaluator executes the generated, test-owned Python candidate and scores its result. The expected measurable result is an improvement from `combined_score=0.0` to `combined_score=1.0`. No external model endpoint, credentials, Docker daemon, paid runner, or network call is required by this test.

Run in a prepared development environment:

```bash
python -m pip install -e ".[openevolve-v11]"
python -m pytest -q -o addopts='' -m v11_sil tests/test_v11_openevolve_vendor_integrity.py
python -m pytest -q -o addopts='' -m v11_sil tests/test_v11_openevolve_full_loop.py
```

## Verification boundary

The integration test was added but **was not executed in this session**. The available Python session does not have `openai` or `dacite`, and the local GDP execution gateway reports `node_selection_disabled`. Therefore the test's runtime result is **NOT RUN**, not PASS. The source-tree integrity check above is a completed PASS for its narrow scope.

The deterministic model is a provider-contract test double, not a reproduction of any external LLM's behavior. The test exercises the upstream process pool and evaluator, but its evaluator does not provide an OS/container security boundary. Do not use this fixture to run untrusted generated code. It makes no claim about external provider reliability, Docker isolation, throughput, or production service parity.

## v11 acceptance status

**v11 remains IN_PROGRESS.** This increment closes neither the complete repository regression nor the remaining full named-system RSI comparisons. Existing Shinka, AlphaEvolve, DGM, Optuna, and other component evidence retains only its previously documented scope. All later roadmap items remain WAIT.

## Additional adapter-path and final repository recheck

The upstream source contract was checked directly at the pinned OpenEvolve revision:

1. \`ProcessParallelController._serialize_config()\` converts each model dataclass with \`dataclasses.asdict()\`, preserving the top-level \`init_client\` callable in the serialized configuration.
2. \`_worker_init()\` reconstructs worker model configuration using \`LLMModelConfig(**model_dict)\`.
3. \`LLMEnsemble._create_model()\` checks \`model_cfg.init_client\` before provider-registry or OpenAI fallback and invokes that factory.

This confirms source-level compatibility of the deterministic local factory with the upstream worker initialization path. It is not a runtime execution result. The integration test also snapshots and restores the original SIGINT/SIGTERM handlers because the upstream controller installs run-specific handlers without restoring them itself.

Final source snapshot reviewed before this report update:
- \`main\` HEAD: \`7b5d120ab833c02ccc84400e98c8e55c70f3f849\`
- Root tree: \`3ee3bf5404d1f06554139061b0261f4cf3f5611c\`
- Branch inventory: \`main\` only.
- Recursive tree: 1,325 entries, not truncated; 282 Python test files; no \`.github/workflows/\` paths.
- Compared with the vendoring baseline \`57db52931e9409f38226eba319e9667e5ab0899e\`: 7 commits ahead, 0 behind, 5 changed paths, 0 deleted files.
- Current source tree independently confirms 64/64 pinned upstream files with exact Git blob SHA-1, byte size, blob type and \`100644\` mode; the Apache-2.0 LICENSE SHA and mode match the manifest.

Execution remains unavailable in this session: the GDP gateway currently reports zero connected execution nodes and \`routing_enforced=false\`; local network access to GitHub is denied. Therefore neither the new pytest tests nor the full 282-file repository suite were run. The two tests remain committed test sources, not executed evidence.

