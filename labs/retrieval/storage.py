"""Persist an immutable local SparseBM25 index for later command-line searches.

The database contains normalized terms, document positions, binary64 impacts
and configuration. Keep the original corpus in the same order to resolve hits.
Treat the index as potentially sensitive because its vocabulary is searchable.
"""

from __future__ import annotations

import errno
import math
import operator
import os
import sqlite3
import sys
import tempfile
import zlib
from array import array
from collections import OrderedDict
from collections.abc import Iterator, Mapping
from contextlib import closing
from functools import partial
from pathlib import Path

if __package__:
    from .sparse import Posting, SparseBM25, _posting, tokenize
else:
    from sparse import Posting, SparseBM25, _posting, tokenize


_APP_ID = 0x424D3235  # ASCII BM25
_VERSION = 1
_FIELDS = "n, k1, b, width, head, packed, avgdl, nnz, vocabulary"


def _check_layout() -> None:
    if array("I").itemsize != 4 or array("d").itemsize != 8:
        raise RuntimeError("index requires 32-bit unsigned integers and binary64 doubles")


def _little(values: array) -> memoryview:
    if sys.byteorder != "little":
        values = values[:]
        values.byteswap()
    return memoryview(values).cast("B")


def _decode(kind: str, blob: bytes) -> array:
    values = array(kind)
    values.frombytes(blob)
    if sys.byteorder != "little":
        values.byteswap()
    return values


def _crc(term: str, ids, impacts) -> int:
    return zlib.crc32(impacts, zlib.crc32(ids, zlib.crc32(term.encode("utf-8"))))


def _rows(index: SparseBM25):
    for term, posting in index.postings.items():
        ids = _little(posting.ids)
        impacts = _little(posting.impacts)
        yield term, len(posting.ids), ids, impacts, _crc(term, ids, impacts)


def _write(index: SparseBM25, staged: Path) -> None:
    config = (index.n, index.k1, index.b, index.block_size, index.head_size,
              int(index.packed), index.avgdl, index.nnz, len(index.postings))
    with closing(sqlite3.connect(staged)) as db:
        # Commit the file header, schema and postings together.
        db.execute("BEGIN")
        db.execute(f"PRAGMA application_id = {_APP_ID}")
        db.execute(f"PRAGMA user_version = {_VERSION}")
        db.execute("CREATE TABLE config (n INTEGER, k1 REAL, b REAL, width INTEGER, "
                   "head INTEGER, packed INTEGER, avgdl REAL, nnz INTEGER, "
                   "vocabulary INTEGER)")
        db.execute("CREATE TABLE postings (term TEXT PRIMARY KEY, df INTEGER, "
                   "ids BLOB, impacts BLOB, crc INTEGER) WITHOUT ROWID")
        db.execute(f"INSERT INTO config ({_FIELDS}) VALUES (?,?,?,?,?,?,?,?,?)", config)
        db.executemany("INSERT INTO postings VALUES (?,?,?,?,?)", _rows(index))
        db.commit()


def save(index: SparseBM25, path: Path) -> None:
    """Publish a new database atomically, raising FileExistsError on collision.

    The target directory must support temporary files and local hard links.
    An interrupted build cannot expose a partly written index at path.
    """
    _check_layout()
    target = Path(path).absolute()
    if os.path.lexists(target):
        raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), os.fspath(target))
    with tempfile.TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / "index.sqlite"
        staged.touch(mode=0o600, exist_ok=False)
        try:
            _write(index, staged)
        except sqlite3.Error as error:
            raise OSError("could not write BM25 database") from error
        # An existing path, including one created during the build, wins.
        os.link(staged, target)


def _config(db: sqlite3.Connection, file_size: int) -> tuple:
    if db.execute("PRAGMA application_id").fetchone()[0] != _APP_ID:
        raise ValueError("unrecognized BM25 index")
    if db.execute("PRAGMA user_version").fetchone()[0] != _VERSION:
        raise ValueError("unsupported BM25 index version")
    db.execute("SELECT term, df, ids, impacts, crc FROM postings LIMIT 0")
    rows = db.execute(f"SELECT {_FIELDS} FROM config LIMIT 2").fetchall()
    if len(rows) != 1:
        raise ValueError("expected a single BM25 configuration")
    n, k1, b, width, head, packed, avgdl, nnz, vocabulary = rows[0]
    if not (
        all(type(v) is int for v in (n, width, head, packed, nnz, vocabulary))
        and all(type(v) is float and math.isfinite(v) for v in (k1, b, avgdl))
        and 0 <= n < 2**32 and k1 >= 0 and 0 <= b <= 1 and avgdl > 0
        and width > 0 and head >= 0 and packed in (0, 1)
        and 0 <= vocabulary <= nnz <= n * vocabulary and 12 * nnz <= file_size
    ):
        raise ValueError("invalid BM25 configuration")
    return rows[0]


class _Postings(Mapping[str, Posting]):
    """Load each requested term once per query, even with caching disabled."""

    def __init__(self, db: sqlite3.Connection, index: SparseBM25, vocabulary: int,
                 cache_size: int, cache_bytes: int, *, accelerators: bool):
        self.db = db
        self.vocabulary = vocabulary
        self.n = index.n
        self.max_df = min(index.n, index.nnz)
        self.build = partial(_posting, n=index.n, width=index.block_size,
                             head=index.head_size, packed=index.packed,
                             accelerators=accelerators)
        self.cache: OrderedDict[str, Posting] = OrderedDict()
        self.cache_size = cache_size
        self.cache_bytes = cache_bytes
        self.used = 0

    def __len__(self) -> int:
        return self.vocabulary

    def __iter__(self) -> Iterator[str]:
        for (term,) in self.db.execute("SELECT term FROM postings ORDER BY term"):
            yield term

    def _row(self, sql: str, term: str) -> tuple | None:
        try:
            return self.db.execute(sql, (term,)).fetchone()
        except sqlite3.DatabaseError as error:
            raise ValueError("unreadable BM25 posting") from error

    def frequency(self, term: str) -> int:
        cached = self.cache.get(term)
        if cached is not None:
            return len(cached.ids)
        row = self._row("SELECT df FROM postings WHERE term=?", term)
        if row is None:
            return 0
        if type(row[0]) is not int or not 1 <= row[0] <= self.max_df:
            raise ValueError("invalid document frequency")
        return row[0]

    def __getitem__(self, term: str) -> Posting:
        cached = self.cache.get(term)
        if cached is not None:
            self.cache.move_to_end(term)
            return cached
        row = self._row("SELECT df,ids,impacts,crc FROM postings WHERE term=?", term)
        if row is None:
            raise KeyError(term)
        df, raw_ids, raw_impacts, crc = row
        if not (
            type(df) is int and 1 <= df <= self.max_df
            and type(raw_ids) is bytes and len(raw_ids) == 4 * df
            and type(raw_impacts) is bytes and len(raw_impacts) == 8 * df
            and _crc(term, raw_ids, raw_impacts) == crc
        ):
            raise ValueError("invalid BM25 posting data")
        ids, impacts = _decode("I", raw_ids), _decode("d", raw_impacts)
        previous = -1
        for doc, weight in zip(ids, impacts):
            if not previous < doc < self.n or not math.isfinite(weight) or weight <= 0:
                raise ValueError("invalid document ID or score")
            previous = doc
        posting = self.build(ids, impacts)
        if self.cache_size and 12 * df <= self.cache_bytes:
            while len(self.cache) >= self.cache_size or self.used + 12 * df > self.cache_bytes:
                _, old = self.cache.popitem(last=False)
                self.used -= 12 * len(old.ids)
            self.cache[term] = posting
            self.used += 12 * df
        return posting


class DiskBM25(SparseBM25):
    """Read a saved index in a context manager, with one reader per thread.

    Opening checks the format and configuration. Posting checksums, IDs and
    impacts are validated on first use. The LRU cache bounds both term count
    and raw ID/impact bytes. Derived search structures and the active query
    use additional memory. A zero limit disables caching.

    For one-shot searches, single_query=True keeps ranked heads and skips
    rebuilding block bounds and packed lanes. Rankings and the saved packed
    setting are unchanged. Execution plans and work counters can differ.
    Repeated queries are allowed and may benefit from the default mode.
    """

    def __init__(self, path: Path, *, cache_size: int = 16, cache_bytes: int = 16 << 20,
                 single_query: bool = False):
        _check_layout()
        cache_size, cache_bytes = operator.index(cache_size), operator.index(cache_bytes)
        if min(cache_size, cache_bytes) < 0:
            raise ValueError("cache limits must be nonnegative")
        file = Path(path).absolute()
        size = file.stat().st_size
        try:
            db = sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)
        except sqlite3.Error as error:
            raise OSError("could not open BM25 database") from error
        try:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")  # Retain one consistent read snapshot.
            values = _config(db, size)
            n, k1, b, width, head, packed, self.avgdl, self.nnz, vocabulary = values
            self._configure(n, k1=k1, b=b, width=width, head=head, packed=bool(packed))
            self.postings = _Postings(db, self, vocabulary, cache_size, cache_bytes,
                                      accelerators=not single_query)
            self._closed = False
        except BaseException as error:
            db.close()
            if isinstance(error, sqlite3.DatabaseError):
                raise ValueError("invalid or unreadable BM25 database") from error
            raise

    def terms(self, query: str) -> list[str]:
        """Sort by document frequency without decoding the posting arrays."""
        if self._closed:
            raise ValueError("BM25 reader is closed")
        pairs = [(df, t) for t in set(tokenize(query)) if (df := self.postings.frequency(t))]
        return [term for _, term in sorted(pairs)]

    def close(self) -> None:
        if not self._closed:
            self.postings.db.close()
            self.postings.cache.clear()
            self.postings.used = 0
            self._closed = True

    def __enter__(self) -> DiskBM25:
        if self._closed:
            raise ValueError("BM25 reader is closed")
        return self

    def __exit__(self, *args) -> None:
        self.close()
