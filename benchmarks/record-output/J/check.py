"""Verify both ledgers, immutable version histories and complete wire bytes."""
import json

from workload import cases


def encode(item):
    return json.dumps(item, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def wire(table, values):
    return encode([[k, values[table[k]]] for k in sorted(table)]) + b"\n"


def check_value(obj, depth=0):
    # Both ledger schemas restrict scalar fields to integer cents, refs and text.
    assert depth <= 32
    if type(obj) is int:
        assert abs(obj) <= 10**18
    elif type(obj) is dict:
        for key, value in obj.items():
            assert type(key) is str
            check_value(value, depth + 1)
    elif type(obj) is list:
        for value in obj:
            check_value(value, depth + 1)
    else:
        assert type(obj) is str


def check_stream(frames, replay):
    assert type(frames) is list and 12 <= len(frames) <= 36
    assert len(frames) == len(replay)
    history, prior, active = {}, {}, set()
    size = 0
    restored = shared = False
    for i, frame in enumerate(frames):
        assert type(frame) is tuple and len(frame) == 2
        table, values = frame
        assert type(table) is type(values) is dict and 30 <= len(table) <= 300
        assert all(type(k) is str for k in table)
        assert all(type(v) is int and v >= 0 for v in (*table.values(), *values))
        assert set(table.values()) == set(values)
        assert all(table is not t and values is not v for t, v in frames[:i])
        restored |= bool((set(values) - active) & history.keys())
        shared |= len(values) < len(table)
        active = set(values)

        for version, payload in values.items():
            check_value(payload)
            raw = encode(payload)
            # Full ordered bytes also check versions which disappeared for a while.
            assert history.setdefault(version, raw) == raw
            if type(payload) is dict and version in prior:
                old = prior[version]
                assert payload is not old and payload["journal"] is not old["journal"]
                assert all(a is not b for a, b in zip(payload["journal"], old["journal"]))
            prior[version] = payload

        data = wire(table, values)
        rows = (b"[" + encode(k) + b"," + history[table[k]] + b"]" for k in sorted(table))
        assert data == b"[" + b",".join(rows) + b"]\n"
        again, copies = replay[i]
        assert list(table.items()) == list(again.items()) and data == wire(again, copies)
        size += len(data)
    assert shared and restored
    assert 60 * 1024 <= size and size * 10 <= 14 * 1024**2
    return size


def unpack(frame):
    table, values = frame
    return {k: values[v] for k, v in table.items()}


def check_cash(frames):
    assert len(frames) == 28
    start = {k: v["opening"] for k, v in unpack(frames[0]).items()}
    assert len(start) == 72
    extra = 'Hall "B" / till pop-up'
    previous = {}
    for i, frame in enumerate(frames):
        rows = unpack(frame)
        balances = start.copy()
        if i == 11 or i >= 13:
            balances[extra] = 0
        assert rows.keys() == balances.keys()
        pairs = {}
        for account, row in rows.items():
            assert row["opening"] == balances[account]
            last = 0
            for move in row["journal"]:
                number = move["ref"]
                assert number > last
                last = number
                pairs.setdefault(number, []).append((account, move["peer"], move["change"]))

        # Collect both legs, then replay each complete transfer exactly once.
        debit = dict.fromkeys(rows, 0)
        credit = dict.fromkeys(rows, 0)
        transfers = {}
        for number in sorted(pairs):
            (src, dst, negative), other = sorted(pairs[number], key=lambda x: x[2])
            assert src != dst and negative < 0 and other == (dst, src, -negative)
            assert src.split(" / ")[0] == dst.split(" / ")[0]
            assert src.endswith("/ safe") != dst.endswith("/ safe")
            amount = -negative
            assert balances[src] >= amount
            balances[src] -= amount
            balances[dst] += amount
            credit[src] += amount
            debit[dst] += amount
            transfers[number] = (src, dst, amount)
        for name, row in rows.items():
            assert row["balance"] == balances[name]
            assert (row["debit"], row["credit"]) == (debit[name], credit[name])
        assert sum(balances.values()) == sum(start.values())
        if i == 0:
            assert not transfers
        elif i == 12:
            assert frame == frames[10] and len(transfers) == len(previous) - 1
        elif i in (5, 18, 25):
            assert frame == frames[i - 1]
        else:
            assert previous.items() <= transfers.items()
            assert 1 <= len(transfers) - len(previous) <= 3
        previous = transfers

    safe = 'Hall "B" / safe'
    old = frames[10][0][safe]
    assert old not in frames[11][1] and frames[12][0][safe] == old
    preview, approved = unpack(frames[11])[extra], unpack(frames[13])[extra]
    assert preview["balance"] == 15_000 and approved["balance"] == 10_000
    assert preview["journal"][0]["ref"] < approved["journal"][0]["ref"]
    assert frames[11][0][extra] != frames[13][0][extra]
    assert list(frames[17][0]) != list(frames[18][0])
    assert wire(*frames[17]) == wire(*frames[18])


def check_closes(frames):
    assert len(frames) == 24
    for frame in frames:
        rows = unpack(frame)
        assert len(rows) == 192
        for i in range(48):
            prefix = f"outlet-{i + 1:02d}/"
            fields = ("sales", "refunds", "fee", "deposit")
            sales, refund, fee, deposit = (rows[prefix + k] for k in fields)
            assert sales < 0 <= refund < -sales
            assert sales + refund + fee + deposit == 0
            # Nearest cent, with an exact half rounded upward.
            basis_points = 165 + 15 * (i % 3)
            error = 10000 * fee - (-sales - refund) * basis_points
            assert -5000 < error <= 5000

    assert frames[4] == frames[5]
    assert frames[11] == frames[13] and frames[12] == frames[14]
    assert set(frames[11][1]) - set(frames[12][1])
    before, after = map(unpack, frames[14:16])
    assert {k for k in before if before[k] != after[k]} == {
        "outlet-07/refunds", "outlet-07/fee", "outlet-07/deposit"
    }
    assert after["outlet-07/refunds"] - before["outlet-07/refunds"] == 12_345


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    for seed in (1, 2):
        streams, replay = cases(seed), cases(seed)
        assert type(streams) is dict and list(streams) == ["j-cash-transfers", "j-daily-close"]
        for name, check in (("j-cash-transfers", check_cash), ("j-daily-close", check_closes)):
            frames = streams[name]
            size = check_stream(frames, replay[name])
            check(frames)
            print(f"seed {seed}  {name}  {len(frames)} snapshots  {size} bytes")


if __name__ == "__main__":
    main()
