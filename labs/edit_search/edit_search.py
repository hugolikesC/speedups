"""Exact Unicode Levenshtein matches, with an optional lossless segment index."""
from array import array
import ctypes as c
from functools import lru_cache
from itertools import accumulate
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Lock
from typing import NamedTuple
import weakref

LIMIT = (1 << 29)-1
MAX_RADIUS = 8
METHODS = ("auto", "scan", "plain")
UTF32 = "utf-32-le" if sys.byteorder == "little" else "utf-32-be"


class Match(NamedTuple):
    distance: int
    index: int
    word: str


class Stats(NamedTuple):
    length_eligible: int
    probes: int
    postings: int
    candidates: int
    rejected: int
    scored: int
    bit_parallel: int
    banded: int
    used_index: int
    fallback: int
    index_candidates: int
    index_scored: int


class Result(NamedTuple):
    matches: tuple
    stats: Stats


def build(directory):
    """Build the optional reusable library file with a local C++17 compiler."""
    def flags(key, default=""):
        return shlex.split(os.getenv(key, default))
    mac = sys.platform == "darwin"
    output = Path(directory).resolve() / ("edit-search.dylib" if mac else "edit-search.so")
    cpp = flags("CPPFLAGS")
    if mac and "SDKROOT" not in os.environ and "-isysroot" not in cpp:
        sdk = subprocess.check_output(["xcrun","--show-sdk-path"],text=True).strip()
        cpp.extend(["-isysroot",sdk])
    command = (flags("CXX","c++") + cpp + flags("CXXFLAGS","-std=c++17 -O3 -Wall -Wextra")
               + ["-fPIC","-dynamiclib" if mac else "-shared",
                  str(Path(__file__).with_name("core.cpp"))] + flags("LDFLAGS")
               + ["-o",str(output)])
    subprocess.run(command,check=True)
    return output


class _Hit(c.Structure):
    _fields_ = [("distance",c.c_uint32),("index",c.c_uint32)]


class Engine:
    """A trusted compiled library that can serve several catalogs."""
    def __init__(self,path):
        if array("I").itemsize != 4 or array("Q").itemsize != 8 or c.sizeof(c.c_void_p) != 8:
            raise RuntimeError("expected 64-bit Python with 32-bit I and 64-bit Q arrays")
        lib = self.lib = c.CDLL(str(Path(path).resolve()))
        addr,u32,u64,i32 = c.c_void_p,c.c_uint32,c.c_uint64,c.c_int
        out = c.POINTER(u64)
        lib.ed_build.argtypes = [addr,u64,addr,u32,i32,out]
        lib.ed_build.restype = addr
        lib.ed_drop.argtypes = [addr]
        lib.ed_drop.restype = None
        lib.ed_search.argtypes = [addr,addr,i32,i32,i32,i32,c.POINTER(c.POINTER(_Hit)),out,out]
        lib.ed_search.restype = i32


@lru_cache(maxsize=1)
def default_engine():
    """Compile and load once per Python process."""
    with TemporaryDirectory(prefix="edit-engine-") as tmp:
        return Engine(build(tmp))


def _packed(text):
    codes = array("I")
    codes.frombytes(text.encode(UTF32,"surrogatepass"))
    return codes


def _radius(k, upper):
    if type(k) is not int or k<0 or k>upper:
        raise ValueError(f"radius must be an integer in [0,{upper}]")
    return k


class Catalog:
    """Index original spellings and preserve duplicates and all distance ties."""
    def __init__(self, words, *, indexed_radius=2, engine=None):
        if isinstance(words,(str,bytes)):
            raise TypeError("pass a collection of strings")
        self._words = tuple(words)
        if any(type(w) is not str for w in self._words):
            raise TypeError("words must be strings")
        if len(self._words) >= (1<<32)-1 or any(len(w)>LIMIT for w in self._words):
            raise ValueError("catalog exceeds supported size")
        k = -1 if indexed_radius is None else _radius(indexed_radius,MAX_RADIUS)
        if k >= 0 and (k+1)*sum(len(w)>k for w in self._words) >= (1<<32)-1:
            raise ValueError("too many segment postings")
        self._engine = default_engine() if engine is None else engine
        offsets = array("Q",accumulate(map(len,self._words),initial=0))
        text = _packed("".join(self._words))
        size = c.c_uint64()
        self._lock = Lock()
        lib = self._engine.lib
        self._handle = lib.ed_build(text.buffer_info()[0],len(text),offsets.buffer_info()[0],
                                    len(self._words),k,c.byref(size))
        if not self._handle:
            raise MemoryError("native catalog construction failed")
        self._release = weakref.finalize(self,lib.ed_drop,self._handle)
        self.index_bytes = size.value
        self.indexed_radius = indexed_radius

    def __len__(self):
        return len(self._words)

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def close(self):
        with self._lock:
            self._release()

    def within(self, query, radius, *, method="auto"):
        """All matches within radius, sorted by (distance, original index)."""
        return self._search(query,_radius(radius,LIMIT),False,method)

    def nearest(self, query, max_distance=None, *, method="auto"):
        """All globally nearest ties, optionally restricted to a maximum distance."""
        k = -1 if max_distance is None else _radius(max_distance,LIMIT)
        return self._search(query,k,True,method)

    def _search(self, query, k, nearest, method):
        if type(query) is not str:
            raise TypeError("query must be a string")
        if len(query)>LIMIT:
            raise ValueError("query is too long")
        strategy = METHODS.index(method)
        text = _packed(query)
        hits = c.POINTER(_Hit)()
        count = c.c_uint64()
        stats = (c.c_uint64*len(Stats._fields))()
        with self._lock:
            if not self._release.alive:
                raise RuntimeError("catalog is closed")
            code = self._engine.lib.ed_search(
                self._handle,text.buffer_info()[0],len(text),k,nearest,strategy,
                c.byref(hits),c.byref(count),stats)
            if code:
                raise RuntimeError(f"native search failed with status {code}")
            result = tuple(Match(h.distance,h.index,self._words[h.index])
                           for h in hits[:count.value]) if count.value else ()
        return Result(result,Stats(*stats))


if __name__ == "__main__":
    words = ["Mira bag 12","Mira bag 12","Mira bag 13","Míra bag 12","東京 12"]
    with Catalog(words) as catalog:
        for term in ("Mira bg 12","東京 11","unrelated"):
            print(repr(term),catalog.nearest(term))
