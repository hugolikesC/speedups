"""Exact byte-record compression, random access and overlapping dictionary search."""
from .matcher import Matcher
from . import frontcode, phrases, prefix, histogram

__all__ = ["Matcher", "frontcode", "phrases", "prefix", "histogram"]
