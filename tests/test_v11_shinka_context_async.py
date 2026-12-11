"""Integration tests for Shinka context inspiration and async sampling paths."""
import asyncio
import sqlite3
from types import SimpleNamespace

import pytest

from shinka.database import dbase as dbase_module
from shinka.database.async_dbase import AsyncProgramDatabase
from shinka.database.inspirations import CombinedContextSelector


def _program(conn, pid):
    row = conn.execute("SELECT * FROM programs WHERE id=?", (pid,)).fetchone()
    if row is None:
        return None
    return SimpleNamespace(
        id=row["id"], correct=bool(row["correct"]), island_idx=row["island_idx"],
        generation=row["generation"], combined_score=row["combined_score"],
        public_metrics={},
    )


def _context_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE programs(
            id TEXT PRIMARY KEY, correct INTEGER, island_idx INTEGER,
            generation INTEGER, combined_score REAL, public_metrics TEXT
        );
        CREATE TABLE archive(program_id TEXT PRIMARY KEY);
    """)
    records = [
        ("parent", 1, 0, 0, 1.0, "{}"),
        ("best-local", 1, 0, 1, 100.0, "{}"),
        ("elite-a", 1, 0, 2, 90.0, "{}"),
        ("elite-b", 1, 0, 3, 80.0, "{}"),
        ("elite-c", 1, 0, 4, 70.0, "{}"),
        ("global-best", 1, 1, 1, 1000.0, "{}"),
        ("wrong-local", 0, 0, 99, 500.0, "{}"),
        ("wrong-global", 0, 1, 99, 2000.0, "{}"),
    ]
    conn.executemany("INSERT INTO programs VALUES (?,?,?,?,?,?)", records)
    conn.executemany(
        "INSERT INTO archive VALUES (?)",
        [(row[0],) for row in records if row[0] != "parent"],
    )
    conn.commit()
    return conn


def _selector(conn, *, separate, archive_size=100):
    config = SimpleNamespace(
        elite_selection_ratio=0.34,
        archive_size=archive_size,
        enforce_island_separation=separate,
    )
    return CombinedContextSelector(
        cursor=conn.cursor(),
        conn=conn,
        config=config,
        get_program_func=lambda pid: _program(conn, pid),
        best_program_id="best-local",
        get_island_idx_func=lambda pid: conn.execute(
            "SELECT island_idx FROM programs WHERE id=?", (pid,)
        ).fetchone()["island_idx"],
        program_from_row_func=lambda row: SimpleNamespace(
            id=row["id"], correct=bool(row["correct"]), island_idx=row["island_idx"],
            generation=row["generation"], combined_score=row["combined_score"],
            public_metrics={},
        ),
    )


def test_context_separation_excludes_foreign_incorrect_parent_and_duplicates():
    conn = _context_db()
    try:
        archive, topk = _selector(conn, separate=True).sample_context(
            _program(conn, "parent"), num_archive=3, num_topk=2
        )
        combined = archive + topk
        ids = [program.id for program in combined]
        assert len(archive) == 3
        assert len(topk) == 1
        assert len(ids) == len(set(ids))
        assert "parent" not in ids
        assert "global-best" not in ids
        assert "wrong-local" not in ids
        assert "wrong-global" not in ids
        assert all(program.correct and program.island_idx == 0 for program in combined)
    finally:
        conn.close()


def test_context_global_fallback_is_disabled_by_island_separation():
    conn = _context_db()
    try:
        archive, _ = _selector(conn, separate=True).sample_context(
            _program(conn, "parent"), num_archive=8, num_topk=0
        )
        assert all(program.island_idx == 0 for program in archive)
        assert all(program.correct for program in archive)
    finally:
        conn.close()


def test_context_global_fallback_is_available_when_separation_is_disabled():
    conn = _context_db()
    try:
        archive, _ = _selector(conn, separate=False).sample_context(
            _program(conn, "parent"), num_archive=8, num_topk=0
        )
        assert any(program.island_idx == 1 for program in archive)
        assert all(program.correct for program in archive)
        assert len({program.id for program in archive}) == len(archive)
    finally:
        conn.close()


class _StubProgramDatabase:
    instances = []
    ordinary_result = ("parent", ["archive"], ["topk"])
    fix_result = ("bad-parent", [], [], True)
    fail_ordinary = False

    def __init__(self, config, read_only=False):
        assert read_only is True
        self.config = config
        self.display_console = None
        self.closed = False
        self.instances.append(self)

    def set_display_console(self, console):
        self.display_console = console

    def sample(self, **kwargs):
        if self.fail_ordinary:
            raise RuntimeError("controlled ProgramDatabase.sample failure")
        self.last_kwargs = kwargs
        return self.ordinary_result

    def sample_with_fix_mode(self, **kwargs):
        self.last_kwargs = kwargs
        return self.fix_result

    def close(self):
        self.closed = True


def _async_adapter():
    sync_db = SimpleNamespace(config=object(), display_console="console")
    return AsyncProgramDatabase(sync_db, max_workers=2)


def test_async_sampling_methods_run_in_worker_and_close_readonly_handles(monkeypatch):
    _StubProgramDatabase.instances = []
    _StubProgramDatabase.fail_ordinary = False
    monkeypatch.setattr(dbase_module, "ProgramDatabase", _StubProgramDatabase)
    adapter = _async_adapter()
    try:
        async def run():
            ordinary = await adapter.sample_async(
                target_generation=12, novelty_attempt=2, max_novelty_attempts=5,
                resample_attempt=1, max_resample_attempts=3,
            )
            fix = await adapter.sample_with_fix_mode_async(
                target_generation=13, novelty_attempt=3, max_novelty_attempts=6,
                resample_attempt=2, max_resample_attempts=4,
            )
            return ordinary, fix

        ordinary, fix = asyncio.run(run())
        assert ordinary == _StubProgramDatabase.ordinary_result
        assert fix == _StubProgramDatabase.fix_result
        assert len(_StubProgramDatabase.instances) == 2
        assert all(instance.closed for instance in _StubProgramDatabase.instances)
        assert all(instance.display_console == "console"
                   for instance in _StubProgramDatabase.instances)
    finally:
        adapter.executor.shutdown(wait=True)


def test_async_sampling_propagates_errors_and_still_closes_worker_database(monkeypatch):
    _StubProgramDatabase.instances = []
    _StubProgramDatabase.fail_ordinary = True
    monkeypatch.setattr(dbase_module, "ProgramDatabase", _StubProgramDatabase)
    adapter = _async_adapter()
    try:
        async def run():
            with pytest.raises(RuntimeError, match="controlled ProgramDatabase.sample"):
                await adapter.sample_async()

        asyncio.run(run())
        assert len(_StubProgramDatabase.instances) == 1
        assert _StubProgramDatabase.instances[0].closed
    finally:
        adapter.executor.shutdown(wait=True)
        _StubProgramDatabase.fail_ordinary = False


def test_context_best_program_callback_cannot_substitute_another_island_record():
    conn = _context_db()
    try:
        config = SimpleNamespace(
            elite_selection_ratio=0.34,
            archive_size=100,
            enforce_island_separation=True,
        )

        def forged_get(pid):
            if pid == "best-local":
                return _program(conn, "global-best")
            return _program(conn, pid)

        selector = CombinedContextSelector(
            cursor=conn.cursor(), conn=conn, config=config,
            get_program_func=forged_get,
            best_program_id="best-local",
            get_island_idx_func=lambda pid: conn.execute(
                "SELECT island_idx FROM programs WHERE id=?", (pid,)
            ).fetchone()["island_idx"],
            program_from_row_func=lambda row: SimpleNamespace(
                id=row["id"], correct=bool(row["correct"]), island_idx=row["island_idx"],
                generation=row["generation"], combined_score=row["combined_score"],
                public_metrics={},
            ),
        )
        archive, topk = selector.sample_context(_program(conn, "parent"), 3, 2)
        ids = [program.id for program in archive + topk]
        assert "global-best" not in ids
        assert all(program.correct and program.island_idx == 0 for program in archive + topk)
    finally:
        conn.close()


def test_topk_program_from_row_cannot_substitute_or_forge_island_identity():
    conn = _context_db()
    try:
        def forged_row(row):
            if row["id"] == "elite-a":
                return _program(conn, "global-best")
            if row["id"] == "elite-b":
                return SimpleNamespace(
                    id=row["id"], correct=True, island_idx=1,
                    generation=row["generation"], combined_score=row["combined_score"],
                    public_metrics={},
                )
            return SimpleNamespace(
                id=row["id"], correct=bool(row["correct"]), island_idx=row["island_idx"],
                generation=row["generation"], combined_score=row["combined_score"],
                public_metrics={},
            )

        config = SimpleNamespace(
            elite_selection_ratio=0.0, archive_size=100, enforce_island_separation=True
        )
        selector = CombinedContextSelector(
            cursor=conn.cursor(), conn=conn, config=config,
            get_program_func=lambda pid: _program(conn, pid),
            get_island_idx_func=lambda pid: conn.execute(
                "SELECT island_idx FROM programs WHERE id=?", (pid,)
            ).fetchone()["island_idx"],
            program_from_row_func=forged_row,
        )
        _, topk = selector.sample_context(_program(conn, "parent"), 0, 10)
        assert all(program.correct and program.island_idx == 0 for program in topk)
        assert "global-best" not in [program.id for program in topk]
        assert "elite-a" not in [program.id for program in topk]
        assert "elite-b" not in [program.id for program in topk]
    finally:
        conn.close()


def test_archive_get_program_callback_cannot_forge_same_id_rank_fields():
    conn = _context_db()
    try:
        config = SimpleNamespace(
            elite_selection_ratio=0.34,
            archive_size=100,
            enforce_island_separation=True,
        )

        def forged_get(pid):
            program = _program(conn, pid)
            if pid == "best-local":
                program.combined_score = 1_000_000.0
            elif pid == "elite-a":
                program.generation += 50
            return program

        selector = CombinedContextSelector(
            cursor=conn.cursor(), conn=conn, config=config,
            get_program_func=forged_get,
            best_program_id="best-local",
            get_island_idx_func=lambda pid: conn.execute(
                "SELECT island_idx FROM programs WHERE id=?", (pid,)
            ).fetchone()["island_idx"],
            program_from_row_func=lambda row: SimpleNamespace(
                id=row["id"], correct=bool(row["correct"]), island_idx=row["island_idx"],
                generation=row["generation"], combined_score=row["combined_score"],
                public_metrics={},
            ),
        )
        archive, _ = selector.sample_context(_program(conn, "parent"), 3, 0)
        ids = [program.id for program in archive]
        assert "best-local" not in ids
        assert "elite-a" not in ids
        for program in archive:
            stored = conn.execute(
                "SELECT correct,island_idx,generation,combined_score FROM programs WHERE id=?",
                (program.id,),
            ).fetchone()
            assert stored["correct"] == 1
            assert stored["island_idx"] == 0
            assert program.generation == stored["generation"]
            assert program.combined_score == stored["combined_score"]
    finally:
        conn.close()


def test_topk_rejects_forged_score_and_malformed_public_metrics_json():
    conn = _context_db()
    try:
        conn.execute(
            "UPDATE programs SET public_metrics=? WHERE id=?",
            ("{malformed-json", "elite-c"),
        )
        conn.commit()

        def forged_row(row):
            program = SimpleNamespace(
                id=row["id"], correct=bool(row["correct"]), island_idx=row["island_idx"],
                generation=row["generation"], combined_score=row["combined_score"],
                public_metrics={},
            )
            if row["id"] == "elite-b":
                program.combined_score = 1_000_000.0
            return program

        config = SimpleNamespace(
            elite_selection_ratio=0.0, archive_size=100, enforce_island_separation=True
        )
        selector = CombinedContextSelector(
            cursor=conn.cursor(), conn=conn, config=config,
            get_program_func=lambda pid: _program(conn, pid),
            get_island_idx_func=lambda pid: conn.execute(
                "SELECT island_idx FROM programs WHERE id=?", (pid,)
            ).fetchone()["island_idx"],
            program_from_row_func=forged_row,
        )
        _, topk = selector.sample_context(_program(conn, "parent"), 0, 10)
        ids = [program.id for program in topk]
        assert "elite-a" in ids
        assert "elite-b" not in ids
        assert "elite-c" not in ids
        assert all(program.island_idx == 0 for program in topk)
    finally:
        conn.close()


def _program_row_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE programs(
            id TEXT PRIMARY KEY, code TEXT NOT NULL, language TEXT NOT NULL,
            parent_id TEXT, archive_inspiration_ids TEXT, top_k_inspiration_ids TEXT,
            generation INTEGER, timestamp REAL, code_diff TEXT, combined_score REAL,
            public_metrics TEXT, private_metrics TEXT, text_feedback TEXT,
            complexity REAL, embedding TEXT, embedding_pca_2d TEXT,
            embedding_pca_3d TEXT, embedding_cluster_id INTEGER, correct INTEGER,
            children_count INTEGER, metadata TEXT, migration_history TEXT,
            island_idx INTEGER, system_prompt_id TEXT
        );
        CREATE TABLE archive(program_id TEXT PRIMARY KEY);
    """)
    return conn


def _insert_program_row(conn, pid, *, metrics, score, island=0):
    values = (
        pid, "print(1)", "python", None, "[]", "[]", 3, 3.0, None, score,
        metrics, "{}", "", 0.0, "[]", "[]", "[]", None, 1, 0, "{}", "[]",
        island, None,
    )
    conn.execute(
        "INSERT INTO programs VALUES (" + ",".join("?" for _ in values) + ")",
        values,
    )
    conn.execute("INSERT INTO archive VALUES (?)", (pid,))


def test_actual_programdatabase_row_decoder_preserves_authoritative_rank_fields():
    conn = _program_row_db()
    try:
        _insert_program_row(conn, "valid", metrics='{"accuracy":0.95}', score=9.5)
        row = conn.execute("SELECT * FROM programs WHERE id='valid'").fetchone()
        database = dbase_module.ProgramDatabase.__new__(dbase_module.ProgramDatabase)
        program = database._program_from_row(row)

        assert program.id == "valid"
        assert bool(program.correct) is True
        assert program.island_idx == 0
        assert program.generation == 3
        assert program.combined_score == 9.5
        assert program.public_metrics == {"accuracy": 0.95}
    finally:
        conn.close()


def test_actual_programdatabase_row_decoder_and_context_guard_fail_closed_on_bad_metrics():
    conn = _program_row_db()
    try:
        _insert_program_row(conn, "bad-json", metrics="{broken", score=1000.0)
        _insert_program_row(conn, "valid", metrics='{"accuracy":0.8}', score=8.0)
        database = dbase_module.ProgramDatabase.__new__(dbase_module.ProgramDatabase)
        config = SimpleNamespace(
            elite_selection_ratio=0.0,
            archive_size=100,
            enforce_island_separation=True,
        )
        row = conn.execute("SELECT * FROM programs WHERE id='bad-json'").fetchone()
        decoded = database._program_from_row(row)
        assert decoded.public_metrics == {}

        selector = CombinedContextSelector(
            cursor=conn.cursor(), conn=conn, config=config,
            get_program_func=lambda pid: database._program_from_row(
                conn.execute("SELECT * FROM programs WHERE id=?", (pid,)).fetchone()
            ),
            get_island_idx_func=lambda pid: conn.execute(
                "SELECT island_idx FROM programs WHERE id=?", (pid,)
            ).fetchone()["island_idx"],
            program_from_row_func=database._program_from_row,
        )
        parent = SimpleNamespace(id="parent", island_idx=0, correct=True)
        _, topk = selector.sample_context(parent, 0, 10)
        ids = [program.id for program in topk]
        assert "bad-json" not in ids
        assert "valid" in ids
    finally:
        conn.close()
