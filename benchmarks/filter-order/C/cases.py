"""Three self-contained searches over synthetic event and alert records."""

import json
import random
import re
import struct


def _order_event(row):
    return row["channel"].startswith("orders.")


def _recent(row):
    return row["age_s"] <= 600


def _slow(row):
    return sum(json.loads(row["payload"])["stages_ms"]) >= 750


def _service_feed(rng):
    """Live traffic followed by a backlog delivery mixed with new arrivals."""
    rows = []
    orders = ("orders.cart.update", "orders.payments.capture", "orders.shipping.quote")
    other = ("catalogue.items.fetch", "inventory.stock.read", "reports.sales.export")
    for replay in (False, True):
        for _ in range(5400):
            # A queue incident produces extra fresh order events in both feeds.
            incident = rng.randrange(10) == 0
            recent_pct = 94 if incident or not replay else 12
            order_pct = 84 if incident or replay else 26
            fresh = rng.randrange(100) < recent_pct
            age = rng.randrange(601) if fresh else rng.randint(601, 86400)
            channel = rng.choice(orders if rng.randrange(100) < order_pct else other)
            queue = rng.randint(310, 860) if incident else rng.randint(1, 210)
            spans = [queue, rng.randint(25, 340), rng.randint(10, 180)]
            if rng.randrange(100) < (30 if replay else 9):
                spans.append(rng.randint(110, 470))
            rows.append({
                "age_s": age,
                "channel": channel,
                "payload": json.dumps({"stages_ms": spans}),
            })
    return rows


_RETRY = re.compile(r"^WARN output=[a-z]+ part=[0-9]+ retry=(?:busy|timeout)$", re.MULTILINE)


def _retry(row):
    return _RETRY.search(row["excerpt"]) is not None


def _unresolved(row):
    return row["status"] == "open"


def _overloaded(row):
    return sum(row["depths"]) > row["depth_limit"] * len(row["depths"])


def _exports(rng):
    """Export alerts with several log lines and six queue-depth samples."""
    rows = []
    for _ in range(10800):
        busy = rng.randrange(100) < 38
        limit = rng.randrange(20, 101)
        center = limit + rng.randint(-2, 15) if busy else limit - rng.randint(1, 17)
        depths = [max(0, center + rng.randint(-9, 9)) for _ in range(6)]
        status = "open" if rng.randrange(100) < (80 if busy else 54) else "closed"
        fmt = rng.choice(("csv", "pdf", "html"))
        lines = [f"INFO output={fmt} queued"]
        parts = rng.randint(2, 6)
        for part in range(1, parts + 1):
            if rng.randrange(100) < (32 if busy else 14):
                reason = rng.choice(("busy", "timeout", "quota", "locked"))
                lines.append(f"WARN output={fmt} part={part} retry={reason}")
            else:
                lines.append(f"INFO output={fmt} part={part} staged")
        rows.append({
            "status": status,
            "depths": depths,
            "depth_limit": limit,
            "excerpt": "\n".join(lines),
        })
    return rows


def _pending(row):
    return row["alarm"] > row["ack_through"]


def _confirmed(row):
    return row["reference_g"] < row["minimum_g"]


def _sustained(row):
    streak = 0
    for grams in struct.unpack(">12H", row["samples"]):
        streak = streak + 1 if grams < row["minimum_g"] else 0
        if streak == 3:
            return True
    return False


def _handoff(rng):
    """Six recent alarms per packing line at a shift change."""
    rows = []
    for line, minimum in enumerate((250, 500, 120, 750, 300, 400)):
        # Two lines with drift, two with brief dips, two with a scale offset.
        profile = ("drift", "dip", "offset")[line % 3]
        base = rng.randrange(200, 800)
        through = base + rng.randint(1, 4)
        for i in range(1, 7):
            width = rng.randint(1, 2) if profile == "dip" else rng.randint(3, 6)
            start = rng.randrange(13 - width)
            grams = [minimum + rng.randint(1, 9) for _ in range(12)]
            grams[start:start + width] = [minimum - rng.randint(1, 7) for _ in range(width)]
            sign = 1 if profile == "offset" else -1
            rows.append({
                "line": line,
                "alarm": base + i,
                "ack_through": through,
                "minimum_g": minimum,
                "reference_g": minimum + sign * rng.randint(1, 7),
                "samples": struct.pack(">12H", *grams),
            })
    rng.shuffle(rows)
    return rows


def cases(seed):
    """Generate independent rows and return the three queries in their given orders."""
    rng = random.Random(seed)
    return [
        ("c-service-feed", (_order_event, _recent, _slow), _service_feed(rng)),
        ("c-export-stalls", (_retry, _unresolved, _overloaded), _exports(rng)),
        ("c-shift-handoff", (_pending, _confirmed, _sustained), _handoff(rng)),
    ]
