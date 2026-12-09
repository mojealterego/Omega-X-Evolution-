"""Paired SQLite benchmark: previous Shinka N+1 parent sampling vs batched sampling.

Fixture models four islands, 90% correct and 50% archived within each island.
Timings are local microbenchmarks, not production throughput claims.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sqlite3
import time
import tracemalloc
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from shinka.database.parents import CombinedParentSelector, _eligible_parent, sample_with_powerlaw


def percentile(values: list[float], q: float) -> float:
    values = sorted(values)
    position = (len(values) - 1) * q
    lo = int(position)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (position - lo)


def make_db(total: int) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE programs(id TEXT PRIMARY KEY, correct INTEGER NOT NULL,
            island_idx INTEGER NOT NULL, generation INTEGER NOT NULL,
            combined_score REAL, children_count INTEGER NOT NULL, parent_id TEXT);
        CREATE TABLE archive(program_id TEXT PRIMARY KEY);
        CREATE INDEX idx_programs_island_idx ON programs(island_idx);
    """)
    programs, archived = [], []
    for i in range(total):
        island, within = i % 4, i // 4
        pid = f"p{i:08d}"
        programs.append((pid, int(within % 10 != 0), island, within % 100,
                         float(total - i), 0, None))
        if within % 20 < 10:
            archived.append((pid,))
    conn.executemany("INSERT INTO programs VALUES (?,?,?,?,?,?,?)", programs)
    conn.executemany("INSERT INTO archive VALUES (?)", archived)
    conn.execute("ANALYZE")
    conn.commit()
    return conn


def get_factory(conn: sqlite3.Connection):
    def get_program(pid: str):
        row = conn.execute("SELECT * FROM programs WHERE id=?", (pid,)).fetchone()
        return SimpleNamespace(**dict(row)) if row is not None else None
    return get_program


def previous_n_plus_one(conn: sqlite3.Connection, get_program, island: int):
    cur = conn.cursor()
    cur.execute("""SELECT a.program_id FROM archive a
        JOIN programs p ON a.program_id=p.id
        WHERE p.correct=1 AND p.island_idx=?""", (island,))
    candidates = []
    for row in cur.fetchall():
        program = get_program(row["program_id"])
        if _eligible_parent(cur, program, island):
            candidates.append(program)
    candidates.sort(key=lambda p: p.combined_score or 0.0, reverse=True)
    if not candidates:
        raise AssertionError("fixture has no eligible archive rows")
    parent = candidates[sample_with_powerlaw(candidates, alpha=1.0)]
    if not _eligible_parent(cur, parent, island):
        raise AssertionError("baseline selected an ineligible parent")
    return parent


def peak_kib(call) -> float:
    tracemalloc.start()
    try:
        call()
        return tracemalloc.get_traced_memory()[1] / 1024.0
    finally:
        tracemalloc.stop()


def run(total: int, repeats: int) -> dict:
    conn = make_db(total)
    get_program = get_factory(conn)
    config = SimpleNamespace(parent_selection_strategy="power_law", exploitation_ratio=.5,
        exploitation_alpha=1., parent_selection_lambda=1., num_beams=5)
    optimized = CombinedParentSelector(conn.cursor(), conn, config, get_program)
    counts = conn.execute("""SELECT
        SUM(CASE WHEN correct=1 AND island_idx=0 THEN 1 ELSE 0 END) AS correct_rows,
        SUM(CASE WHEN correct=1 AND island_idx=0 AND id IN
            (SELECT program_id FROM archive) THEN 1 ELSE 0 END) AS archived_correct_rows
        FROM programs""").fetchone()

    old = lambda: previous_n_plus_one(conn, get_program, 0)
    new = lambda: optimized.sample_parent(0)
    for _ in range(5):
        old()
        new()
    old_ms, new_ms = [], []
    for seed in range(repeats):
        np.random.seed(120000 + seed)
        start = time.perf_counter_ns()
        old_parent = old()
        old_ms.append((time.perf_counter_ns() - start) / 1e6)
        np.random.seed(120000 + seed)
        start = time.perf_counter_ns()
        new_parent = new()
        new_ms.append((time.perf_counter_ns() - start) / 1e6)
        if old_parent.id != new_parent.id:
            raise AssertionError(f"selected-parent mismatch at {total} rows / seed {seed}")

    np.random.seed(4242)
    old_peak = peak_kib(old)
    np.random.seed(4242)
    new_peak = peak_kib(new)

    def summary(values, peak):
        return {"p50_ms": round(percentile(values, .50), 3),
                "p95_ms": round(percentile(values, .95), 3),
                "p99_ms": round(percentile(values, .99), 3),
                "mean_ms": round(statistics.mean(values), 3),
                "python_peak_kib": round(peak, 1)}

    result = {
        "total_programs": total,
        "island_count": 4,
        "correct_rows_in_island_0": int(counts["correct_rows"]),
        "archived_correct_rows_in_island_0": int(counts["archived_correct_rows"]),
        "timed_samples": repeats,
        "selected_program_id_parity": True,
        "old_n_plus_one": summary(old_ms, old_peak),
        "new_batched": summary(new_ms, new_peak),
    }
    result["mean_latency_reduction_percent"] = round(
        (1 - result["new_batched"]["mean_ms"] / result["old_n_plus_one"]["mean_ms"]) * 100, 1)
    result["python_peak_reduction_percent"] = round(
        (1 - new_peak / old_peak) * 100, 1)
    conn.close()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, nargs="+", default=[1000, 10000, 50000, 100000])
    parser.add_argument("--repeats", type=int, default=30)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if any(n < 100 for n in args.rows) or not 5 <= args.repeats <= 500:
        parser.error("rows must be >=100 and repeats must be between 5 and 500")
    report = {"schema": "omega-v11-shinka-parent-selection-v1",
        "kind": "local deterministic SQLite microbenchmark; not production throughput",
        "python": "CPython 3.13.5", "numpy": np.__version__, "sqlite": sqlite3.sqlite_version,
        "cases": [run(n, args.repeats if n <= 50000 else max(12, args.repeats // 2))
                  for n in args.rows]}
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
