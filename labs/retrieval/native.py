"""Optional C++17 sparse BM25 scorer for immutable local text indexes.

Building is explicit. From this folder, on macOS use

    xcrun --sdk macosx clang++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -fPIC -dynamiclib native.cpp -o libbm25.dylib

On Linux use

    c++ -O3 -std=c++17 -fno-fast-math -ffp-contract=off -fPIC -shared native.cpp -o libbm25.so

Alternatively call build_library(destination) with a new .dylib or .so path
on a filesystem supporting hard links. Imports never compile code.
NativeBM25(index, library_path) supports concurrent readers.
Keep the source SparseBM25 immutable. The wrapper copies its postings once
into packed arrays and reuses 12 bytes of scratch per document per active
reader thread. A one-word search can read its exact cached hits directly.
For a long final posting, native ranking can use the same cached hits plus
the documents already touched by earlier terms. Each search returns a fresh
list of (document ID, score) pairs.

If all but the final posting together contain at least half as many entries
as there are documents, the optimized engine switches to a dense traversal.
It can fold a full last posting directly into this traversal.

search_scan and search_many_scan provide a same-library baseline. For any
query with a known term, these methods accumulate the complete matching
postings and rank every document through the same heap, zeros included.
Both engines return the earliest zero-score IDs directly for unknown terms.
"""
from __future__ import annotations

import ctypes as ct
import operator
import os
import subprocess
import sys
import threading
from array import array
from bisect import bisect_left
from collections.abc import Iterable
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .sparse import SparseBM25
else:
    from sparse import SparseBM25

Hit = tuple[int, float]


def build_library(destination: Path) -> Path:
    """Create a new .dylib or .so without replacing files or following links."""
    path = Path(destination)
    if path.suffix not in {".dylib", ".so"}:
        raise ValueError("destination must end in .dylib or .so")
    # Resolve the directory only. A dangling final link is also an existing
    # destination. The atomic link below handles concurrent creators.
    path = path.parent.resolve() / path.name
    if os.path.lexists(path):
        raise FileExistsError(f"{path} already exists, omit --build to reuse it")
    source = Path(__file__).with_name("native.cpp").resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    mac = sys.platform == "darwin"
    linker = "-dynamiclib" if mac else "-shared"
    compiler = ["xcrun", "--sdk", "macosx", "clang++"] if mac else ["c++"]
    if os.environ.get("CXX"):
        compiler = [os.environ["CXX"]]
    with TemporaryDirectory(dir=path.parent) as tmp:
        output = Path(tmp) / path.name
        subprocess.run(
            [*compiler, "-O3", "-std=c++17",
             "-fno-fast-math", "-ffp-contract=off", "-fPIC", linker,
             str(source), "-o", str(output)],
            check=True, env={**os.environ, "TMPDIR": tmp},
        )
        os.link(output, path)
    return path


class _Index(ct.Structure):
    _fields_ = [
        ("documents", ct.c_uint32), ("terms", ct.c_uint32),
        ("entries", ct.c_uint64), ("starts", ct.c_void_p),
        ("ids", ct.c_void_p), ("impacts", ct.c_void_p),
        ("heads", ct.c_uint64), ("head_starts", ct.c_void_p),
        ("positions", ct.c_void_p),
    ]


class _Hit(ct.Structure):
    _fields_ = [("score", ct.c_double), ("id", ct.c_uint32)]


class NativeBM25:
    """Rank exact positive posting sums and fill remaining slots with zeros."""

    def __init__(self, index: SparseBM25, library_path: Path):
        if not (0 <= index.n < 2**32 and len(index.postings) < 2**32):
            raise OverflowError("documents and distinct terms must fit uint32")
        lib = ct.CDLL(str(Path(library_path).resolve()))
        if getattr(lib, "retrieval_abi_version", lambda: None)() != 2:
            raise ValueError("incompatible library, rebuild from native.cpp")
        lib.retrieval_validate.argtypes = [ct.POINTER(_Index)]
        lib.retrieval_validate.restype = ct.c_int
        lib.retrieval_many.argtypes = [
            ct.POINTER(_Index), ct.c_uint64, ct.c_void_p, ct.c_uint64,
            ct.c_void_p, ct.c_uint32, ct.POINTER(ct.c_double),
            ct.POINTER(ct.c_uint32), ct.POINTER(_Hit),
        ]
        lib.retrieval_many.restype = ct.c_int
        self._scan = getattr(lib, "retrieval_many_scan", None)
        if self._scan is not None:
            self._scan.argtypes = lib.retrieval_many.argtypes
            self._scan.restype = ct.c_int

        starts, ids, impacts = array("Q", [0]), array("I"), array("d")
        if (starts.itemsize, ids.itemsize, impacts.itemsize) != (8, 4, 8):
            raise RuntimeError("native scoring needs 64-bit Q, 32-bit I and binary64 d")
        self._terms = index.terms
        self._postings = index.postings
        self._numbers = {}
        head_starts, positions = array("Q", [0]), array("I")
        for i, (word, posting) in enumerate(index.postings.items()):
            if len(posting.ids) != len(posting.impacts):
                raise ValueError("posting lengths differ")
            self._numbers[word] = i
            ids.extend(posting.ids)
            impacts.extend(posting.impacts)
            starts.append(len(ids))
            # Only keep a small directory into long, sorted postings.
            if len(posting.ids) >= 64:
                for doc, _ in getattr(posting, "head", ())[:32]:
                    positions.append(bisect_left(posting.ids, doc))
            head_starts.append(len(positions))
        # Keep owners alive and pin all buffers for the lifetime of the index.
        self._arrays = tuple(memoryview(a) for a in
                             (starts, ids, impacts, head_starts, positions))
        self._data = _Index(index.n, len(self._numbers), len(ids),
                            starts.buffer_info()[0], ids.buffer_info()[0],
                            impacts.buffer_info()[0], len(positions),
                            head_starts.buffer_info()[0], positions.buffer_info()[0])
        if not lib.retrieval_validate(ct.byref(self._data)):
            raise ValueError("invalid BM25 postings")
        self._lib = lib
        self._scratch = threading.local()

    def _limit(self, k: int) -> int:
        k = operator.index(k)
        if k < 0:
            raise ValueError("k must be nonnegative")
        return min(k, self._data.documents)

    def _rank(self, starts: array, terms: array, k: int, scan: bool):
        rank = self._scan if scan else self._lib.retrieval_many
        if rank is None:
            raise RuntimeError("rebuild from native.cpp to enable scan comparisons")
        local = self._scratch
        if not hasattr(local, "scores"):
            n = self._data.documents
            local.touched = (ct.c_uint32 * n)()
            local.scores = (ct.c_double * n)()
        count = len(starts) - 1
        output = (_Hit * (k * count))()
        ok = rank(
            ct.byref(self._data), count, starts.buffer_info()[0], len(terms),
            terms.buffer_info()[0], k, local.scores, local.touched, output,
        )
        if not ok:
            raise ValueError("invalid native query batch")
        return output

    def search(self, query: str, k: int = 5) -> list[Hit]:
        return self._search(query, k, False)

    def search_scan(self, query: str, k: int = 5) -> list[Hit]:
        """Use the native full-document scan for any known query terms."""
        return self._search(query, k, True)

    def _search(self, query: str, k: int, scan: bool) -> list[Hit]:
        k = self._limit(k)
        words = self._terms(query)
        if not k or not words:
            return [(i, 0.0) for i in range(k)]
        if not scan and len(words) == 1:
            head = getattr(self._postings[words[0]], "head", ())
            if k <= len(head):
                return list(head[:k])
        terms = array("I", map(self._numbers.__getitem__, words))
        output = self._rank(array("Q", [0, len(terms)]), terms, k, scan)
        return [(hit.id, hit.score) for hit in output]

    def search_many(self, queries: Iterable[str], k: int = 5) -> list[list[Hit]]:
        """Rank in bounded batches while preserving the input query order."""
        return self._many(queries, k, False)

    def search_many_scan(self, queries: Iterable[str], k: int = 5) -> list[list[Hit]]:
        """Use the native full-document scan in the same bounded batches."""
        return self._many(queries, k, True)

    def _many(self, queries: Iterable[str], k: int, scan: bool) -> list[list[Hit]]:
        if isinstance(queries, (str, bytes)):
            raise TypeError("expected an iterable of query strings")
        k = self._limit(k)
        if not k:
            # Match search() validation even on empty corpora.
            return [self.search(query, 0) for query in queries]
        batch_size = min(256, max(1, 65536 // k))
        source = iter(queries)
        result = []
        lookup = self._numbers.__getitem__
        while block := list(islice(source, batch_size)):
            starts, terms = array("Q", [0]), array("I")
            for query in block:
                terms.extend(map(lookup, self._terms(query)))
                starts.append(len(terms))
            if not terms:
                blank = [(i, 0.0) for i in range(k)]
                result.extend(blank.copy() for _ in block)
                continue
            output = self._rank(starts, terms, k, scan)
            for i in range(0, len(output), k):
                result.append([(hit.id, hit.score) for hit in output[i:i+k]])
        return result
