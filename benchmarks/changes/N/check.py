"""Replay both streams against separate Markdown and Python reference views."""

import argparse
import ast
from hashlib import sha256
import json

import cases

JOURNAL = "83f9a23c70852a397fa78f7afddc8d493d625c9669c71186bcbe09579eef8360"


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def reference_links(page, state):
    # Split on the delimiter, then reduce components without a path library.
    targets = {}
    for tail in state["text:" + page].split("](")[1:]:
        target, end, _ = tail.partition(")")
        if not end or "(" in target or any(c.isspace() for c in target):
            continue
        rel = target.partition("#")[0]
        if not rel or rel[0] == "/" or not rel.isascii():
            continue
        if any(not (c.isalnum() or c in "._-/") for c in rel):
            continue
        parts = page.split("/")[:-1]
        for part in rel.split("/"):
            if part == "..":
                if not parts:
                    break
                parts.pop()
            elif part and part != ".":
                parts.append(part)
        else:
            key = "/".join(parts) or "."
            targets[key] = state.get("oid:" + key, "-")
    return "\n".join(f"{p}\t{targets[p]}" for p in sorted(targets))


def python_index(source):
    # AST only. No importing or executing the files being indexed.
    imports, definitions = [], {}
    for stmt in ast.parse(source).body:
        if isinstance(stmt, (ast.ClassDef, ast.FunctionDef)):
            definitions[stmt.name] = stmt.lineno
        if not isinstance(stmt, ast.ImportFrom):
            continue
        if stmt.level == 1:
            module = stmt.module
        elif stmt.module == "speedups":
            module = None
        elif stmt.module and stmt.module.startswith("speedups."):
            module = stmt.module.split(".", 1)[1]
        else:
            continue
        for alias in stmt.names:
            require(not alias.asname and alias.name != "*", "unsupported import")
            imports.append((alias.name, module))
    return imports, definitions


def reference_jumps(client, index):
    exports = dict(index.get("speedups/__init__.py", ([], {}))[0])
    lines = []
    for symbol, module in index[client][0]:
        module = module or exports.get(symbol)
        path = f"speedups/{module}.py" if module else "-"
        number = index[path][1].get(symbol, 0) if path in index else 0
        lines.append(f"{symbol}\t{path}\t{number}")
    return "\n".join(lines)


def replay(streams, public=False):
    links, jumps = streams
    require([links[0], jumps[0]] == ["n-link-manifests", "n-import-jumps"], "names")
    require(links[2] == jumps[2] == {}, "initial state")
    state, index, last = {}, {}, {}
    digest = sha256()
    counts = [[0, 0, 0], [0, 0, 0]]
    rows = [0, 0]

    def read(key):
        require(type(key) is str, "read argument")
        return state.get(key)

    for frame, (left, right) in enumerate(zip(links[3], jumps[3], strict=True)):
        delta, pages = left
        other, clients = right
        require(type(delta) is type(other) is dict and delta == other and delta is not other,
                "journals")
        digest.update(json.dumps([delta, pages, clients], sort_keys=True,
                                 separators=(",", ":")).encode("ascii") + b"\n")
        for key, value in delta.items():
            require(type(key) is str and (value is None or type(value) is str), "key/value")
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
            if key.startswith("text:") and key.endswith(".py"):
                if value is None:
                    index.pop(key[5:], None)
                else:
                    index[key[5:]] = python_index(value)
        for i, (view, requests, eligible) in enumerate(((links, pages, cases.PAGES),
                                                       (jumps, clients, cases.CLIENTS))):
            require(requests == sorted(q for q in eligible if "text:" + q in state), "requests")
            for q in requests:
                want = reference_links(q, state) if i == 0 else reference_jumps(q, index)
                got = view[1](q, read)
                require(type(got) is str and got == want, (frame, q))
                rows[i] += len(got.splitlines())
                counts[i][0] += 1
                if q in last and last[q] != got:
                    counts[i][1] += 1
                    counts[i][2] += "text:" + q not in delta
                last[q] = got
    if public:
        require(digest.hexdigest() == JOURNAL, "wrong journal or request order")
        require(counts == [[104, 78, 30], [280, 13, 4]], counts)
        require(rows == [3310, 653], rows)
    return counts


def synthetic():
    page, client = "reports/README.md", "examples/utilization.py"
    a, b = "speedups/adaptive.py", "speedups/flight.py"
    bodies = {
        "m": "[A](../speedups/adaptive.py#tip) [again](../speedups/./adaptive.py) "
             "[all](../speedups/) [up](../../ignored) [site](https://example.invalid)",
        "c": "from speedups import Tool\n",
        "p": "from .adaptive import Tool\n",
        "q": "from .flight import Tool\n",
        "a": "class Tool:\n    pass\n",
        "b": "# header\n\ndef Tool():\n    pass\n",
    }
    edits = [{page: "m", client: "c", cases.INIT: "p", "speedups": "tree", a: "a"},
             {a: None}, {cases.INIT: "q", b: "b"}, {cases.INIT: None},
             {cases.INIT: "p", a: "a"}, {page: None, client: None}]
    streams = list(cases._streams(edits, bodies))
    replay(streams)
    state = {}
    expected = ["adaptive.py\t1", "adaptive.py\t0", "flight.py\t3", "-\t0",
                "adaptive.py\t1", None]
    for (delta, _), suffix in zip(streams[0][3], expected, strict=True):
        for key, value in delta.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        if suffix is not None:
            oid = state.get("oid:" + a, "-")
            want = f"speedups\ttree\n{a}\t{oid}"
            require(cases.link_manifest(page, state.get) == want, "link removal")
        answer = cases.import_jumps(client, state.get)
        require(answer is None if suffix is None else answer.endswith(suffix), "rebind")
    require(cases.link_manifest(page, state.get) is None, "removed page")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--synthetic", action="store_true", help="skip the Git replay")
    mode.add_argument("--repo", help="local speedups checkout with the pinned history")
    args = parser.parse_args()
    synthetic()
    print("PASS synthetic edits, missing targets, redirection and deletion")
    if not args.synthetic:
        try:
            result = replay(cases.cases(0, repo=args.repo), public=True)
        except RuntimeError as error:
            raise SystemExit(str(error)) from None
        print("PASS pinned history. Requests, changed outputs, dependency-only changes", result)
