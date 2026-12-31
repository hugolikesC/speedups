"""Four independent lists with signed components and a closed-form answer."""
SOURCE="sum((a[0]*b[0]+c[0])*d[0] for a in A for b in B for c in C for d in D)"


def generate(seed,n):
    return {tag:tuple(((i*7+seed+j)%19-5,i,j,n) for i in range(n))
            for j,tag in enumerate("ABCD")}


def direct(data):
    A,B,C,D=(data[k] for k in "ABCD")
    return sum((a[0]*b[0]+c[0])*d[0] for a in A for b in B for c in C for d in D)


def closed(data):
    a,b,c,d=(sum(row[0] for row in data[k]) for k in "ABCD")
    return (a*b*len(data["C"])+c*len(data["A"])*len(data["B"]))*d
