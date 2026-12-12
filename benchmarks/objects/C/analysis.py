"""Offline, insertion-ordered JSON stream accounting."""

import json


def _wire(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def _ppm(n, d):
    return n * 1_000_000 // d if d else 0


class _Documents:
    """Keep a bounded exact index. Materialized overflow can be rescanned."""

    def __init__(self):
        self.positions = {}
        self.seen = set()
        self.available = 4 << 20
        self.overflow = False
        self.complete = 1

    def repeat(self, frames, index, data):
        if type(frames) is list or type(frames) is tuple:
            # Only the first record of each adjacent run reaches this path.
            # A collision can hide an older match, so check backwards.
            slot = hash(data) & 0xffff
            start = self.positions.get(slot)
            self.positions[slot] = index
            if start is None:
                return False
            return any(_wire(frames[i]) == data for i in range(start, -1, -1))

        # Iterators can mutate a single record and cannot be rewound.
        if data in self.seen:
            return True
        if self.overflow:
            self.complete = 0
        elif len(self.seen) < 256 and len(data) <= self.available:
            self.seen.add(data)
            self.available -= len(data)
        else:
            self.overflow = True
        return False


class _Runs:
    def __init__(self):
        self.fields = self.runs = self.longest = self.size = 0

    def add(self, length, size):
        self.fields += 1
        self.runs += length == 1
        self.longest = max(self.longest, length)
        self.size += size + (length > 1)  # Only commas inside this run.

    def totals(self, name):
        return {name + "_fields": self.fields, name + "_runs": self.runs,
                name + "_longest_run": self.longest, name + "_run_bytes": self.size}


def describe(frames) -> dict[str, int]:
    """Summarize a stream of flat records as plain integer counts.

    Comparisons are between adjacent snapshots except repeated_documents
    and repeated_document_bytes, which also recognize older documents.
    A list or tuple provides exact historical counts at any stream length.
    """
    out = dict(frames=0, empty_frames=0, fields=0, min_fields=0, max_fields=0,
               string_values=0, integer_values=0, boolean_values=0, null_values=0,
               non_ascii_keys=0, non_ascii_strings=0, escaped_keys=0, escaped_strings=0,
               wire_bytes=0, max_wire_bytes=0, key_bytes=0, literal_bytes=0,
               first_fields=0, first_literal_bytes=0, added_literal_bytes=0,
               common_keys=0, added_keys=0, removed_keys=0, moved_keys=0,
               schema_resets=0, order_resets=0, pure_reorders=0, survivor_reorders=0,
               same_key_refs=0, same_value_refs=0, same_pair_refs=0,
               changed_literals=0, type_changes=0, bool_int_changes=0,
               equal_but_changed=0, changed_literal_bytes=0, layout_literal_bytes=0,
               adjacent_repeats=0, adjacent_repeat_bytes=0,
               repeated_documents=0, repeated_document_bytes=0)
    fixed, shifted = _Runs(), _Runs()
    fixed_literal_bytes = 0
    documents = _Documents()
    old, old_data = {}, None
    for index, record in enumerate(frames):
        if type(record) is not dict:
            raise TypeError("expected a plain dictionary")
        n = len(record)
        out["frames"] += 1
        out["empty_frames"] += n == 0
        out["fields"] += n
        out["min_fields"] = min(out["min_fields"], n) if index else n
        out["max_fields"] = max(out["max_fields"], n)
        current = {}
        parts = []
        common = literal_bytes = changed_bytes = 0
        last_common = -1
        reordered = False
        run = 0
        last_match = -1
        for pos, (name, value) in enumerate(record.items()):
            if type(name) is not str:
                raise TypeError("expected a plain string key")
            kind = type(value)
            if kind is str:
                out["string_values"] += 1
                out["non_ascii_strings"] += not value.isascii()
            elif kind is int:
                if not -(1 << 63) <= value < (1 << 63):
                    raise ValueError("integer outside signed 64-bit range")
                out["integer_values"] += 1
            elif kind is bool:
                out["boolean_values"] += 1
            elif value is None:
                out["null_values"] += 1
            else:
                raise TypeError("unsupported scalar type")

            key, literal = _wire(name), _wire(value)
            parts.append(key + b":" + literal)
            out["key_bytes"] += len(key)
            out["non_ascii_keys"] += not name.isascii()
            out["escaped_keys"] += b"\\" in key
            out["escaped_strings"] += b"\\" in literal
            literal_bytes += len(literal)
            current[name] = pos, name, value, literal
            prior = old.get(name)
            if prior is None:
                if index:
                    out["added_literal_bytes"] += len(literal)
                run = 0
                continue

            common += 1
            i, old_name, old_value, old_literal = prior
            reordered |= i < last_common
            last_common = i
            out["moved_keys"] += i != pos
            out["same_key_refs"] += name is old_name
            out["same_value_refs"] += value is old_value
            out["same_pair_refs"] += name is old_name and value is old_value
            if literal != old_literal:
                out["changed_literals"] += 1
                changed_bytes += len(literal)
                if kind is not type(old_value):
                    out["type_changes"] += 1
                    out["bool_int_changes"] += (kind is bool and type(old_value) is int
                                                or kind is int and type(old_value) is bool)
                    out["equal_but_changed"] += value == old_value
                run = 0
                continue

            # Both the current and previous field indices must be consecutive.
            run = run + 1 if run and i == last_match + 1 else 1
            last_match = i
            if i == pos:
                fixed.add(run, len(parts[-1]))
                fixed_literal_bytes += len(literal)
            else:
                shifted.add(run, len(parts[-1]))

        data = b"{" + b",".join(parts) + b"}"
        size = len(data)
        out["wire_bytes"] += size
        out["max_wire_bytes"] = max(out["max_wire_bytes"], size)
        out["literal_bytes"] += literal_bytes
        out["changed_literal_bytes"] += changed_bytes
        if index:
            out["common_keys"] += common
            out["added_keys"] += n - common
            out["removed_keys"] += len(old) - common
            schema = common != n or common != len(old)
            out["schema_resets"] += schema
            out["order_resets"] += reordered and not schema
            out["pure_reorders"] += reordered and not schema and not changed_bytes
            out["survivor_reorders"] += reordered
            reset = schema or reordered
        else:
            out["first_fields"] = n
            out["first_literal_bytes"] = literal_bytes
            reset = True
        out["layout_literal_bytes"] += literal_bytes if reset else changed_bytes
        adjacent = data == old_data
        if adjacent:
            out["adjacent_repeats"] += 1
            out["adjacent_repeat_bytes"] += size
        if adjacent or documents.repeat(frames, index, data):
            out["repeated_documents"] += 1
            out["repeated_document_bytes"] += size
        old, old_data = current, data

    later = out["fields"] - out["first_fields"]
    fresh = out["first_fields"] + out["added_keys"] + out["changed_literals"]
    out.update(fixed.totals("fixed"))
    out.update(shifted.totals("shifted"))
    out.update(transitions=max(0, out["frames"] - 1), references=2 * out["fields"],
               layout_resets=out["schema_resets"] + out["order_resets"],
               syntax_bytes=out["wire_bytes"] - out["key_bytes"] - out["literal_bytes"],
               fresh_fields=fresh, fresh_fields_ppm=_ppm(fresh, out["fields"]),
               changed_common_ppm=_ppm(out["changed_literals"], out["common_keys"]),
               position_changed_ppm=_ppm(later - fixed.fields, later),
               positional_literal_bytes=out["literal_bytes"] - fixed_literal_bytes,
               fresh_literal_bytes=(out["first_literal_bytes"] + out["added_literal_bytes"]
                                    + out["changed_literal_bytes"]),
               history_complete=documents.complete)
    return out
