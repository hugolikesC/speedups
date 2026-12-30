"""Additional CPython keyword lifetime check. Requires ctypes."""

import ctypes
from pathlib import Path
import sys
import weakref


if not __debug__:
    raise RuntimeError("Run checks without optimization flags")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _rankruns import rank

# Call the documented C API directly so the caller owns the keyword dict.
# Python's rank(**options) can create a separate dictionary for the call.
PyObject = ctypes.py_object
call = ctypes.PYFUNCTYPE(PyObject, PyObject, PyObject, PyObject)(("PyObject_Call", ctypes.pythonapi))


class Halt(Exception):
    pass


class Row:
    def __init__(self, a, b):
        self.a, self.b = a, b


def verify(fail):
    options = {}

    class A:
        def __call__(self, row):
            options.clear()
            assert all(r() is not None for r in refs)
            if fail == 1:
                raise Halt
            return row.a


    class B:
        def __call__(self, row):
            assert not options
            assert all(r() is not None for r in refs)
            if fail == 2:
                raise Halt
            return row.b

    options.update(rows=(Row(2, 5), Row(1, 8), Row(1, 3)),
                   primary=A(), secondary=B(), limit=1)
    refs = [weakref.ref(x) for x in (*options['rows'], options['primary'], options['secondary'])]
    try:
        result = call(rank, (), options)
    except Halt:
        assert fail
    else:
        assert fail == 0
        assert len(result) == 1 and result[0] is refs[2]()
        del result
    assert not options
    assert all(r() is None for r in refs)


if __name__ == "__main__":
    for which in (0, 1, 2):
        verify(which)
    print("Direct PyObject_Call keyword mutations passed", sys.version.split()[0])
