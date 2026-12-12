"""Use the independent correctness suite before any joint timing."""
from __future__ import annotations

import json
import platform
import sys

from compare import FIXED, HERE, IMPLEMENTATIONS, ROOT, adaptive, digest, load


def main():
    manifest = json.loads((HERE / "sources.json").read_bytes())
    suite = HERE / "S/check.py"
    if digest(suite) != manifest[suite.relative_to(ROOT).as_posix()]:
        raise ValueError("correctness suite has changed")
    passed, failures, checks = [], {}, {}
    audit = load(suite).audit
    methods = {**FIXED, "adaptive": adaptive}
    for name in IMPLEMENTATIONS:
        path = HERE / name / "candidate.py"
        if digest(path) != manifest[path.relative_to(ROOT).as_posix()]:
            raise ValueError(f"candidate {name} has changed")
        methods[name] = load(path).run
    for name, method in methods.items():
        try:
            checks[name] = audit(method)
        except Exception as exc:
            if name in FIXED:
                raise
            failures[name] = f"{type(exc).__name__}: {exc}"
        else:
            if name not in FIXED:
                passed.append(name)
        print(name, failures.get(name, "passed"), file=sys.stderr)
    data = {"python": platform.python_version(), "passed": passed, "failed": failures,
            "checks": checks, "suite_sha256": digest(suite)}
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
