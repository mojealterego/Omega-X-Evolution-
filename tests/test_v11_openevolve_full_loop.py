"""Deterministic software-in-the-loop coverage for the vendored OpenEvolve runtime.

Run after installing the `openevolve-v11` extra:
    python -m pytest -q -o addopts='' -m v11_sil tests/test_v11_openevolve_full_loop.py

The fake LLM is deliberately local and deterministic. OpenEvolve's real controller,
worker process pool, prompt sampler, evaluator, and ProgramDatabase remain in use.
"""
from __future__ import annotations

import asyncio
import runpy
import signal
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_ROOT = ROOT / "third_party" / "openevolve" / "upstream"
if str(UPSTREAM_ROOT) not in sys.path:
    sys.path.insert(0, str(UPSTREAM_ROOT))

# OpenEvolve is vendored as an unmodified source mirror, not installed by the
# root project's package finder. Its optional runtime dependencies are explicit.
pytest.importorskip("openai")
pytest.importorskip("dacite")
pytest.importorskip("yaml")

from openevolve.config import (  # noqa: E402
    Config,
    DatabaseConfig,
    EvaluatorConfig,
    LLMConfig,
    LLMModelConfig,
    PromptConfig,
)
from openevolve.controller import OpenEvolve  # noqa: E402
from openevolve.llm.base import LLMInterface  # noqa: E402


DIFF_RESPONSE = (
    "<<<<<<< SEARCH\n"
    "    return 0\n"
    "=======\n"
    "    return 1\n"
    ">>>>>>> REPLACE\n"
)


class DeterministicImprovementLLM(LLMInterface):
    """A network-free model that applies one known, fitness-improving diff."""

    def __init__(self) -> None:
        self.last_usage: dict[str, int] | None = None

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        return DIFF_RESPONSE

    async def generate_with_context(
        self,
        system_message: str,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> str:
        if not messages or not any("return 0" in item.get("content", "") for item in messages):
            raise AssertionError("OpenEvolve prompt did not contain the expected parent program")
        return DIFF_RESPONSE


def build_deterministic_llm(model_config: LLMModelConfig) -> LLMInterface:
    """Top-level, pickleable factory used by ProcessPoolExecutor workers."""
    return DeterministicImprovementLLM()


@pytest.mark.v11_sil
def test_vendored_openevolve_runs_real_process_loop_with_local_model(tmp_path: Path) -> None:
    """Run one complete iteration through OpenEvolve without a network provider."""
    initial_program = tmp_path / "initial.py"
    initial_program.write_text(
        "def score():\n"
        "    return 0\n",
        encoding="utf-8",
    )

    evaluation_file = tmp_path / "evaluation.py"
    evaluation_file.write_text(
        "import runpy\n"
        "\n"
        "def evaluate(program_path: str) -> dict[str, float]:\n"
        "    namespace = runpy.run_path(program_path, run_name='omega_v11_candidate')\n"
        "    return {'combined_score': float(namespace['score']())}\n",
        encoding="utf-8",
    )

    local_model = LLMModelConfig(
        name="omega-v11-deterministic-sil",
        weight=1.0,
        init_client=build_deterministic_llm,
    )
    config = Config(
        max_iterations=1,
        checkpoint_interval=100,
        random_seed=20261210,
        log_level="ERROR",
        llm=LLMConfig(models=[local_model]),
        prompt=PromptConfig(
            use_template_stochasticity=False,
            num_top_programs=1,
            num_diverse_programs=0,
            include_artifacts=False,
        ),
        database=DatabaseConfig(
            in_memory=True,
            population_size=8,
            archive_size=8,
            num_islands=1,
            feature_dimensions=[],
            random_seed=20261210,
        ),
        evaluator=EvaluatorConfig(
            timeout=10,
            max_retries=0,
            cascade_evaluation=False,
            parallel_evaluations=1,
            use_llm_feedback=False,
            enable_artifacts=False,
        ),
    )

    engine = OpenEvolve(
        initial_program_path=str(initial_program),
        evaluation_file=str(evaluation_file),
        config=config,
        output_dir=str(tmp_path / "openevolve-output"),
    )
    original_sigint = signal.getsignal(signal.SIGINT)
    original_sigterm = signal.getsignal(signal.SIGTERM)
    try:
        best = asyncio.run(engine.run(iterations=1))
        assert best is not None
        assert best.code == "def score():\n    return 1\n"
        assert best.metrics["combined_score"] == pytest.approx(1.0)
        assert best.parent_id is not None

        saved_best = tmp_path / "openevolve-output" / "best" / "best_program.py"
        assert saved_best.is_file()
        assert saved_best.read_text(encoding="utf-8") == best.code
    finally:
        signal.signal(signal.SIGINT, original_sigint)
        signal.signal(signal.SIGTERM, original_sigterm)
        engine.close()
