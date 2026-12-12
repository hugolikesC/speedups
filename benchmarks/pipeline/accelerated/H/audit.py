"""Check one complete scalar-report sample and replay its writer twice."""

import json


_LIMIT = 4 * 1024 * 1024


def _text(x, where):
    if type(x) is not str:
        raise TypeError(f"{where} must be a plain string")
    if len(x) > 2048:
        raise ValueError(f"{where} exceeds 2048 code points")


def _value(x, where):
    if x is None:
        return
    if type(x) is str:
        _text(x, where)
    elif type(x) is int:
        if not -(10**18) <= x <= 10**18:
            raise ValueError(f"{where} is outside the integer range")
    else:
        raise TypeError(f"{where} must be a plain str, int or None")


def _check(sample):
    if type(sample) is not tuple:
        raise TypeError("sample must be a plain tuple")
    if len(sample) != 3:
        raise ValueError("expected (names, frames, writer_factory)")
    names, frames, factory = sample
    if type(names) is not tuple or type(frames) is not list:
        raise TypeError("expected a plain tuple of names and a plain list of frames")
    if not callable(factory):
        raise TypeError("writer_factory must be callable")
    n, f = len(names), len(frames)
    if not 4 <= n <= 800:
        raise ValueError("expected 4 to 800 labels")
    if not 40 <= f <= 200:
        raise ValueError("expected 40 to 200 frames")
    if not 1000 <= n * f <= 30000:
        raise ValueError("expected 1000 to 30000 scalar slots")
    for i, name in enumerate(names):
        _text(name, f"label {i}")
    if len(set(names)) != n:
        raise ValueError("labels must be distinct before escaping")
    for t, values in enumerate(frames):
        if type(values) is not tuple:
            raise TypeError(f"frame {t} must be a plain tuple")
        if len(values) != n:
            raise ValueError(f"frame {t} must have exactly {n} values")
        for i, x in enumerate(values):
            _value(x, f"frame {t} value {i}")


def _reference(names, frames):
    replies = []
    total = 0
    for t, values in enumerate(frames):
        rows = sorted(zip(names, values))
        text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        # Escaped JSON is ASCII. Include the final LF even on a repeated frame.
        total += len(text) + 1
        if total >= _LIMIT:
            raise ValueError(f"cumulative output reaches 4 MiB at frame {t}")
        replies.append((text + "\n").encode("ascii"))
    return replies


def _unchanged(frames, saved):
    # The tuples and all their validated contents are immutable. Only the
    # outer list can be edited, for example through a shared reference.
    if len(frames) != len(saved) or any(a is not b for a, b in zip(frames, saved)):
        raise AssertionError("writer changed the caller's frame list")


def validate(sample) -> list[bytes]:
    """Validate all data and both fresh writer runs, then return reference bytes."""
    _check(sample)
    names, frames, factory = sample
    saved = tuple(frames)
    expected = _reference(names, saved)
    histories = []
    for run in (1, 2):
        try:
            writer = factory(names)
        except Exception as exc:
            raise AssertionError(f"writer {run} construction failed") from exc
        finally:
            _unchanged(frames, saved)
        if run == 1:
            first = writer
        elif writer is first:
            raise AssertionError("the factory reused its first writer")

        actual = []
        for t, (values, want) in enumerate(zip(saved, expected, strict=True)):
            try:
                got = writer.encode(values)
            except Exception as exc:
                raise AssertionError(f"writer {run} failed at frame {t}") from exc
            finally:
                _unchanged(frames, saved)
            if type(got) is not bytes:
                raise AssertionError(f"writer {run} frame {t} must return plain bytes")
            if got != want:
                offset = next(
                    (i for i, (a, b) in enumerate(zip(got, want)) if a != b),
                    min(len(got), len(want)),
                )
                raise AssertionError(f"writer {run} frame {t} differs at byte {offset}")
            actual.append(got)
        histories.append(actual)

    del first, writer
    _unchanged(frames, saved)
    if any(replies != expected for replies in histories):
        raise AssertionError("a retained reply changed")
    return expected
