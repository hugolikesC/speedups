"""Run explicitly allowed cascade.v1 queries against one local JSONL snapshot."""
import argparse
import json
import sys

if __package__:
    from .cascade import Cascade, MAX_REQUEST_BYTES, _integer, _reject_number, _unique
else:
    from cascade import Cascade, MAX_REQUEST_BYTES, _integer, _reject_number, _unique


# Snapshot records use the same strict JSON values as requests. The trusted
# local file can have wider lines than the bounded request stream.
_DECODER = json.JSONDecoder(object_pairs_hook=_unique, parse_int=_integer,
                            parse_float=_reject_number, parse_constant=_reject_number)
_TYPES = {"int": int, "str": str, "bool": bool}


def _record(raw, number):
    try:
        value = _DECODER.decode(raw.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise ValueError(f"Invalid snapshot JSON on line {number}") from error
    if type(value) is not dict:
        raise ValueError(f"Expected an object on snapshot line {number}")
    return value


def load_snapshot(stream, enabled):
    """Load a binary UTF-8 JSONL file. Only the caller can enable operations."""
    header = _record(stream.readline(), 1)
    required = {"dataset", "schema"}
    allowed = required | {"indexed", "monotone", "windows", "ranged"}
    if not required <= header.keys() <= allowed:
        raise ValueError("Missing or unexpected snapshot header field")
    schema = header["schema"]
    if type(schema) is not dict or any(type(v) is not str or v not in _TYPES
                                       for v in schema.values()):
        raise ValueError("Expected a schema with int, str or bool column types")
    header["schema"] = {k: _TYPES[v] for k, v in schema.items()}
    rows = (_record(raw, i) for i, raw in enumerate(stream, 2))
    return Cascade(rows=rows, enabled=enabled, **header)


def _reply(snapshot, payload):
    try:
        raw = payload.decode("utf-8")
    except UnicodeDecodeError:
        return {"error": "invalid_request"}
    decision = snapshot.decide(raw, trusted=True)
    return decision.output if decision.local else {"error": decision.reason}


def serve(snapshot, source, target):
    """Reply once per input line using binary streams, including a final partial line."""
    chunk = MAX_REQUEST_BYTES + 2  # reserve room for CRLF
    while line := source.readline(chunk):
        payload = line[:-2] if line.endswith(b"\r\n") else line.removesuffix(b"\n")
        if len(payload) > MAX_REQUEST_BYTES:
            # Discard the rest of this line without retaining it or interpreting
            # any fragment as a second request.
            while line and not line.endswith(b"\n"):
                line = source.readline(chunk)
            result = {"error": "invalid_request"}
        else:
            result = _reply(snapshot, payload)
        text = json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        target.write(text.encode("utf-8") + b"\n")
        target.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("snapshot", help="UTF-8 JSONL file with a schema header and rows")
    parser.add_argument("--allow", action="append", choices=("filter", "group"),
                        required=True, help="enable an operation, repeat for each")
    args = parser.parse_args(argv)
    try:
        with open(args.snapshot, "rb") as stream:
            snapshot = load_snapshot(stream, args.allow)
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    serve(snapshot, sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    main()
