// Translation-invariant replay at turns of a two-word cursor.
// A matching shape is just a candidate. A skip requires either complete
// state equality or a checked induction over the future run lengths.
using Wide = __int128;

struct Linear {
    Wide base=0, slope=0;
    Wide at(Time i) const { return base + slope*i; }
    Linear operator+(Linear b) const { return {base+b.base,slope+b.slope}; }
    Linear operator*(Wide k) const { return {base*k,slope*k}; }
    Wide sum(Time n) const { return (base+at(n-1))*n/2; }

    // Require positivity on i in [0,n). Shrink the proven range on demand.
    bool positive(Time& n) const {
        if (base<1) return false;
        if (slope<0) n=Time(min(Wide(n),(base-1)/-slope+1));
        return n>=2;
    }
};

struct Predictor {
    struct Snapshot {
        Cursor c{};
        int q=0;
        Time epoch=0,visits=0,steps=0;
    };
    struct Symbolic { Linear count; Word word; };
    struct Extent { Linear lo,hi; };

    static constexpr std::size_t slots=256, maxShape=160;
    static constexpr Time maxPeriod=4096;
    std::vector<Snapshot> history;
    Time epoch=1;

    explicit Predictor(bool enabled) : history(enabled ? slots : 0) {}

    // Frequency bins reduce collisions between different phases of one trip.
    static Word hash(const Cursor& c,int q) {
        Word h=Word(2*q+c.dir);
        auto mix=[&](Word x) { h=(h^x)*16777619u; };
        for (int d=0;d<2;++d) {
            mix(c.w[d]);
            for (const Run& r:c.tape[d].runs)
                mix(r.word*4+Word(min(r.count,Time(3))));
        }
        return (h^(h>>16)) % slots;
    }

    // Re-execute a proposed period symbolically. We only compose validated
    // first exits. Every data-dependent branch must agree for all copies.
    static bool verify(Cache& cache,Cursor& c,Result& out,const Snapshot& prev) {
        const Time period=out.visits-prev.visits;
        if (period>maxPeriod || prev.q!=out.q || prev.c.dir!=c.dir) return false;
        const Time budget=out.remaining();
        Time copies=budget;
        bool same=prev.c.cut==c.cut;
        std::vector<Symbolic> side[2];
        for (int d=0;d<2;++d) {
            const auto& a=prev.c.tape[d].runs;
            const auto& b=c.tape[d].runs;
            if (prev.c.w[d]!=c.w[d] || a.size()!=b.size()) return false;
            side[d].reserve(b.size()+1);
            for (std::size_t k=0;k<b.size();++k) {
                if (a[k].word!=b[k].word) return false;
                Linear n{b[k].count,Wide(b[k].count)-a[k].count};
                if (!n.positive(copies)) return false;
                if (n.slope) same=false;
                side[d].push_back({n,b[k].word});
            }
        }
        if (same) {
            // A complete global configuration recurred at the same address.
            // All cells reached in a repeat are already inside the bounds.
            Time dt=out.steps-prev.steps;
            Time jump=budget/dt*dt;
            if (!jump) return false;
            out.steps+=jump; out.cycles+=jump;
            return true;
        }

        int q=out.q,dir=c.dir;
        Word w[2]={c.w[0],c.w[1]};
        Linear elapsed,cut;
        const int width=cache.width;
        std::vector<Extent> path;
        path.reserve(std::size_t(period));
        for (Time t=0;t<period;++t) {
            out.charge();
            auto a=cache.known(w[0],w[1],q,dir);
            if (!a) return false;
            Word z[2]={a->word&cache.mask,a->word>>width};
            int next=a->p>=width;
            auto& front=side[next];
            auto& back=side[1-next];
            Linear n{1,0};
            if (next==dir && a->q==q && z[dir]==w[1-dir]) {
                if (front.empty() && !w[dir]) return false;  // unbounded blank strip
                if (!front.empty() && front.back().word==w[dir]) {
                    n=n+front.back().count;
                    front.pop_back();
                }
            }
            if (n.base>budget/a->dt || n.at(1)>budget/a->dt) return false;
            elapsed=elapsed+n*a->dt;
            if (elapsed.base>budget || elapsed.at(1)>budget) return false;

            int step=next ? width:-width;
            Linear drift=(n+Linear{-1,0})*step;
            Linear lo=cut+Linear{a->lo-width,0},hi=cut+Linear{a->hi-width,0};
            if (next) hi=hi+drift;
            else lo=lo+drift;
            path.push_back({lo,hi});
            cut=cut+n*step;

            if (!back.empty() && back.back().word==z[1-next])
                back.back().count=back.back().count+n;
            else if (!back.empty() || z[1-next])
                back.push_back({n,z[1-next]});
            w[1-next]=z[next];
            if (front.empty()) w[next]=0;
            else {
                w[next]=front.back().word;
                auto& r=front.back().count;
                --r.base;
                if (!r.base && !r.slope) front.pop_back();
                else if (!r.positive(copies)) return false;
            }
            q=a->q; dir=next;
        }

        // The end must be the entry at i+1 as a polynomial identity.
        // Constant net translation makes each absolute extremum linear in i.
        if (q!=out.q || dir!=c.dir || cut.slope!=0) return false;
        for (int d=0;d<2;++d) {
            const auto& a=prev.c.tape[d].runs;
            const auto& b=c.tape[d].runs;
            if (w[d]!=c.w[d] || b.size()!=side[d].size()) return false;
            for (std::size_t k=0;k<b.size();++k) {
                auto r=side[d][k];
                Wide delta=Wide(b[k].count)-a[k].count;
                if (r.word!=b[k].word || r.count.slope!=delta ||
                    r.count.base!=b[k].count+delta) return false;
            }
        }

        // Each copy costs at least one step. Cap a growing last term before
        // computing any series sum, keeping products within signed 128 bits.
        if (elapsed.slope>0)
            copies=Time(min(Wide(copies),(budget-elapsed.base)/elapsed.slope+1));
        Time best=0,upper=copies;
        while (best<upper) {
            Time mid=(best+upper+1)/2;
            if (elapsed.sum(mid)<=budget) best=mid;
            else upper=mid-1;
        }
        if (best<2) return false;
        for (auto e:path) {
            Wide shift=cut.base*(best-1);
            out.see(Pos(c.cut+min(e.lo.base,e.lo.at(best-1)+shift)),
                    Pos(c.cut+max(e.hi.base,e.hi.at(best-1)+shift)));
        }
        for (int d=0;d<2;++d) {
            auto& b=c.tape[d].runs;
            for (std::size_t k=0;k<b.size();++k)
                b[k].count=Time(side[d][k].count.at(best-1));
        }
        c.cut+=Pos(cut.base*best);
        out.p=c.cut+c.dir-1;
        Time jump=Time(elapsed.sum(best));
        out.steps+=jump; out.affine+=jump;
        return true;
    }

    void observe(Cache& cache,Cursor& c,Result& out) {
        if (c.tape[0].runs.size()+c.tape[1].runs.size()>maxShape) return;
        auto& prev=history[hash(c,out.q)];
        if (prev.epoch==epoch && verify(cache,c,out,prev)) {
            ++epoch;  // prevent proposals that cross an earlier skip
            return;
        }
        prev.c=c; prev.q=out.q; prev.epoch=epoch;
        prev.steps=out.steps; prev.visits=out.visits;
    }
};
