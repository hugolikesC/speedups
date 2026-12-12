"""Run deterministic Cascade correctness checks without external packages."""

if __package__:
    from . import bench, grouping_test, range_group_test, redteam, rowfilter_test, table_test
else:
    import bench
    import grouping_test
    import range_group_test
    import redteam
    import rowfilter_test
    import table_test


def run():
    if not __debug__:
        raise RuntimeError("Run check.py with assertions enabled")
    rowfilter_test.run()
    print("Ordered filter, lazy limit and reusable plan checks passed")
    grouping_test.run()
    range_group_test.run()
    print("Grouped scan and prefix window checks passed")
    count = table_test.run()
    print(f"Table passed {count:,} differential comparisons plus validation and isolation checks")
    counts = redteam.run()
    print(f"Bounded JSON and prepared query interface passed {sum(counts.values()):,} checks")
    try:
        import sqlite3
    except ImportError:
        use_sql = False
        print("Skipping optional SQLite checks because sqlite3 is unavailable")
    else:
        use_sql = True
        if __package__:
            from . import sqlite_reference_test
        else:
            import sqlite_reference_test
        n = sqlite_reference_test.run()
        print(f"SQLite {sqlite3.sqlite_version} passed {n} independent comparisons")
    bench.run(size=90, count=4, repeats=1, sqlite=use_sql)
    print("All benchmark methods matched on a small fixture")


if __name__ == "__main__":
    run()
