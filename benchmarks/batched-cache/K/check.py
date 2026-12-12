"""Check generated requests against separate RGB and PCM calculations."""
from io import BytesIO
from struct import iter_unpack
import wave

from cases import _duration, _fixtures, _swatch, cases


def _round(numerator, denominator):
    whole, remainder = divmod(numerator, denominator)
    return whole + (2 * remainder >= denominator)


def _rgb(blob):
    image = BytesIO(blob)
    assert image.readline() == b"P6\n"
    w, h = map(int, image.readline().split())
    assert image.readline() == b"255\n"
    payload = image.read()
    assert w > 0 and h > 0 and len(payload) == w * h * 3
    totals = [0, 0, 0]
    for r, g, b in iter_unpack("BBB", payload):
        totals[0] += r
        totals[1] += g
        totals[2] += b
    return "#" + bytes(_round(total, w * h) for total in totals).hex()


def _milliseconds(blob):
    with wave.open(BytesIO(blob), "rb") as sound:
        assert sound.getcomptype() == "NONE"
        assert sound.getnchannels() in (1, 2) and sound.getsampwidth() in (1, 2)
        frame_bytes = sound.getnchannels() * sound.getsampwidth()
        frames = sound.getnframes()
        assert len(sound.readframes(frames + 1)) == frames * frame_bytes
        return _round(1000 * frames, sound.getframerate())


def _edges():
    # Half units round up. A pixel can itself contain a newline byte.
    two = b"P6\n2 1\n255\n" + bytes((0, 0, 10, 1, 255, 11))
    assert _swatch({"pair": two}, "pair") == "#01800b"
    sample = BytesIO()
    with wave.open(sample, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(1)
        sound.setframerate(8000)
        sound.writeframes(bytes([128]) * 12)
    assert _duration({"tie": sample.getvalue()}, "tie") == 2


def _check(seed):
    streams = list(cases(seed))
    assert all(type(x) is tuple and len(x) == 3 for x in streams)
    assert [x[0] for x in streams] == ["k-catalog-swatch", "k-click-duration"]
    for stream, fixture, oracle in zip(streams, _fixtures(seed), (_rgb, _milliseconds)):
        name, evaluate, batches = stream
        assets, regenerated = fixture
        assert type(batches) is list and 5 <= len(batches) <= 100
        assert all(type(batch) is list for batch in batches)
        assert len(set(map(id, batches))) == len(batches)
        ids = [key for batch in batches for key in batch]
        assert all(type(k) is str for k in ids)
        assert 300 <= len(ids) <= 4500
        assert set(ids) == set(assets) and len(assets) < len(ids)
        reference = {k: oracle(data) for k, data in assets.items()}
        assert evaluate("no-such-asset") is None
        for order in (ids, reversed(ids)):
            for k in order:
                actual = evaluate(k)
                assert type(actual) is type(reference[k]) and actual == reference[k]
        assert batches == regenerated
        print(f"{seed} {name}  {len(batches)} batches  {len(ids)} requests  {len(assets)} assets")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    _edges()
    for seed in (131047, 700823):
        _check(seed)
