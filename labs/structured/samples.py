"""Deterministic synthetic JSON fixtures. All content is generated here.

The scale factor multiplies the number of rows, never the size of a cell.
The tiny controls stay fixed. Each call builds independent mutable values.
"""
from hashlib import sha256


_PHRASES = (
    ("fr", "Café fermé à 18 h", "Café", "Cafe\u0301"),
    ("ja", "乗り場は右側です。", "南口", "３番線"),
    ("ar", "تصل الحافلة غدًا", "غرب", "٢١"),
    ("hi", "अगला पड़ाव", "पूर्व", "तीन"),
    ("zh", "下一站，图书馆。", "北门", "夜班"),
    ("en", 'Platform "A", then B', "north", "🚆 🟢"),
)


def _opaque(i):
    # Fixed public labels give repeatable, mostly unique hex fragments.
    return sha256(f"synthetic tile {i}".encode("ascii")).hexdigest()[:16]


def _event(i):
    # Omission, explicit null, empty string and a changed key order all matter.
    if i % 4 == 0:
        return {"event_id": i, "status": "ready", "notes": None}
    if i % 4 == 1:
        return {"event_id": i, "status": "ready"}
    if i % 4 == 2:
        return {"status": "sent", "event_id": i, "notes": ""}
    return {"event_id": i, "status": "sent", "attempts": 2}


def cases(scale=1):
    """Return named JSON values. Reject non-integral and nonpositive scales."""
    if type(scale) is not int or scale < 1:
        raise ValueError("scale must be a positive integer")
    return {
        "telemetry": [
            {
                "sample_id": 12000 + 5*i,
                "elapsed_ms": 250*i,
                "rack_number": 3 + (i//8) % 4,
                "temperature_c": (19.5, 19.75, 20.0, 19.75)[i % 4],
                "pressure_kpa": (101, 102, 102, 103, 101, 99)[i % 6],
                "enabled": i % 2 == 0,
                "operating_mode": ("idle", "tracking", "cooldown")[(i//6) % 3],
            }
            for i in range(24*scale)
        ],
        "repeated_rows": [
            {
                "product_family": ("desk lamps", "wall clocks", "bookends")[i % 3],
                "shipping_region": "coastal delivery zone",
                "units_per_carton": (6, 10, 4)[i % 3],
                "fragile": i % 3 != 2,
            }
            for i in range(18*scale)
        ],
        "multilingual": [
            {"locale": lang, "案内": msg, "المنطقة": area, "label": label}
            for _ in range(2*scale)
            for lang, msg, area, label in _PHRASES
        ],
        "mixed_cells": [
            {
                "type": ("", "0", "1", "false", "null", "001")[i % 6],
                "value": (None, 0, False, 0.0, -0.0, "0")[i % 6],
                "empty_column": None,
                "details": ('a,b', 'a"b', "a\rb", "a\nb", "a\r\nb", "a\tb")[i % 6],
            }
            for i in range(6*scale)
        ],
        "sparse_events": [_event(i) for i in range(16*scale)],
        "nested_orders": {
            "currency": "AUD",
            "orders": [
                {
                    "order_number": 8100+i,
                    "delivery": {"method": "collection", "window": [9, 12]},
                    "items": [
                        {"item_code": f"B{j}", "quantity": 1 + (j+i) % 3}
                        for j in range(i % 4)
                    ],
                }
                for i in range(8*scale)
            ],
        },
        "literal_markers": [
            {
                "a": "b", "b": "a", "$ref": "$0", "0": 0,
                "message": "a repeated, unexpanded field name",
                "payload": [[], {}, {"$ref": "message", "nested": [None, i]}],
            }
            for i in range(6*scale)
        ],
        # The following cases can favor unmodified JSON. Neither uniqueness
        # nor a short fixture implies information-theoretic incompressibility.
        "opaque_fragments": [_opaque(i) for i in range(9*scale)],
        "short_keys": [
            {"x": int(_opaque(i)[:3], 16), "y": int(_opaque(i)[3:6], 16)}
            for i in range(5*scale)
        ],
        "single_record": [{"code": 7, "ok": True}],
        "tiny": [None, 2, "雨", False],
    }
