"""Measure Shinka parent-index read gains vs file-backed write/storage cost.

Fixture: four islands, 90% correct and 50% archived within each island. The
optional covering index is (island_idx, correct, combined_score DESC, id).
This is a deterministic SQLite benchmark, not a production workload claim.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import statistics
import tempfile
import time
import tracemalloc
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from shinka.database.parents import CombinedParentSelector


def percentile(values: list[float], q: float) -> float:
    values = sorted(values)
    position = (len(values) - 1) * q
    lo = int(position)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (position - lo)


def ddl(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE programs(id TEXT PRIMARY KEY, correct INTEGER NOT NULL,
            island_idx INTEGER NOT NULL, generation INTEGER NOT NULL,
            combined_score REAL, children_count INTEGER NOT NULL, parent_id TEXT);
        CREATE TABLE archive(program_id TEXT PRIMARY KEY,
            FOREIGN KEY(program_id) REFERENCES programs(id) ON DELETE CASCADE);
        CREATE INDEX idx_programs_island_idx ON programs(island_idx);
    """)


def rows(total: int):
    programs, archived = [], []
    for i in range(total):
        island, within = i % 4, i // 4
        pid = f"p{i:08d}"
        programs.append((pid, int(within % 10 != 0), island, within % 100,
                         float(total - i), 0, None))
        if within % 20 < 10:
            archived.append((pid,))
    return programs, archived


def query_case(total: int, composite: bool, repeats: int) -> dict:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    ddl(conn)
    programs, archived = rows(total)
    conn.executemany("INSERT INTO programs VALUES (?,?,?,?,?,?,?)", programs)
    conn.executemany("INSERT INTO archive VALUES (?)", archived)
    if composite:
        conn.execute("CREATE INDEX idx_programs_parent_eligibility "
                     "ON programs(island_idx,correct,combined_score DESC,id)")
    conn.execute("ANALYZE")
    conn.commit()

    def get_program(pid: str):
        row = conn.execute("SELECT * FROM programs WHERE id=?", (pid,)).fetchone()
        return SimpleNamespace(**dict(row)) if row is not None else None

    config = SimpleNamespace(parent_selection_strategy="power_law", exploitation_ratio=.5,
        exploitation_alpha=1., parent_selection_lambda=1., num_beams=5)
    selector = CombinedParentSelector(conn.cursor(), conn, config, get_program)
    for _ in range(5):
        selector.sample_parent(0)
    timings = []
    for seed in range(repeats):
        np.random.seed(8000 + seed)
        start = time.perf_counter_ns()
        selector.sample_parent(0)
        timings.append((time.perf_counter_ns() - start) / 1e6)
    tracemalloc.start()
    try:
        selector.sample_parent(0)
        peak = tracemalloc.get_traced_memory()[1] / 1024.0
    finally:
        tracemalloc.stop()
    plan = [row[3] for row in conn.execute(
        "EXPLAIN QUERY PLAN SELECT p.id,p.correct,p.island_idx,p.combined_score "
        "FROM archive a JOIN programs p ON a.program_id=p.id "
        "WHERE p.correct=1 AND p.island_idx=?", (0,)
    ).fetchall()]
    result = {
        "rows": total,
        "composite_index": composite,
        "timed_samples": repeats,
        "p50_ms": round(percentile(timings, .50), 3),
        "p95_ms": round(percentile(timings, .95), 3),
        "p99_ms": round(percentile(timings, .99), 3),
        "mean_ms": round(statistics.mean(timings), 3),
        "python_peak_kib": round(peak, 1),
        "query_plan": plan,
    }
    conn.close()
    return result


def write_trial(total: int, composite: bool, trial: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="omega-v11-index-write-") as folder:
        path = os.path.join(folder, "db.sqlite")
        conn = sqlite3.connect(path)
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA synchronous=FULL")
        ddl(conn)
        if composite:
            conn.execute("CREATE INDEX idx_programs_parent_eligibility "
                         "ON programs(island_idx,correct,combined_score DESC,id)")
        programs, archived = rows(total)
        start = time.perf_counter_ns()
        conn.execute("BEGIN IMMEDIATE")
        conn.executemany("INSERT INTO programs VALUES (?,?,?,?,?,?,?)", programs)
        conn.executemany("INSERT INTO archive VALUES (?)", archived)
        conn.commit()
        elapsed = (time.perf_counter_ns() - start) / 1e6
        conn.close()
        return {"trial": trial, "insert_ms": round(elapsed, 3),
                "database_mib": round(os.path.getsize(path) / 1024 / 1024, 3)}


def write_case(total: int, composite: bool) -> dict:
    trials = [write_trial(total, composite, i) for i in range(3)]
    return {
        "rows": total,
        "composite_index": composite,
        "trials": trials,
        "median_insert_ms": round(statistics.median(x["insert_ms"] for x in trials), 3),
        "median_database_mib": round(statistics.median(x["database_mib"] for x in trials), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeats", type=int, default=30)
    args = parser.parse_args()
    if not 5 <= args.repeats <= 500:
        parser.error("repeats must be between 5 and 500")
    report = {
        "schema": "omega-v11-shinka-index-tradeoff-v1",
        "fixture": "four islands, 90% correct and 50% archived per island",
        "query_measurements": [query_case(n, composite, args.repeats)
            for composite in (False, True) for n in (1000, 10000, 50000, 100000)],
        "file_backed_write_measurements": [write_case(n, composite)
            for n in (10000, 100000) for composite in (False, True)],
        "write_settings": "journal_mode=DELETE, synchronous=FULL; one transaction",
    }
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
