"""Local, exact BM25 text search. Optional native and disk modules are lazy."""

from .excerpts import PreparedExcerpts, prepare_excerpts
from .sparse import SearchStats, SparseBM25, search_batch, tokenize

__all__ = ["PreparedExcerpts", "SearchStats", "SparseBM25", "prepare_excerpts",
           "search_batch", "tokenize"]
