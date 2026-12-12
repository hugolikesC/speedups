// Bounded binary tape interpreter. Native line protocol documented in README.md.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using Time = std::uint64_t;
using Pos = std::int64_t;
using Word = std::uint32_t;
using std::max;
using std::min;
constexpr int stop = 25;
constexpr Time maxSteps = Time{1} << 60;
constexpr Pos maxFull = 10000000;
constexpr std::size_t maxRuns = 1u << 20;

void require(bool ok, const char* why) {
    if (!ok) throw std::runtime_error(why);
}
Time number(const std::string& text) {
    require(!text.empty() && text.find_first_not_of("0123456789") == std::string::npos,
            "expected a nonnegative integer");
    return std::stoull(text);
}
struct Rule {
    int mark=0, move=0, next=0;
    bool operator==(const Rule& b) const {
        return mark==b.mark && move==b.move && next==b.next;
    }
};
struct Program {
    std::array<Rule,50> rules{};
    std::array<Word,50> changed{};
    std::string table;
    Word generation=0;
    int states=0;

    void load(const std::string& text) {
        if (text==table && generation) return;
        require(text.size()<=174 && (text.size()+1)%7==0, "invalid table length");
        require(++generation!=0, "too many tables");
        table=text;
        states=int((text.size()+1)/7);
        for (int i=0;i<50;++i) {
            Rule a;
            if (i<2*states) {
                int k=(i/2)*7+3*(i%2);
                if (k && !(i%2)) require(text[k-1]=='_', "invalid state separator");
                char bit=text[k],dir=text[k+1],q=text[k+2];
                require((bit=='0'||bit=='1') && (dir=='L'||dir=='R') &&
                        (q=='Z'||(q>='A'&&q<'A'+states)), "invalid action");
                a={bit-'0',dir=='R' ? 1 : -1,q-'A'};
            }
            if (!(rules[i]==a)) changed[i]=generation;
            rules[i]=a;
        }
    }

    // Dependencies are tracked per rule. A changed and then restored rule
    // conservatively invalidates entries made before either change.
    bool valid(Word built, Time used) const {
        if (!built) return false;
        if (built==generation) return true;
        for (;used;used&=used-1)
            if (changed[__builtin_ctzll(used)]>built) return false;
        return true;
    }
};
struct Input {
    int q=0;
    Time limit=0;
    Pos offset=0;
    std::string bits;
    void read(Program& program,const std::string& line) {
        std::istringstream in(line);
        std::string text,start,steps,address,extra;
        require(bool(in>>text>>start>>steps>>address>>bits) && !(in>>extra), "invalid input row");
        bool neg=address[0]=='-';
        Time magnitude=number(neg ? address.substr(1) : address);
        require(magnitude<=1000000,"bad offset");
        offset=neg ? -Pos(magnitude) : Pos(magnitude);
        program.load(text);
        require(start.size()==1 && 'A'<=start[0] && start[0]<'A'+program.states, "bad start");
        q=start[0]-'A';
        limit=number(steps);
        if (bits=="-") bits.clear();
        require(limit<=maxSteps &&
                bits.size()<=1000000 && bits.find_first_not_of("01")==std::string::npos, "bad seed or limit");
    }

    Word word(Pos origin,int width) const {
        Word data=0;
        Pos end=min(origin+width,offset+Pos(bits.size()));
        for (Pos p=max(origin,offset);p<end;++p)
            data|=Word(bits[std::size_t(p-offset)]-'0')<<(p-origin);
        return data;
    }
};
struct Result {
    int q;
    Pos p=0,low=0,high=0;
    Time steps=0,literal=0,cached=0,repeated=0,cycles=0,affine=0,work=0,visits=0;
    const Time cap,limit;

    Result(const Input& in,Time budget) : q(in.q),cap(budget),limit(in.limit) {
        if (!in.bits.empty()) {
            low=min(low,in.offset);
            high=max(high,in.offset+Pos(in.bits.size())-1);
        }
    }
    void charge() { require(++work<=cap, "work limit exceeded"); }
    void see(Pos l,Pos h) { low=min(low,l); high=max(high,h); }
    bool live() const { return q!=stop && steps<limit; }
    Time remaining() const { return limit-steps; }
    template<class Read>
    void report(Time ones,bool full,Read read) const {
        require(!live() && steps<=limit && literal+cached+repeated+cycles+affine==steps, "invalid clock");
        require(low<=p && p<=high && ones<=Time(high-low+1), "invalid tape bounds");
        require(!full || high-low<maxFull, "full output exceeds ten million cells");
        std::string tape=full ? read(low,high) : "-";
        if (full) require(Pos(tape.size())==high-low+1 &&
                          Time(std::count(tape.begin(),tape.end(),'1'))==ones,"invalid tape");
        std::cout<<steps<<'\t'<<char('A'+q)<<'\t'<<p<<'\t'<<low<<'\t'<<high<<'\t'<<ones<<'\t'<<tape
                 <<'\t'<<literal<<'\t'<<cached<<'\t'<<repeated<<'\t'<<cycles<<'\t'<<affine
                 <<'\t'<<work<<'\t'<<visits<<'\n';
    }
};

// Native baseline. Each visited cell is one byte, without a hash table or
// any allocations in the main loop unless a tape half needs to grow.
void literal(const Program& m,const Input& in,Result& out,bool full) {
    std::vector<unsigned char> left(std::size_t(-out.low)),right(std::size_t(out.high+1));
    auto cell=[&](Pos p)->unsigned char& {
        return p<0 ? left[std::size_t(-1-p)] : right[std::size_t(p)];
    };
    for (std::size_t i=0;i<in.bits.size();++i) cell(in.offset+Pos(i))=in.bits[i]-'0';
    const Time limit=min(out.limit,out.cap);
    while (out.steps<limit && out.q!=stop) {
        auto& b=cell(out.p);
        const auto r=m.rules[2*out.q+b];
        b=static_cast<unsigned char>(r.mark);
        out.q=r.next; out.p+=r.move; ++out.steps;
        if (out.p<out.low) {
            require(left.size()<1u<<24, "literal tape limit");
            left.push_back(0); out.low=out.p;
        } else if (out.p>out.high) {
            require(right.size()<1u<<24, "literal tape limit");
            right.push_back(0); out.high=out.p;
        }
    }
    require(!out.live(),"work limit exceeded");
    out.work=out.visits=out.literal=out.steps;
    auto ones=std::count(left.begin(),left.end(),1)+std::count(right.begin(),right.end(),1);
    out.report(Time(ones),full,[&](Pos l,Pos h) {
        std::string s;
        for (Pos i=l;i<=h;++i) s+=char('0'+cell(i));
        return s;
    });
}

struct Exit {
    Time dt=0,used=0;
    Word word=0;
    std::int8_t q=0,p=0,lo=0,hi=0;
};
struct Slot {
    Exit value;
    Word input=0,part=0,built=0;
};
struct Cache {
    const int width;
    const Word mask;
    const Program& m;
    std::vector<Slot> single,pair;
    Cache(const Program& program,int w,bool pairs,bool blocks) : width(w),mask((Word(1)<<w)-1),m(program),
          single(blocks ? (w<=9 ? 50u<<w : 32768) : 0),pair(pairs ? 32768 : 0) {}

    Slot& slot(bool two,Word data,Word part) {
        if (!two && width<=9) return single[(part<<width)|data];
        Word mix=data+part*0x9e3779b1u;
        mix^=mix>>16;
        return (two ? pair:single)[(mix*0x85ebca6bu)>>17];
    }
    bool valid(const Slot& s,Word data,Word part) const {
        return s.input==data && s.part==part && m.valid(s.built,s.value.used);
    }
    // Only complete exits already in the cache are available for a replay.
    const Exit* known(Word l,Word r,int q,int dir) {
        Word data=l|(r<<width),part=Word(2*q+dir);
        auto& s=slot(true,data,part);
        if (!valid(s,data,part) || s.value.q==stop) return nullptr;
        return &s.value;
    }

    template<bool Two>
    Exit visit(Word data,int state,int dir,Time budget,Result& out) {
        out.charge();
        Word part=Word(2*state+dir);
        auto& saved=slot(Two,data,part);
        if (saved.value.dt<=budget && valid(saved,data,part)) {
            out.cached+=saved.value.dt;
            return saved.value;
        }
        int size=Two ? 2*width:width;
        int p=Two ? width-1+dir : (dir ? 0:width-1);
        int q=state,lo=p,hi=p;
        Word w=data,old=w;
        Time dt=0,used=0,then=0,next=1;
        int oldP=p,oldQ=q;
        do {
            if constexpr (Two) {
                int off=p>=width ? width:0;
                auto a=visit<false>((w>>off)&mask,q,p==width,budget-dt,out);
                w=(w&~(mask<<off))|(a.word<<off);
                q=a.q; p=off+a.p; dt+=a.dt; used|=a.used;
                lo=min(lo,off+a.lo); hi=max(hi,off+a.hi);
            } else {
                out.charge(); ++out.literal;
                int i=2*q+int((w>>p)&1);
                auto r=m.rules[i];
                used|=Time(1)<<i;
                w=(w&~(1u<<p))|(Word(r.mark)<<p);
                q=r.next; p+=r.move; ++dt;
                lo=min(lo,p); hi=max(hi,p);
            }
            if (p<0 || p>=size || q==stop || dt==budget) break;
            if (w==old && p==oldP && q==oldQ) {
                Time period=dt-then,skip=(budget-dt)/period*period;
                dt+=skip; out.cycles+=skip;
            }
            if (dt>=next) { old=w; oldP=p; oldQ=q; then=dt; next=dt*2+1; }
        } while (dt<budget);
        Exit a{dt,used,w,std::int8_t(q),std::int8_t(p),std::int8_t(lo),std::int8_t(hi)};
        if (p<0 || p>=size || q==stop) saved={a,data,part,m.generation};
        return a;
    }
};

Pos indexOf(Pos p,int width) {
    return p>=0 ? p/width : -1-((-1-p)/width);
}

// Block baseline. Signed word coordinates use the same increasing bit order.
void block(Cache& cache,const Input& in,Result& out,bool full) {
    const int w=cache.width;
    std::vector<Word> tape[2];
    for (Pos j=0;j<=indexOf(out.high,w);++j) tape[1].push_back(in.word(j*w,w));
    for (Pos j=-1;j>=indexOf(out.low,w);--j) tape[0].push_back(in.word(j*w,w));
    Pos tile=0;
    int dir=1;
    while (out.live()) {
        ++out.visits;
        auto& v=tape[tile>=0];
        auto k=std::size_t(tile>=0 ? tile:-1-tile);
        if (k==v.size()) {
            require(k<(1u<<22),"block tape limit");
            v.push_back(0);
        }
        auto a=cache.visit<false>(v[k],out.q,dir,out.remaining(),out);
        v[k]=a.word;
        out.steps+=a.dt; out.p=w*tile+a.p; out.q=a.q;
        out.see(w*tile+a.lo,w*tile+a.hi);
        dir=a.p>=w;
        tile+=dir ? 1:-1;
    }
    Time ones=0;
    for (const auto& v:tape) for (Word z:v) ones+=__builtin_popcount(z);
    out.report(ones,full,[&](Pos l,Pos h) {
        std::string s;
        for (Pos p=l;p<=h;++p) {
            Pos j=indexOf(p,w);
            auto& v=tape[j>=0];
            auto k=std::size_t(j>=0 ? j:-1-j);
            Word z=k<v.size() ? v[k] : 0;
            s+=char('0'+((z>>(p-w*j))&1));
        }
        return s;
    });
}

struct Run { Time count; Word word; };
struct Stack {
    std::vector<Run> runs;  // nearest run last, zeros beyond the bottom
    void push(Word z,Time n=1) {
        if (!runs.empty() && runs.back().word==z) runs.back().count+=n;
        else if (!runs.empty() || z) {
            require(runs.size()<maxRuns,"too many runs");
            runs.push_back({n,z});
        }
    }
    Time take(Word z,Time n) {
        if (runs.empty()) return z ? 0:n;
        auto& r=runs.back();
        if (r.word!=z) return 0;
        n=min(n,r.count);
        if (!(r.count-=n)) runs.pop_back();
        return n;
    }
    Word pop() {
        if (runs.empty()) return 0;
        Word z=runs.back().word;
        if (!--runs.back().count) runs.pop_back();
        return z;
    }
};
struct Cursor {
    Stack tape[2];
    Word w[2];
    Pos cut=0;
    int dir=1;
};

#include "replay.hpp"
#include "stream.hpp"
#include "nested.hpp"

void strips(Cache& cache,Nested& nested,const Input& in,Result& out,bool full,bool replay) {
    int width=cache.width;
    Cursor c;
    c.w[0]=in.word(-width,width); c.w[1]=in.word(0,width);
    for (Pos j=indexOf(out.low,width);j< -1;++j) c.tape[0].push(in.word(j*width,width));
    for (Pos j=indexOf(out.high,width);j>0;--j) c.tape[1].push(in.word(j*width,width));
    Predictor predict(replay);
    Stream stream;
    Trigger hot;
    while (out.live()) {
        ++out.visits;
        if (replay && !stream.copies && out.remaining()>=1024 && hot.matches(c,out.q)) {
            ++predict.epoch;
            stream.pattern.clear();
            nested.run(c,out);
            continue;
        }
        int q=out.q,dir=c.dir;
        auto a=cache.visit<true>(c.w[0]|(c.w[1]<<width),q,dir,out.remaining(),out);
        out.steps+=a.dt; out.p=c.cut-width+a.p; out.q=a.q;
        out.see(c.cut-width+a.lo,c.cut-width+a.hi);
        Word z[2]={a.word&cache.mask,a.word>>width};
        if (!out.live()) { c.w[0]=z[0]; c.w[1]=z[1]; break; }
        if (replay && a.dt>=Time(8*width)) hot={c.cut,c.w[0],c.w[1],q,dir};
        int next=a.p>=width;
        Time extra=0;
        // The new trailing word equals the original trailing word. Taking
        // one more identical front word now recreates the entire entry.
        if (dir==next && out.q==q && z[dir]==c.w[1-dir]) {
            extra=c.tape[dir].take(c.w[dir],out.remaining()/a.dt);
            if (extra) {
                out.repeated+=extra*a.dt; out.steps+=extra*a.dt;
                Pos d=Pos(extra)*(dir ? width:-width);
                out.see(c.cut-width+a.lo+d,c.cut-width+a.hi+d);
                out.p+=d;
            }
        }
        bool closed=replay && stream.record(c,q,next,z,a,width);
        c.tape[1-next].push(z[1-next],extra+1);
        c.w[1-next]=z[next]; c.w[next]=c.tape[next].pop();
        c.cut+=Pos(extra+1)*(next ? width:-width); c.dir=next;
        if (closed) stream.advance(c,out,width);
        if (replay && next!=dir && out.live()) predict.observe(cache,c,out);
    }
    auto forRuns=[&](auto f) {
        for (int j=0;j<2;++j) {
            Pos p=c.cut;
            auto scan=[&](Word w,Time n) {
                Pos d=Pos(n)*width;
                f(w,j ? p:p-d,j ? p+d:p,n);
                p+=j ? d:-d;
            };
            scan(c.w[j],1);
            auto& v=c.tape[j].runs;
            for (auto i=v.rbegin();i!=v.rend();++i) scan(i->word,i->count);
            if (stream.copies && j!=stream.dir) {
                p=stream.origin+(j ? width:-width);
                auto& old=stream.prior.runs;
                for (auto i=old.rbegin();i!=old.rend();++i) scan(i->word,i->count);
            }
        }
    };
    Time ones=stream.ones();
    forRuns([&](Word w,Pos,Pos,Time n) { ones+=n*__builtin_popcount(w); });
    out.report(ones,full,[&](Pos l,Pos h) {
        std::string s(std::size_t(h-l+1),'0');
        auto paint=[&](Word w,Pos p,Pos end,Time) {
            if (w) for (Pos x=max(l,p);x<=min(h,end-1);++x)
                s[std::size_t(x-l)]=char('0'+((w>>((x-p)%width))&1));
        };
        forRuns(paint);
        stream.render(width,paint);
        return s;
    });
}
} // namespace

int main(int argc,char** argv) {
    Time row=0;
    try {
        std::ios::sync_with_stdio(false); std::cin.tie(nullptr);
        require(argc==5,"usage: tape-native ENGINE WIDTH OUTPUT WORK");
        std::string engine=argv[1],output=argv[3];
        Time w=number(argv[2]),work=number(argv[4]);
        bool pairs=engine=="strip" || engine=="auto";
        require(pairs || engine=="block" || engine=="literal","unknown engine");
        require(w>=1 && w<=16 && work>=1 && work<=1000000000,"invalid width or work");
        require(output=="full" || output=="summary","unknown output style");
        Program m;
        Cache cache(m,int(w),pairs,engine!="literal");
        Nested nested(cache);
        std::string line;
        while (std::getline(std::cin,line)) {
            ++row;
            require(line.size()<=1000500,"input line too long");
            Input input; input.read(m,line);
            Result result(input,work);
            if (engine=="literal") literal(m,input,result,output=="full");
            else if (pairs) strips(cache,nested,input,result,output=="full",engine=="auto");
            else block(cache,input,result,output=="full");
        }
    } catch (const std::exception& e) {
        std::cerr<<"row "<<row<<": "<<e.what()<<'\n';
        return 2;
    }
}
