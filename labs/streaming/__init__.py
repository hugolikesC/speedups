"""Incremental readers for byte streams of SSE events, logs and NDJSON."""

from .consumer import FeedConsumer, FeedError, Metric, Summary, Update
from .lines import (
    LineLimitError,
    LineReader,
    NDJSONError,
    UnterminatedLineError,
    aiter_lines,
    iter_lines,
    iter_ndjson,
)
from .sse import SSEEvent, SSELimitError, SSEParser, aiter_events, iter_events

__all__ = [
    "SSEEvent", "SSELimitError", "SSEParser", "iter_events", "aiter_events",
    "LineLimitError", "LineReader", "NDJSONError", "UnterminatedLineError",
    "iter_lines", "aiter_lines", "iter_ndjson", "FeedConsumer", "FeedError",
    "Metric", "Summary", "Update",
]
