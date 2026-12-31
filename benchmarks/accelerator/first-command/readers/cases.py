"""Positive and negative documents for the bounded numeric readers."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
NAMES=["D","G","R","V","AA","AE","AM","AN","AS","AY","BD","BH"]


def cases():
    for kind in ("sum","step"):
        for label in NAMES:
            source=HERE/"cases"/kind/label/"stress.py"
            fixtures=runpy.run_path(str(source))["cases"]()
            assert len(fixtures)==len({key for key,_,_ in fixtures})==8
            assert sum(y is None for _,_,y in fixtures)==4
            for key,raw,expected in fixtures:
                assert type(raw) is bytes
                if expected is not None:
                    assert json.loads(raw)==expected,(kind,label,key)
                    if kind=="sum":
                        expected=[expected["red"],expected["blue"]]
                yield dict(kind=kind,name=label,case=key,hash=sha256(raw).hexdigest(),length=len(raw),
                           raw=b64encode(raw).decode("ascii"),expected=expected)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    for row in cases():
        print(json.dumps(row,separators=(",",":")))
