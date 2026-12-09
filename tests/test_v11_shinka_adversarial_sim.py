"""Deterministic adversarial regression around SQLite parent eligibility."""
from types import SimpleNamespace
import random
import sqlite3

import pytest
from shinka.database.parents import CombinedParentSelector

STRATEGIES = ('best_of_n', 'sequential', 'weighted', 'power_law', 'beam_search')


def _db():
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    conn.executescript('''
        CREATE TABLE programs(id TEXT PRIMARY KEY, correct INTEGER, island_idx INTEGER,
            generation INTEGER, combined_score REAL, children_count INTEGER, parent_id TEXT);
        CREATE TABLE archive(program_id TEXT PRIMARY KEY);
    ''')
    return conn


def _insert(conn, pid, correct, island, generation, score, archived):
    conn.execute('INSERT INTO programs VALUES (?,?,?,?,?,0,NULL)',
                 (pid, int(correct), island, generation, score))
    if archived:
        conn.execute('INSERT INTO archive VALUES (?)', (pid,))


def _selector(conn, strategy, callback, **kwargs):
    config = SimpleNamespace(parent_selection_strategy=strategy,
        exploitation_ratio=.5, exploitation_alpha=1., parent_selection_lambda=1., num_beams=3)
    return CombinedParentSelector(conn.cursor(), conn, config, callback, **kwargs)


@pytest.mark.parametrize('seed', range(100))
@pytest.mark.parametrize('strategy', STRATEGIES)
def test_100_seeded_two_island_schedules_never_emit_ineligible_parent(seed, strategy):
    rng = random.Random(seed)
    conn = _db()
    try:
        for i in range(24):
            _insert(conn, f'p{i:02d}', rng.choice((True, False)), rng.randrange(2),
                    rng.randrange(8), rng.uniform(-5, 5), rng.choice((True, False)))
        # Ensure each schedule has a trusted eligible parent in each island.
        _insert(conn, 'trusted-0', True, 0, 0, 1000., True)
        _insert(conn, 'trusted-1', True, 1, 0, 1000., True)

        def adversarial_get(pid):
            row = conn.execute('SELECT * FROM programs WHERE id=?', (pid,)).fetchone()
            if row is None:
                return None
            record = dict(row)
            # Lie about eligibility in memory; authoritative SQLite must win.
            if not record['correct'] or record['island_idx'] != 0:
                record['correct'] = 1
                record['island_idx'] = 0
            return SimpleNamespace(**record)

        picked = _selector(conn, strategy, adversarial_get,
                           best_program_id='trusted-0',
                           beam_search_parent_id='p00',
                           get_best_program_func=lambda: adversarial_get('p01'))
        parent = picked.sample_parent(0)
        stored = conn.execute('SELECT correct,island_idx FROM programs WHERE id=?',
                              (parent.id,)).fetchone()
        assert stored is not None
        assert stored['correct'] == 1
        assert stored['island_idx'] == 0
    finally:
        conn.close()


@pytest.mark.parametrize('strategy', STRATEGIES)
def test_callback_cannot_hide_database_change_between_load_and_qualification(strategy):
    conn = _db()
    try:
        _insert(conn, 'candidate', True, 0, 0, 100., True)
        _insert(conn, 'trusted', True, 0, 0, 10., True)

        changed = False
        def racing_get(pid):
            nonlocal changed
            row = conn.execute('SELECT * FROM programs WHERE id=?', (pid,)).fetchone()
            if row is None:
                return None
            obj = SimpleNamespace(**dict(row))
            if pid == 'candidate' and not changed:
                conn.execute('UPDATE programs SET correct=0 WHERE id=?', (pid,))
                changed = True
            return obj

        selected = _selector(conn, strategy, racing_get, best_program_id='trusted')
        parent = selected.sample_parent(0)
        stored = conn.execute('SELECT correct,island_idx FROM programs WHERE id=?',
                              (parent.id,)).fetchone()
        assert stored is not None and stored['correct'] == 1 and stored['island_idx'] == 0
        assert parent.id != 'candidate'
    finally:
        conn.close()
