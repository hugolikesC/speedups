"""Check every answer against independent views, or run offline fixtures."""

import argparse
from hashlib import sha256
import json
import re

import cases

# Canonical snapshots, deltas, requests and answers from independent tree replay.
RESULT = "f07e5416e1bb874ef8dd4f2afcda0d4309487bbfef5b7a8be0b6accaec6d5a75"


def require(ok, where):
    if not ok:
        raise AssertionError(where)


def menu_reference(lab, state):
    choices = [f"labs/{lab}/{name}.md" for name in ("README", "TRANSFER", "HYBRID", "NEXT")]
    found = [p for p in choices if p in state]
    if not found:
        return None
    path = found[-1]
    text = state[path]
    rows = [path]
    fence = None
    for match in re.finditer(r"^(`{3}|~{3}|#{1,3} [^\r\n]*)", text, re.MULTILINE):
        token = match[1]
        if token.startswith("#"):
            if fence is None:
                number = text.count("\n", 0, match.start()) + 1
                rows.append(str(number) + "\t" + token.rstrip())
        elif fence is None:
            fence = token
        elif fence == token:
            fence = None
    return "\n".join(rows)


def card_reference(topic, state):
    catalog = json.JSONDecoder().decode(state["labs/catalog.json"])
    rows = []
    for lab, entry in catalog.items():
        fields = (lab.replace("_", " "), entry["description"])
        if not any(topic.casefold() in text.casefold() for text in fields):
            continue
        path, prose = "labs/catalog.json", fields[1]
        for name in ("SUMMARY", "TRANSFER_SUMMARY"):
            candidate = f"labs/{lab}/{name}.md"
            if candidate in state:
                path, prose = candidate, state[candidate]
        words = re.findall(r"\S+", re.sub(r"^[# \t\r\n]+", "", prose))
        rows.append((lab, path, " ".join(words[:24])))
    return "\n".join("\t".join(row) for row in sorted(rows))


def replay(streams, pinned=False):
    menus, searches = streams
    require((menus[0], searches[0]) == ("n-edition-outline", "n-topic-cards"), "names")
    require(menus[2] == searches[2] and menus[2] is not searches[2], "initial")
    require([d for d, _ in menus[3]] == [d for d, _ in searches[3]], "deltas")
    record = []
    views = ((menus, menu_reference, (388, 9, 7, 2, 0)),
             (searches, card_reference, (120, 16, 16, 7, 31)))
    for stream, reference, expected in views:
        name, evaluate, initial, frames = stream
        state, last, results = initial.copy(), {}, []
        requests = changed = different_reads = absence_only = same_output = 0
        for i, (delta, queries) in enumerate(frames):
            for key, value in delta.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            answers = []
            for q in queries:
                reads = {}

                def read(key):
                    require(type(key) is str, "read key")
                    reads[key] = state.get(key)
                    return reads[key]

                answer = evaluate(q, read)
                want = reference(q, state)
                require(type(answer) is type(want) and answer == want, (name, i, q))
                if q in last:
                    old, prior = last[q]
                    changed += old != answer
                    different_reads += prior.keys() != reads.keys()
                    modified = [v for k, v in prior.items() if state.get(k) != v]
                    if old != answer:
                        require(modified, "new answer with identical previous inputs")
                        absence_only += all(v is None for v in modified)
                    elif modified:
                        same_output += 1
                last[q] = (answer, reads)
                answers.append(answer)
            requests += len(queries)
            results.append([delta, queries, answers])
        record.append([initial, results])
        if pinned:
            stats = requests, changed, different_reads, absence_only, same_output
            require(stats == expected, stats)
    if pinned:
        payload = json.dumps(record, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
        require(sha256(payload.encode("ascii")).hexdigest() == RESULT, "history digest")


def synthetic():
    base = "labs/image_tools/"
    catalog = "labs/catalog.json"
    start = {catalog: '{"image_tools":{"description":"Exact search"}}',
             base + "README.md": "# Intro\n```sh\n## hidden\n```\n### Guide",
             base + "SUMMARY.md": "# First\nPreview"}
    edits = [start, {base + "TRANSFER.md": "~~~\n# hidden\n~~~\n# New",
                     base + "TRANSFER_SUMMARY.md": " ".join(map(str, range(32)))},
             {base + "NEXT.md": "", base + "TRANSFER_SUMMARY.md": None},
             {base + "NEXT.md": None, base + "SUMMARY.md": None},
             {base + "TRANSFER.md": None, catalog: "{}"}]
    replay(cases._streams(edits))
    require(cases.outline("image_tools", start.get) ==
            base + "README.md\n1\t# Intro\n5\t### Guide", "code fence")
    require(cases.cards("IMAGE TOOLS", start.get) ==
            "image_tools\t" + base + "SUMMARY.md\tFirst Preview", "catalog search")
    require(cases.outline("missing", start.get) is None, "absent guide")
    require(cases.cards("search", {}.get) is None, "absent catalog")
    require(cases.cards("search", {catalog: "{"}.get) is None, "bad catalog")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--synthetic", action="store_true", help="no Git required")
    mode.add_argument("--repo", help="local speedups checkout containing the pinned blobs")
    args = cli.parse_args()
    synthetic()
    print("PASS synthetic publication, fallback, removal and missing files")
    if not args.synthetic:
        try:
            replay(cases.cases(0, repo=args.repo), pinned=True)
        except RuntimeError as error:
            raise SystemExit(str(error)) from None
        print("PASS 12 editions, 388 outlines and 120 card lists")
