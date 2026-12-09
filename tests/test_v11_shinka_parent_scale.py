"""Bound the parent selector's database work and stale-snapshot recovery."""
from types import SimpleNamespace
import sqlite3

import pytest
from shinka.database import parents
from shinka.database.parents import CombinedParentSelector


@pytest.fixture
def db():
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    conn.executescript('''
        CREATE TABLE programs(id TEXT PRIMARY KEY, correct INTEGER, island_idx INTEGER,
            generation INTEGER, combined_score REAL, children_count INTEGER, parent_id TEXT);
        CREATE TABLE archive(program_id TEXT PRIMARY KEY);
    ''')
    try:
        yield conn
    finally:
        conn.close()


def add(conn, pid, score, *, correct=True, island=0, archived=True):
    conn.execute('INSERT INTO programs VALUES (?,?,?,?,?,0,NULL)',
                 (pid, int(correct), island, 0, score))
    if archived:
        conn.execute('INSERT INTO archive VALUES (?)', (pid,))


def make_selector(conn, get_program, *, best_program_id=None):
    config = SimpleNamespace(parent_selection_strategy='power_law', exploitation_ratio=.5,
        exploitation_alpha=1., parent_selection_lambda=1., num_beams=5)
    return CombinedParentSelector(conn.cursor(), conn, config, get_program,
                                   best_program_id=best_program_id)


def test_power_law_loads_only_the_selected_archive_member(db):
    for i in range(2048):
        add(db, f'p{i:05d}', float(2048 - i))
    calls = []

    def get_program(pid):
        calls.append(pid)
        row = db.execute('SELECT * FROM programs WHERE id=?', (pid,)).fetchone()
        return SimpleNamespace(**dict(row)) if row else None

    selected = make_selector(db, get_program).sample_parent(0)

    stored = db.execute('SELECT correct,island_idx FROM programs WHERE id=?',
                         (selected.id,)).fetchone()
    assert stored['correct'] == 1 and stored['island_idx'] == 0
    assert len(calls) == 1


def test_power_law_rechecks_live_row_after_candidate_load(db, monkeypatch):
    add(db, 'candidate', 100.0)
    add(db, 'trusted', 10.0)
    monkeypatch.setattr(parents, 'sample_with_powerlaw', lambda items, alpha: 0)
    calls = []

    def racing_get(pid):
        calls.append(pid)
        row = db.execute('SELECT * FROM programs WHERE id=?', (pid,)).fetchone()
        if row is None:
            return None
        program = SimpleNamespace(**dict(row))
        if pid == 'candidate':
            db.execute('UPDATE programs SET correct=0 WHERE id=?', (pid,))
        return program

    selected = make_selector(db, racing_get).sample_parent(0)

    assert selected.id == 'trusted'
    assert calls == ['candidate', 'trusted']


def test_power_law_rejects_stale_cached_fields_and_resamples(db, monkeypatch):
    add(db, 'candidate', 100.0)
    add(db, 'trusted', 10.0)
    monkeypatch.setattr(parents, 'sample_with_powerlaw', lambda items, alpha: 0)
    calls = []

    def stale_get(pid):
        calls.append(pid)
        row = db.execute('SELECT * FROM programs WHERE id=?', (pid,)).fetchone()
        if row is None:
            return None
        program = SimpleNamespace(**dict(row))
        if pid == 'candidate':
            program.combined_score = -999.0
        return program

    selected = make_selector(db, stale_get).sample_parent(0)

    assert selected.id == 'trusted'
    assert calls == ['candidate', 'trusted']
