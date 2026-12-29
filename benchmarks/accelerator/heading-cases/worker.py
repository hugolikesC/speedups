"""One trusted child per observation, with a clean import boundary."""
import gc
import marshal
import sys
from time import perf_counter_ns


def load(source, name="headings"):
    ns = {"__name__": "scanner"}
    exec(compile(source, "<scanner>", "exec", dont_inherit=True), ns)
    return ns[name]


def prepare(source):
    if type(source) is bytes:
        return load(source)
    router, ref, dl = source
    prefer = load(router, "prefer_reference")
    high, low = load(ref), load(dl)
    return lambda page: high(page) if prefer(page) else low(page)


def valid(page):
    return type(page) is tuple and all(
        type(row) is tuple and len(row) == 2 and type(row[0]) is int and
        1 <= row[0] <= 6 and type(row[1]) is str for row in page)


def once(source, text, mode, tick):
    if mode == "Loaded":
        import re
    batch = mode in ("Prepared", "Probe")
    routed = type(source) is tuple
    if batch:
        scan = prepare(source)
        pages = text if mode == "Probe" else (text,) * 8
    gc.collect()
    start = tick() if tick is not None else None
    if batch:
        reply = tuple(map(scan, pages))
    else:
        if routed:
            rule, ref, dl = source
            source = ref if load(rule, "prefer_reference")(text) else dl
        scan = load(source)
        reply = scan(text)
    elapsed = None if tick is None else tick() - start
    loaded = "re" in sys.modules
    if batch:
        if len(reply) != len(pages) or not all(map(valid, reply)):
            return "shape", elapsed, loaded, None
        if mode == "Prepared":
            if any(x != reply[0] for x in reply[1:]):
                return "changed", elapsed, loaded, None
            reply = reply[0]
    elif not valid(reply):
        return "shape", elapsed, loaded, None
    return "ok", elapsed, loaded, reply


def main():
    if (not sys.flags.no_site or not sys.flags.safe_path or sys.flags.ignore_environment or
            sys.flags.optimize or not sys.dont_write_bytecode or not gc.isenabled()):
        raise ValueError("worker settings")
    # The trusted parent passes source bytes and text, never expected answers or routes.
    source, text, mode, timed = marshal.load(sys.stdin.buffer)
    if "re" in sys.modules:
        raise ValueError("early re import")
    try:
        data = once(source, text, mode, perf_counter_ns if timed else None)
    except (Exception, SystemExit):
        data = ("raised", None, None, None)
    import json
    sys.stdout.buffer.write(json.dumps(data, ensure_ascii=False, separators=(",", ":"))
                            .encode("utf8", "surrogatepass"))


if __name__ == "__main__":
    main()
