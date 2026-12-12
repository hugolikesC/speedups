"""Assemble pen-and-pad kits from a local inventory. No HTTP client is used."""
from types import MappingProxyType

if "." in (__package__ or ""):
    from ..dispatch import Batch, Job, Operation, Ref, dispatch
else:
    from dispatch import Batch, Job, Operation, Ref, dispatch

EXPECTED_VALUES = ({"available": 12}, {"available": 12}, {"available": 5},
                   5, {"reserved": 5}, {"available": 7})


def run() -> Batch:
    snapshot = MappingProxyType({"/pens": 12, "/pads": 5})

    def get(args):
        return {"available": snapshot[args["path"]]}

    def reserve(args):
        nonlocal snapshot
        n = args["kits"]
        if args["path"] != "/kits" or not 0 <= n <= min(snapshot.values()):
            raise ValueError("invalid reservation")
        snapshot = MappingProxyType({path: qty - n for path, qty in snapshot.items()})
        return {"reserved": n}

    operations = {
        "GET": Operation(get, pure=True),  # Snapshot is fixed between writes.
        "capacity": Operation(lambda args: min(args.values()), pure=True),
        "POST": Operation(reserve),  # Default exclusive barrier invalidates prior reads.
    }
    jobs = [
        Job("pens", "GET", {"path": "/pens"}),
        Job("pens-copy", "GET", {"path": "/pens"}),
        Job("pads", "GET", {"path": "/pads"}),
        Job("kits", "capacity", bindings={"pens": Ref("pens", ("available",)),
                                          "pads": Ref("pads", ("available",))}),
        Job("reserve", "POST", {"path": "/kits"}, bindings={"kits": Ref("kits")}),
        Job("remaining", "GET", {"path": "/pens"}),
    ]
    return dispatch(jobs, operations, workers=2)


def main() -> None:
    batch = run()
    assert all(row.ok for row in batch.results)
    assert tuple(row.value for row in batch.results) == EXPECTED_VALUES
    assert (batch.executed, batch.reused, batch.skipped) == (5, 1, 0)
    for row in batch.results:
        print(row.id, row.value)
    print(f"{batch.executed} executed, {batch.reused} reused, {batch.skipped} skipped")


if __name__ == "__main__":
    main()
