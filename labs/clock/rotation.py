"""Ordered products of labels on integer rotations, without inverses.

The only structure required of the labels is an associative operation and
an identity. Induce on complete blocks of additions before a wrap, clip
the two end blocks, and descend by Euclidean division. No point list is
materialized. For a large quotient the slots between cuts remain runs.
"""

from bisect import bisect_right
from itertools import groupby
from operator import index


class Store:
    def __init__(self,combine,identity):
        self.combine = combine
        self.identity = identity
        self.cache = {}

    def mul(self,left,right):
        if left is self.identity or right is self.identity:
            return right if left is self.identity else left
        key = (left,right)
        value = self.cache.get(key)
        if value is None:
            value = self.combine(left,right)
            self.cache[key] = value
        return value

    def power(self,g,k):
        acc = self.identity
        while k:
            if k&1:
                acc = self.mul(acc,g)
            k >>= 1
            if k:
                g = self.mul(g,g)
        return acc

    def take(self,stops,row,lo,hi):
        """Compose entries with indices in [lo,hi) in one block."""
        assert lo<=hi
        acc = self.identity
        i = bisect_right(stops,lo)-1
        while lo<hi:
            end = min(stops[i+1],hi)
            acc = self.mul(acc,row[i] if end==lo+1 else self.power(row[i],end-lo))
            lo,i = end,i+1
        return acc


def induce(store,n,a,cuts,labels):
    q,r = divmod(n,a)
    sentinel = object()
    split = [(0,0,sentinel)]
    stops = {0,q+1}
    for x,g in zip(cuts[1:]+[n],labels[1:]+[store.identity]):
        j,u = divmod(x,a)
        if u:
            split.append((u,j,g))
        stops.update((j,j+1))
    stops = sorted(stops)
    index = {j:i for i,j in enumerate(stops)}
    row = [labels[bisect_right(cuts,j*a)-1] if j*a<n else store.identity
           for j in stops[:-1]]
    keys,words,regions,values = [],[],[],[]
    for u,group in groupby(sorted(split),key=lambda z:z[0]):
        for _,j,g in group:
            if g is not sentinel:
                row[index[j]] = g
        full = store.take(stops,row,0,q+(u<r))
        if not values or values[-1]!=full:
            regions.append(u)
            values.append(full)
        keys.append(u)
        words.append(tuple(row))
    return q,r,stops,keys,words,regions,values


def ordered_products(modulus,step,cuts,labels,queries,*,combine,identity):
    """Return chronological monoid products for multiple modular progressions.

    A query (x,k) takes k points, starting at x, adding step modulo modulus.
    Label j applies at cuts[j] through cuts[j+1]-1, or through modulus-1
    for the last label. Inputs to combine are ordered earlier, later.
    combine must be pure and associative. Use immutable, hashable values.
    Zero-length queries return identity. Negative steps are supported.
    """
    n,a = index(modulus),index(step)
    if n<=0:
        raise ValueError("The modulus must be positive")
    cuts,labels = list(map(index,cuts)),list(labels)
    if not cuts or len(cuts)!=len(labels) or cuts[0]!=0 or cuts[-1]>=n:
        raise ValueError("Use one label per cut and begin at zero")
    if any(l>=h for l,h in zip(cuts,cuts[1:])):
        raise ValueError("Cuts must be strictly increasing")
    a %= n
    result,pending = [],[]
    for i,(x,k) in enumerate(queries):
        x,k = index(x)%n,index(k)
        if k<0:
            raise ValueError("Negative query length")
        result.append(identity)
        if k:
            t,y = divmod(x+k*a,n)
            pending.append((i,x,y,k,t,identity,identity))
    while pending:
        if a>n-a:
            a = n-a
            cuts = [0]+[n-c for c in reversed(cuts[1:])]
            labels = labels[::-1]
            pending = [(i,n-1-x,n-1-y,k,k-t,left,right)
                       for i,x,y,k,t,left,right in pending]
        store = Store(combine,identity)
        if a==0 or len(cuts)==1:
            for i,x,_,k,t,left,right in pending:
                g = labels[bisect_right(cuts,x)-1]
                result[i] = store.mul(store.mul(left,store.power(g,k)),right)
            break
        q,r,stops,sections,blocks,newcuts,newlabels = induce(store,n,a,cuts,labels)
        todo = []
        for i,x,y,k,t,left,right in pending:
            dx,u = divmod(x,a)
            dy,w = divmod(y,a)
            first = blocks[bisect_right(sections,u)-1]
            if t==0:
                assert u==w and dy-dx==k
                word = store.take(stops,first,dx,dy)
                result[i] = store.mul(store.mul(left,word),right)
                continue
            front = store.take(stops,first,dx,q+(u<r))
            back = store.take(stops,blocks[bisect_right(sections,w)-1],0,dy)
            left,right = store.mul(left,front),store.mul(back,right)
            if t==1:
                result[i] = store.mul(left,right)
                continue
            count = t-1
            turns = q+(u<r)-dx+dy+count*(q+int(r!=0))-k
            assert 0<=turns<=count
            todo.append((i,(u-r)%a,w,count,turns,left,right))
        n,a = a,(-r)%a
        cuts,labels,pending = newcuts,newlabels,todo
    return result
