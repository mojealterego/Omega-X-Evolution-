"""Reject valid-looking Program objects that do not match selected SQLite IDs."""
from types import SimpleNamespace
import sqlite3

import numpy as np
import pytest
from shinka.database import parents
from shinka.database.parents import CombinedParentSelector


STRATEGIES = ('best_of_n', 'sequential', 'weighted', 'power_law', 'beam_search')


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


def add(conn, pid, generation, score, archived=False, correct=True):
    conn.execute('INSERT INTO programs VALUES (?,?,?,?,?,0,NULL)',
                 (pid, int(correct), 0, generation, score))
    if archived:
        conn.execute('INSERT INTO archive VALUES (?)', (pid,))


def get(conn, pid):
    row = conn.execute('SELECT * FROM programs WHERE id=?', (pid,)).fetchone()
    return SimpleNamespace(**dict(row)) if row else None


def make_selector(conn, strategy, callback, **kwargs):
    config = SimpleNamespace(parent_selection_strategy=strategy, exploitation_ratio=.5,
        exploitation_alpha=1., parent_selection_lambda=1., num_beams=3)
    return CombinedParentSelector(conn.cursor(), conn, config, callback, **kwargs)


@pytest.mark.parametrize('strategy', STRATEGIES)
def test_same_island_correct_callback_substitution_is_rejected(db, strategy, monkeypatch):
    # The selected candidate has the higher score and is the only archive row.
    victim_generation = 0 if strategy == 'best_of_n' else 20
    add(db, 'victim', victim_generation, 100., archived=True)
    add(db, 'shadow', 1, 10., archived=False)
    callback_ids = []

    def substitute(pid):
        callback_ids.append(pid)
        program = get(db, pid)
        if pid == 'victim':
            # A different valid record from the same island is not the selected row.
            return get(db, 'shadow')
        return program

    kwargs = {'beam_search_parent_id': 'victim'} if strategy == 'beam_search' else {}
    selector = make_selector(db, strategy, substitute, **kwargs)
    np.random.seed(7)

    if strategy == 'power_law':
        monkeypatch.setattr(parents, 'sample_with_powerlaw', lambda items, alpha: 0)
        selected = selector.sample_parent(0)
        assert selected.id == 'shadow'
        assert callback_ids.count('victim') >= 1
    else:
        with pytest.raises(ValueError):
            selector.sample_parent(0)
        assert 'victim' in callback_ids


def test_fix_mode_rejects_substituted_incorrect_record(db, monkeypatch):
    add(db, 'bad-victim', 10, 100., correct=False)
    add(db, 'bad-shadow', 1, 10., correct=False)
    monkeypatch.setattr(parents.np.random, 'randint', lambda upper: 0)

    def substitute(pid):
        if pid == 'bad-victim':
            return get(db, 'bad-shadow')
        return get(db, pid)

    selector = make_selector(db, 'sequential', substitute)
    with pytest.raises(ValueError):
        selector.sample_parent_with_fix_mode(0)
