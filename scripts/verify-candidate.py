"""Verify and extract exactly the release ZIP that will be delivered, not the staging tree."""
import argparse
import hashlib
import json
import re
import stat
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def verify(directory, output, expected_commit=None):
    assert not output.exists(), 'extraction destination must be new'
    inv = json.loads((directory / 'inventory.json').read_text(encoding='utf-8'))
    assert inv['status'] == 'candidate-not-deployed'
    assert re.fullmatch(r'1\.0\.0-rc\.\d+', inv['version'])
    assert re.fullmatch(r'[0-9a-f]{40}', inv['commit'])
    if expected_commit is not None:
        assert inv['commit'] == expected_commit, 'wrong source commit'
    rows = inv['files']
    files = {row['path']: row for row in rows}
    assert len(files) == len(rows) == inv['site_files'], 'duplicate inventory path'
    assert 'REVIEW_ONLY.json' not in files, 'review-only site cannot be a candidate'
    assert sum(row['delivery'] == 'precache' for row in rows) == inv['precache_files']
    assert inv['cache_entries'] == inv['precache_files'] + 1
    archive = directory / ('kodomo-keizai-city-' + inv['version'] + '.zip')
    with ZipFile(archive) as z:
        members = z.infolist()
        assert len(members) == len(files) and {m.filename for m in members} == set(files), 'ZIP file list mismatch'
        assert z.testzip() is None, 'ZIP CRC error'
        for member in members:
            name = member.filename
            p = PurePosixPath(name)
            row = files[name]
            assert name == p.as_posix() and not p.is_absolute() and '..' not in p.parts and '\\' not in name
            assert not member.is_dir() and not stat.S_ISLNK(member.external_attr >> 16)
            assert not name.startswith(('tests/', 'scripts/', 'qa-', '.github/'))
            assert name == '.nojekyll' or not name.startswith('.')
            assert row['delivery'] in ('precache', 'online')
            data = z.read(member)
            assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256'], name
        sw = z.read('sw.js').decode('utf-8')
        core = z.read('core.mjs').decode('utf-8')
        version = inv['version']
        assert "const RELEASE='" + version + "';" in sw
        assert "export const VERSION = '" + version + "'" in core
        assert "export const STORAGE_KEY = 'manabitane.s09.economy-city.v1'" in core
        cache = set(re.findall(r'''["']\./([^"']*)["']''', sw))
        assert '' in cache and cache - {''} == {row['path'] for row in rows if row['delivery'] == 'precache'}
        # Extract only after every path and byte has passed verification.
        output.mkdir(parents=True)
        for member in members:
            dest = output / member.filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(member))
    print(json.dumps({'version': version, 'commit': inv['commit'], 'verified_zip_files': len(files), 'cache_entries': inv['cache_entries'], 'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest()}, ensure_ascii=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--expected-commit')
    a = p.parse_args()
    verify(a.directory.resolve(), a.output.resolve(), a.expected_commit)
