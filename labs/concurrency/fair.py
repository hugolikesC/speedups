"""Weighted, capacity-aware scheduling of ready I/O jobs.

One event loop owns the queue. Keep payloads, running jobs and retry timers
outside it. A popped key can rejoin the ready queue when its timer expires.
The caller must reject jobs that exceed the total capacity.
"""

from collections import OrderedDict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field


def _check_tenant(tenant: str) -> None:
    if not isinstance(tenant, str) or not tenant:
        raise ValueError("tenant must be a nonempty string")


@dataclass(slots=True)
class _Lane:
    remaining: int
    jobs: OrderedDict[int, int] = field(default_factory=OrderedDict)
    bypasses: int = 0


class FairQueue:
    """Round-robin turns with FIFO service within each tenant.

    A tenant's weight is its maximum dispatches per turn, default one.
    Continuously backlogged tenants whose jobs always fit receive their
    relative weights in job counts over every full round. An empty tenant
    leaves the rotation and rejoins at the end on its next arrival.

    If a head job is too costly, a later tenant may use spare capacity.
    Each head can be passed at most max_bypass times. At that limit it
    blocks all later tenants until dispatched or cancelled. Earlier tenants
    retain their turns. With max_bypass=0 the queue waits for the first head.

    Cancellation and enqueue take expected O(1) time. Selection examines
    at most one head per active tenant. Queue storage is linear in ready
    jobs and configured weights, independent of the size of each weight.
    """

    def __init__(
        self, weights: Mapping[str, int] | None = None, max_bypass: int = 8
    ) -> None:
        if type(max_bypass) is not int or max_bypass < 0:
            raise ValueError("max_bypass must be a nonnegative integer")
        self._max_bypass = max_bypass
        self._weights = {} if weights is None else dict(weights)
        for tenant, weight in self._weights.items():
            _check_tenant(tenant)
            if type(weight) is not int or weight < 1:
                raise ValueError("weights must be positive integers")
        self._lanes: OrderedDict[str, _Lane] = OrderedDict()
        self._owners: dict[int, str] = {}

    def __len__(self) -> int:
        return len(self._owners)

    def add(self, key: int, tenant: str, cost: int) -> None:
        """Append a unique ready key with a positive cost in capacity units."""
        if type(key) is not int or key in self._owners:
            raise ValueError("key must be a unique integer")
        _check_tenant(tenant)
        if type(cost) is not int or cost < 1:
            raise ValueError("cost must be a positive integer")
        lane = self._lanes.get(tenant)
        if lane is None:
            lane = self._lanes[tenant] = _Lane(self._weights.get(tenant, 1))
        lane.jobs[key] = cost
        self._owners[key] = tenant

    def remove(self, key: int) -> bool:
        """Cancel a ready job without using a turn. Return False if absent."""
        if type(key) is not int:
            raise ValueError("key must be an integer")
        tenant = self._owners.pop(key, None)
        if tenant is None:
            return False
        lane = self._lanes[tenant]
        if next(iter(lane.jobs)) == key:
            lane.bypasses = 0
        del lane.jobs[key]
        if not lane.jobs:
            del self._lanes[tenant]
        return True

    def _candidates(self) -> Iterator[tuple[str, _Lane, int, int]]:
        for tenant, lane in self._lanes.items():
            key, cost = next(iter(lane.jobs.items()))
            yield tenant, lane, key, cost
            if lane.bypasses >= self._max_bypass:
                break

    def needed(self) -> int | None:
        """Minimum available units for pop to succeed, or None when empty."""
        best = None
        for _, _, _, cost in self._candidates():
            if cost == 1:  # Every admitted cost is a positive integer.
                return 1
            if best is None or cost < best:
                best = cost
        return best

    def pop(self, available_units: int) -> int | None:
        """Dispatch the first eligible key that fits, or leave the queue intact."""
        if type(available_units) is not int or available_units < 0:
            raise ValueError("available_units must be a nonnegative integer")
        if not available_units:
            return None
        skipped = []
        for tenant, lane, key, cost in self._candidates():
            if cost <= available_units:
                break
            skipped.append(lane)
        else:
            return None

        # Polling an idle queue never consumes another job's bypass allowance.
        for other in skipped:
            other.bypasses += 1
        del self._owners[key]
        del lane.jobs[key]
        lane.bypasses = 0
        lane.remaining -= 1
        if not lane.jobs:
            del self._lanes[tenant]
        elif lane.remaining == 0:
            lane.remaining = self._weights.get(tenant, 1)
            self._lanes.move_to_end(tenant)
        return key
