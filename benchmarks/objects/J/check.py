"""Validate the ordered JSON records and reconcile staged and live pages."""
import json
from html import unescape
from itertools import groupby
from random import getstate

from records import cases


def wire(record):
    return json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def string(value):
    assert type(value) is str and len(value) <= 4096
    value.encode("utf-8")  # Strict encoding rejects surrogate code points.


def validate(records):
    assert type(records) is list and 60 <= len(records) <= 250
    header = ("seq", "job", "tag", "process")
    fields, orders, sets, messages = set(), set(), set(), []
    for number, record in enumerate(records, 1):
        assert type(record) is dict and 1 <= len(record) <= 400
        assert record["seq"] == number
        keys = tuple(record)
        if record["process"] in ("queue", "release"):
            assert keys[:4] == header
        else:
            assert keys[-4:] == header
        for key, value in record.items():
            string(key)
            if type(value) is str:
                string(value)
            elif type(value) is int:
                assert -(1 << 63) <= value < (1 << 63)
            else:
                assert value is None or type(value) is bool
        data = wire(record)
        pairs = json.loads(data, object_pairs_hook=list)
        assert data.startswith(b"{") and data.endswith(b"}")
        assert [key for key, _ in pairs] == list(record)
        for key, value in pairs:
            assert type(value) is type(record[key]) and value == record[key]
        fields.update(record)
        orders.add(keys)
        sets.add(frozenset(keys))
        messages.append(data)
    width = sum(map(len, records))
    size = sum(map(len, messages))
    assert 1500 <= width <= 40_000 and size < 4 * 1024**2
    assert len(orders) > len(sets)
    assert {"Résumé", "Re\u0301sume\u0301", "概要", "الملخص"} <= fields
    assert any("📻".encode("utf-8") in message for message in messages)
    tags = {r["tag"] for r in records}
    changes = [len(a.keys() ^ b.keys()) for a, b in zip(records, records[1:])]
    assert min(changes) > 0
    print(len(records), "events,", width, "fields,", size, "bytes")
    print(len(tags), "tags,", len(fields), "keys,", len(sets), "key sets,", len(orders), "orders")
    print(min(changes), "to", max(changes), "labels enter or leave per transition,",
          sum(not data.isascii() for data in messages), "non-ASCII replies")
    return messages


def lifecycle(records):
    live, failed = {}, None
    jobs = [list(rows) for _, rows in groupby(records, key=lambda r: r["job"])]
    assert len(jobs) == 9 and sum(r["tag"] == "release.discarded" for r in records) == 1
    for job, events in enumerate(jobs, 1):
        queue, worker, media = events[:3]
        audit, release, inventory, finish = events[-4:]
        assert queue["job"] == job and worker["tag"] == "worker.started"
        page, rev = queue["section"], queue["revision"]
        old_rev, old = live.get(page, (0, {}))
        assert rev == old_rev + 1 and worker["existing"] == len(old)
        if failed is None:
            assert queue["tag"] == "job.queued" and queue["parent_job"] is None
        else:
            assert queue["tag"] == "job.retry" and queue["attempt"] == 2
            assert (page, queue["parent_job"], sum(old.values()), worker["opens"]) == failed
        assert media["asset"] == worker["shared_poster"]
        assert media["output_width"] == min(900, media["original_width"])
        assert abs(media["output_height"] * media["original_width"]
                   - media["output_width"] * media["original_height"]) * 2 <= media["original_width"]
        staged, faults = {}, []
        for lang, rows in groupby(events[3:-4], key=lambda r: r["lang"]):
            source, layout, render, index, write, *warnings = rows
            assert lang not in staged and source["tag"] == "copy.loaded"
            assert index["tag"] == "search.staged" and index["published"] is False
            native = list(source.values())[3:6]
            title, summary, room = native if rev == 1 else native[::-1]
            assert room == worker["room"] and summary.endswith(worker["opens"])
            assert title == index["display"] and summary.split("\n")[0] == index["snippet"]
            body = render["markup"]
            assert f'<img src="{render["image"]}" alt="">' in body
            assert len(body) == render["characters"]
            if lang == "ar":
                assert layout["isolated_clock"] and '<bdi dir="ltr">' in body
                body = body.replace('<bdi dir="ltr">', "").replace("</bdi>", "")
            assert f"<h1>{title}</h1>" in unescape(body)
            assert f"<p>{summary}</p>" in unescape(body)
            size = len(render["markup"].encode("utf-8"))
            assert size == render["utf8_bytes"] == write["bytes_written"]
            assert write["previous_bytes"] == old.get(lang)
            assert write["byte_delta"] == size - old.get(lang, 0)
            staged[lang] = size
            if render["image"] != media["asset"]:
                assert len(warnings) == 1 and warnings[0]["tag"] == "asset.missing"
                faults.append(lang)
            else:
                assert not warnings
        assert set(staged) == {"en", "fr", "ja", "ar"}
        assert [(k, v) for k, v in audit.items() if k.endswith(".bytes")] == [
            (lang + ".bytes", n) for lang, n in staged.items()]
        assert audit["total_bytes"] == sum(staged.values())
        assert audit["valid"] is (not faults) and finish["committed"] is (not faults)
        assert finish["status"] == int(bool(faults))
        if faults:
            assert rev == 2 and faults == [audit["failed_locale"]]
            assert release["tag"] == "release.discarded"
            assert release["retained_bytes"] == sum(old.values())
            failed = (page, job, sum(old.values()), worker["opens"])
        else:
            assert release["tag"] == "release.activated"
            assert release["previous_total"] == sum(old.values())
            assert release["new_bytes"] == sum(staged.values())
            live[page] = rev, staged
            assert release["live_pages"] == 4 * len(live)
            failed = None
        expected = [(f"{lang}/show-{section}.html", size) for section, (_, files) in live.items()
                    for lang, size in files.items()]
        assert inventory["tag"] == "site.inventory" and inventory["sections"] == len(live)
        assert inventory["pages_online"] == len(expected)
        assert inventory["html_bytes"] == sum(size for _, size in expected)
        assert [(k, v) for k, v in inventory.items() if k.endswith(".html")] == expected
    assert failed is None and len(live) == 4 and all(rev == 2 for rev, _ in live.values())


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    state = getstate()
    samples = {seed: cases(seed) for seed in (1, 2)}
    output = {}
    for seed, sample in samples.items():
        assert type(sample) is dict and list(sample) == ["guide-build-events"]
        records = sample["guide-build-events"]
        print("seed", seed)
        output[seed] = validate(records)
        lifecycle(records)
        duplicate = cases(seed)["guide-build-events"]
        assert output[seed] == list(map(wire, duplicate))
        for record in duplicate:
            record.clear()
        assert output[seed] == list(map(wire, records))
    assert output[1] != output[2] and getstate() == state
    print("All UTF-8, ordering, publication and retry checks passed.")


if __name__ == "__main__":
    main()
