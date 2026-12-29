"""Run one approved source in a clean child. Keep re and json out of setup."""
import gc
import marshal
import sys
from time import perf_counter_ns


def valid(reply, size):
    return type(reply) is tuple and len(reply) == size and all(
        type(page) is tuple and all(
            type(h) is tuple and len(h) == 2 and type(h[0]) is int and
            1 <= h[0] <= 6 and type(h[1]) is str for h in page
        ) for page in reply
    )


def once(source, pages, tick):
    start = tick() if tick is not None else None
    try:
        namespace = {"__name__": "scanner"}
        code = compile(source, "<scanner>", "exec", dont_inherit=True)
        exec(code, namespace)
        reply = tuple(map(namespace["headings"], pages))
    except (Exception, SystemExit):
        return "raised", None if tick is None else tick() - start, None
    ns = None if tick is None else tick() - start
    return ("ok", ns, reply) if valid(reply, len(pages)) else ("shape", ns, None)


def main():
    path, mode = sys.argv[1:]
    if (mode not in ("measure", "replay") or not sys.flags.no_site or sys.flags.optimize or
            not sys.flags.safe_path or not sys.dont_write_bytecode or sys.flags.ignore_environment):
        raise ValueError("worker settings")
    source = sys.stdin.buffer.read()
    # Only the parent creates this trusted temporary file.
    with open(path, "rb") as f:
        pages = marshal.load(f)
    gc.collect()
    if "re" in sys.modules or not gc.isenabled():
        raise ValueError("premature import or changed GC")
    status, ns, reply = once(source, pages, perf_counter_ns if mode == "measure" else None)
    import json
    sys.stdout.buffer.write(json.dumps([status, ns, reply], ensure_ascii=False,
                                       separators=(",", ":")).encode("utf8", "surrogatepass"))


if __name__ == "__main__":
    main()
