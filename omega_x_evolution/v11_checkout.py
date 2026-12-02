"""Recover a complete source snapshot against an independently pinned Git tree.

The archive is untrusted. No extraction before path validation, no execution of
archive contents, and no success on partial trees. Only ordinary Git files and
executable files are supported; symlinks, submodules and unsafe names fail closed.
The destination parent must be controlled by the caller, not a hostile writer.
This restores source bytes, not Git history, and does not run the test suite.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.request import HTTPRedirectHandler, build_opener, Request
import zipfile
import zlib

MAX_ARCHIVE = 64 << 20
MAX_BYTES = 128 << 20
MAX_FILES = 10000
MAX_ENTRIES = 20000
CHUNK = 1 << 20


@dataclass(frozen=True)
class Snapshot:
    tree_sha: str
    file_count: int
    byte_count: int
    archive_sha256: str


def _pin(value: str) -> str:
    if type(value) is not str or re.fullmatch(r'[0-9a-f]{40}', value) is None:
        raise ValueError('independent lowercase Git SHA-1 required')
    return value


def _limit(value: int, maximum: int) -> int:
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError('invalid resource limit')
    return value


def _object(kind: str, data: bytes) -> bytes:
    return hashlib.sha1(f'{kind} {len(data)}\0'.encode('ascii') + data).digest()


def _tree(entries: dict) -> bytes:
    records = []
    for name, value in entries.items():
        if isinstance(value, dict):
            mode, digest, order = b'40000', _tree(value), name + b'/'
        else:
            mode, digest = value
            order = name
        records.append((order, mode + b' ' + name + b'\0' + digest))
    return _object('tree', b''.join(record for _, record in sorted(records)))


def _path(info: zipfile.ZipInfo) -> tuple[str, ...]:
    name = info.orig_filename
    if (name != info.filename or '\0' in name or '\\' in name or ':' in name
            or len(name.encode('utf-8')) > 4096):
        raise ValueError('unsafe archive name')
    parts = tuple(name.rstrip('/').split('/'))
    if (not 1 <= len(parts) <= 64 or any(not p or p in ('.','..')
            or p.casefold()=='.git' or len(p.encode('utf-8'))>255 for p in parts)
            or name.endswith('//')):
        raise ValueError('unsafe archive path')
    return parts


def _mode(info: zipfile.ZipInfo) -> bytes:
    mode = info.external_attr >> 16
    kind = stat.S_IFMT(mode)
    if info.is_dir():
        if kind not in (0, stat.S_IFDIR):
            raise ValueError('non-directory entry')
        return b'40000'
    if kind not in (0, stat.S_IFREG):
        raise ValueError('unsupported file type (symlink or special file)')
    if mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
        raise ValueError('unsafe mode')
    return b'100755' if mode & 0o111 else b'100644'


def _scan(archive: Path, expected_tree: str, stage: Path | None,
          max_files: int, max_bytes: int) -> Snapshot:
    _pin(expected_tree)
    _limit(max_files, MAX_FILES)
    _limit(max_bytes, MAX_BYTES)
    with Path(archive).open('rb') as raw:
        if not stat.S_ISREG(os.fstat(raw.fileno()).st_mode):
            raise ValueError('archive must be a regular file')
        sha = hashlib.sha256()
        size = 0
        while block := raw.read(CHUNK):
            size += len(block)
            if size > MAX_ARCHIVE:
                raise ValueError('compressed archive too large')
            sha.update(block)
        raw.seek(0)
        try:
            with zipfile.ZipFile(raw) as z:
                infos=z.infolist()
                if not 1 <= len(infos) <= MAX_ENTRIES:
                    raise ValueError('archive entry limit')
                root = None
                tree: dict = {}
                seen: set[tuple[str,...]] = set()
                spellings: dict[tuple[str,...],tuple[str,...]] = {}
                kinds: dict[tuple[str,...],bool] = {}
                count=total=0
                # Validate all names, types and declared budgets before writing.
                files=[]
                for info in infos:
                    parts=_path(info)
                    mode=_mode(info)
                    if root is None:
                        root=parts[0]
                    if parts[0]!=root or parts in seen:
                        raise ValueError('multiple roots or duplicate entry')
                    seen.add(parts)
                    if info.flag_bits & 1:
                        raise ValueError('encrypted archive entry')
                    if len(parts)==1 and not info.is_dir():
                        raise ValueError('archive must contain one wrapper directory')
                    for i in range(1,len(parts)+1):
                        prefix=parts[:i]
                        folded=tuple(p.casefold() for p in prefix)
                        if spellings.setdefault(folded,prefix)!=prefix:
                            raise ValueError('case-colliding paths')
                        is_dir=i<len(parts) or info.is_dir()
                        if kinds.setdefault(prefix,is_dir)!=is_dir:
                            raise ValueError('file/directory collision')
                    if info.is_dir():
                        if info.file_size!=0:
                            raise ValueError('directory contains data')
                        continue
                    count+=1
                    total+=info.file_size
                    if count>max_files or total>max_bytes:
                        raise ValueError('expanded archive exceeds budget')
                    files.append((info,parts[1:],mode))
                if not files:
                    raise ValueError('empty source archive')
                # Git does not track empty directories. Reject untracked dirs.
                parents={parts[:i] for _,parts,_ in files for i in range(1,len(parts))}
                if any(parts[1:] and is_dir and parts[1:] not in parents
                       for parts,is_dir in kinds.items()):
                    raise ValueError('untracked empty directory')
                for info,parts,mode in files:
                    digest=hashlib.sha1(f'blob {info.file_size}\0'.encode('ascii'))
                    actual=0
                    target=None if stage is None else stage.joinpath(*parts)
                    if target is not None:
                        target.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(info) as src:
                        # Stream actual bytes; no decompression to unbounded RAM.
                        if target is None:
                            while block:=src.read(CHUNK):
                                actual+=len(block)
                                if actual>info.file_size: raise ValueError('invalid entry size')
                                digest.update(block)
                        else:
                            with target.open('xb') as out:
                                while block:=src.read(CHUNK):
                                    actual+=len(block)
                                    if actual>info.file_size: raise ValueError('invalid entry size')
                                    digest.update(block)
                                    out.write(block)
                            target.chmod(0o755 if mode==b'100755' else 0o644)
                    if actual!=info.file_size:
                        raise ValueError('entry size mismatch')
                    node=tree
                    for part in parts[:-1]:
                        node=node.setdefault(part.encode('utf-8'),{})
                    node[parts[-1].encode('utf-8')]=(mode,digest.digest())
                observed=_tree(tree).hex()
                if not hmac.compare_digest(observed,expected_tree):
                    raise ValueError(f'Git tree mismatch: {observed}')
                # Re-read compressed archive to bind evidence to processed bytes.
                raw.seek(0)
                final=hashlib.sha256()
                final_size=0
                while block:=raw.read(CHUNK):
                    final_size+=len(block)
                    if final_size>MAX_ARCHIVE: raise ValueError('archive changed')
                    final.update(block)
                if final_size!=size or not hmac.compare_digest(final.digest(),sha.digest()):
                    raise ValueError('archive changed during verification')
                return Snapshot(observed,count,total,sha.hexdigest())
        except (zipfile.BadZipFile,RuntimeError,NotImplementedError,UnicodeError,zlib.error) as exc:
            raise ValueError('invalid or unsupported ZIP archive') from exc


def verify_archive(archive: Path, expected_tree: str, *, max_files: int=MAX_FILES,
                   max_bytes: int=MAX_BYTES) -> Snapshot:
    return _scan(archive,expected_tree,None,max_files,max_bytes)


def recover_archive(archive: Path, expected_tree: str, destination: Path, *,
                    max_files: int=MAX_FILES,max_bytes: int=MAX_BYTES) -> Snapshot:
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(prefix='.omega-recover-',dir=dest.parent) as temp:
        stage=Path(temp)/'source'
        stage.mkdir(mode=0o700)
        result=_scan(archive,expected_tree,stage,max_files,max_bytes)
        # Reserve a new destination; never replace an existing user directory.
        dest.mkdir(mode=0o700,exist_ok=False)
        try:
            os.replace(stage,dest)
        except BaseException:
            dest.rmdir()
            raise
        return result


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('unexpected archive redirect')


def download_archive(repository: str, commit: str, destination: Path) -> None:
    if type(repository) is not str or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):
        raise ValueError('invalid owner/repository')
    if any(p in ('.','..') for p in repository.split('/')):
        raise ValueError('invalid owner/repository')
    _pin(commit)
    # Fixed public host; no credential headers, arbitrary URLs or redirects.
    url=f'https://codeload.github.com/{repository}/zip/{commit}'
    request=Request(url,headers={'User-Agent':'OMEGA-X-v11-checkout/1'})
    opener=build_opener(_NoRedirect())
    with opener.open(request,timeout=20) as response:
        with Path(destination).open('xb') as out:
            count=0
            while block:=response.read(CHUNK):
                count+=len(block)
                if count>MAX_ARCHIVE:
                    raise ValueError('download exceeds archive budget')
                out.write(block)


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',required=True,help='independently retained Git tree SHA')
    p.add_argument('--destination',type=Path,required=True)
    p.add_argument('--archive',type=Path)
    p.add_argument('--repository')
    p.add_argument('--commit')
    a=p.parse_args()
    try:
        _pin(a.tree)
        if a.archive is not None:
            if a.repository is not None or a.commit is not None:
                p.error('choose archive or repository/commit')
            result=recover_archive(a.archive,a.tree,a.destination)
        elif a.repository and a.commit:
            with tempfile.TemporaryDirectory(prefix='omega-download-') as tmp:
                archive=Path(tmp)/'snapshot.zip'
                download_archive(a.repository,a.commit,archive)
                result=recover_archive(archive,a.tree,a.destination)
        else:
            p.error('archive or repository plus commit required')
    except (ValueError,OSError) as exc:
        p.error(str(exc))
    print(json.dumps({**asdict(result),'full_source_tree_verified':True,
                      'tests_executed':False,'release_authorized':False},sort_keys=True))


if __name__=='__main__':
    main()
