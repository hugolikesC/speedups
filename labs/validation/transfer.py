#!/usr/bin/env python3
"""Independent JSON validity transfer to changing festival programs.

Only the published Validator depends on the sibling validation package.
The strict reference, whole-input cache, event cache, rolling extension,
workloads and checks use the Python standard library.
"""
import argparse
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import platform
from random import Random
import re
from statistics import median
import sys
from time import perf_counter_ns, process_time_ns

LIMIT = 1 << 20
EVENT_LIMIT = 384
COUNT = 192
LENGTH = 24
WIDTH = 16
SEED = 701249
METHODS = ("plain","whole","published-full","published","entries","rolling")
ROOMS = ("Main Stage","Black Box","Gallery","Courtyard","Café","Screening Room")
STATES = ("open","full","moved","cancelled")


def closed(properties,required=None):
    return {"type":"object","properties":properties,"additionalProperties":False,
            "required":list(properties if required is None else required)}


def integer(lo,hi):
    return {"type":"integer","minimum":lo,"maximum":hi}


REQUIRED = ("id","title","slot","room","state","tags")
EVENT = closed({
    "id":integer(1,10**9),
    "title":{"type":"string","minLength":1,"maxLength":96},
    "slot":closed({"day":integer(1,7),"start":integer(0,1439),"minutes":integer(5,300)}),
    "room":{"type":"string","enum":list(ROOMS)},
    "state":{"type":"string","enum":list(STATES)},
    "tags":{"type":"array","maxItems":6,"items":{"type":"string","minLength":1,"maxLength":24}},
    "ticket":closed({"open":{"type":"boolean"},"left":integer(0,5000),
                     "fee":{"type":"number","minimum":0,"maximum":250}}),
    "note":{"type":"string","maxLength":144},
}, REQUIRED)
SCHEMA = {"type":"array","minItems":1,"maxItems":EVENT_LIMIT,"items":EVENT}

# Specialized reference. Closed objects imply a much smaller maximum depth
# than the general profile's 64-container limit on every successful parse.
NEEDED = frozenset(REQUIRED)
ALLOWED = NEEDED | {"ticket","note"}
SLOT_KEYS = {"day","start","minutes"}
TICKET_KEYS = {"open","left","fee"}


def pairs(fields):
    result = dict(fields)
    if len(result)!=len(fields):
        raise ValueError("duplicate key")
    return result


def whole_number(token):
    if len(token)>256:
        raise ValueError("long number")
    return int(token)


def fractional(token):
    if len(token)>256:
        raise ValueError("long number")
    exp = token.lower().partition("e")[2]
    if exp and abs(int(exp))>10000:
        raise ValueError("exponent")
    return Decimal(token)


def nonfinite(_):
    raise ValueError("nonfinite")


def integral(v,lo,hi):
    return (type(v) is int or (type(v) is Decimal and v==v.to_integral_value())) and lo<=v<=hi


def text(v,lo,hi):
    if type(v) is not str or not lo<=len(v)<=hi:
        return False
    if not v.isascii():
        v.encode("utf-8")
    return True


def valid_event(item):
    if type(item) is not dict or not NEEDED <= item.keys() <= ALLOWED:
        return False
    slot,tags = item["slot"],item["tags"]
    if not (integral(item["id"],1,10**9) and text(item["title"],1,96)
            and item["room"] in ROOMS and item["state"] in STATES
            and type(slot) is dict and slot.keys()==SLOT_KEYS
            and integral(slot["day"],1,7) and integral(slot["start"],0,1439)
            and integral(slot["minutes"],5,300)
            and type(tags) is list and len(tags)<=6 and all(text(t,1,24) for t in tags)):
        return False
    if "ticket" in item:
        t = item["ticket"]
        if not (type(t) is dict and t.keys()==TICKET_KEYS and type(t["open"]) is bool
                and integral(t["left"],0,5000) and type(t["fee"]) in (int,Decimal)
                and 0<=t["fee"]<=250):
            return False
    return "note" not in item or text(item["note"],0,144)


class Plain:
    def __init__(self):
        self.decode = json.JSONDecoder(object_pairs_hook=pairs,parse_int=whole_number,
                                      parse_float=fractional,parse_constant=nonfinite).decode

    def board(self,data):
        if len(data)>LIMIT:
            return False
        try:
            value = self.decode(data.decode("utf-8"))
            return type(value) is list and 1<=len(value)<=EVENT_LIMIT and all(map(valid_event,value))
        except (ValueError,RecursionError,InvalidOperation,OverflowError):
            return False

    def event(self,data):
        try:
            return valid_event(self.decode(data.decode("utf-8")))
        except (ValueError,RecursionError,InvalidOperation,OverflowError):
            return False


class Entries:
    """Strong fragment control. A failed split or child check retries the full parser."""
    def __init__(self):
        plain = Plain()
        self.full = plain.board
        self.memo = lru_cache(maxsize=1024)(plain.event)
        self.retries = 0

    def board(self,data):
        if len(data)>LIMIT:
            return False
        if data.startswith(b"[\n") and data.endswith(b"\n]"):
            bodies = data[2:-2].split(b",\n",EVENT_LIMIT)
            if 1<=len(bodies)<=EVENT_LIMIT and all(map(self.memo,bodies)):
                return True
        self.retries += 1
        return self.full(data)

    def info(self):
        return dict(self.memo.cache_info()._asdict(),retries=self.retries)


class Rolling:
    """Transfer of grouped byte comparisons to a variable number of framed events.

    Each verified token owns a complete event plus either comma/LF or LF/].
    A reused closing bracket must coincide with the current end of input.
    """
    def __init__(self):
        plain = Plain()
        self.event = plain.event
        self.full = plain.board
        self.ref = ()
        self.retries = self.checked = self.skipped = 0

    def board(self,data):
        if len(data)>LIMIT:
            return False
        if data.startswith(b"[\n") and data.endswith(b"\n]") and self.prove(data):
            return True
        self.retries += 1
        return self.full(data)

    def prove(self,data):
        p,n,count = 2,len(data),0
        new = []
        while p<n:
            i = len(new)
            if i<len(self.ref):
                block,old = self.ref[i]
                if data.startswith(block,p):
                    p += len(block)
                    if block[-1]==93 and p!=n:
                        return False
                    count += len(old)
                    self.skipped += len(old)
                    new.append(self.ref[i])
                    continue
            else:
                old = ()
            current = []
            while p<n and len(current)<WIDTH:
                if count>=EVENT_LIMIT:
                    return False
                j = len(current)
                if j<len(old) and data.startswith(old[j],p):
                    token = old[j]
                    if token[-1]==93 and p+len(token)!=n:
                        return False
                    self.skipped += 1
                else:
                    lf = data.find(b"\n",p)
                    if lf==n-2:
                        end,stop = n,lf
                    elif lf>p and data[lf-1]==44:
                        end,stop = lf+1,lf-1
                    else:
                        return False
                    self.checked += 1
                    if not self.event(data[p:stop]):
                        return False
                    token = data[p:end]
                current.append(token)
                p += len(token)
                count += 1
            new.append((b"".join(current),tuple(current)))
        if not 1<=count<=EVENT_LIMIT or p!=n:
            return False
        self.ref = tuple(new)
        return True

    def info(self):
        retained = sum(len(block)+sum(map(len,rows)) for block,rows in self.ref)
        return dict(checked=self.checked,skipped=self.skipped,retries=self.retries,retained=retained)


def encode(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()


def frame(rows):
    return b"[\n"+b",\n".join(rows)+b"\n]"


def event(i,revision=0):
    series = ("Glass and light","Small stages 🎭","音楽の時間","Café rehearsal",
              'Reading: "North, South"',"Clay workshop","Dancers {in motion}","Reel / two")
    labels = ("dance","music","staged reading","drop-in","音楽","visual art","all ages","accessible")
    item = {"id":81000+i,"title":f"{series[i%8]} · {i+1}",
            "slot":{"day":1+i%7,"start":480+(i*37+revision*11)%850,"minutes":30+(i%8)*15},
            "room":ROOMS[i%6],"state":STATES[(i//5)%4],
            "tags":[labels[(i+j)%8] for j in range(i%6)]}
    if i%4:
        item["ticket"] = {"open":i%3!=0,"left":(7*i+revision*13)%300,"fee":(i%56)+0.75}
    if i%5==1:
        item["note"] = "Use the side lift.\nAsk for a map at the desk."
    if revision and revision%3==0:
        item["note"] = f"Updated for the {revision} minute changeover."
    if i%7==3:
        item = dict(reversed(item.items()))
    return encode(item)


def replace_id(row,token):
    changed,n = re.subn(br'"id":[0-9]+',lambda m:b'"id":'+token,row,count=1)
    if n!=1:
        raise ValueError("missing id field")
    return changed


def defect(row,kind):
    if kind=="utf8":
        return row.replace(b'"title":"',b'"title":"\xff',1)
    if kind=="surrogate":
        return row.replace(b'"title":"',b'"title":"\\ud800',1)
    if kind=="duplicate":
        return b'{"\\u0069d":81,'+row[1:]
    if kind=="missing":
        return row.replace(b'"slot":',b'"detail":',1)
    if kind=="bad-day":
        return re.sub(br'"day":[0-9]+',b'"day":9',row,count=1)
    if kind=="syntax":
        return row[:-1]+b",}"
    if kind=="title-long":
        return row.replace(b'"title":"',b'"title":"'+b"x"*100,1)
    return replace_id(row,{"bool":b"true","fraction":b"1.01","constant":b"NaN",
                           "leading-zero":b"07"}[kind])


DEFECTS = ("utf8","duplicate","surrogate","bool","bad-day","missing","syntax",
           "title-long","fraction","constant","leading-zero")


def programs():
    rng = Random(SEED)
    base = [event(i) for i in range(COUNT)]
    positions = rng.sample(range(COUNT),2*(LENGTH-1))
    def edits(mode):
        entries = base.copy()
        for t in range(LENGTH):
            if mode=="new":
                entries = [event(i+t*COUNT) for i in range(COUNT)]
            elif mode=="resize" and t:
                if t%2:
                    k = (t*47)%COUNT
                    entries.insert(k,event(COUNT+t))
                else:
                    entries.pop(k)
                    j = (61*t)%COUNT
                    entries[j] = event(j,t)
            elif t:
                if mode!="cumulative":
                    entries = base.copy()
                targets = (5,143) if mode=="fixed" else positions[2*t-2:2*t]
                for i in targets:
                    entries[i] = event(i,t)
            yield entries.copy()
    def accepted(data):
        return [(doc,True) for doc in data]

    yield "cold",[(frame(base),True)]
    yield "small",accepted(frame([event(0,t),event(1),event(2)]) for t in range(LENGTH))
    for mode in ("fixed","moving","cumulative","resize","new"):
        yield mode,accepted(frame(rows) for rows in edits(mode))
    formatted = []
    for t,rows in enumerate(edits("moving")):
        doc = frame(rows)
        if t%3==1:
            doc = b"["+b",".join(rows)+b"]"
        if t%3==2:
            doc = json.dumps(json.loads(doc),ensure_ascii=False,indent=2).encode()
        formatted.append((doc,True))
    yield "mixed-format",formatted

    samples = list(edits("cumulative"))
    damaged = [(frame(samples[0]),True),(frame(samples[1]),True)]
    for t,kind in enumerate(DEFECTS,2):
        rows = samples[t].copy()
        index = COUNT-1 if t%2==0 else t+13
        rows[index] = defect(rows[index],kind)
        damaged.extend(((frame(rows),False),(frame(samples[t]),True)))
    yield "damaged",damaged
    originals = [frame(rows) for rows in samples[:4]]
    yield "replay",accepted(originals*6)


def methods(name,validator,capacity):
    if name in ("published","published-full"):
        v = validator(SCHEMA,**({"cache_bytes":0} if name=="published-full" else {}))
        return v.validate,v.info
    if name=="plain":
        return Plain().board,dict
    if name=="whole":
        cached = lru_cache(maxsize=capacity)(Plain().board)
        return cached,lambda:cached.cache_info()._asdict()
    v = Entries() if name=="entries" else Rolling()
    return v.board,v.info


def probes():
    template = [event(i) for i in range(35)]
    base = frame(template)
    yield "first",base,True
    yield "second",frame([event(0,1)]+template[1:]),True
    for j in (0,15,16,34):
        for k,kind in enumerate(DEFECTS):
            entries = template.copy()
            entries[1] = event(1,k+2)
            entries[j] = defect(entries[j],kind)
            yield kind,frame(entries),False
            entries[j] = event(j,k+4)
            yield "repair",frame(entries),True
    obj = event(1)
    for num,valid in ((b"1.0",True),(b"10e-1",True),(b"1.0000000000000000001",False),
                      (b"1."+b"0"*254,True),(b"1."+b"0"*255,False)):
        yield "number",frame([replace_id(obj,num)]),valid
    for fee,valid in ((b"250",True),(b"250.000000000000000000001",False),(b"true",False),
                      (b"0e10000",True),(b"0e10001",False),(b"Infinity",False)):
        yield "price",frame([obj.replace(b'"fee":1.75',b'"fee":'+fee)]),valid
    special = (
        ("paired",obj.replace(b'"title":"',b'"title":"\\ud83c\\udfb5'),True),
        ("missing-note-value",obj.replace(b'"note":',b'"note":null,"z":'),False),
        ("brackets",obj.replace(b'"title":"',b'"title":"}, {\\n] / '),True),
        ("wrong-bool",obj.replace(b'"open":true',b'"open":1'),False),
        ("empty-tag",obj.replace(b'"tags":[',b'"tags":["",'),False),
        ("slot-extra",obj.replace(b'"slot":{',b'"slot":{"extra":0,'),False),
        ("unknown",b'{"extra":'+b"["*70+b"0"+b"]"*70+b","+obj[1:],False),
        ("embedded-lf",obj.replace(b'"title":"',b'"title":"raw\nline'),False),
        ("split-object",obj.replace(b',"title":',b',\n"title":'),True),
    )
    for name,row,valid in special:
        yield name,frame([row]),valid
    docs = (
        ("trailing-space",base+b"\r\n",True),("appended",base+b",\n"+obj+b"\n]",False),
        ("lone-array",b"[]",False),("nested-array",frame([base]),False),
        ("normal",base,True),("bom",b"\xef\xbb\xbf"+base,False),
        ("truncated",base[:-1],False),("trailing-comma",base[:-2]+b",\n]",False),
        ("bad-stop",base[:-2]+b"\n}",False),("garbage",base+b"!",False),
        ("pretty",json.dumps(json.loads(base),indent=1).encode(),True),
        ("max-count",frame([obj]*EVENT_LIMIT),True),
        ("excess-count",frame([obj]*(EVENT_LIMIT+1)),False),
        ("oversize",base.ljust(LIMIT+1,b" "),False),
        ("after",base,True),
    )
    yield from docs


def verify(validator):
    samples = list(probes())
    for name in METHODS:
        test,_ = methods(name,validator,16)
        for label,doc,want in samples:
            owner = getattr(test,"__self__",None)
            saved = owner.ref if name=="rolling" else None
            if test(doc) is not want:
                raise AssertionError(f"{name} disagreed on {label}")
            if not want and name=="rolling" and saved is not owner.ref:
                raise AssertionError("rejected input replaced verified reference")
    return {"cases":len(samples),"negative":sum(not want for _,_,want in samples),
            "methods":len(METHODS)}


def trial(name,validator,rows,capacity):
    # Input identity and precomputed byte hashes cannot carry over between methods.
    fresh = [memoryview(buf).tobytes() for buf in rows]
    t0 = perf_counter_ns()
    c0 = process_time_ns()
    test,info = methods(name,validator,capacity)
    results = [test(fresh[0])]
    c1 = process_time_ns()
    t1 = perf_counter_ns()
    results.extend(map(test,fresh[1:]))
    c2 = process_time_ns()
    t2 = perf_counter_ns()
    times = dict(first_cpu=c1-c0,all_cpu=c2-c0,first_wall=t1-t0,all_wall=t2-t0)
    return results,times,info()


def measure(case,examples,validator,rounds):
    rows,truth = zip(*examples)
    unique = len(set(rows))
    if unique!=len(rows) and case!="replay":
        raise AssertionError(f"unexpected exact repeat in {case}")
    cap = max(1,min(1024,(LIMIT+LIMIT//2)//max(map(len,rows))))
    order = list(METHODS)
    rng = Random(SEED+len(rows)+sum(case.encode()))
    rng.shuffle(order)
    trials = []
    counters = {}
    for _ in range(rounds):
        times = {}
        for name in order:
            result,t,info = trial(name,validator,rows,cap)
            if any(type(x) is not bool for x in result) or tuple(result)!=truth:
                raise AssertionError(f"incorrect decisions for {case} by {name}")
            if counters.setdefault(name,info)!=info:
                raise AssertionError("search counters changed")
            times[name] = t
        trials.append({"order":list(order),"ns":times})
        order = order[1:]+order[:1]
    medians = {name:{k:median(trial["ns"][name][k] for trial in trials) for k in times[name]}
               for name in METHODS}
    digest = sha256()
    for buf in rows:
        digest.update(len(buf).to_bytes(8,"little"))
        digest.update(buf)
    return dict(name=case,rows=len(rows),unique=unique,invalid=truth.count(False),
                bytes=sum(map(len,rows)),max_bytes=max(map(len,rows)),whole_capacity=cap,
                digest=digest.hexdigest(),decisions=truth,medians_ns=medians,
                stats=counters,trials=trials)


def table(data,metric):
    print("Case | Rows | Invalid | Plain | Whole LRU | Published full | Published | Event LRU | Rolling")
    print("---|---:|---:|---:|---:|---:|---:|---:|---:")
    for item in data["cases"]:
        t = item["medians_ns"]
        print(" | ".join([item["name"],str(item["rows"]),str(item["invalid"])]
                         + [f"{t[m][metric]/1e6:.3f}" for m in METHODS]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,help="display a saved result without importing validation")
    p.add_argument("--lab",type=Path,default=Path(__file__).resolve().parent)
    p.add_argument("--check",action="store_true")
    p.add_argument("--json",action="store_true")
    p.add_argument("--rounds",type=int,default=6)
    p.add_argument("--metric",choices=("all_cpu","all_wall","first_cpu","first_wall"),default="all_cpu")
    opts = p.parse_args()
    if opts.report:
        table(json.loads(opts.report.read_bytes()),opts.metric)
        return
    if opts.rounds<1:
        p.error("rounds must be positive")
    sys.path.insert(0,str(opts.lab.resolve().parent))
    from validation import Validator
    source = Path(sys.modules[Validator.__module__].__file__)
    if not source.resolve().is_relative_to(opts.lab.resolve()):
        raise RuntimeError("specify the published validation lab with --lab")
    checks = verify(Validator)
    if opts.check:
        print("PASS",checks)
        return
    cases = []
    for name,rows in programs():
        cases.append(measure(name,rows,Validator,opts.rounds))
        if opts.json:
            print("verified",name,file=sys.stderr,flush=True)
    record = dict(schema=1,seed=SEED,rounds=opts.rounds,python=platform.python_version(),
                  machine=platform.machine(),os=platform.system(),checks=checks,
                  validator_sha256=sha256(source.read_bytes()).hexdigest(),cases=cases)
    if opts.json:
        print(json.dumps(record,sort_keys=True,allow_nan=False))
    else:
        table(record,opts.metric)


if __name__=="__main__":
    main()
