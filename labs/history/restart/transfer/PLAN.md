# Does reuse still help outside this repository?

Take three historical release tags from other Python projects. Use their
16 consecutive first-parent commits ending at the indicated release,
including all regular files whose names end in the bytes `.py`. Keep
commits that do not change any selected path. Keep syntax errors as
data. Work from local bare repositories with no checkout. Do not import
or run the archived programs.

| Project | Release | Commit |
|---|---|---|
| Requests | [v2.32.3](https://github.com/psf/requests/releases/tag/v2.32.3) | [0e322af](https://github.com/psf/requests/commit/0e322af87745eff34caffe4df68456ebc20d9068) |
| Flask | [3.0.3](https://github.com/pallets/flask/releases/tag/3.0.3) | [c12a5d8](https://github.com/pallets/flask/commit/c12a5d874c5a014495eb2db8a73f40037bc813ac) |
| pytest | [8.2.2](https://github.com/pytest-dev/pytest/releases/tag/8.2.2) | [329d371](https://github.com/pytest-dev/pytest/commit/329d3712146e69c471be3e30883d54bdde2f76cb) |

These projects were chosen for familiarity and accessibility. They are
a convenience sample. We saw the results on our own revision window and
the sizes of the release trees before making this comparison. The main
question is whether keeping one generation across separate Python
processes beats a fresh evaluation for outlines in each of the three
windows. Report the three ratios separately, including losses. Run the
same comparison for byte, line and tab counts. Include the together
method for a caller given every revision at startup.

Keep the [original timing design](../PLAN.md), changing only the source
history. Use the [published driver](../trial.py), exact worker code,
same machine, CPython 3.13.18 and Git 2.56.0. Test Requests, Flask and
pytest in this order. Each job gets a warmup and all six method orders.
Use the ratio of median totals excluding warmup. Include all output,
startup, Git and disk cache operations. Exclude the initial Git clone,
verification, directory management and cleanup. No clearing of system
caches. Rerun only to address a failed check or interruption and record
any such event.

Publish all revision lists, workload counts and program hashes before
collecting timings. Record output sizes and digests alongside the clocks
and counts. Never copy third-party code into the published measurements.
For each window, require byte-for-byte agreement with full recomputation
during measurement. Rebuild the archived output digests from scratch
in a separate pass through Git using the [second reader](../rebuild.py).
Check each observed output against these records. Report overheads even
where the reduced work does not save time.
