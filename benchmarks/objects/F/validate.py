"""Validate one benchmark scenario and fingerprint its ordered input."""

from hashlib import sha256
import json


def _checked(frames):
    if type(frames) is not list:
        raise TypeError("frames must be a plain list")
    if not 60 <= len(frames) <= 250:
        raise ValueError("expected 60 to 250 frames")

    fields = size = 0
    first = None
    changed = False
    for i, record in enumerate(frames):
        if type(record) is not dict:
            raise TypeError(f"frame {i} must be a plain dict")
        if not 1 <= len(record) <= 400:
            raise ValueError(f"frame {i} must have 1 to 400 fields")
        fields += len(record)
        if fields > 40_000:
            raise ValueError("more than 40000 fields")

        for key, value in record.items():
            if type(key) is not str:
                raise TypeError(f"frame {i} has a key other than a plain string")
            if len(key) > 4096:
                raise ValueError(f"frame {i} has a key longer than 4096 code points")
            if type(value) is str:
                if len(value) > 4096:
                    raise ValueError(f"frame {i} has a string longer than 4096 code points")
            elif type(value) is int:
                if not -(1 << 63) <= value < (1 << 63):
                    raise ValueError(f"frame {i} has an integer outside signed 64-bit range")
            elif type(value) is not bool and value is not None:
                raise TypeError(f"frame {i} has an unsupported value")

        # Compare keys only after ruling out subclasses and other user objects.
        if first is None:
            first = tuple(record)
        elif not changed:
            changed = tuple(record) != first

        # With ensure_ascii=False, strict UTF-8 also rejects surrogate code points.
        data = json.dumps(record, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode("utf-8")
        size += len(data)
        if size >= 4 * 1024 * 1024:
            raise ValueError("combined JSON must be strictly under 4 MiB")
        yield record, data

    if fields < 1500:
        raise ValueError("fewer than 1500 fields")
    if not changed:
        raise ValueError("the ordered keys must change at least once")


def validate(frames) -> list[bytes]:
    """Return the compact UTF-8 reference replies for one complete scenario."""
    return [data for _, data in _checked(frames)]


def _text(update, value):
    raw = value.encode("utf-8")
    update(len(raw).to_bytes(2, "big"))
    update(raw)


def digest(frames) -> str:
    """SHA-256 of a framed, typed binary stream, with the same validation rules."""
    h = sha256(b"objects-v1\0")
    update = h.update
    for record, _ in _checked(frames):
        update(len(record).to_bytes(2, "big"))
        for key, value in record.items():
            _text(update, key)
            if type(value) is str:
                update(b"s")
                _text(update, value)
            elif type(value) is int:
                update(b"i")
                update(value.to_bytes(8, "big", signed=True))
            elif value is None:
                update(b"n")
            else:
                update(b"t" if value else b"f")
    return h.hexdigest()
