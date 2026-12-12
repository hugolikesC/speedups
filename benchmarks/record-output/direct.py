"""Two exact full-snapshot baselines. Both pay for ordering and every output byte."""
import json


class Direct:
    def encode(self, table, values):
        rows = [[k, values[table[k]]] for k in sorted(table)]
        return (json.dumps(rows, ensure_ascii=True, allow_nan=False,
                           separators=(",", ":")) + "\n").encode("ascii")


class Bound:
    def __init__(self):
        self.dump = json.JSONEncoder(ensure_ascii=True, allow_nan=False,
                                     separators=(",", ":")).encode

    def encode(self, table, values):
        rows = [[k, values[version]] for k, version in sorted(table.items())]
        return (self.dump(rows) + "\n").encode("ascii")
