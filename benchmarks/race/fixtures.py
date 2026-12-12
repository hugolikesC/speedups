"""Independent deterministic tasks for cooperative races, using only Python's standard library.

cases() yields (name, direct, factories). Every callable takes zero arguments.
A factory returns a new generator. A block yields None or ends with an answer.
Only the immutable input is shared between calls.
"""
from bisect import bisect_left
from collections import deque
from functools import partial
from itertools import accumulate
from operator import contains
from random import Random

VERTICES = 64
COMPARISONS = 512
STARTS = 16*1024


def bfs(edges, start, goal):
    """Minimum unweighted distance, or -1. Fixture degrees are at most two."""
    if start==goal:
        return 0
    queue = deque([(start,0)])
    seen = {start}
    while queue:
        for _ in range(VERTICES):
            node,dist = queue.popleft()
            for child in edges[node]:
                if child==goal:
                    return dist+1
                if child not in seen:
                    seen.add(child)
                    queue.append((child,dist+1))
            if not queue:
                return -1
        yield None
    return -1


def bidirectional(edges, reverse, start, goal):
    """Ordinary two-ended BFS, expanding one whole smaller layer at a time."""
    if start==goal:
        return 0
    front, back = [start], [goal]
    seen, other = {start}, {goal}
    depth = 0
    while front and back:
        if len(front)>len(back):
            front, back = back, front
            seen, other = other, seen
            edges, reverse = reverse, edges
        next_layer = []
        depth += 1
        for node in front:
            for child in edges[node]:
                if child in other:
                    return depth
                if child not in seen:
                    next_layer.append(child)
                    seen.add(child)
        front = next_layer
    return -1


def adjacency(n, arcs):
    out = [[] for _ in range(n)]
    rev = [[] for _ in range(n)]
    for a,b in arcs:
        out[a].append(b)
        rev[b].append(a)
    return tuple(map(tuple,out)),tuple(map(tuple,rev))


def network(left, right, rng):
    """Two directed distribution/collection trees with two transfer routes."""
    n = (1<<(left+1))-1
    m = (1<<(right+1))-1
    arcs = [((i-1)//2,i) for i in range(1,n)]
    arcs.extend((n+i,n+(i-1)//2) for i in range(1,m))
    a,b = rng.sample(range(n//2,n),2)
    x,y = rng.sample(range(n+m//2,n+m),2)
    arcs.extend(((a,x),(b,n+m),(n+m,y)))
    edges,reverse = adjacency(n+m+1,arcs)
    return edges,reverse,0,n


def merge_count(a,b):
    """Linear intersection of two strictly increasing integer sequences."""
    i = j = count = 0
    n,m = len(a),len(b)
    while i<n and j<m:
        for _ in range(COMPARISONS//2):
            x,y = a[i],b[j]
            if x==y:
                count += 1
                i += 1
                j += 1
            elif x<y:
                i += 1
            else:
                j += 1
            if i==n or j==m:
                return count
        yield None
    return count


def probe_count(a,b):
    """Probe the larger sequence and exclude its already-consumed prefix."""
    if len(a)>len(b):
        a,b = b,a
    i = lo = count = 0
    n,m = len(a),len(b)
    # One binary search and one equality test per item. Python sequences
    # have at most sys.maxsize entries, so this budget always holds one.
    per_block = COMPARISONS//(m.bit_length()+1)
    while i<n and lo<m:
        for _ in range(per_block):
            value = a[i]
            lo = bisect_left(b,value,lo)
            if lo==m:
                return count
            if b[lo]==value:
                count += 1
                lo += 1
            i += 1
            if i==n or lo==m:
                return count
        yield None
    return count


def hash_count(a,b):
    """C-backed direct baseline. Build and discard the set on every call."""
    if len(a)>len(b):
        a,b = b,a
    return len(set(a).intersection(b))


def marker(data, token, backward):
    """Give each possible starting position to one block, including edge matches."""
    if not token:
        return True
    overlap = len(token)-1
    lo,hi = 0,len(data)-overlap
    while lo<hi:
        if backward:
            start = max(lo,hi-STARTS)
            if data.rfind(token,start,hi+overlap)>=0:
                return True
            hi = start
        else:
            end = min(hi,lo+STARTS)
            if data.find(token,lo,end+overlap)>=0:
                return True
            lo = end
        if lo<hi:
            yield None
    return False


def request_log(records):
    data = bytearray()
    for i in range(records):
        line = f"seq={i:08d} shard={i%23:02d} status=200 bytes={i*7919%1000000:06d}"
        data.extend(line.encode("ascii").ljust(63)+b"\n")
    return bytes(data)


def cases():
    """Yield independent one-shot inputs. No protocol or scheduler import needed."""
    rng = Random(840231)
    for name,left,right in (("route-distribute",14,7),("route-collect",7,14),("route-balanced",11,11)):
        edges,reverse,start,goal = network(left,right,rng)
        yield name,partial(bidirectional,edges,reverse,start,goal),{
            "forward": partial(bfs,edges,start,goal),
            "reverse": partial(bfs,reverse,goal,start),
        }

    ids = tuple(accumulate(rng.randrange(4,39) for _ in range(65536)))
    # Two snapshots with occasional different omissions.
    a = tuple(x for i,x in enumerate(ids) if i%17!=3)
    b = tuple(x+0 for i,x in enumerate(ids) if i%23!=7)
    yield "ids-snapshots",partial(hash_count,a,b),{
        "merge": partial(merge_count,a,b),
        "probe": partial(probe_count,a,b),
    }
    # A small manifest spanning the complete inventory, some IDs absent.
    selected = tuple(ids[i]+(j%5==0) for j,i in enumerate(range(19,len(ids),251)))
    yield "ids-manifest",partial(hash_count,ids,selected),{
        "merge": partial(merge_count,ids,selected),
        "probe": partial(probe_count,ids,selected),
    }

    records = 32768
    normal = request_log(records)
    token = b"status=503"
    for name,i in (("log-early",records//32),("log-late",records-1-records//32),("log-none",None)):
        if i is None:
            data = normal
        else:
            at = normal.index(b"status=200",64*i,64*(i+1))
            data = normal[:at]+token+normal[at+len(token):]
        yield name,partial(contains,data,token),{
            "forward": partial(marker,data,token,False),
            "backward": partial(marker,data,token,True),
        }
