// Local loops that cross the same cut repeatedly can benefit from a hierarchy
// of first exits. A level r covers r words on either side of one fixed cut.
// At the center, reuse a level r-1 exit. Elsewhere, use an ordinary pair.
// This leaves changing outer words out of the inner cache keys.
struct Trigger {
    Pos cut=0;
    Word l=0,r=0;
    int q=-1,dir=0;
    bool matches(const Cursor& c,int state) const {
        return q==state && cut==c.cut && dir==c.dir && l==c.w[0] && r==c.w[1];
    }
};

struct Nested {
    static constexpr int depth=16;
    using Words=std::array<std::uint16_t,2*depth>;
    struct Trip {
        Time dt=0,used=0;
        int q=0,p=0,lo=0,hi=0;  // positions relative to the fixed center
    };
    struct Entry {
        Words input{},output{};
        Trip trip;
        Word built=0,part=0;
    };
    Cache& cache;
    std::array<std::vector<Entry>,depth+1> levels;
    explicit Nested(Cache& c) : cache(c) {}

    static bool equal(const Words& a,const Words& b,int r) {
        return std::equal(a.begin()+depth-r,a.begin()+depth+r,b.begin()+depth-r);
    }

    // On return, z contains the modified window. The result can be a first
    // exit, a halt or an exact partial execution ending at the query budget.
    Trip visit(int r,Words& z,int state,int dir,Time budget,Result& out) {
        out.charge();
        Word part=Word(2*state+dir),hash=part;
        for (int j=depth-r;j<depth+r;++j) hash=(hash^z[j])*16777619u;
        auto& level=levels[r];
        if (level.empty()) level.resize(64);
        auto& saved=level[(hash^(hash>>16))&63];
        if (saved.part==part && saved.trip.dt<=budget &&
            cache.m.valid(saved.built,saved.trip.used) && equal(z,saved.input,r)) {
            std::copy(saved.output.begin()+depth-r,saved.output.begin()+depth+r,z.begin()+depth-r);
            out.cached+=saved.trip.dt;
            return saved.trip;
        }

        const int width=cache.width;
        const Words input=z;
        Words anchor=z;
        int b=0,mark=dir-1,oldQ=state,oldDir=dir;
        Time then=0,checkpoint=1,passes=0;
        Trip result{0,0,state,mark,mark,mark};
        while (result.dt<budget) {
            Trip a;
            if (!b && r>2) {
                a=visit(r-1,z,result.q,dir,budget-result.dt,out);
            } else {
                int i=depth+b;
                auto x=cache.visit<true>(z[i-1]|(Word(z[i])<<width),result.q,dir,
                                         budget-result.dt,out);
                z[i-1]=std::uint16_t(x.word&cache.mask);
                z[i]=std::uint16_t(x.word>>width);
                int base=(b-1)*width;
                a={x.dt,x.used,x.q,base+x.p,base+x.lo,base+x.hi};
            }
            result.dt+=a.dt; result.used|=a.used;
            result.q=a.q; result.p=a.p;
            result.lo=min(result.lo,a.lo); result.hi=max(result.hi,a.hi);
            if (a.q==stop || a.p < -r*width || a.p>=r*width) {
                saved={input,z,result,cache.m.generation,part};
                break;
            }
            if (result.dt==budget) break;

            // A live child left its window at a word boundary. If it left
            // on the left it landed one cell before the new cut.
            dir=a.p>=b*width;
            b=(a.p+1-dir)/width;
            if (dir==oldDir && a.p==mark && a.q==oldQ && equal(z,anchor,r)) {
                Time period=result.dt-then;
                Time skip=(budget-result.dt)/period*period;
                result.dt+=skip; out.cycles+=skip;
            }
            if (++passes==checkpoint) {
                checkpoint*=2;
                anchor=z; mark=a.p; oldQ=a.q; oldDir=dir; then=result.dt;
            }
        }
        return result;
    }

    void run(Cursor& c,Result& out) {
        Words z;
        z[depth-1]=std::uint16_t(c.w[0]); z[depth]=std::uint16_t(c.w[1]);
        for (int i=1;i<depth;++i) {
            z[depth-1-i]=std::uint16_t(c.tape[0].pop());
            z[depth+i]=std::uint16_t(c.tape[1].pop());
        }
        auto a=visit(depth,z,out.q,c.dir,out.remaining(),out);
        out.steps+=a.dt; out.q=a.q; out.p=c.cut+a.p;
        out.see(c.cut+a.lo,c.cut+a.hi);

        // A terminal partial can be reinstalled at the original cut. For
        // another dispatch, use the boundary at which the window was left.
        int k=depth;
        if (out.live()) {
            c.dir=a.p>=0;
            k=c.dir ? 2*depth:0;
            c.cut+=(k-depth)*cache.width;
        }
        for (int i=0;i<k-1;++i) c.tape[0].push(z[i]);
        for (int i=2*depth-1;i>k;--i) c.tape[1].push(z[i]);
        c.w[0]=k ? z[k-1] : c.tape[0].pop();
        c.w[1]=k<2*depth ? z[k] : c.tape[1].pop();
    }
};
