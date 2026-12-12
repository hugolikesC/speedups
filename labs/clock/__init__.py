"""Polynomial clock kernels with an optional local C++ backend."""

from .kernel import PythonClock, block
from .native import NativeClock

__all__ = ("PythonClock","NativeClock","block")
from .rotation import ordered_products

__all__ += ("ordered_products",)
