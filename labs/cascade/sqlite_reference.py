"""Optional in-memory SQLite baseline for the Cascade benchmark fixture.

Assume ordinary typed rows in nondecreasing t order. Each active flag is a
bool. Integers, parameters and every partial sum fit SQLite's signed 64-bit
range. The insertion sequence breaks timestamp ties. The benchmark measures
matching Python lists of dicts or scalar integer counts.

The SQLite import is deferred so the main package works without sqlite3.
"""
from __future__ import annotations


_LOOKUP = """
    SELECT t, amount FROM events
    WHERE active = 1 AND account = ? AND amount >= ?
    ORDER BY seq LIMIT 8
"""
_INTERVAL = """
    SELECT account, amount FROM events
    WHERE active = 1 AND t >= ? AND t < ?
    ORDER BY t, seq LIMIT 12
"""
_TOTALS = """
    SELECT region, COUNT(*), SUM(amount) FROM events
    WHERE t >= ? AND t < ?
    GROUP BY region ORDER BY MIN(seq)
"""
_BAND = """
    SELECT t, amount FROM events
    WHERE active = 1 AND amount >= ? AND amount < ?
    ORDER BY seq LIMIT 8
"""
_COUNTS = """
    SELECT COUNT(*) FROM events
    WHERE active = ? AND region <> ? AND region <> ? AND t >= ? AND t < ?
"""
_EARLY = """
    SELECT t, amount FROM events
    WHERE active = 1 AND amount >= ?
    ORDER BY t, seq LIMIT 8
"""


class SqlReference:
    """Build once, query repeatedly, then call close()."""

    def __init__(self, rows):
        import sqlite3

        db = sqlite3.connect(":memory:")
        try:
            db.execute("PRAGMA temp_store = MEMORY")
            db.execute("""
                CREATE TABLE events (
                    seq INTEGER PRIMARY KEY, t INTEGER NOT NULL,
                    account INTEGER NOT NULL, region TEXT NOT NULL,
                    active INTEGER NOT NULL, amount INTEGER NOT NULL
                )
            """)
            db.executemany("""
                INSERT INTO events (t, account, region, active, amount)
                VALUES (:t, :account, :region, :active, :amount)
            """, rows)
            # Keep active postings in output order, including their projections.
            # The region-first index can group wide intervals without a group
            # sort. ANALYZE lets the planner see the small number of regions.
            db.executescript("""
                CREATE INDEX active_account ON events(account, seq, amount, t)
                    WHERE active = 1;
                CREATE INDEX active_time ON events(t, seq, account, amount)
                    WHERE active = 1;
                CREATE INDEX active_amount ON events(amount, seq, t)
                    WHERE active = 1;
                CREATE INDEX region_time ON events(region, t, amount);
                CREATE INDEX active_time_region ON events(active, t, region);
                ANALYZE events;
            """)
        except BaseException:
            db.close()
            raise
        self._db = db

    def lookup(self, query):
        return [{"t": t, "amount": amount} for t, amount in self._db.execute(_LOOKUP, query)]

    def interval(self, query):
        return [{"account": key, "amount": amount}
                for key, amount in self._db.execute(_INTERVAL, query)]

    def totals(self, query):
        return [{"key": key, "count": count, "sum": total}
                for key, count, total in self._db.execute(_TOTALS, query)]

    def band(self, query):
        return [{"t": t, "amount": amount} for t, amount in self._db.execute(_BAND, query)]

    def counts(self, query):
        return self._db.execute(_COUNTS, query).fetchone()[0]

    def early(self, query):
        return [{"t": t, "amount": amount} for t, amount in self._db.execute(_EARLY, query)]

    def close(self):
        self._db.close()
