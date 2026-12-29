"""Source selection and independent line-by-line heading and path references."""
from collections import Counter
import re

from corpus import digest, need, wire

INLINE = re.compile(r"(?P<code>`+)[^`\n]*(?P=code)|(?<![!\\])\[[^\[\]\n]*\]\((?P<ref>[^()\s<>]+)\)")
LOCAL = re.compile(r"[a-zA-Z0-9_./-]*")
CLOSING = re.compile(r"(?:^|[ \t]+)#+\Z")
CASES = ("All", "Unique")


def classify(literal):
    path = literal.partition("#")[0]
    if path.startswith("/") or ":" in path:
        return "external"
    if not LOCAL.fullmatch(path):
        return "other"
    if not path and literal.startswith("#"):
        return "self"
    if path.endswith("/"):
        return "directory"
    return "file" if path.endswith(".md") else "other"


def canonical(source, literal):
    """Collapse dot components manually, without calling the timed path resolver."""
    path = literal.split("#", 1)[0]
    if not path:
        return source
    parts = source.split("/")[:-1]
    for token in path.split("/"):
        if token in ("", "."):
            continue
        if token == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(token)
    if path.endswith("/"):
        parts.append("README.md")
    return "/".join(parts)


def parse(text):
    """Return headings, matched inline destinations with code-point spans, and fence counts."""
    titles, links, active, fences, offset = [], [], "", 0, 0
    for line in text.split("\n"):
        start = offset
        offset += len(line)+1
        body = line.lstrip(" ")
        shallow = len(line) - len(body) <= 3
        if shallow and body.startswith(("`", "~")):
            rest = body.lstrip(body[0])
            marker = body[:len(body)-len(rest)]
            if not active and len(marker) >= 3:
                active = marker
                fences += 1
                continue
            if active and marker.startswith(active) and not rest.strip(" \t"):
                active = ""
                continue
        if active:
            continue
        if shallow and body.startswith("#"):
            rest = body.lstrip("#")
            level = len(body)-len(rest)
            if level <= 6 and (not rest or rest[0] in " \t"):
                title = CLOSING.sub("", rest.strip(" \t")).rstrip(" \t")
                titles.append((level, title))
        if "](" in line:
            for match in INLINE.finditer(line):
                if match["ref"]:
                    links.append((start+match.start(), start+match.end(), match["ref"]))
    return tuple(titles), links, fences, bool(active)


def resolved(spans, files, case):
    seen = set()
    for source, ordinal, _, _, literal, target in spans:
        if target in files and (case == "All" or target not in seen):
            yield (source, ordinal, literal), target
            seen.add(target)


def case_stats(spans, targets, case):
    pairs = list(resolved(spans, targets, case))
    events, names = zip(*pairs)
    return dict(rows=len(events), distinct_inputs=len(set(events)), sources=len({e[0] for e in events}),
                literals=len({e[2] for e in events}), targets=len(set(names)),
                source_targets=len(set(zip((e[0] for e in events), names))),
                input=digest(wire(events)), paths=digest(wire(names)),
                target_bytes=sum(targets[n][0] for n in names),
                heading_rows=sum(targets[n][1] for n in names),
                heading_index=digest(wire([(n, targets[n][2]) for n in names])))


def analyze(docs):
    all_heads, spans = {}, []
    kinds = Counter()
    fences = 0
    for source, text in sorted(docs.items()):
        titles, links, count, unclosed = parse(text)
        need(not unclosed, "unclosed document fence")
        all_heads[source] = titles
        fences += count
        for ordinal, (start, end, literal) in enumerate(links, 1):
            kind = classify(literal)
            kinds[kind] += 1
            if kind in ("external", "other"):
                continue
            dest = canonical(source, literal)
            spans.append([source, ordinal, start, end, literal, dest])
    names = sorted({s[5] for s in spans if s[5] in docs})
    targets = {name: [len(docs[name].encode("utf8")), len(all_heads[name]), digest(wire(all_heads[name]))]
               for name in names}
    counts = dict(files=len(docs), bytes=sum(len(s.encode("utf8")) for s in docs.values()),
                  headings=sum(map(len, all_heads.values())), fences=fences,
                  headingless=sum(not h for h in all_heads.values()),
                  matched=sum(kinds.values()), kinds=dict(kinds), candidates=len(spans),
                  unresolved=sum(s[5] not in docs for s in spans),
                  unresolved_targets=len({s[5] for s in spans if s[5] not in docs}),
                  headingless_targets=sum(row[1] == 0 for row in targets.values()))
    cases = {}
    answers = {}
    for case in CASES:
        details = case_stats(spans, targets, case)
        result = tuple((path, all_heads[path]) for _, path in resolved(spans, targets, case))
        answers[case] = wire(result)
        cases[case] = dict(details, answer=digest(answers[case]))
    return dict(counts=counts, spans=spans, targets=targets, cases=cases), answers


def payload(docs, audit, case):
    targets = {name: docs[name] for name in audit["targets"]}
    events = tuple(e for e, _ in resolved(audit["spans"], targets, case))
    need(digest(wire(events)) == audit["cases"][case]["input"], "changed events")
    return events, targets
