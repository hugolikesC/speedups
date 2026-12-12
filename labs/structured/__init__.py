"""Compact JSON frames and selective table reads, using only the standard library."""
from .compact import format_of, pack, unpack, variants
from .indexed import IndexedTable
from .grouped import sum_by
from .periodic import sum_periodic

__all__ = ['IndexedTable', 'sum_by', 'sum_periodic', 'format_of', 'pack', 'unpack', 'variants']
