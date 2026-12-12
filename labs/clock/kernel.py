"""Small polynomial transformations of seven integer registers.

A clock operates in the ring of integers modulo 2**bits. Its register
order is A,B,V,N,L,M,T. compose(first,second) uses chronological order.
The backend-neutral wire format is seven tuples of integers.
"""

from functools import lru_cache
from math import isqrt
from operator import index

BASIS = ('', 'A','B','V', 'AA','AB','BB','AV','BV','VV',
         'AAA','AAB','ABB','BBB','AAV','ABV','BBV','AVV','BVV','VVV',
         'N','AN','BN','NV')
I = {w:i for i,w in enumerate(BASIS)}
DIMS = (4,4,10,4,10,24)


def terms(size):
    return tuple(tuple((j,k) for j,w in enumerate(BASIS[:4])
                       for k,u in enumerate(BASIS[:size])
                       if ''.join(sorted(w+u)) == word)
                 for word in BASIS[:10 if size==4 else 24])


LL = terms(4)
LQ = terms(10)


def one_step(shift, mask):
    """Substitution matrix on the 24 monomials of interest."""
    e,f,h,d = shift
    base = {'A':(('A',e), ('B',f)), 'B':(('A',f),('B',(e+f)&mask)),
            'N':(('N',1), ('',d)), 'V':(('V',1),('',h))}
    cols = {'':{'':1}}
    for word in BASIS[1:]:
        out = {}
        for atom,x in base[word[-1]]:
            for w,y in cols[word[:-1]].items():
                key = ''.join(sorted(w+atom))
                out[key] = (out.get(key,0)+x*y)&mask
        cols[word] = out
    rows = []
    for size in (4,10,24):
        mat = [[] for _ in range(size)]
        for j,w in enumerate(BASIS[:size]):
            assert cols[w].keys() <= I.keys()
            for term,value in cols[w].items():
                if value:
                    mat[I[term]].append((j,value))
        rows.append(tuple(tuple(row) for row in mat))
    return rows


def sub(matrix, p):
    return tuple(sum(p[i]*a for i,a in row) for row in matrix)


def plus(x,y,mask):
    return tuple((u+v)&mask for u,v in zip(x,y))


def triangular(x,y,r,s,mask):
    return tuple((u+v+sum(r[i]*s[j] for i,j in row))&mask
                 for u,v,row in zip(x,y,LL))


def cubic(x,y,a,b,c,d,mask):
    return tuple((u+v+sum(a[i]*b[j]+c[i]*d[j] for i,j in row))&mask
                 for u,v,row in zip(x,y,LQ))


def dot(p, values):
    return sum(x*y for x,y in zip(p,values))


def block(*, shift=(1,0,0,0), length=None, moment_length=None,
          moment=None, time_moment=None, time_length=None, time=None):
    """Build a portable action. The empty monomial names a constant.

    shift=(e,f,h,d) updates (A,B,V,N) to (eA+fB,fA+(e+f)B,V+h,N+d).
    The other keyword arguments specify polynomials P,Q,R,U,W,Z.
    Simultaneously, L += P, M += Q*L+R and T += U*M+W*L+Z.
    """
    base = tuple(map(index,shift))
    if len(base)!=4:
        raise ValueError("shift needs four integers")
    out = [base]
    for p,size in zip((length,moment_length,moment,time_moment,time_length,time),DIMS):
        row = [0]*size
        if p is not None:
            for word,coefficient in p.items():
                key = ''.join(sorted(word))
                if key not in I or I[key]>=size:
                    raise ValueError(f"Unsupported monomial {word!r} in component {len(out)}")
                row[I[key]] += index(coefficient)
        out.append(tuple(row))
    return tuple(out)


def _count(k):
    k = index(k)
    if k<0:
        raise ValueError("A repetition count must be nonnegative")
    return k


class PythonClock:
    """Arbitrary-precision reference implementation with no external packages."""

    def __init__(self,bits=64):
        self.bits = index(bits)
        if self.bits<=0:
            raise ValueError("Use a positive bit count")
        mask = self.mask = (1<<self.bits)-1
        self._matrix = lru_cache(maxsize=128)(lambda shift: one_step(shift,mask))
        self.identity = self.compile(block())

    def normalize(self,state):
        values = tuple(index(x)&self.mask for x in state)
        if len(values)!=7:
            raise ValueError("Expected seven integer registers")
        return values

    def compile(self,coefficients):
        """Validate seven coefficient rows and reduce them to this ring."""
        out = tuple(tuple(index(x)&self.mask for x in row) for row in coefficients)
        if tuple(map(len,out))!=(4,)+DIMS:
            raise ValueError("Expected row lengths 4, 4, 4, 10, 4, 10, 24")
        return out

    def coefficients(self,action):
        """Export an action as a portable tuple of rows."""
        return action

    def compose(self,first,second):
        if first is self.identity or second is self.identity:
            return second if first is self.identity else first
        mask = self.mask
        a,P,Q,R,U,W,Z = first
        b,p,q,r,u,w,z = second
        e,f,h,d = a
        i,j,k,l = b
        shift = ((e*i+f*j)&mask,(e*j+f*(i+j))&mask,(h+k)&mask,(d+l)&mask)
        l1,l2,l3 = self._matrix(a)
        p,q,r,u,w,z = sub(l1,p),sub(l1,q),sub(l2,r),sub(l1,u),sub(l2,w),sub(l3,z)
        q = tuple(x&mask for x in q)
        u = tuple(x&mask for x in u)
        w = tuple(x&mask for x in w)
        return (shift, plus(P,p,mask),plus(Q,q,mask),triangular(R,r,q,P,mask),
                plus(U,u,mask),triangular(W,w,u,Q,mask),cubic(Z,z,u,R,P,w,mask))

    def apply(self,action,state):
        (e,f,h,d),P,Q,R,U,W,Z = action
        a,b,v,n,l,m,t = self.normalize(state)
        mask = self.mask
        aa,ab,bb,av,bv,vv = a*a&mask,a*b&mask,b*b&mask,a*v&mask,b*v&mask,v*v&mask
        vector = (1,a,b,v,aa,ab,bb,av,bv,vv,a*aa,a*ab,b*ab,b*bb,
                  v*aa,v*ab,v*bb,a*vv,b*vv,v*vv,n,n*a,n*b,n*v)
        return ((e*a+f*b)&mask,(f*a+(e+f)*b)&mask,(v+h)&mask,(n+d)&mask,
                (l+dot(P,vector))&mask,(m+(dot(Q,vector)&mask)*l+dot(R,vector))&mask,
                (t+(dot(U,vector)&mask)*m+(dot(W,vector)&mask)*l+dot(Z,vector))&mask)

    def batch(self,actions):
        """Pack an ordered sequence once and return a function of the initial state."""
        sequence = tuple(actions)

        def run(state):
            current = self.normalize(state)
            for action in sequence:
                current = self.apply(action,current)
            return current

        return run

    def power(self,action,count):
        """Binary powering, valid for any action."""
        k = _count(count)
        out = self.identity
        while k:
            if k&1:
                out = self.compose(out,action)
            k >>= 1
            if k:
                action = self.compose(action,action)
        return out

    def plan(self,action):
        """Prepare one action for many independent repetition counts."""
        return RepeatPlan(self,action)


class RepeatPlan:
    """A reusable repeated-duration evaluator, with an exact general fallback."""

    def __init__(self,clock,action):
        self.clock = clock
        self.original = action
        e,f,_,_ = clock.coefficients(action)[0]
        self.period = 3 if (f & 1) else (e & 1)
        if not self.period:
            return
        # After this short power the base matrix is the identity mod 2.
        base = clock.power(action,self.period)
        bits = clock.bits
        step = self.step = 4
        split = (5+isqrt(step*bits)+step-1)//step*step
        self.depth = (bits+split-6)//(split-5)
        self.work = 1<<(bits+self.depth)
        self.divisions = []
        for j in range(1,self.depth):
            shift = (j&-j).bit_length()-1
            self.divisions.append((shift,pow(j>>shift,-1,self.work)))
        self.windows = []
        for _ in range(0,split,step):
            row = [clock.identity,base]
            for _ in range(2,(1<<step)+1):
                row.append(clock.compose(row[-1],base))
            base = row.pop()
            self.windows.append(row)
        self.top = base

    def apply(self,state,count):
        """Return the exact residue after count repetitions from state."""
        count = _count(count)
        clock = self.clock
        if not self.period:
            return clock.apply(clock.power(self.original,count),state)
        count,rem = divmod(count,self.period)
        values = clock.normalize(state)
        for _ in range(rem):
            values = clock.apply(self.original,values)
        # The 63 weighted monomials through degree three transform by a
        # unitriangular matrix mod 2. Its 64th power is I mod 2.
        count &= (1<<(clock.bits+5))-1
        for row in self.windows:
            if not count:
                return values
            j = count&((1<<self.step)-1)
            if j:
                values = clock.apply(row[j],values)
            count >>= self.step
        if count<self.depth:
            for _ in range(count):
                values = clock.apply(self.top,values)
            return values
        # Finite differences evaluate the truncated binomial expansion.
        # Dividing i! loses fewer than depth bits, supplied as guard bits.
        last = [values]
        total = values
        coefficient = 1
        for i,(shift,inv) in enumerate(self.divisions):
            values = clock.apply(self.top,values)
            v = values
            for j,prior in enumerate(last):
                last[j],v = v,tuple(a-b for a,b in zip(v,prior))
            last.append(v)
            coefficient = ((coefficient*(count-i)*inv)&(self.work-1))>>shift
            total = tuple((x+coefficient*y)&clock.mask for x,y in zip(total,v))
        return total
