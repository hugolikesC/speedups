"""Validate complete versioned snapshots and produce their exact JSON answers."""
import json


def _version(number, where):
    if type(number) is not int:
        raise TypeError(f"{where} needs a plain integer version ID")
    if number < 0:
        raise ValueError(f"{where} has a negative version ID")


def _payload(value, where, ancestors=()):
    kind = type(value)
    if value is None or kind is bool or kind is str:
        return
    if kind is int:
        if not -(10**18) <= value <= 10**18:
            raise ValueError(f"{where} exceeds the payload integer limit")
        return
    if kind is not list and kind is not dict:
        raise TypeError(f"{where} is outside the plain JSON types")
    if len(ancestors) >= 32:
        raise ValueError(f"{where} exceeds 32 nested containers")
    if any(value is parent for parent in ancestors):
        raise ValueError(f"{where} contains a cycle")
    path = ancestors + (value,)
    if kind is list:
        for i, child in enumerate(value):
            _payload(child, f"{where}[{i}]", path)
    else:
        for i, (name, child) in enumerate(value.items()):
            if type(name) is not str:
                raise TypeError(f"{where} member {i} needs a plain string key")
            _payload(child, f"{where} member {i}", path)


def _wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def validate(stream: list[tuple[dict[str, int], dict[int, object]]]) -> list[bytes]:
    """Check every supplied ID and payload. Return one reference line per snapshot."""
    if type(stream) is not list:
        raise TypeError("expected a plain list of snapshots")
    versions = {}
    answers = []
    for frame, pair in enumerate(stream):
        loc = f"snapshot {frame}"
        if type(pair) is not tuple:
            raise TypeError(f"{loc} needs a plain tuple")
        if len(pair) != 2:
            raise ValueError(f"{loc} needs exactly two dictionaries")
        table, values = pair
        if type(table) is not dict or type(values) is not dict:
            raise TypeError(f"{loc} needs two plain dictionaries")

        # Include unused entries. The first wire bytes survive drops and renames.
        for i, (number, value) in enumerate(values.items()):
            where = f"{loc} values entry {i}"
            _version(number, where)
            _payload(value, where)
            token = _wire(value)
            if number in versions:
                first, previous = versions[number]
                if previous != token:
                    raise ValueError(f"{where} changed a version first seen at {first}")
            else:
                versions[number] = (where, token)

        for i, (name, number) in enumerate(table.items()):
            where = f"{loc} table entry {i}"
            if type(name) is not str:
                raise TypeError(f"{where} needs a plain string name")
            _version(number, where)
            if number not in values:
                raise ValueError(f"{where} has no value in this snapshot")

        rows = [[name, values[table[name]]] for name in sorted(table)]
        answers.append(_wire(rows) + b"\n")
    return answers


def validate_workload(stream) -> list[bytes]:
    """Also enforce the per-stream size limits for a full workload."""
    answers = validate(stream)
    if not 12 <= len(answers) <= 36:
        raise ValueError("expected 12 to 36 snapshots")
    for frame, (table, _) in enumerate(stream):
        if not 30 <= len(table) <= 300:
            raise ValueError(f"snapshot {frame} needs 30 to 300 names")
    total = sum(map(len, answers))
    if total < 60 * 1024 or 5 * total > 7 * 1024**2:
        raise ValueError("total output falls outside 60 KiB to 1.4 MiB")
    return answers
