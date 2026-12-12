"""Two fixed-layout views of SQL diagnostics, with their own JSON writers."""

from json.encoder import encode_basestring_ascii as _quote
from operator import itemgetter
from random import Random


class _Terminal:
    """Sorted labels and display strings from a restricted ASCII grammar."""

    def __init__(self, names):
        parts = []
        for name in names:
            prefix = '"],[' if parts else '[['
            parts.extend((prefix + _quote(name) + ',"', ""))
        parts.append('"]]\n')
        self.parts = parts

    def encode(self, values):
        parts = self.parts
        parts[1::2] = values
        return "".join(parts).encode("ascii")


class _Editor:
    """Sorted header and consecutive six-field findings with exact source text."""

    def __init__(self, names):
        spans = [slice(0, 4)]
        spans.extend(slice(i, i + 6) for i in range(4, len(names), 6))
        self.split = itemgetter(*spans)
        self.indices = tuple(range(len(spans)))
        layouts = []
        for i, span in enumerate(spans):
            labels = (_quote(k).replace("%", "%%") for k in names[span])
            rows = ",".join("[" + k + ",%s]" for k in labels)
            layouts.append(("[" if i == 0 else ",") + rows)
        layouts[-1] += "]\n"

        self.layouts = layouts
        self.current = [None] * len(spans)
        self.parts = [b""] * len(spans)
        self.spare = [(None, b"")] * len(spans)
        self.latest = self.back = (None, b"")

    def _render(self, i, fields):
        if i == 0:
            tokens = tuple(map(_quote, fields))
        elif fields[0] is None:
            tokens = ("null",) * 6
        else:
            code, col, line, message, level, source = fields
            tokens = (_quote(code), col, line, _quote(message), _quote(level), _quote(source))
        return (self.layouts[i] % tokens).encode("ascii")

    def encode(self, values):
        if values == self.latest[0]:
            return self.latest[1]
        if values == self.back[0]:
            self.latest, self.back = self.back, self.latest
            return self.latest[1]

        # The fragment state tracks the last assembly, even after a reply hit.
        groups = self.split(values)
        current, parts, spare = self.current, self.parts, self.spare
        for i in self.indices:
            if groups[i] != current[i]:
                # One displaced version per position makes undo a direct swap.
                old, fragment = spare[i]
                spare[i] = current[i], parts[i]
                parts[i] = fragment if groups[i] == old else self._render(i, groups[i])
        self.current = groups
        self.back = self.latest
        self.latest = values, b"".join(parts)
        return self.latest[1]


def _terminal(pick):
    names = ("code", "file", "hint", "language", "location", "message",
             "project", "severity", "source", "tool", "view")
    tables = ("deliveries", "invoices", "payments", "shipments", "returns")
    ambiguous = ("status", "currency", "batch_id", "owner_id", "region_id", "updated_at")
    regions = ("north", "south", "east", "west")
    frames = []
    for i in range(128):
        table = tables[pick(len(tables))]
        field = ambiguous[pick(len(ambiguous))]
        region = regions[pick(len(regions))]
        view = f"compare_{table}_{i + 1:03d}"
        line = 2 + i % 8 * 4
        file = f"generated/comparison_{1 + i // 8:02d}.sql"
        prefix = f"CREATE VIEW {view} AS SELECT cur.id, hist.id AS old_id, "
        source = (
            f"{prefix}{field}, cur.total AS new_total, hist.total AS old_total "
            f"FROM {table} AS cur JOIN {table}_history AS hist ON cur.id = hist.id "
            f"WHERE cur.region = '{region}' AND hist.region = '{region}'"
        )
        message = (
            f"The third result column in '{view}' has two possible bindings. "
            f"Both '{table}' and '{table}_history' expose '{field}'. "
            "The equality on id restricts which records match but leaves both "
            "sets of column names visible to the projection."
        )
        hint = f"Choose 'cur.{field}' for the current value or 'hist.{field}' for the archive."
        location = f"{line}:{len(prefix) + 1}-{len(prefix) + len(field)}"
        frames.append(("Q101", file, hint, "SQL", location, message, "reconciliation",
                       "error", source, "query-check", view))
    return names, frames, _Terminal


def _finding(pick, table, slot):
    keys = ("status", "amount", "region", "revision", "quantity", "currency")
    headings = ("Coût", "Cafe\u0301", "配送 📦", "Δ value", 'State "now"', "Menge")
    key = keys[pick(len(keys))]
    heading = headings[pick(len(headings))].replace('"', '""')
    kind = pick(3)
    if kind == 0:
        code, level = "Q101", "error"
        prefix, token = "\t", f'"{key}"'
        message = (
            f'Both "{table}" and "{table}_history" expose {token}. '
            f'Use cur.{token} for the latest value or hist.{token} for the prior '
            f'value when comparing against the output column "{heading}".'
        )
    elif kind == 1:
        code, level = "Q204", "warning"
        prefix, token = f'\thist."{key}" AS ', f'"{heading}"'
        message = (
            f"The heading {token} already names the previous result column. "
            "Exporting by name would hide one value. Give the historical column "
            "a distinct alias so the two versions can be compared."
        )
    else:
        code, level = "Q115", "error"
        prefix, token = "\t", f'old."{key}"'
        message = (
            f"The expression {token} refers to an unknown alias. "
            f'This statement binds "{table}" as cur and "{table}_history" as hist. '
            f'To export the archived value, use hist."{key}" with a distinct heading.'
        )
    source = (
        f'SELECT cur."id", cur."{key}" AS "{heading}",\r\n'
        f"{prefix}{token}\r\n"
        f'FROM "{table}" AS cur JOIN "{table}_history" AS hist\r\n'
        f'\tON cur."id" = hist."id"\r\n'
        f"""WHERE cur."import" = 'inbox\\batch_{slot + 1:02d}.csv'"""
    )
    return code, len(prefix) + 1, 8 * slot + 3, message, level, source


def _editor(pick):
    names = ("document/language", "document/path", "document/project", "document/tool")
    fields = ("code", "column", "line", "message", "severity", "source")
    names += tuple(f"finding/{s + 1:02d}/{field}" for s in range(16) for field in fields)
    frames = []
    for table in ("orders", "refunds", "receipts", "transfers"):
        header = ("SQL", f"reports/比較/{table}.sql", "reconciliation", "query-check")
        rows = [_finding(pick, table, i) for i in range(16)]
        undo = None
        for tick in range(30):
            event = pick(10) if tick else 0
            if event in (1, 2) and undo is not None:
                start, old = undo
                rows[start:start + len(old)] = old
                undo = None
            elif event:
                width = 5 if event == 9 else 3 if event == 8 else 1
                start = pick(len(rows) - width + 1)
                undo = start, rows[start:start + width]
                for i in range(start, start + width):
                    if rows[i][0] is not None and pick(5) == 0:
                        rows[i] = (None,) * 6
                    else:
                        rows[i] = _finding(pick, table, i)
            # Event zero is a fresh diagnostic pass with no visible edits.
            frames.append(header + tuple(v for row in rows for v in row))
    return names, frames, _Editor


def cases(seed: int):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    return {"terminal-review": _terminal(pick), "editor-findings": _editor(pick)}
