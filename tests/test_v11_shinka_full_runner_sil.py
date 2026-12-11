"""Full Shinka AsyncRunner + ProgramDatabase SIL using local contracts only."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import pytest

import shinka.core.async_runner as async_runner_module
from shinka.core.async_runner import ShinkaEvolveRunner
from shinka.core.config import EvolutionConfig
from shinka.database import DatabaseConfig, ProgramDatabase
from shinka.launch import LocalJobConfig


PATCH_RESPONSE = """<NAME>score-increase</NAME>
<DESCRIPTION>Increase the deterministic fixture score from zero to one.</DESCRIPTION>
```python
# EVOLVE-BLOCK-START
def score():
    return 1.0
# EVOLVE-BLOCK-END
```
"""

INITIAL_PROGRAM = """# EVOLVE-BLOCK-START
def score():
    return 0.0
# EVOLVE-BLOCK-END
"""

EVALUATOR_PROGRAM = """from __future__ import annotations

import argparse
import json
import runpy
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--program_path", required=True)
parser.add_argument("--results_dir", required=True)
args = parser.parse_args()

namespace = runpy.run_path(args.program_path, run_name="shinka_v11_candidate")
score = float(namespace["score"]())
results = Path(args.results_dir)
results.mkdir(parents=True, exist_ok=True)
(results / "correct.json").write_text(
    json.dumps({"correct": score >= 0.0}),
    encoding="utf-8",
)
(results / "metrics.json").write_text(
    json.dumps({
        "combined_score": score,
        "public": {"score": score},
        "private": {},
        "text_feedback": "deterministic local evaluator",
    }),
    encoding="utf-8",
)
print(json.dumps({"score": score}))
"""


class _LocalLLMResponse:
    """Minimal response matching the fields consumed by Shinka's patch pipeline."""

    def __init__(self) -> None:
        self.content = PATCH_RESPONSE
        self.cost = 0.0
        self.model_name = "omega-v11-local-contract"
        self.kwargs: dict[str, Any] = {}
        self.new_msg_history: list[dict[str, str]] = []

    def to_dict(self) -> dict[str, Any]:
        return {
            "content": self.content,
            "cost": self.cost,
            "model_name": self.model_name,
            "kwargs": {},
        }


class _DeterministicLocalLLM:
    """Network-free provider adapter; the real Shinka prompt/parser path remains active."""

    def __init__(self) -> None:
        self.query_count = 0
        self.prompts: list[str] = []

    def get_kwargs(self, **kwargs: Any) -> dict[str, Any]:
        return {"model_name": "omega-v11-local-contract", "temperature": 0.0}

    async def query(self, *, msg: str, system_msg: str, **kwargs: Any) -> _LocalLLMResponse:
        if "return 0.0" not in msg:
            raise AssertionError("Shinka did not send the actual initial program to the model")
        self.query_count += 1
        self.prompts.append(msg)
        return _LocalLLMResponse()


@pytest.mark.v11_sil
def test_shinka_async_runner_executes_full_local_pipeline_and_persists_to_sqlite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise the real Shinka runner, process evaluator, sync DB and async DB."""
    monkeypatch.setenv("SHINKA_PRICING_MODE", "offline")
    monkeypatch.setenv("SHINKA_CACHE_DIR", str(tmp_path / "model-cache"))

    # Replace only the external identity/catalog check and LLM transport boundary.
    monkeypatch.setattr(
        async_runner_module,
        "_validate_evo_config_model_env_access",
        lambda _config: None,
    )
    clients: list[_DeterministicLocalLLM] = []

    def local_client_factory(*args: Any, **kwargs: Any) -> _DeterministicLocalLLM:
        client = _DeterministicLocalLLM()
        clients.append(client)
        return client

    monkeypatch.setattr(async_runner_module, "AsyncLLMClient", local_client_factory)

    results_dir = tmp_path / "shinka-v11-full-runner"
    evolution_config = EvolutionConfig(
        task_sys_msg="Apply the one requested deterministic improvement.",
        patch_types=["full"],
        patch_type_probs=[1.0],
        num_generations=2,
        max_patch_resamples=1,
        max_patch_attempts=1,
        job_type="local",
        language="python",
        llm_models=["omega-v11-local-contract"],
        llm_dynamic_selection=None,
        llm_kwargs={},
        meta_rec_interval=None,
        meta_llm_models=None,
        embedding_model="",
        init_program_path=None,
        results_dir=str(results_dir),
        enable_wandb_logging=False,
        max_novelty_attempts=1,
        novelty_llm_models=None,
        novelty_llm_kwargs={},
        use_text_feedback=False,
        max_api_costs=None,
        evolve_prompts=False,
    )
    job_config = LocalJobConfig(
        eval_program_path="evaluate.py",
        eval_verbose=False,
        time="00:00:20",
        python_executable=sys.executable,
    )
    database_config = DatabaseConfig(
        num_islands=1,
        archive_size=8,
        num_archive_inspirations=0,
        num_top_k_inspirations=0,
        migration_interval=50,
        migration_rate=0.0,
        island_elitism=True,
        enforce_island_separation=True,
        parent_selection_strategy="weighted",
    )

    runner = ShinkaEvolveRunner(
        evo_config=evolution_config,
        job_config=job_config,
        db_config=database_config,
        banner_style="minimal",
        verbose=False,
        max_evaluation_jobs=1,
        max_proposal_jobs=1,
        max_db_workers=1,
        init_program_str=INITIAL_PROGRAM,
        evaluate_str=EVALUATOR_PROGRAM,
    )

    # Make the infrastructure-simulation boundary executable, not implicit.
    assert runner.pricing_snapshot.source == "bundled"
    assert runner.scheduler.job_type == "local"
    assert runner.embedding_client is None
    assert runner.novelty_judge is None
    assert runner.meta_summarizer is None
    assert runner.prompt_llm is None
    assert runner.llm_selection is None

    try:
        asyncio.run(asyncio.wait_for(runner.run_async(), timeout=45.0))

        assert len(clients) == 1
        assert clients[0].query_count == 1
        assert len(clients[0].prompts) == 1

        assert runner.db is not None
        programs = runner.db.get_all_programs()
        assert len(programs) == 2

        initial = next(program for program in programs if program.generation == 0)
        evolved = next(program for program in programs if program.generation == 1)

        assert initial.correct == 1
        assert initial.combined_score == pytest.approx(0.0)
        assert evolved.correct == 1
        assert evolved.combined_score == pytest.approx(1.0)
        assert evolved.code == INITIAL_PROGRAM.replace("return 0.0", "return 1.0")
        assert evolved.parent_id == initial.id
        assert evolved.metadata["patch_name"] == "score-increase"
        assert evolved.metadata["patch_type"] == "full"

        best_dir = results_dir / "best"
        best_program = best_dir / "main.py"
        assert best_program.is_file()
        assert best_program.read_text(encoding="utf-8") == evolved.code

        sqlite_path = results_dir / "programs.sqlite"
        assert sqlite_path.is_file()
        assert runner.completed_generations == 2
        assert runner.total_proposals_generated == 1

        # Re-open the file-backed database through a fresh production instance.
        # This verifies committed SQLite persistence, not only the runner's cache.
        runner.db.close()
        runner.db = None
        reopened_db = ProgramDatabase(
            DatabaseConfig(db_path=str(sqlite_path), num_islands=1),
            embedding_model="",
        )
        try:
            reopened_programs = reopened_db.get_all_programs()
            assert len(reopened_programs) == 2
            reopened_initial = next(
                program for program in reopened_programs if program.generation == 0
            )
            reopened_evolved = next(
                program for program in reopened_programs if program.generation == 1
            )
            assert reopened_initial.correct == 1
            assert reopened_evolved.correct == 1
            assert reopened_evolved.parent_id == reopened_initial.id
            assert reopened_evolved.combined_score == pytest.approx(1.0)
            assert reopened_evolved.code == evolved.code
        finally:
            reopened_db.close()
    finally:
        if runner.db is not None:
            runner.db.close()
