"""Verify schedules and source identity, recompute plans and render all tables."""
import contextlib
import io
import json

import bench


def main():
    base = bench.HERE
    expected = bench.run(base.parents[2], timed=False)
    for name in ("python", "machine", "system"):
        del expected[name]
    for tag, version in (("315", "3.15.3"), ("310", "3.10.22"), ("313", "3.13.18")):
        data = json.loads((base / f"plan-{tag}.json").read_bytes())
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            bench.report(data)
        stored = (base / f"PLAN-{tag}.md").read_text(encoding="utf-8")
        bench.require(stored.rstrip() == text.getvalue().rstrip(), "generated table differs")
        bench.require(data.pop("python") == version and data.pop("machine") == "arm64"
                      and data.pop("system") == "Darwin", "unexpected environment")
        for record in [data["planning"], *data["isolated"]]:
            record["trials"] = []
        bench.require(data == expected, "reference plan, input hash or source mismatch")
    print("Three planner tables, schedules, sources and all reference answers verified.")


if __name__ == "__main__":
    main()
