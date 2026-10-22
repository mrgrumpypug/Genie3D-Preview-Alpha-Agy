"""Portable folder groups with atomic metadata and a bounded SQLite item journal."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
import zipfile
from contextlib import contextmanager
from pathlib import Path

GROUP_FILE = 'group.genie3d-group.json'
FORMAT = 'Genie3D Group Project'


class GroupLease:
    """OS-owned single writer lease; process death releases it automatically."""
    def __init__(self, folder: Path):
        self.stream = (folder / '.scheduler.lock').open('a+b')
        if self.stream.seek(0, os.SEEK_END) == 0:
            self.stream.write(b'\0')
            self.stream.flush()
        self.stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            self.stream.close()
            self.stream = None
            raise ValueError('Another backend owns this group. Wait for its workers to stop before resuming.') from error

    def close(self):
        if self.stream is None:
            return
        try:
            self.stream.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_UN)
        finally:
            self.stream.close()
            self.stream = None


def atomic_json(path: Path, value: dict) -> None:
    temporary = path.with_name(f'.{path.name}-{uuid.uuid4().hex}.tmp')
    try:
        with temporary.open('w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def group_metadata(path: Path) -> dict:
    if path.name != GROUP_FILE or path.is_symlink() or path.stat().st_size > 1024 * 1024:
        raise ValueError('Invalid group project.')
    value = json.loads(path.read_text(encoding='utf-8'))
    if value.get('format') != FORMAT or value.get('version') != 1:
        raise ValueError('Unsupported group project format.')
    uuid.UUID(value['id'])
    return value


class BatchStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def folder(self, identity: str) -> Path:
        identity = str(uuid.UUID(identity))
        # ID-named directories avoid mutable names becoming queue identities.
        path = self.root / identity
        if path.is_symlink() or not (path / GROUP_FILE).is_file():
            raise FileNotFoundError('Group project not found.')
        return path

    @contextmanager
    def db(self, identity: str):
        connection = sqlite3.connect(self.folder(identity) / 'queue.sqlite3', timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def create(self, name: str, kind: str, settings: dict, mode: str, workers: int, override: bool) -> dict:
        from genie3d_api.project_library import clean_name
        name = clean_name(name)
        identity = str(uuid.uuid4())
        folder = self.root / identity
        folder.mkdir(parents=True)
        (folder / 'items').mkdir()
        value = dict(format=FORMAT, version=1, id=identity, name=name, input_kind=kind,
                     settings=settings, mode=mode, requested_workers=workers, manual_override=override,
                     created_at=time.time(), queue='queue.sqlite3')
        db = sqlite3.connect(folder / 'queue.sqlite3')
        try:
            db.executescript('''
                CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), status TEXT NOT NULL,
                  message TEXT NOT NULL DEFAULT '', effective_workers INTEGER NOT NULL DEFAULT 1,
                  updated_at REAL NOT NULL);
                CREATE TABLE items (ordinal INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL,
                  name TEXT NOT NULL, kind TEXT NOT NULL, prompt TEXT, seed INTEGER NOT NULL,
                  source TEXT, status TEXT NOT NULL DEFAULT 'QUEUED', progress REAL NOT NULL DEFAULT 0,
                  stage TEXT NOT NULL DEFAULT '', error TEXT, attempt INTEGER NOT NULL DEFAULT 0,
                  result TEXT, updated_at REAL NOT NULL);
                CREATE INDEX item_status_order ON items(status, ordinal);
            ''')
            db.execute('INSERT INTO state(id,status,updated_at) VALUES(1,?,?)', ('DRAFT', time.time()))
            db.commit()
        finally:
            db.close()
        # Publish only a fully initialized collection. A crash before this
        # atomic rename cannot expose a header with a missing journal/schema.
        atomic_json(folder / GROUP_FILE, value)
        return self.summary(identity)

    def add(self, identity: str, *, name: str, kind: str, prompt: str | None = None,
            source: str | None = None, item_id: str | None = None, seed: int | None = None) -> str:
        item_id = item_id or str(uuid.uuid4())
        with self.db(identity) as db:
            if db.execute('SELECT status FROM state').fetchone()[0] != 'DRAFT':
                raise ValueError('Inputs can only be added before starting the batch.')
            cursor = db.execute('INSERT INTO items(id,name,kind,prompt,seed,source,updated_at) VALUES(?,?,?,?,?,?,?)',
                       (item_id, name[:240], kind, prompt, seed or 0, source, time.time()))
            if seed is None:
                db.execute('UPDATE items SET seed=? WHERE id=?', ((uuid.UUID(identity).int + cursor.lastrowid) % 2147483647, item_id))
        return item_id

    def metadata(self, identity: str) -> dict:
        return group_metadata(self.folder(identity) / GROUP_FILE)

    def add_prompts(self, identity: str, definitions):
        with self.db(identity) as db:
            if db.execute('SELECT status FROM state').fetchone()[0] != 'DRAFT':
                raise ValueError('Inputs can only be added before starting the batch.')
            for prompt, count in definitions:
                for index in range(count):
                    item_id = str(uuid.uuid4())
                    name = prompt[:90] + (f' · {index + 1}' if count > 1 else '')
                    cursor = db.execute('INSERT INTO items(id,name,kind,prompt,seed,updated_at) VALUES(?,?,?,?,?,?)',
                               (item_id, name, 'prompt', prompt, 0, time.time()))
                    db.execute('UPDATE items SET seed=? WHERE id=?', ((uuid.UUID(identity).int + cursor.lastrowid) % 2147483647, item_id))

    def summary(self, identity: str) -> dict:
        meta = self.metadata(identity)
        with self.db(identity) as db:
            state = dict(db.execute('SELECT * FROM state').fetchone())
            counts = dict(db.execute('SELECT status, COUNT(*) FROM items GROUP BY status').fetchall())
            total, progress = db.execute('SELECT COUNT(*), COALESCE(SUM(CASE WHEN status IN (\'SUCCEEDED\',\'FAILED\',\'CANCELLED\') THEN 1 ELSE progress END),0) FROM items').fetchone()
        return {**meta, **state, 'id': meta['id'], 'counts': counts, 'total': total,
                'progress': progress / total if total else 0, 'path': str(self.folder(identity) / GROUP_FILE)}

    def state(self, identity: str, status: str | None = None, message: str = '', workers: int | None = None):
        with self.db(identity) as db:
            db.execute('UPDATE state SET status=COALESCE(?,status), message=?, effective_workers=COALESCE(?,effective_workers), updated_at=? WHERE id=1',
                       (status, message, workers, time.time()))

    def page(self, identity: str, offset: int = 0, limit: int = 48) -> list[dict]:
        with self.db(identity) as db:
            return [self.serialize(row) for row in db.execute('SELECT * FROM items ORDER BY ordinal LIMIT ? OFFSET ?', (limit, offset))]

    @staticmethod
    def serialize(row) -> dict:
        item = dict(row)
        item['result'] = json.loads(item['result']) if item.get('result') else None
        return item

    def item(self, identity: str, item_id: str) -> dict:
        with self.db(identity) as db:
            row = db.execute('SELECT * FROM items WHERE id=?', (item_id,)).fetchone()
        if row is None:
            raise FileNotFoundError('Batch item not found.')
        return self.serialize(row)

    def update_item(self, identity: str, item_id: str, **values):
        allowed = {'status', 'progress', 'stage', 'error', 'attempt', 'result'}
        if not values or not values.keys() <= allowed:
            raise ValueError('Invalid item update.')
        if 'result' in values:
            values['result'] = json.dumps(values['result']) if values['result'] is not None else None
        values['updated_at'] = time.time()
        with self.db(identity) as db:
            db.execute('UPDATE items SET ' + ','.join(f'{key}=?' for key in values) + ' WHERE id=?', (*values.values(), item_id))

    def claim(self, identity: str) -> dict | None:
        with self.db(identity) as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT * FROM items WHERE status='QUEUED' ORDER BY ordinal LIMIT 1").fetchone()
            if row is None:
                return None
            db.execute("UPDATE items SET status='RUNNING', progress=0, error=NULL, attempt=attempt+1, updated_at=? WHERE id=?", (time.time(), row['id']))
            return self.serialize(db.execute('SELECT * FROM items WHERE id=?', (row['id'],)).fetchone())

    def recover(self, identity: str, *, retry_failed: bool = False):
        # Iterate the journal, not an in-memory mesh/image collection. A saved
        # Generated geometry must match; normal edits to a valid child archive
        # are preserved rather than mistaken for an incomplete generation.
        with self.db(identity) as db:
            rows = db.execute("SELECT id,result FROM items WHERE status='SUCCEEDED'")
            for row in rows:
                try:
                    result = json.loads(row['result'])
                    root = self.folder(identity)
                    valid = file_hash(root / result['glb']) == result['glb_sha256']
                    project_hash = file_hash(root / result['project'])
                    if project_hash != result['project_sha256']:
                        # Child projects are editable. An intentional normal
                        # Save must not turn a completed item into regeneration.
                        with zipfile.ZipFile(root / result['project']) as archive:
                            manifest = json.loads(archive.read('manifest.json'))
                            valid = valid and manifest.get('format') == 'Genie3D Project' and archive.testzip() is None
                            archive.getinfo('project.json')
                        if valid:
                            result.update(project_sha256=project_hash, project_modified=True)
                            db.execute('UPDATE items SET result=? WHERE id=?', (json.dumps(result), row['id']))
                except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile):
                    valid = False
                if not valid:
                    db.execute("UPDATE items SET status='QUEUED',progress=0,result=NULL,error='Saved artifacts missing or changed' WHERE id=?", (row['id'],))
            statuses = ('RUNNING', 'CANCELLED', 'FAILED') if retry_failed else ('RUNNING', 'CANCELLED')
            db.execute('UPDATE items SET status=\'QUEUED\',progress=0,error=NULL WHERE status IN (' + ','.join('?' for _ in statuses) + ')', statuses)

    def list_groups(self, limit: int = 100) -> list[dict]:
        if not self.root.exists():
            return []
        groups = []
        for path in self.root.glob(f'*/{GROUP_FILE}'):
            try:
                groups.append(group_metadata(path))
            except (OSError, ValueError, KeyError):
                continue
        groups.sort(key=lambda g: g['created_at'], reverse=True)
        summaries = []
        for group in groups[:limit]:
            try:
                summaries.append(self.summary(group['id']))
            except (OSError, ValueError, sqlite3.Error):
                continue
        return summaries
