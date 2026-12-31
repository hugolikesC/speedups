"""Python helper for the standalone program. Calls use one temporary input each."""
from pathlib import Path
from struct import Struct
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from . import wire
else:
    import wire

HERE = Path(__file__).resolve().parent
DEFAULT = HERE / "speedups-batch"


def unpack(kind, blob, size):
    """Decode exactly size answers. Raise on length or representation errors."""
    widths = {"text":4,"reach":1,"span":16,"rect":12}
    if kind not in widths or len(blob)!=widths[kind]*size:
        raise ValueError("wrong kind or result length")
    if kind=="reach":
        if any(v>1 for v in blob):
            raise ValueError("invalid boolean")
        return tuple(map(bool,blob))
    if kind=="text":
        return tuple(x for x, in Struct("<I").iter_unpack(blob))
    if kind=="rect":
        return tuple(wire.HITS.iter_unpack(blob))
    return tuple((None,None,0) if row==wire.EMPTY else row
                 for row in wire.STATS.iter_unpack(blob))


def solve(kind, data, requests, *, program=DEFAULT, method="auto"):
    """Run one complete batch using a local trusted executable."""
    if method not in ("auto", "0", "1", "2", "3", "4", "5"):
        raise ValueError("invalid method")
    raw = wire.encode(kind,data,requests)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "input.sb"
        path.write_bytes(raw)
        cmd = [Path(program).resolve()]
        if method!="auto":
            cmd.append(method)
        out = subprocess.run([*cmd,path],capture_output=True,check=True)
    return unpack(kind,out.stdout,len(requests))
