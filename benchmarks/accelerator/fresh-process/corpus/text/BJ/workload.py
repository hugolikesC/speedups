"""Prepare literal searches for benchmark commands in linked Markdown pages."""

import re


_TOPIC = re.compile(rb"bench|timing|measur|latency|throughput|profil|performance|hyperfine", re.I)
_RUN = re.compile(
    rb"(?:^\s*(?:[-*+$>]\s*)?|\x60)(?:[A-Za-z_]\w*=\S+\s+)*"
    rb"(?:(?:time|uv run|poetry run)\s+)?"
    rb"(?:python(?:\d+(?:\.\d+)?)?|pypy3?|node|cargo|go|bash|sh|"
    rb"pytest|hyperfine|make|\./[^\s\x60]+)(?=\s|\x60|$)"
)
_ARG = re.compile(rb"""'[^']*'|"[^"]*"|[^\s\x60'"=,|]+""")
_FLAG = re.compile(rb"--?[A-Za-z][A-Za-z0-9_-]*")
_INPUTS = (b"--input", b"--dataset", b"--corpus", b"--fixture", b"--workload", b"--case")
_FILES = (
    b".csv", b".tsv", b".json", b".jsonl", b".txt", b".bin", b".dat",
    b".npy", b".npz", b".parquet", b".yaml", b".yml", b".toml", b".zip",
)


def _commands(path, body, limit):
    in_path = bool(_TOPIC.search(path.encode("utf-8")))
    in_section = in_path
    continued = False
    block = bytearray()
    for line in body.splitlines():
        stripped = line.lstrip()
        if stripped.startswith((b"\x60\x60\x60", b"~~~")):
            continued = False
            continue
        if stripped.startswith(b"#"):
            in_section = in_path or bool(_TOPIC.search(line))
        if continued or ((in_section or _TOPIC.search(line)) and _RUN.search(line)):
            if len(block) + len(line) + 1 > limit:
                break
            block.extend(line)
            block.append(10)
            continued = line.rstrip().endswith(b"\\")
    return bytes(block)


def _terms(block):
    wants_name = False
    for line in block.splitlines():
        for match in _ARG.finditer(line):
            token = match[0].strip(b"'\"")
            if token == b"\\":
                continue
            if _FLAG.fullmatch(token):
                yield token
                wants_name = token in _INPUTS
            else:
                name = token.rsplit(b"/", 1)[-1]
                if wants_name or name.lower().endswith(_FILES):
                    yield name
                wants_name = False
        if not line.rstrip().endswith(b"\\"):
            wants_name = False


def build(docs):
    data = bytearray()
    spans = {}
    for i, (path, body, _) in enumerate(docs):
        room = 131_071 - len(data)
        if not room:
            break
        block = _commands(path, body, min(2048, room))
        if block:
            start = len(data)
            data.extend(block)
            spans[i] = (start, len(data))

    data = bytes(data)
    requests = {}
    for i, (start, stop) in spans.items():
        linked = next((spans[j] for j in docs[i][2] if j != i and j in spans), None)
        for word in _terms(data[start:stop]):
            if not 1 <= len(word) <= 64:
                continue
            for window in ((0, len(data)), (start, stop), linked):
                if window is not None:
                    requests[(*window, word)] = None
                    if len(requests) == 1024:
                        return data, tuple(requests)
    return data, tuple(requests)
