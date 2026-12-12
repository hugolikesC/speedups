"""Audit one trusted _fastrows extension in a fresh GIL-enabled CPython process."""

from contextlib import contextmanager
import gc
from importlib.machinery import EXTENSION_SUFFIXES, ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import sysconfig
from weakref import ref


LIMIT = 10**18
PAIR, POINT = "\ud800\udc00", "\U00010000"
LEAD = "ahead\t\x00\n\U0001f600" * 3
TRIP = 'middle/"\\\x00\udfff'
REASON = "synthetic string encoder failure"
ORDER = (2, 0, 3, 1, 4, 7, 8, 6, 5)


def scatter(sorted_values):
    return tuple(sorted_values[i] for i in ORDER)


# The trigger is fifth in both orders. The first two integer sizes trade
# 19 bytes, then a longer escaped string and a null change the net offset.
NAMES = scatter(("", "\n", 'a"\\', "b", "m", "n", PAIR, "\ue000", POINT))
BASE = scatter((0, -LIMIT, "keep", 1, "old", None, PAIR, POINT, "tail"))
EDIT = scatter((-LIMIT, 7, LEAD, None, TRIP, LIMIT, POINT, PAIR, "tail"))


def changed(values, i, value):
    return values[:i] + (value,) + values[i+1:]


def oracle(names, values):
    rows = sorted(zip(names, values, strict=True), key=lambda pair: pair[0])
    text = json.dumps(rows, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return (text + "\n").encode("ascii")


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def refs(items):
    return tuple(sys.getrefcount(item) for item in items)


def fail(_):
    raise MemoryError(REASON)


class Hook:
    """Only construction sees the temporary method. Each writer binds its own."""

    def __init__(self):
        self.action = None
        self.hits = 0
        self.lead_quote = json.dumps(LEAD)

    def build(self, make, names):
        original = json.JSONEncoder.encode

        def intercept(encoder, text):
            if type(text) is str:
                if text == LEAD:
                    return self.lead_quote
                if text == TRIP and self.action is not None:
                    self.hits += 1
                    return self.action(lambda: original(encoder, text))
            return original(encoder, text)

        self.method = ref(intercept)
        json.JSONEncoder.encode = intercept
        try:
            return make(names)
        finally:
            json.JSONEncoder.encode = original

    @contextmanager
    def armed(self, action):
        before = self.hits
        self.action = action
        try:
            yield
        finally:
            self.action = None
        require(self.hits > before, "targeted JSON encoder hook never ran")


class Audit:
    def __init__(self, make):
        self.make = make
        self.held = []
        self.rejections = 0
        self.where = "initial"

    def reject(self, error, function, *args):
        # Do not keep the exception or its traceback alive across lifetime tests.
        try:
            function(*args)
        except Exception as exc:
            if type(exc) is not error:
                raise AssertionError(f"{self.where} expected {error.__name__}, "
                                     f"got {type(exc).__name__}") from exc
            if error is MemoryError:
                require(exc.args == (REASON,), f"{self.where} lost the encoder error")
            self.rejections += 1
            return
        raise AssertionError(f"{self.where} missing {error.__name__}")

    def valid(self, writer, values, names=NAMES):
        wanted = oracle(names, values)
        result = writer.encode(values)
        require(type(result) is bytes, f"{self.where} expected plain bytes")
        if result != wanted:
            offset = next((i for i, (a, b) in enumerate(zip(wanted, result)) if a != b),
                          min(len(wanted), len(result)))
            raise AssertionError(f"{self.where} byte {offset} expected "
                                 f"{wanted[offset:offset+32]!r}, got {result[offset:offset+32]!r}")
        self.held.append((self.where, result, wanted))

    def clear(self, writer):
        for _ in range(2):
            require(writer.clear() is None, f"{self.where} clear must return None")

    def interruptions(self):
        class Token:
            pass

        class Quoted(str):
            pass

        markers = []

        def invalid_owner(_):
            item = Token()
            markers.append(ref(item))
            return item

        subclass = Quoted(json.dumps(TRIP))
        non_ascii = '"' + chr(0xe9) + '"'
        surrogate = '"' + chr(0xd800) + '"'
        failures = (
            ("memory", fail, MemoryError),
            ("object", invalid_owner, TypeError),
            ("subclass", lambda _: subclass, TypeError),
            ("non-ascii", lambda _: non_ascii, ValueError),
            ("surrogate", lambda _: surrogate, UnicodeEncodeError),
        )
        hook = Hook()
        gap = changed(changed(BASE, ORDER.index(2), LEAD), ORDER.index(5), TRIP)
        tracked = (EDIT, gap, hook.lead_quote, subclass, non_ascii, surrogate)
        baseline = refs(tracked)

        def released():
            gc.collect()
            require(refs(tracked) == baseline, f"{self.where} failed edit or quote retained")
            require(all(m() is None for m in markers), f"{self.where} invalid result retained")

        for label, action, error in failures:
            self.where = "layout " + label
            with hook.armed(action):
                self.reject(error, hook.build, self.make, ("z", TRIP, LEAD, ""))
            released()
            require(hook.method() is None, f"{self.where} failed layout retained its method")

        writer = hook.build(self.make, NAMES)
        for round_no in range(3):
            self.where = f"cold retry {round_no}"
            if round_no:
                self.clear(writer)
            with hook.armed(fail):
                self.reject(MemoryError, writer.encode, EDIT)
            released()
            if round_no == 2:
                self.clear(writer)
            self.valid(writer, EDIT)  # Retry the very same rejected tuple.
        self.valid(writer, BASE)

        for label, action, error in failures:
            for probe_slot, replacement in ((8, "new\0tail"), (1, 7)):
                self.where = f"hot {label} probe {probe_slot}"
                for _ in range(2):
                    with hook.armed(action):
                        self.reject(error, writer.encode, EDIT)
                    released()
                # Do not encode BASE first. A cache hit could hide a partial write.
                probe = changed(BASE, ORDER.index(probe_slot), replacement)
                self.valid(writer, probe)
                self.valid(writer, BASE)
                self.valid(writer, EDIT)
                self.valid(writer, BASE)

        self.where = "hot immediate retry"
        with hook.armed(fail):
            self.reject(MemoryError, writer.encode, EDIT)
        released()
        self.valid(writer, EDIT)
        self.valid(writer, BASE)

        # Sorted slot 5 is caller slot 8 and the second changed slot. The
        # rejected token's last reference disappears during error cleanup.
        observed = []

        def on_release(_):
            for fn, args in ((writer.encode, (BASE,)), (writer.clear, ())):
                try:
                    fn(*args)
                except Exception as exc:
                    observed.append(type(exc))
                else:
                    observed.append(None)

        def invalid_with_callback(_):
            token = Token()
            markers.append(ref(token, on_release))
            return token

        self.where = "sparse failure during cleanup"
        with hook.armed(invalid_with_callback):
            self.reject(TypeError, writer.encode, gap)
        released()
        require(observed == [RuntimeError, RuntimeError], "unguarded cleanup recursion")
        self.valid(writer, changed(BASE, ORDER.index(6), -1))
        self.valid(writer, gap)
        self.clear(writer)
        released()

    def recursion(self):
        primary, peer = Hook(), Hook()
        mirror = NAMES[::-1]
        a = primary.build(self.make, NAMES)
        b = peer.build(self.make, mirror)
        self.where = "reentrant setup"
        # Identical tuple objects must produce different rows for these layouts.
        self.valid(a, BASE)
        self.valid(b, BASE, mirror)

        def inside_b(real):
            self.reject(RuntimeError, a.encode, BASE)
            self.reject(RuntimeError, b.clear)
            return real()

        def inside_a(real):
            self.reject(RuntimeError, a.encode, BASE)  # Cached identity path.
            self.reject(RuntimeError, a.encode, changed(BASE, 4, 17))
            self.reject(RuntimeError, a.clear)
            self.reject(RuntimeError, a.encode, ())
            self.clear(b)
            with peer.armed(inside_b):
                self.valid(b, EDIT, mirror)
            self.reject(RuntimeError, a.clear)
            return real()

        self.where = "caught recursion"
        with primary.armed(inside_a):
            self.valid(a, EDIT)
        self.valid(a, BASE)
        self.valid(b, EDIT, mirror)
        for operation in ("encode", "clear"):
            self.where = "propagated nested " + operation
            action = (lambda _: a.encode(BASE)) if operation == "encode" else (lambda _: a.clear())
            with primary.armed(action):
                self.reject(RuntimeError, a.encode, EDIT)
            self.valid(a, changed(BASE, ORDER.index(8), 17))
            self.valid(a, BASE)
            self.valid(b, EDIT, mirror)
        self.clear(a)
        self.valid(a, EDIT)
        self.valid(b, BASE, mirror)

    def invalid_inputs(self):
        calls = []

        def crooked(self, other):
            calls.append("equality")
            return self is not other

        def forbidden(*args):
            calls.append("conversion or dispatch")
            raise AssertionError("rejected object received a call")

        class Meta(type):
            __eq__ = crooked
            __ne__ = __hash__ = forbidden

        class Number(int, metaclass=Meta):
            __eq__ = crooked
            __ne__ = __int__ = __index__ = __hash__ = __lt__ = forbidden
            __str__ = __repr__ = __bool__ = forbidden

        class Text(str, metaclass=Meta):
            __eq__ = crooked
            __ne__ = __str__ = __hash__ = __lt__ = forbidden
            __repr__ = __len__ = __bool__ = forbidden

        class Row(tuple):
            __eq__ = crooked
            __ne__ = __len__ = __iter__ = __getitem__ = forbidden
            __repr__ = __hash__ = forbidden

        class Pretender:
            __eq__ = crooked
            __ne__ = __int__ = __index__ = __hash__ = forbidden
            __str__ = __repr__ = __bool__ = forbidden

            @property
            def __class__(self):
                calls.append("class")
                return int

        self.where = "layout classes"
        empty = self.make(())
        self.valid(empty, (), ())
        self.clear(empty)
        self.valid(empty, (), ())
        for bad in (["z"], Row(("z",)), (Text("z"),), (Pretender(),), ("a", "a", Text("z"))):
            self.reject(TypeError, self.make, bad)
        self.reject(ValueError, self.make, (PAIR, POINT, PAIR))
        names = ("z", "a", "y", "b")
        base = (1, 0, "same", None)
        w = self.make(names)
        self.where = "first write with boolean"
        self.reject(TypeError, w.encode, (True, 0, "same", None))
        self.valid(w, base, names)
        self.where = "shape and error precedence"
        self.reject(TypeError, w.encode, Row(base))
        self.reject(TypeError, w.encode, Row(()))
        self.reject(TypeError, w.encode, list(base))
        self.reject(ValueError, w.encode, (Pretender(),))
        # The public writer checks values in sorted label order.
        self.reject(ValueError, w.encode, (True, LIMIT+1, 0, 0))
        self.reject(TypeError, w.encode, (LIMIT+1, True, 0, 0))
        require(not calls, f"{self.where} called rejected methods {calls}")

        cases = [(0, True), (1, False), (0, Number(1)), (2, Text("same")),
                 (0, 1.0), (1, -0.0), (0, float("nan")), (2, b"same"),
                 (3, Pretender()), (0, Pretender()), (2, {}), (3, [])]
        attempts = [(i, x, TypeError) for i, x in cases]
        attempts.extend((0, sign*n, ValueError) for sign in (1, -1)
                        for n in (LIMIT+1, 2**63, 2**128+1))
        for j, (i, x, error) in enumerate(attempts):
            self.where = f"cold invalid scalar {j}"
            self.clear(w)
            bad = changed(base, i, x)
            self.reject(error, w.encode, bad)
            self.reject(error, w.encode, bad)
            self.valid(w, base, names)
            self.where = f"invalid scalar {j}"
            for source in (base, (-LIMIT, "longer\nvalue", None, LIMIT)):
                bad = changed(source, i, x)
                self.reject(error, w.encode, bad)
                self.reject(error, w.encode, bad)
                self.valid(w, changed(base, (i+1) % 4, j+10), names)
                self.valid(w, base, names)
            require(not calls, f"{self.where} called rejected methods {calls}")
        self.clear(w)
        self.valid(w, base, names)

    def release(self):
        self.where = "release"
        names = tuple(f"field-{i}-" * 24 for i in range(2))
        labels = (names, *names)
        old, new = ("a" * 513 + names[0], -LIMIT), ("b" * 521 + names[1], LIMIT)
        retired, live = (old, old[0]), (new, new[0])
        before, first, last = refs(labels), refs(retired), refs(live)
        writer = self.make(names)
        self.valid(writer, old, names)
        result = writer.encode(new)
        require(type(result) is bytes and result == oracle(names, new), "release snapshot")
        copy = bytes(bytearray(result))
        require(refs(retired) == first, "retired values retained")
        self.clear(writer)
        require(refs(live) == last, "clear retained values")
        a, b = refs((result, copy))
        require(a == b and result == copy, "clear retained or altered reply")
        self.valid(writer, old, names)
        del writer
        gc.collect()
        require(refs(retired) == first and refs(labels) == before, "destruction retained sources")

        def cycle():
            hook = Hook()
            hook.writer = hook.build(self.make, NAMES)
            self.valid(hook.writer, BASE)
            return ref(hook)

        sentinel = cycle()
        gc.collect()
        require(sentinel() is None, "writer and bound encoder cycle survived collection")


def exercise(make):
    audit = Audit(make)
    audit.interruptions()
    audit.recursion()
    audit.invalid_inputs()
    audit.release()
    for label, reply, expected in audit.held:
        require(reply == expected, f"{label} old reply changed")
    return {"held_replies": len(audit.held), "expected_errors": audit.rejections}


def load(filename):
    path = Path(filename).resolve(strict=True)
    name = "_fastrows"
    if not path.is_file() or not path.name.endswith(tuple(EXTENSION_SUFFIXES)):
        raise ValueError("expected a trusted CPython extension file")
    if name in sys.modules:
        raise RuntimeError("use a fresh interpreter for each extension")
    loader = ExtensionFileLoader(name, str(path))
    spec = spec_from_file_location(name, path, loader=loader)
    module = module_from_spec(spec)
    sys.modules[name] = module
    loader.exec_module(module)
    require(Path(module.__file__).resolve() == path, "unexpected extension location")
    return module.make


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -I -B -S check.py PATH_TO_BUILT_EXTENSION")
    if sys.implementation.name != "cpython" or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1"):
        raise SystemExit("requires GIL-enabled CPython")
    print(json.dumps(exercise(load(sys.argv[1])), sort_keys=True))
