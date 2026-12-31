"""Compare the installed interface with independent answers and known extremes."""
from pathlib import Path
from random import Random
import sys

HERE=Path(__file__).resolve().parent
if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if "--installed" not in sys.argv:
        sys.path.insert(0,str(HERE.parents[2]))
    from speedups.accelerator import Accelerator
    sys.path.insert(0,str(HERE))
    import model

    engine=Accelerator()
    rng=Random(821017)
    for i in range(4096):
        n=rng.randrange(1,80)
        nxt=tuple(rng.randrange(n) for _ in range(n))
        cost=tuple(rng.randrange(-1000000,1000001) for _ in range(n))
        queries=tuple((rng.randrange(n),rng.choice((0,8,9,n,n*2,rng.randrange(10**15),10**15)))
                      for _ in range(i%21))
        args=nxt,cost,queries
        assert engine.walk(*args)==model.orbit(*args)==model.oracle(*args)

    n=200000
    h=10**15
    for mode in range(4):
        if mode==0:
            nxt=(0,)+tuple(range(n-1))
            cost=tuple(-50000+i for i in range(n))
            def want(i,t):
                end=max(i-t,0)
                return end,(i-end)*(i+end+1)//2-t*50000
        elif mode==1:
            nxt=tuple(range(1,n))+(0,)
            cost=(1000000,)*n
            def want(i,t):
                return (i+t)%n,10**6*t
        elif mode==2:
            nxt=tuple(i^1 for i in range(n))
            cost=(-1000000,1000000)*(n//2)
            def want(i,t):
                return i^(t%2),(t%2)*cost[i]
        else:
            nxt=tuple(i//2 for i in range(n))
            cost=(-1000000,)*n
            def want(i,t):
                return i>>min(t,32),-10**6*t
        queries=tuple((i,i//2+10 if i%3==1 else h-i) for i in range(n))
        answers=engine.walk(nxt,cost,queries)
        assert len(answers)==n and all(answers[i]==want(*job) for i,job in enumerate(queries))
        del answers,queries,nxt,cost
    print("Verified 4,096 generated graphs and 800,000 answers at the size limits.")
