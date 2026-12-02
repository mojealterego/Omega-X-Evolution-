import subprocess
import zipfile

import pytest
from omega_x_evolution.v11_checkout import recover_archive, verify_archive


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args]).decode().strip()


@pytest.fixture
def snapshot(tmp_path):
    repo = tmp_path / 'repo'
    repo.mkdir()
    git(repo, 'init', '-b', 'main')
    git(repo, 'config', 'user.email', 'fixture@example.invalid')
    git(repo, 'config', 'user.name', 'Fixture')
    (repo / 'src').mkdir()
    (repo / 'src' / 'a.py').write_text('print(42)\n')
    (repo / 'src' / 'a.c').write_bytes(b'\x00\xff\n')
    (repo / 'src.c').write_text('root\n')
    (repo / 'empty').write_bytes(b'')
    (repo / 'run.sh').write_text('#!/bin/sh\nexit 0\n')
    (repo / 'run.sh').chmod(0o755)
    (repo / 'źródło.txt').write_text('żółć\n')
    git(repo, 'add', '.')
    git(repo, 'commit', '-m', 'fixture')
    commit, tree = git(repo, 'rev-parse', 'HEAD'), git(repo, 'rev-parse', 'HEAD^{tree}')
    archive = tmp_path / 'repo.zip'
    subprocess.run(['git', '-C', str(repo), 'archive', '--format=zip', '--prefix=repo-'+commit+'/', '-o', str(archive), commit], check=True)
    return archive, tree, repo


def rewrite(path, out, change):
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(out,'w') as dst:
        for entry in src.infolist():
            value=change(entry, src.read(entry))
            if value is not None:
                dst.writestr(*value)
    return out


def test_exact_tree_and_recovery(snapshot,tmp_path):
    archive, tree, repo = snapshot
    result=verify_archive(archive, tree)
    assert result.tree_sha == tree and result.file_count == 6
    dest=tmp_path/'recovered'
    assert recover_archive(archive,tree,dest)==result
    for p in repo.rglob('*'):
        if p.is_file() and '.git' not in p.relative_to(repo).parts:
            q=dest/p.relative_to(repo)
            assert q.read_bytes()==p.read_bytes()
            assert bool(q.stat().st_mode & 0o111)==bool(p.stat().st_mode & 0o111)


@pytest.mark.parametrize('kind',['modified','missing','executable','extra','traversal','symlink','duplicate','other-root','case-collision','dotgit'])
def test_tampering_denied(snapshot,tmp_path,kind):
    archive,tree,_=snapshot
    out=tmp_path/'bad.zip'
    if kind in ('modified','missing','executable','symlink'):
        def change(e,data):
            if e.filename.endswith('/src/a.py'):
                if kind=='missing': return None
                if kind=='modified': data+=b'# modified\n'
                if kind=='executable': e.external_attr=0o100755<<16
                if kind=='symlink': e.external_attr=0o120777<<16
            return e,data
        rewrite(archive,out,change)
    else:
        out.write_bytes(archive.read_bytes())
        with zipfile.ZipFile(out,'a') as z:
            root=z.infolist()[0].filename.rstrip('/')
            name={'extra':root+'/extra.txt','traversal':root+'/../../escape',
                  'duplicate':root+'/src/a.py','other-root':'other/extra',
                  'case-collision':root+'/SRC/a.py','dotgit':root+'/.git/config'}[kind]
            z.writestr(name,b'x')
    dest=tmp_path/'must-not-exist'
    with pytest.raises(ValueError): recover_archive(out,tree,dest)
    assert not dest.exists() and not (tmp_path/'escape').exists()


def test_wrong_pin(snapshot):
    archive,_,_=snapshot
    with pytest.raises(ValueError): verify_archive(archive,'0'*40)
    with pytest.raises(ValueError): verify_archive(archive,'bad')


def test_existing_destination_not_overwritten(snapshot,tmp_path):
    archive,tree,_=snapshot
    dest=tmp_path/'existing'; dest.mkdir(); (dest/'keep').write_text('untouched')
    with pytest.raises(FileExistsError): recover_archive(archive,tree,dest)
    assert (dest/'keep').read_text()=='untouched'


def test_limits(snapshot):
    archive,tree,_=snapshot
    with pytest.raises(ValueError): verify_archive(archive,tree,max_files=5)
    with pytest.raises(ValueError): verify_archive(archive,tree,max_bytes=5)


def test_truncated_zip(snapshot,tmp_path):
    archive,tree,_=snapshot
    p=tmp_path/'truncated.zip';p.write_bytes(archive.read_bytes()[:50])
    with pytest.raises(ValueError): verify_archive(p,tree)
