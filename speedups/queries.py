"""A sequential, quote-based choice between direct and prepared queries."""
from __future__ import annotations

from typing import Callable, Generic, NamedTuple, TypeVar, cast

Q = TypeVar("Q")
S = TypeVar("S")
R = TypeVar("R")


class QueryCosts(NamedTuple):
    """Cumulative quoted costs for successful calls since the last reset."""

    requests: int
    prepared_calls: int
    built_at: int | None  # one-based request number
    direct: int          # every request processed directly
    eager: int           # build immediately and use prepared for every request
    optimum: int         # best of direct and building with free choice of route
    online: int          # this rule, including construction if it happened


def _cost(value: int) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("Use nonnegative integer costs in one common unit")
    return value


class AdaptiveQuery(Generic[Q, S, R]):
    """Prepare once when the next direct query would exhaust the setup budget.

    Both routes must give interchangeable answers on a fixed input snapshot.
    quote(q) returns (direct_cost, prepared_cost) before either route runs.
    Only successful calls enter the accounting. A failed first prepared call
    discards the provisional state. Use sequentially, with independent callbacks.
    """

    def __init__(
        self,
        direct: Callable[[Q], R],
        build: Callable[[], S],
        prepared: Callable[[S, Q], R],
        *,
        build_cost: int,
        quote: Callable[[Q], tuple[int, int]],
    ):
        self._direct = direct
        self._build = build
        self._prepared = prepared
        self._setup = _cost(build_cost)
        self._quote = quote
        self._running = False
        self.reset()

    def reset(self) -> None:
        """Drop prepared state and start a fresh accounting period."""
        if self._running:
            raise RuntimeError("Cannot reset during a query")
        self._state: S | None = None
        self._built_at: int | None = None
        self._requests = self._prepared_calls = 0
        self._raw = self._ready = self._savings = self._paid = 0

    @property
    def costs(self) -> QueryCosts:
        """Return a snapshot. Eager includes a build even for an empty stream."""
        setup = self._setup
        return QueryCosts(
            self._requests, self._prepared_calls, self._built_at,
            self._raw, setup + self._ready,
            self._raw - max(self._savings - setup, 0), self._paid,
        )

    def query(self, request: Q) -> R:
        """Answer the next request without looking ahead or running both routes."""
        if self._running:
            raise RuntimeError("Cannot call the same AdaptiveQuery recursively")
        self._running = True
        try:
            d, p = self._quote(request)
            d, p = _cost(d), _cost(p)
            savings = self._savings + (d - p if d > p else 0)
            paid = d
            if p < d and (self._built_at is not None or savings >= self._setup):
                if self._built_at is None:
                    state = self._build()
                    answer = self._prepared(state, request)
                    self._state = state
                    self._built_at = self._requests + 1
                    paid = self._setup + p
                else:
                    answer = self._prepared(cast(S, self._state), request)
                    paid = p
                self._prepared_calls += 1
            else:
                answer = self._direct(request)
            self._requests += 1
            self._raw += d
            self._ready += p
            self._savings = savings
            self._paid += paid
            return answer
        finally:
            self._running = False
