"""Exact top-k over sparse real vectors. No nonstandard dependencies."""

from .index import SearchStats, SparseVectorIndex

__all__ = ["SparseVectorIndex", "SearchStats"]
