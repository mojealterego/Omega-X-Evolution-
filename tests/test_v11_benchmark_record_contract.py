"""Validate the committed v11 comparison report without re-running its campaign.

These checks protect the published per-run record structure and paired summaries.
They do not claim new benchmark execution or external-system parity.
"""

import json
import math
from collections import Counter
from pathlib import Path


REPORT = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "omega"
    / "comparative-benchmark-v11.json"
)
STRATEGIES = {"enumeration", "random", "evolution"}


def _load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def _paired_outcomes(runs, left, right, tolerance=1e-12):
    wins = ties = losses = 0
    by_key = {(row["task"], row["seed"], row["strategy"]): row for row in runs}
    workloads = sorted({(row["task"], row["seed"]) for row in runs})
    for task, seed in workloads:
        left_score = by_key[(task, seed, left)]["holdout_rmse"]
        right_score = by_key[(task, seed, right)]["holdout_rmse"]
        if math.isclose(left_score, right_score, rel_tol=0.0, abs_tol=tolerance):
            ties += 1
        elif left_score < right_score:
            wins += 1
        else:
            losses += 1
    return wins, ties, losses


def test_v11_report_has_complete_unique_equal_budget_workload_matrix():
    report = _load_report()
    assert report["schema"] == "omega-benchmark-v1"
    assert set(report["seeds"]) == {81, 82, 83, 84}
    assert set(report["tasks"]) == {"sum", "product", "squares", "distance", "ratio"}
    assert report["proposal_budget_per_run"] == 256

    runs = report["runs"]
    expected = len(report["tasks"]) * len(report["seeds"]) * len(STRATEGIES)
    assert len(runs) == expected == 60

    counts = Counter(
        (row["task"], row["seed"], row["strategy"])
        for row in runs
    )
    assert len(counts) == expected
    assert set(counts.values()) == {1}

    for row in runs:
        assert row["strategy"] in STRATEGIES
        assert row["attempts"] == report["proposal_budget_per_run"]
        assert 0 <= row["valid_candidates"] <= row["unique_attempts"] <= row["attempts"]
        assert row["holdout_evaluations"] == 1

    for task in report["tasks"]:
        for seed in report["seeds"]:
            cohort = [
                row for row in runs
                if row["task"] == task and row["seed"] == seed
            ]
            assert {row["strategy"] for row in cohort} == STRATEGIES
            assert len({row["dataset_sha256"] for row in cohort}) == 1


def test_v11_report_summary_matches_raw_paired_run_records():
    report = _load_report()
    runs = report["runs"]
    expected = {
        "enumeration": (16, 0.028375418452453772),
        "random": (9, 0.1427489322594222),
        "evolution": (16, 0.03434343852634901),
    }

    for strategy, (matches, mean_rmse) in expected.items():
        selected = [row for row in runs if row["strategy"] == strategy]
        actual_matches = sum(
            bool(row["empirical_match"]) and row["holdout_rmse"] == 0.0
            for row in selected
        )
        actual_mean = sum(row["holdout_rmse"] for row in selected) / len(selected)
        assert actual_matches == matches
        assert math.isclose(actual_mean, mean_rmse, rel_tol=0.0, abs_tol=1e-12)

    assert _paired_outcomes(runs, "evolution", "random") == (8, 12, 0)
    assert _paired_outcomes(runs, "evolution", "enumeration") == (0, 18, 2)


def test_v11_baseline_does_not_claim_external_system_comparison():
    report = _load_report()
    assert report["external_systems_compared"] == []
