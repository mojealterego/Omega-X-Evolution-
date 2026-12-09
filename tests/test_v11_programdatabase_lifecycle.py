"""Regression coverage for Shinka ProgramDatabase startup and SQLite lifecycle."""

import sqlite3

import pytest

from shinka.database import DatabaseConfig, Program, ProgramDatabase


def _open_database(path, *, read_only=False):
    return ProgramDatabase(
        config=DatabaseConfig(db_path=str(path), num_islands=1),
        embedding_model="",
        read_only=read_only,
    )


def _program(program_id, *, generation=0, parent_id=None):
    return Program(
        id=program_id,
        code="def evolve():\n    return 1\n",
        parent_id=parent_id,
        correct=True,
        combined_score=float(generation + 1),
        generation=generation,
        complexity=1.0,
        embedding=[],
    )


def _create_legacy_schema_without_prompt_columns(path):
    """Create the pre-migration table shape used by older Shinka databases."""
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            """
            CREATE TABLE programs (
                id TEXT PRIMARY KEY,
                code TEXT NOT NULL,
                language TEXT NOT NULL,
                parent_id TEXT,
                archive_inspiration_ids TEXT,
                top_k_inspiration_ids TEXT,
                generation INTEGER NOT NULL,
                timestamp REAL NOT NULL,
                code_diff TEXT,
                combined_score REAL,
                public_metrics TEXT,
                private_metrics TEXT,
                complexity REAL,
                embedding TEXT,
                embedding_pca_2d TEXT,
                embedding_pca_3d TEXT,
                embedding_cluster_id INTEGER,
                correct BOOLEAN DEFAULT 0,
                children_count INTEGER NOT NULL DEFAULT 0,
                metadata TEXT,
                migration_history TEXT,
                island_idx INTEGER
            )
            """
        )
        connection.execute(
            """
            INSERT INTO programs (
                id, code, language, generation, timestamp,
                combined_score, public_metrics, private_metrics,
                complexity, embedding, embedding_pca_2d, embedding_pca_3d,
                correct, children_count, metadata, migration_history, island_idx
            ) VALUES (
                'legacy-seed', 'def f(): return 1', 'python', 0, 1.0,
                1.0, '{}', '{}', 1.0, '[]', '[]', '[]',
                1, 0, '{}', '[]', 0
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def test_legacy_schema_migration_adds_prompt_columns_before_their_index(tmp_path):
    db_path = tmp_path / "legacy.sqlite"
    _create_legacy_schema_without_prompt_columns(db_path)

    db = _open_database(db_path)
    try:
        columns = {
            row["name"]
            for row in db.cursor.execute("PRAGMA table_info(programs)").fetchall()
        }
        assert "text_feedback" in columns
        assert "system_prompt_id" in columns

        indexes = {
            row["name"]
            for row in db.cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            ).fetchall()
        }
        assert "idx_programs_system_prompt_id" in indexes

        legacy = db.get("legacy-seed")
        assert legacy is not None
        assert legacy.text_feedback == ""
        assert legacy.system_prompt_id is None
    finally:
        db.close()


def test_duplicate_program_insert_rolls_back_parent_child_count(tmp_path):
    db = _open_database(tmp_path / "atomic.sqlite")
    try:
        db.add(_program("parent"), defer_maintenance=True)
        db.add(_program("child", generation=1, parent_id="parent"), defer_maintenance=True)

        with pytest.raises(sqlite3.IntegrityError):
            db.add(
                _program("child", generation=99, parent_id="parent"),
                defer_maintenance=True,
            )

        parent = db.get("parent")
        child = db.get("child")
        assert parent is not None
        assert child is not None
        assert parent.children_count == 1
        assert child.generation == 1
        assert db._count_programs_in_db() == 2
    finally:
        db.close()


def test_read_only_database_allows_reads_and_rejects_program_writes(tmp_path):
    db_path = tmp_path / "readonly.sqlite"
    writer = _open_database(db_path)
    try:
        writer.add(_program("persisted"), defer_maintenance=True)
    finally:
        writer.close()

    reader = _open_database(db_path, read_only=True)
    try:
        persisted = reader.get("persisted")
        assert persisted is not None
        assert persisted.id == "persisted"

        with pytest.raises(PermissionError, match="read-only"):
            reader.add(_program("forbidden"), defer_maintenance=True)
    finally:
        reader.close()


def test_read_only_constructor_fails_for_missing_database(tmp_path):
    missing_path = tmp_path / "does-not-exist.sqlite"
    with pytest.raises(FileNotFoundError, match="read-only"):
        _open_database(missing_path, read_only=True)


def test_close_is_idempotent(tmp_path):
    db = _open_database(tmp_path / "close.sqlite")
    db.close()
    db.close()


def test_program_database_sample_runs_real_parent_and_context_selectors(tmp_path):
    db = _open_database(tmp_path / "sample.sqlite")
    try:
        db.add(_program("seed"), defer_maintenance=True)

        parent, archive_inspirations, top_k_inspirations = db.sample()

        assert parent.id == "seed"
        assert parent.correct is True
        assert parent.island_idx == 0
        assert archive_inspirations == []
        assert top_k_inspirations == []
    finally:
        db.close()


def test_async_program_database_sample_uses_persistent_readonly_worker(tmp_path):
    import asyncio

    from shinka.database.async_dbase import AsyncProgramDatabase

    sync_db = _open_database(tmp_path / "async-sample.sqlite")
    sync_db.add(_program("async-seed"), defer_maintenance=True)
    async_db = AsyncProgramDatabase(sync_db=sync_db, max_workers=1)

    async def run_sample():
        try:
            return await async_db.sample_async()
        finally:
            await async_db.close_async()

    try:
        parent, archive_inspirations, top_k_inspirations = asyncio.run(run_sample())
        assert parent.id == "async-seed"
        assert parent.correct is True
        assert parent.island_idx == 0
        assert archive_inspirations == []
        assert top_k_inspirations == []
    finally:
        sync_db.close()
