"""Exercise the real Shinka parent strategies with a SQLite contract fixture."""
from types import SimpleNamespace
import sqlite3

import numpy as np
import pytest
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


def add(db, ident, correct, island=0, generation=0, score=1., archived=False):
    db.execute('INSERT INTO programs VALUES (?,?,?,?,?,0,NULL)',
               (ident,int(correct),island,generation,score))
    if archived:
        db.execute('INSERT INTO archive VALUES (?)',(ident,))


def get(db, ident):
    row = db.execute('SELECT * FROM programs WHERE id=?',(ident,)).fetchone()
    return SimpleNamespace(**dict(row)) if row else None


def selector(db, strategy, **kwargs):
    return CombinedParentSelector(db.cursor(),db,
        SimpleNamespace(parent_selection_strategy=strategy,exploitation_ratio=.5,
                        exploitation_alpha=1.,parent_selection_lambda=1.,num_beams=5),
        kwargs.pop('get_program_func',lambda ident:get(db,ident)),**kwargs)


def test_power_law_excludes_invalid_archive_member(db):
    add(db,'bad',False,archived=True,score=100.)
    add(db,'good',True)
    s=selector(db,'power_law')
    assert s.sample_parent_with_fix_mode(0)[0].id=='good'


def test_weighted_rejects_stale_incorrect_best(db):
    add(db,'bad',False,score=100.)
    add(db,'good',True)
    assert selector(db,'weighted',best_program_id='bad').sample_parent(0).id=='good'


def test_beam_cannot_reuse_parent_from_other_island(db):
    add(db,'foreign',True,island=1,score=100.)
    add(db,'local',True)
    s=selector(db,'beam_search',beam_search_parent_id='foreign')
    assert s.sample_parent(0).id=='local'


def test_beam_cannot_persist_foreign_parent(db):
    add(db,'foreign',True,island=1,score=100.)
    add(db,'local',True)
    updates=[]
    s=selector(db,'beam_search',get_best_program_func=lambda:get(db,'foreign'),
               update_metadata_func=lambda k,v:updates.append((k,v)))
    assert s.sample_parent(0).id=='local'
    assert all(v!='foreign' for _,v in updates)


@pytest.mark.parametrize('strategy',['best_of_n','sequential','weighted','power_law','beam_search'])
def test_normal_sampling_never_returns_incorrect_only_row(db,strategy):
    add(db,'bad',False)
    with pytest.raises(ValueError):
        selector(db,strategy).sample_parent()


@pytest.mark.parametrize('strategy',['best_of_n','sequential','weighted','power_law','beam_search'])
def test_explicit_fix_mode_still_returns_invalid_local_program(db,strategy):
    add(db,'bad',False,island=0)
    add(db,'foreign',True,island=1)
    p,fix=selector(db,strategy).sample_parent_with_fix_mode(0)
    assert p.id=='bad' and fix is True


def test_stale_callback_cannot_bypass_authoritative_row(db):
    add(db,'bad',False,archived=True,score=100.)
    add(db,'good',True)
    def stale(ident):
        p=get(db,ident)
        if p and ident=='bad': p.correct=1
        return p
    assert selector(db,'power_law',get_program_func=stale).sample_parent(0).id=='good'


def test_valid_modes_keep_local_parent(db):
    add(db,'good',True,archived=True)
    add(db,'foreign',True,island=1,archived=True)
    np.random.seed(42)
    for strategy in ('best_of_n','sequential','weighted','power_law','beam_search'):
        p,fix=selector(db,strategy,best_program_id='good').sample_parent_with_fix_mode(0)
        assert p.id=='good' and fix is False


def test_empty_island_never_selects_foreign(db):
    add(db,'foreign',True,island=1)
    with pytest.raises(ValueError):
        selector(db,'beam_search',best_program_id='foreign').sample_parent(0)


def test_repair_callback_cannot_return_correct_or_foreign_program(db):
    add(db,'bad',False)
    add(db,'foreign',True,island=1)
    s=selector(db,'best_of_n',get_program_func=lambda ident:get(db,'foreign'))
    with pytest.raises(ValueError):
        s.sample_parent_with_fix_mode(0)
