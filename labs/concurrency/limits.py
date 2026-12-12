"""Sliding I/O operation and work unit windows with optional adaptive concurrency.

All times use the injected monotonic clock in seconds. The controller never
sleeps. A scheduler can race delay() against its next completion, then call
acquire() to check all constraints and reserve a ticket atomically.
"""

import math
import sys
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock


def _count(name: str, value: int, minimum: int = 1) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _time_value(name: str, value: float) -> float:
    """Accept finite binary64 times, including exactly representable integers."""
    if type(value) is float and math.isfinite(value):
        return value
    if type(value) is int and abs(value) <= sys.float_info.max:
        converted = float(value)
        if converted == value:
            return converted
    raise ValueError(f"{name} must be exactly representable as a finite float")


def _seconds(name: str, value: float, *, allow_zero: bool = False) -> float:
    value = _time_value(name, value)
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"invalid {name} in seconds")
    return value


def _deadline(now: float, duration: float) -> float:
    """Least upward-rounded timestamp, requiring a finite usable wait."""
    if type(now) is not float:
        now = _time_value("clock", now)
    if type(duration) is not float:
        duration = _time_value("duration", duration)
    if duration < 0:
        raise ValueError("duration must be nonnegative")
    # FastTwoSum. Subtract the larger-magnitude operand first. If the
    # recovered smaller operand is short, addition rounded down.
    large, small = (now, duration) if abs(now) >= duration else (duration, now)
    end = large + small
    if end - large < small:
        end = math.nextafter(end, math.inf)
    if not math.isfinite(end):
        raise ValueError("deadline exceeds the finite clock range")
    # A negative origin can put a finite deadline beyond a finite wait.
    if now < 0 and (not math.isfinite(end - now) or now + sys.float_info.max < end):
        raise ValueError("wait exceeds the finite clock range")
    return end


@dataclass(slots=True)
class _Reservation:
    expires: float
    cost: int
    wave: int
    index: int = 0


_BLOCK = 8


class _Charges:
    """Fenwick tree over eight-row blocks in admission order.

    Zero-based tree node i holds totals for blocks i & (i+1) through i.
    The current partial block ends the tree, so ordinary appends touch
    just one number. A lookup scans at most one block after tree search.
    """

    def __init__(self):
        self.rows: list[_Reservation] = []
        self.tree: list[int] = []
        self.head = self.holes = self.released = self.used = 0

    def append(self, charge: _Reservation) -> None:
        pos = len(self.rows)
        charge.index = pos // _BLOCK
        self.rows.append(charge)
        self.used += charge.cost
        tree = self.tree
        if pos % _BLOCK:
            tree[-1] += charge.cost
            return
        # The new block begins with this charge. Fold in adjacent complete
        # nodes covering the rest of its Fenwick interval.
        j = len(tree)
        start = j & (j + 1)
        subtotal = charge.cost
        while j > start:
            subtotal += tree[j - 1]
            j &= j - 1
        tree.append(subtotal)

    def reconcile(self, charge: _Reservation, actual: int) -> None:
        refund = charge.cost - actual
        charge.cost = actual
        if actual == 0:
            self.holes += 1
        self.used -= refund
        tree = self.tree
        i = charge.index
        while i < len(tree):
            tree[i] -= refund
            i |= i + 1

    def expire(self, now: float) -> None:
        while self.head < len(self.rows):
            first = self.rows[self.head]
            if first.expires > now and first.cost:
                break
            if not first.cost:
                self.holes -= 1
            self.head += 1
            self.released += first.cost
            self.used -= first.cost
        # Include fully refunded interior rows. A long-lived first charge
        # must not pin arbitrarily many later refunds. Each rebuild removes
        # at least half the rows and refreshes unfinished ticket indices.
        dead = self.head + self.holes
        if dead >= 64 and 2 * dead >= len(self.rows):
            tail = self.rows[self.head:]
            self.rows = []
            self.tree = []
            self.head = self.holes = self.released = self.used = 0
            for charge in tail:
                if charge.cost:
                    self.append(charge)

    def release_time(self, needed: int) -> float:
        """First expiration releasing at least needed of the live units."""
        rows = self.rows
        if rows[self.head].cost >= needed:
            return rows[self.head].expires
        # Include the expired prefix in the target since its costs remain
        # in the tree until compaction. Skip blocks strictly below target.
        target = self.released + needed
        tree = self.tree
        n = len(tree)
        i = -1
        step = 1 << (n.bit_length() - 1)
        while step:
            j = i + step
            if j < n and tree[j] < target:
                target -= tree[j]
                i = j
            step >>= 1
        start = (i + 1) * _BLOCK
        for row in rows[start:start + _BLOCK]:
            target -= row.cost
            if target <= 0:
                return row.expires
        raise AssertionError("insufficient live charges")


class Controller:
    """Nonblocking gate for one shared quota.

    Each sliding window allows at most operations admissions. Each unit_window
    allows at most units of work. The latter duration defaults to the former.
    Omit either ceiling to skip tracking that budget. Without a unit budget,
    the single-operation ceiling is sys.maxsize. Reservations must be positive
    integers no greater than the single-operation ceiling.

    Clock readings and durations must have exact finite float representations.
    Deadlines round upward to the next representable timestamp when needed.
    A nonfinite deadline or wait raises ValueError before any reservation,
    refund or ticket closure.

    With adaptive=True, each group of limit successes earns one extra slot,
    capped at maximum. Setting slow_start=True adds a slot for each success
    until the first 429. The first 429 in each wave halves the slot limit,
    rounded down with a floor of one. Static mode holds initial fixed. Both
    modes honor all 429 cooldowns and count failed attempts against quota.

    Admission, expiration and ordinary completion take amortized constant
    time. A blocked delay query or a refund takes logarithmic time in the
    number of work charges, plus any pending expiration work.
    Storage grows with active tickets and enabled budgets. The operation
    window stores one timestamp per unexpired admission. The unit window
    retains at most twice the positive live charge count plus 64 records.
    """

    def __init__(
        self,
        operations: int | None = None,
        units: int | None = None,
        *,
        initial: int = 1,
        maximum: int = 8,
        window: float = 60.0,
        unit_window: float | None = None,
        adaptive: bool = True,
        slow_start: bool = False,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._operations = None if operations is None else _count("operations", operations)
        self._units = sys.maxsize if units is None else _count("units", units)
        self._limit = _count("initial", initial)
        self._maximum = _count("maximum", maximum)
        if initial > maximum:
            raise ValueError("initial must be <= maximum")
        if type(adaptive) is not bool:
            raise ValueError("adaptive must be a boolean")
        if type(slow_start) is not bool:
            raise ValueError("slow_start must be a boolean")
        self._window = _seconds("window", window)
        self._unit_window = (
            self._window if unit_window is None else _seconds("unit_window", unit_window)
        )
        self._adaptive = adaptive
        self._slow_start = slow_start
        self._clock = clock
        self._lock = Lock()
        self._last = self._cooldown = -math.inf
        self._wave = self._credit = self._ticket = 0
        self._active: dict[int, _Reservation] = {}
        self._expiries: deque[float] | None = None if operations is None else deque()
        self._charges = None if units is None else _Charges()

    @property
    def operations(self) -> int | None:
        return self._operations

    @property
    def units(self) -> int:
        """Single-operation cost ceiling. Defaults to sys.maxsize."""
        return self._units

    @property
    def limit(self) -> int:
        with self._lock:
            return self._limit

    @property
    def in_flight(self) -> int:
        with self._lock:
            return len(self._active)

    def _now(self) -> float:
        now = _time_value("clock", self._clock())
        if now < self._last:
            raise ValueError("clock must be finite and nondecreasing")
        return now

    def _refresh(self, now: float | None = None) -> float:
        if now is None:
            now = self._now()
        self._last = now
        if self._expiries is not None:
            while self._expiries and self._expiries[0] <= now:
                self._expiries.popleft()
        if self._charges is not None:
            self._charges.expire(now)
        return now

    def _available(self, now: float) -> int:
        if (
            len(self._active) >= self._limit
            or now < self._cooldown
            or (self._expiries is not None and len(self._expiries) == self._operations)
        ):
            return 0
        return self._units if self._charges is None else self._units - self._charges.used

    def available_units(self) -> int:
        """Largest reservation admissible now, or zero if blocked."""
        with self._lock:
            return self._available(self._refresh())

    def _check(self, cost: int) -> None:
        if _count("cost", cost) > self._units:
            raise ValueError("reservation exceeds units")

    def delay(self, cost: int) -> float:
        """Seconds to admission assuming no other changes.

        A full slot pool returns infinity, since a completion is required.
        Any completion can change this estimate, including by a work unit refund.
        """
        self._check(cost)
        with self._lock:
            now = self._refresh()
            if len(self._active) >= self._limit:
                return math.inf
            ready = max(now, self._cooldown)
            if self._expiries is not None and len(self._expiries) == self._operations:
                ready = max(ready, self._expiries[0])
            if self._charges is not None:
                needed = self._charges.used + cost - self._units
                if needed > 0:
                    ready = max(ready, self._charges.release_time(needed))
            wait = ready - now
            # Adding the returned delay to a floating clock must reach ready.
            return math.nextafter(wait, math.inf) if now + wait < ready else wait

    def acquire(self, cost: int) -> int | None:
        """Charge one attempt and reserve its work unit ceiling if capacity allows."""
        self._check(cost)
        with self._lock:
            now = self._now()
            # Validate both deadlines before changing either ledger.
            op_end = _deadline(now, self._window) if self._expiries is not None else 0.0
            unit_end = _deadline(now, self._unit_window) if self._charges is not None else 0.0
            if cost > self._available(self._refresh(now)):
                return None
            charge = _Reservation(unit_end, cost, self._wave)
            if self._expiries is not None:
                self._expiries.append(op_end)
            if self._charges is not None:
                self._charges.append(charge)
            self._ticket += 1
            self._active[self._ticket] = charge
            return self._ticket

    def finish(
        self,
        ticket: int,
        *,
        status: int = 200,
        retry_after: float | None = None,
        actual: int | None = None,
    ) -> None:
        """Close one ticket. Unknown or already closed tickets raise KeyError.

        Set actual to the final usage, from zero to the reservation.
        Unused units are refunded only while the original charge is live.
        Retry-After is a duration in seconds from this response. A missing
        duration on a 429 defaults to one second.
        """
        if not isinstance(status, int) or isinstance(status, bool):
            raise ValueError("status must be an integer")
        if retry_after is not None:
            retry_after = _seconds("retry_after", retry_after, allow_zero=True)
        with self._lock:
            if type(ticket) is not int:
                raise KeyError(ticket)
            charge = self._active[ticket]
            if actual is not None and _count("actual", actual, 0) > charge.cost:
                raise ValueError("actual usage exceeds reservation")
            now = self._now()
            if status == 429:
                cooldown = _deadline(now, 1.0 if retry_after is None else retry_after)
            self._refresh(now)
            del self._active[ticket]
            if (
                self._charges is not None
                and actual is not None
                and actual != charge.cost
                and charge.expires > now
            ):
                self._charges.reconcile(charge, actual)

            if status == 429:
                self._cooldown = max(self._cooldown, cooldown)
            # Every ticket outstanding at a cut belongs to the old wave.
            # Late replies still extend the cooldown but cannot change slots.
            if not self._adaptive or charge.wave != self._wave:
                return
            if status == 429:
                self._wave += 1
                self._credit = 0
                self._limit = max(1, self._limit // 2)
            elif 200 <= status < 300 and self._limit < self._maximum:
                self._credit += 1
                if (self._slow_start and self._wave == 0) or self._credit >= self._limit:
                    self._credit = 0
                    self._limit += 1
