# v11 — full Shinka AsyncRunner and ProgramDatabase SIL (2026-12-11)

## Objective

Close the previously open Shinka full-runner gap. Earlier v11 work exercised exact source slices, selectors, parent qualification, context sampling, and SQLite lifecycle independently, but had not executed the complete ShinkaEvolveRunner proposal/evaluation/persistence pipeline with the real ProgramDatabase and AsyncProgramDatabase.

## Added deterministic end-to-end test

File: tests/test_v11_shinka_full_runner_sil.py.

The test instantiates the production ShinkaEvolveRunner with:
- actual ProgramDatabase backed by a temporary file-backed SQLite database;
- actual AsyncProgramDatabase and its persistent read-only sampling workers;
- actual PromptSampler, full-patch application, sampling, proposal coordinator, job monitor, and generation completion logic;
- actual LocalJobConfig / JobScheduler, launching the evaluator as a separate local process with a strict timeout;
- actual production persistence, best-program tracking, and best-directory export.

The fixture asserts the simulation boundaries at runtime: bundled/offline pricing source, local scheduler, no embedding client, no novelty judge, no meta summarizer, no prompt-evolution LLM, and no dynamic LLM selector.

The initial source has one mutable EVOLVE block and score 0. The deterministic model adapter returns one full rewrite with score 1. A local evaluator computes the score by importing only this test-owned candidate and writes the production correct.json / metrics.json result contract. The expected persisted lineage is exactly generation 0 -> generation 1, with the candidate's parent_id set to the initial program. The test asserts a single model request, two database programs, the expected scores and metadata, completion count, and best-program export. It then closes the writer connection and reopens the same SQLite file with a fresh production ProgramDatabase instance, verifying that both rows, parent lineage, score and candidate code survived a real database reopen.

Only external identity validation and the LLM transport/catalog network boundary are replaced. Pricing is explicitly offline. Embeddings, novelty provider, prompt evolution, W&B, and remote schedulers are disabled by configuration. The actual Shinka control flow, SQLite implementation, patch parser, evaluator process lifecycle and persistence remain enabled.

## Security and fidelity boundaries

The generated code is a fixed fixture owned by this test, not arbitrary provider output. Local subprocess execution is not an OS/container sandbox and must not be used for untrusted candidates. The test does not claim production LLM fidelity, Docker isolation, external provider reliability, or distributed scheduler parity.

## Verification status

The exact committed test source (Git blob `d6826bd048ecc615c4c55cfabf5519149552eacf`) was retrieved from `main` and passed a syntax-only `compile(source, filename, 'exec')` check in an isolated Python interpreter (252 source lines, current blob). This check does not import Shinka, resolve dependencies, launch a process, or exercise the runtime. The test itself was NOT RUN in this session.

A separate smoke check executed the same evaluator fixture in a real local Python subprocess (CPython 3.13.5). Result: exit code 0; `correct.json` parsed as `{"correct": true}`; `metrics.json` parsed as an object with `combined_score=1.0` and `public.score=1.0`. This validates only the evaluator-script/result-file contract. It does not instantiate Shinka's JobScheduler, AsyncProgramDatabase, or ShinkaEvolveRunner. The local interpreter does not have importable `shinka`, `openai`, or `dacite`, and the repository checkout is not mounted, so the complete runner test cannot be imported or executed here. The execution container has no checkout of this repository, DNS resolution for GitHub is unavailable, and the connected GDP gateway has no execution nodes. Syntax and runtime results must therefore not be reported as PASS.

Required local command on a complete checkout:

```bash
python -m pytest -q -o addopts='' -m v11_sil tests/test_v11_shinka_full_runner_sil.py
```

A passing run must be followed by the affected Shinka selector / ProgramDatabase / async lifecycle tests, then the complete repository regression against the exact final commit.

## v11 acceptance

v11 remains IN_PROGRESS. This test adds the missing full-runner integration path but does not close it until execution evidence exists. Complete repository regression and remaining full named-system comparisons also remain open. No v12 work is started.
