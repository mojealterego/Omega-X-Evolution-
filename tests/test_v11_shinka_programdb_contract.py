"""Exercise the Shinka ProgramDatabase-to-parent-selector contract on real SQLite.

The test uses the production programs/archive column contract and the actual
CombinedParentSelector implementation. ProgramDatabase construction, island
selection and context selection are deterministic test collaborators.
"""
import json
import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from shinka.database.parents import CombinedParentSelector


STRATEGIES = ("best_of_n", "sequential", "weighted", "power_law", "beam_search")


def make_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE programs (
            id TEXT PRIMARY KEY, code TEXT NOT NULL DEFAULT '',
            language TEXT NOT NULL DEFAULT 'python', parent_id TEXT,
            archive_inspiration_ids TEXT, top_k_inspiration_ids TEXT,
            generation INTEGER NOT NULL, timestamp REAL NOT NULL, code_diff TEXT,
            combined_score REAL, public_metrics TEXT, private_metrics TEXT,
            text_feedback TEXT, complexity REAL, embedding TEXT,
            embedding_pca_2d TEXT, embedding_pca_3d TEXT,
            embedding_cluster_id INTEGER, correct BOOLEAN DEFAULT 0,
            children_count INTEGER NOT NULL DEFAULT 0, metadata TEXT,
            migration_history TEXT, island_idx INTEGER, system_prompt_id TEXT
        );
        CREATE INDEX idx_programs_generation ON programs(generation);
        CREATE INDEX idx_programs_island_idx ON programs(island_idx);
        CREATE TABLE archive (program_id TEXT PRIMARY KEY);
    """)
    return conn


def add_program(conn, pid, *, correct, island, generation, score, archived):
    values = (
        pid, "print(1)", "python", None, "[]", "[]", generation,
        float(generation), None, score, "{}", "{}", "", 0.0, "[]",
        "[]", "[]", None, int(correct), 0, "{}", "[]", island, None,
    )
    conn.execute(
        "INSERT INTO programs VALUES (" + ",".join("?" for _ in values) + ")",
        values,
    )
    if archived:
        conn.execute("INSERT INTO archive VALUES (?)", (pid,))


def get_program(conn, pid):
    row = conn.execute("SELECT * FROM programs WHERE id=?", (pid,)).fetchone()
    if row is None:
        return None
    data = dict(row)
    for key in (
        "public_metrics", "private_metrics", "metadata", "archive_inspiration_ids",
        "top_k_inspiration_ids", "embedding", "embedding_pca_2d",
        "embedding_pca_3d", "migration_history",
    ):
        raw = data.get(key)
        if raw:
            data[key] = json.loads(raw)
        elif key in ("public_metrics", "private_metrics", "metadata"):
            data[key] = {}
        else:
            data[key] = []
    return SimpleNamespace(**data)


class ProgramDatabaseSamplingContract:
    """Narrow test adapter for the ProgramDatabase.sample selector handoff."""

    def __init__(self, conn, strategy):
        self.conn = conn
        self.cursor = conn.cursor()
        self.config = SimpleNamespace(
            parent_selection_strategy=strategy,
            exploitation_ratio=0.5,
            exploitation_alpha=1.0,
            parent_selection_lambda=1.0,
            num_beams=3,
        )
        self.best_program_id = "good"
        self.beam_search_parent_id = "foreign"
        self.last_iteration = 0

    def sample(self, sampled_island=0):
        selector = CombinedParentSelector(
            cursor=self.cursor,
            conn=self.conn,
            config=self.config,
            get_program_func=lambda pid: get_program(self.conn, pid),
            best_program_id=self.best_program_id,
            beam_search_parent_id=self.beam_search_parent_id,
            last_iteration=self.last_iteration,
            update_metadata_func=None,
            get_best_program_func=lambda: get_program(self.conn, "foreign"),
        )
        return selector.sample_parent(island_idx=sampled_island)

    def sample_with_fix_mode(self, sampled_island=0):
        selector = CombinedParentSelector(
            cursor=self.cursor,
            conn=self.conn,
            config=self.config,
            get_program_func=lambda pid: get_program(self.conn, pid),
            best_program_id=self.best_program_id,
        )
        return selector.sample_parent_with_fix_mode(island_idx=sampled_island)


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_programdatabase_sample_handoff_never_crosses_island_or_correctness(strategy):
    conn = make_db()
    try:
        add_program(conn, "good", correct=True, island=0, generation=0, score=10.0, archived=True)
        add_program(conn, "foreign", correct=True, island=1, generation=8, score=1000.0, archived=True)
        add_program(conn, "incorrect", correct=False, island=0, generation=9, score=500.0, archived=True)
        adapter = ProgramDatabaseSamplingContract(conn, strategy)
        np.random.seed(1234)

        parent = adapter.sample(sampled_island=0)

        stored = conn.execute(
            "SELECT correct,island_idx FROM programs WHERE id=?", (parent.id,)
        ).fetchone()
        assert parent.id == "good"
        assert stored["correct"] == 1
        assert stored["island_idx"] == 0
    finally:
        conn.close()


def test_programdatabase_fix_mode_is_scoped_to_selected_island():
    conn = make_db()
    try:
        add_program(conn, "foreign-good", correct=True, island=1, generation=0, score=1000.0, archived=True)
        add_program(conn, "local-bad", correct=False, island=0, generation=9, score=50.0, archived=True)
        adapter = ProgramDatabaseSamplingContract(conn, "beam_search")
        np.random.seed(1234)

        parent, needs_fix = adapter.sample_with_fix_mode(sampled_island=0)

        assert parent.id == "local-bad"
        assert parent.correct == 0
        assert parent.island_idx == 0
        assert needs_fix is True
    finally:
        conn.close()
