// Detect periodic streams over an empty half-tape. Each recorded pair exit
// advances one word without reading farther back than the trailing word.
// Repeating the control state and that word therefore repeats this whole
// path at a translated cut, including all the emitted words in order.
struct Stream {
    std::vector<Word> pattern;
    Stack prior;
    Word carry=0;
    Pos origin=0,low=0,high=0;
    int state=0,dir=1;
    Time copies=0,period=0;
    std::size_t traceLimit=1;

    // Called before changing the cursor, after counting the current exit.
    bool record(const Cursor& c,int q,int next,const Word z[2],const Exit& a,int width) {
        if (copies) return false;
        if (c.dir!=next || c.w[next] || !c.tape[next].runs.empty()) {
            pattern.clear(); traceLimit=1;
            return false;
        }
        if (pattern.empty()) {
            state=q; dir=next; carry=c.w[1-dir]; period=0;
            low=high=c.cut+c.dir-1;
        }
        period+=a.dt;
        low=min(low,c.cut-width+a.lo); high=max(high,c.cut-width+a.hi);
        pattern.push_back(z[1-dir]);
        if (state==a.q && carry==z[dir]) return true;
        if (pattern.size()==traceLimit) {
            pattern.clear();
            traceLimit=min(std::size_t(4096),traceLimit*2);
        }
        return false;
    }

    void advance(Cursor& c,Result& out,int width) {
        copies=out.remaining()/period;
        if (!copies) { pattern.clear(); return; }
        // Only a strict prefix of the proven path remains. No earlier word
        // can be read again. Keep the old stack at its original coordinates.
        prior.runs.swap(c.tape[1-dir].runs);
        origin=c.cut;
        Pos shift=Pos(copies*pattern.size())*(dir ? width:-width);
        out.see(low+shift,high+shift);
        c.cut+=shift; out.p+=shift;
        out.repeated+=period*copies; out.steps+=period*copies;
    }

    Time ones() const {
        if (!copies) return 0;
        Time n=0;
        for (Word w:pattern) n+=__builtin_popcount(w);
        return n*copies;
    }

    template<class Paint>
    void render(int width,Paint paint) const {
        Pos p=dir ? origin-width : origin;
        for (Time i=0;i<copies;++i) for (Word w:pattern) {
            paint(w,p,p+width,1);
            p+=dir ? width:-width;
        }
    }
};
