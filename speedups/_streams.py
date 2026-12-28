"""Run or calibrate clean, independent streams of a captured Program."""
from functools import partial
from sys import maxsize

from .accelerator import Program, _direct, _fresh, _function, _update


class Streams:
    """A reusable specification. Each invocation owns all mutable execution state."""

    __slots__ = ("_engine", "_first", "_steps", "_k", "_initial", "_emit",
                 "_integers", "_size", "_methods", "_baseline")

    def __init__(self, program, integers, size, baseline=None):
        if program._busy:
            raise RuntimeError("program is already in use")
        if type(integers) is not bool:
            raise TypeError("integers must be a boolean")
        if size is not None:
            if type(size) is not int:
                raise TypeError("size must be a plain integer")
            if not 1 <= size <= maxsize:
                raise ValueError("size must be positive and fit a tuple")

        self._baseline = None if baseline is None else _function(baseline)
        self._engine = program._engine
        self._first = program._first, program._key
        self._steps, self._k = program._steps, program._k
        self._integers, self._size = integers, size
        methods = ["reference", "configured"]
        if integers:
            from ._integers import _initial
            if len(self._steps) != 1 or program._key is not None or self._steps[0][1] is not None:
                raise ValueError("expected exactly one then and no key projections")
            if self._k is not None and self._k > maxsize:
                raise ValueError("k must fit a frame")
            self._initial = _initial(program._fields)
            methods.append("integers")
        else:
            self._initial = program.fields
        if size is not None:
            methods.append("table")
        self._methods = tuple(methods)
        output = program._output
        self._emit = None if output is None else (output.names, output.style)

    @property
    def methods(self):
        """Available method names in calibration order, starting with reference."""
        return self._methods

    def reference(self, job):
        """Call the supplied baseline or recompute every requested position."""
        return self._run("reference", job)

    def __call__(self, job):
        """Run the original configured Program from the captured fields."""
        return self._run("configured", job)

    def run(self, name, job):
        """Run an explicitly enabled method on one complete job."""
        if type(name) is not str:
            raise TypeError("method name must be a plain string")
        if name not in self._methods:
            raise ValueError("unknown or disabled stream method")
        return self._run(name, job)

    def _run(self, name, job):
        if type(job) is not tuple:
            raise TypeError("a job must be a plain tuple of frames")
        if name == "reference" and self._baseline is not None:
            # Keep the caller's original cost on this route. A supplied
            # baseline owns input validation and the complete job semantics.
            return self._baseline(job)
        if not job:
            return ()
        fields = self._initial
        # IntegerProgram copies and validates the starting dictionary itself.
        if fields is not None and name != "integers":
            fields = fields.copy()
        first, steps, k = self._first, self._steps, self._k
        if name == "reference":
            apply = None
        elif name == "integers":
            apply = self._engine.integers(first[0], steps[0][0], fields, k).apply
        else:
            program = Program(self._engine, first, fields, steps, k)
            apply = program.table(self._size).apply if name == "table" else program.apply

        # A job publishes only its complete tuple. Even if encoding fails after
        # a numeric update, neither that stream nor its writer can escape.
        encode = None
        if self._emit is not None:
            from ._output import Output
            encode = Output(self._engine, *self._emit).encode

        # Specializations check their own inputs. Other routes must honor
        # the same declared key range and fixed integer field set.
        check_int = self._integers and name != "integers"
        check_range = self._size is not None and name != "table"
        if check_int:
            from ._integers import _validate
        answers = []
        for frame in job:
            if fields is None:
                items, changes = frame, None
            else:
                if type(frame) is not tuple or len(frame) != 2:
                    raise TypeError("a watch frame must be a plain (items, changes) pair")
                items, changes = frame
            if type(items) is not tuple:
                raise TypeError("items must be a plain tuple")
            if k is not None and len(items) < k:
                raise ValueError("fewer items than k")
            if check_range:
                for item in items:
                    if type(item) is not int:
                        raise TypeError("keys must be plain integers")
                    if not 0 <= item < self._size:
                        raise ValueError("key outside the declared domain")
            if check_int and (self._size is None or changes is not None):
                # With a declared range, either the loop above or the table
                # checks every ID. Only the changes still need checking here.
                _validate(items if self._size is None else (),
                          {} if changes is None else changes, fields, None)
            if apply is None:
                fields, _ = _update(fields, changes)
                reply = _fresh(_direct(first[0], steps, items, fields), k)
            else:
                reply = apply(items, changes)
            answers.append(reply if encode is None else encode(reply))
        return tuple(answers)

    def _alternatives(self):
        return {name: partial(self._run, name) for name in self._methods[1:]}

    def tune(self, samples, *, group=None, rounds=None, min_gain=10, max_loss=20):
        """Calibrate whole jobs with the accelerator's usual per-group guards."""
        return self._engine.tune(self.reference, self._alternatives(), samples,
                                 group=group, rounds=rounds,
                                 min_gain=min_gain, max_loss=max_loss)

    def restore(self, data, *, revision, group=None):
        """Bind a trusted local profile to this plan's enabled methods."""
        return self._engine.restore(self.reference, self._alternatives(), data,
                                    revision=revision, group=group)
