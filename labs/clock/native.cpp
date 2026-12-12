// Optional fixed-width accelerator for the formulas in kernel.py.
// The limbs are little-endian. Every product is reduced by truncation.
// Compile with -DBITS equal to the requested bit count.
#include <stdint.h>
#include <string.h>

#ifndef BITS
#error Please specify BITS.
#endif
static_assert(BITS >= 1 && BITS <= 4096);
constexpr int W = (BITS+63)/64;
using Limb = uint64_t;
using Wide = unsigned __int128;
struct Num { Limb a[W]; };

inline void trim(Num& x) {
    if constexpr (BITS%64) x.a[W-1] &= (Limb(1)<<(BITS%64))-1;
}
inline void add(Num& x,const Num& y) {
    Limb carry = 0;
    for(int i=0;i<W;++i) {
        Wide t = Wide(x.a[i])+y.a[i]+carry;
        x.a[i] = Limb(t);
        carry = Limb(t>>64);
    }
}
inline Num sum(Num x,const Num& y) {
    add(x,y);
    return x;
}
// The output never aliases a factor. (2^64-1)^2+2(2^64-1)<2^128.
inline void mac(Num& z,const Num& x,const Num& y) {
    for(int i=0;i<W;++i) {
        if(!x.a[i]) continue;
        Limb carry = 0;
        for(int j=0;j<W-i;++j) {
            Wide t = Wide(x.a[i])*y.a[j]+z.a[i+j]+carry;
            z.a[i+j] = Limb(t);
            carry = Limb(t>>64);
        }
    }
}
inline Num mul(const Num& x,const Num& y) {
    Num z{};
    mac(z,x,y);
    return z;
}
inline Num dot(const Num* u,const Num* v,int n) {
    Num z{};
    for(int j=0;j<n;++j) mac(z,u[j],v[j]);
    return z;
}

// 1,A,B,V,AA,AB,BB,AV,BV,VV,AAA,AAB,ABB,BBB,AAV,ABV,BBV,AVV,BVV,VVV,N,AN,BN,NV
constexpr int index_of_product[4][10] = {
    {0,1,2,3,4,5,6,7,8,9},
    {1,4,5,7,10,11,12,14,15,17},
    {2,5,6,8,11,12,13,15,16,18},
    {3,7,8,9,14,15,16,17,18,19},
};
inline void product_add(Num* out,const Num* linear,const Num* other,int count) {
    for(int i=0;i<4;++i)
        for(int j=0;j<count;++j)
            mac(out[index_of_product[i][j]],linear[i],other[j]);
}

struct Action {
    Num s[4],p[4],q[4],r[10],u[4],w[10],z[24];
};
struct State { Num a,b,v,n,l,m,t; };
static_assert(sizeof(Action)==60*sizeof(Num) && sizeof(State)==7*sizeof(Num));
static_assert(sizeof(Num)==W*sizeof(Limb));

// Change of base variables (A,B,V,N). Build the degree d homogeneous
// part by multiplying the degree d-1 part by the image of A or B.
struct Change {
    Num h,d,basis[4][4][4]{};
    explicit Change(const Num* shift):h(shift[2]),d(shift[3]) {
        basis[1][0][0] = shift[0];
        basis[1][0][1] = basis[1][1][0] = shift[1];
        basis[1][1][1] = sum(shift[0],shift[1]);
        for(int k=2;k<=3;++k) for(int i=0;i<=k;++i) {
            const int useB = i>0;
            const Num* prev = basis[k-1][i-useB];
            for(int j=0;j<k;++j) {
                mac(basis[k][i][j],prev[j],basis[1][useB][0]);
                mac(basis[k][i][j+1],prev[j],basis[1][useB][1]);
            }
        }
    }
    void homogeneous(Num* coeff,int k) const {
        Num result[4]{};
        for(int i=0;i<=k;++i)
            for(int j=0;j<=k;++j)
                mac(result[j],coeff[i],basis[k][i][j]);
        for(int j=0;j<=k;++j) coeff[j] = result[j];
    }
    template<int size> void apply(Num (&x)[size]) const {
        // Translate V by h, starting at the highest powers.
        if constexpr (size==24) {
            mac(x[9],x[19],h);
            mac(x[3],x[9],h);
            mac(x[0],x[3],h);
            mac(x[9],x[19],h);
            mac(x[3],x[9],h);
            mac(x[9],x[19],h);
            for(int i=0;i<2;++i) {
                mac(x[7+i],x[17+i],h);
                mac(x[1+i],x[7+i],h);
                mac(x[7+i],x[17+i],h);
            }
            for(int i=0;i<3;++i) mac(x[4+i],x[14+i],h);
            mac(x[20],x[23],h);
            // Translate N by d after translating V in the N*V term.
            for(int i=0;i<4;++i) mac(x[i],x[20+i],d);
            homogeneous(x+10,3);
            homogeneous(x+14,2);
            homogeneous(x+17,1);
            homogeneous(x+21,1);
        } else if constexpr (size==10) {
            mac(x[3],x[9],h);
            mac(x[0],x[3],h);
            mac(x[3],x[9],h);
            mac(x[1],x[7],h);
            mac(x[2],x[8],h);
        } else {
            static_assert(size==4);
            mac(x[0],x[3],h);
        }
        if constexpr (size>=10) {
            homogeneous(x+4,2);
            homogeneous(x+7,1);
        }
        homogeneous(x+1,1);
    }
};

template<int n> inline void finish(Num (&out)[n],const Num (&left)[n]) {
    for(int i=0;i<n;++i) {
        add(out[i],left[i]);
        trim(out[i]);
    }
}

extern "C" void clock_product(void* result,const void* first,const void* second) {
    Action left,right;
    memcpy(&left,first,sizeof left);
    memcpy(&right,second,sizeof right);
    Change basis(left.s);
    basis.apply(right.p); basis.apply(right.q); basis.apply(right.r);
    basis.apply(right.u); basis.apply(right.w); basis.apply(right.z);
    // Compose clock and moment additions in descending triangular order.
    product_add(right.z,right.u,left.r,10);
    product_add(right.z,left.p,right.w,10);
    product_add(right.w,right.u,left.q,4);
    product_add(right.r,right.q,left.p,4);
    finish(right.z,left.z); finish(right.w,left.w); finish(right.u,left.u);
    finish(right.r,left.r); finish(right.q,left.q); finish(right.p,left.p);
    Num e = mul(left.s[0],right.s[0]);
    Num f = mul(left.s[0],right.s[1]);
    mac(e,left.s[1],right.s[1]);
    mac(f,left.s[1],sum(right.s[0],right.s[1]));
    right.s[0]=e; right.s[1]=f;
    add(right.s[2],left.s[2]); add(right.s[3],left.s[3]);
    for(auto& x:right.s) trim(x);
    memcpy(result,&right,sizeof right);
}

extern "C" void clock_apply(void* result,const void* action,const void* input) {
    Action g;
    State x;
    memcpy(&g,action,sizeof g);
    memcpy(&x,input,sizeof x);
    Num v[24] = {};
    v[0].a[0]=1; v[1]=x.a; v[2]=x.b; v[3]=x.v;
    for(int j=1;j<=3;++j) for(int i=1;i<=j;++i)
        v[index_of_product[i][j]]=mul(v[i],v[j]);
    for(int j=4;j<10;++j) {
        int first = (j==4 || j==5 || j==7) ? 1 : (j==6 || j==8 ? 2 : 3);
        for(int i=1;i<=first;++i)
            v[index_of_product[i][j]]=mul(v[i],v[j]);
    }
    v[20]=x.n;
    for(int i=1;i<=3;++i) v[20+i]=mul(v[i],x.n);
    mac(x.t,dot(g.u,v,4),x.m);
    mac(x.t,dot(g.w,v,10),x.l);
    add(x.t,dot(g.z,v,24));
    mac(x.m,dot(g.q,v,4),x.l);
    add(x.m,dot(g.r,v,10));
    add(x.l,dot(g.p,v,4));
    Num a = mul(g.s[0],x.a);
    Num b = mul(g.s[1],x.a);
    mac(a,g.s[1],x.b);
    mac(b,sum(g.s[0],g.s[1]),x.b);
    x.a=a; x.b=b;
    add(x.v,g.s[2]); add(x.n,g.s[3]);
    trim(x.a); trim(x.b); trim(x.v); trim(x.n); trim(x.l); trim(x.m); trim(x.t);
    memcpy(result,&x,sizeof x);
}

// Prepacked actions stay contiguous throughout a sequential walk. Only the
// initial and final states cross the Python/C++ boundary.
extern "C" void clock_batch(void* result,const void* actions,const void* input,
                            uint64_t count) {
    State state;
    memcpy(&state,input,sizeof state);
    const unsigned char* next = static_cast<const unsigned char*>(actions);
    for(uint64_t i=0;i<count;++i) {
        clock_apply(&state,next,&state);
        next += sizeof(Action);
    }
    memcpy(result,&state,sizeof state);
}
