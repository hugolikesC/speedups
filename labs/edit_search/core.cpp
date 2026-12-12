// Exact unit-cost Levenshtein search over arrays of Unicode code points.
// A hashed segment match only selects candidates. Every reported score is exact.
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <iterator>
#include <limits>
#include <map>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace {
using U = std::uint32_t;
using Wide = std::uint64_t;
constexpr U NONE = std::numeric_limits<U>::max();
constexpr int LIMIT = std::numeric_limits<int>::max()/4;
constexpr int MAX_RADIUS = 8;
struct Hit { U distance, index; };
struct Row { Wide symbols; const U *text; U id; int length; };
struct Posting { Wide key; U row, next; };
struct Group { U start = 0, end = 0; };

enum Counter { ELIGIBLE, PROBES, POSTINGS, CANDIDATES, REJECTED, SCORED, BITS, BANDED,
               INDEXED, FALLBACK, FIRST_CANDIDATES, FIRST_SCORED, COUNT };

Wide symbols(const U *s, int len) {
    Wide mask = 0;
    for (int i=0; i<len; ++i) mask |= Wide(1) << (s[i]&63);
    return mask;
}
int pop(Wide x) {
#if defined(__GNUC__) || defined(__clang__)
    return __builtin_popcountll(x);
#else
    int n=0;
    while (x) { x &= x-1; ++n; }
    return n;
#endif
}
Wide fingerprint(int length, int part, const U *x, int size) {
    Wide h = (Wide(length)<<8) | Wide(part);
    for (int j=0; j<size; ++j) h = (h ^ x[j])*0x9e3779b185ebca87ULL;
    h ^= h>>29;
    h *= 0xbf58476d1ce4e5b9ULL;
    return h ^ (h>>31);
}
int cut(int length, int i, int parts) {
    return int(Wide(length)*Wide(i)/Wide(parts));
}

struct Scorer {
    const U *query;
    int m;
    const Wide mask;
    Wide low[256]{};
    std::unordered_map<U,Wide> high;
    std::vector<int> prev, cur;

    Scorer(const U *q, int size): query(q), m(size), mask(symbols(q,size)) {
        if (m<=64) for (int j=0; j<m; ++j) {
            if (q[j]<256) low[q[j]] |= Wide(1)<<j;
            else high[q[j]] |= Wide(1)<<j;
        }
    }
    Wide lookup(U c) const {
        if (c<256) return low[c];
        auto it = high.find(c);
        return it==high.end() ? 0 : it->second;
    }
    int myers(const U *x, int n, int bound) const {
        Wide pv = ~Wide(0), mv = 0, last = Wide(1)<<(m-1);
        int score = m;
        for (int i=0; i<n; ++i) {
            Wide eq = lookup(x[i]);
            Wide xv = eq | mv;
            Wide xh = (((eq & pv)+pv)^pv) | eq;
            Wide ph = mv | ~(xh | pv);
            Wide mh = pv & xh;
            score += int((ph & last)!=0) - int((mh & last)!=0);
            // Every remaining text character can improve the score by at most one.
            if (score > bound + (n-i-1)) return bound+1;
            ph = (ph<<1) | 1;
            mh <<= 1;
            pv = mh | ~(xv | ph);
            mv = ph & xv;
        }
        return score;
    }
    int banded(const U *x, int n, int bound) {
        const U *y = query;
        int b = m;
        while (n && b && *x==*y) { ++x; ++y; --n; --b; }
        while (n && b && x[n-1]==y[b-1]) { --n; --b; }
        if (!n || !b) return n+b;
        const int inf = bound+1;
        prev.resize(b+1);
        cur.resize(b+1);
        for (int j=0; j<=std::min(b,inf); ++j) prev[j] = j;
        for (int i=1; i<=n; ++i) {
            int lo = std::max(1,i-bound), hi = std::min(b,i+bound);
            int best = cur[lo-1] = lo==1 ? std::min(i,inf) : inf;
            for (int j=lo; j<=hi; ++j) {
                cur[j] = std::min({prev[j]+1,cur[j-1]+1,prev[j-1]+int(x[i-1]!=y[j-1]),inf});
                best = std::min(best,cur[j]);
            }
            if (best>bound) return inf;
            if (hi<b) cur[hi+1] = inf;
            prev.swap(cur);
        }
        return prev[b];
    }
    int distance(const Row& row, int bound, Wide *stats) {
        int n = row.length;
        if (!m || !n) return n+m;
        if (!bound) return int(std::memcmp(row.text,query,sizeof(U)*m)!=0);
        if (m<=64) {
            ++stats[BITS];
            return myers(row.text,n,bound);
        }
        ++stats[BANDED];
        return banded(row.text,n,bound);
    }
};

struct Catalog {
    int radius;
    std::vector<U> text;
    std::vector<Row> rows;
    std::map<int,Group> groups;
    std::vector<U> heads, seen;
    std::vector<Posting> links;
    std::vector<Hit> result;
    U generation = 0;

    Catalog(const U *data, Wide size, const Wide *offset, U count, int k): radius(k) {
        if (k < -1 || k>MAX_RADIUS || !offset || offset[0] || offset[count]!=size ||
            (size && !data) || count==NONE || size>=text.max_size())
            throw std::invalid_argument("invalid catalog shape");
        text.resize(size+1);
        if (size) std::copy(data,data+size,text.begin());
        rows.resize(count);
        Wide slots = 0;
        for (U i=0; i<count; ++i) {
            Wide n = offset[i+1]-offset[i];
            if (n>LIMIT || offset[i+1]>size) throw std::invalid_argument("invalid offset");
            ++groups[int(n)].end;
            if (radius>=0 && int(n)>radius) slots += radius+1;
        }
        U begin = 0;
        for (auto& pair : groups) {
            Group& g = pair.second;
            U amount = g.end;
            g.start = g.end = begin;
            begin += amount;
        }
        for (U i=0; i<count; ++i) {
            int n = int(offset[i+1]-offset[i]);
            const U *x = text.data()+offset[i];
            rows[groups[n].end++] = Row{symbols(x,n),x,i,n};
        }
        if (!slots) return;
        if (slots>=NONE) throw std::length_error("posting limit");
        links.reserve(slots);
        std::size_t buckets = 1;
        while (buckets<slots) buckets*=2;
        heads.assign(buckets,NONE);
        seen.assign(count,0);
        const int parts = radius+1;
        for (U id=0; id<count; ++id) {
            const Row& word = rows[id];
            int n = word.length;
            if (n<parts) continue;
            for (int i=0; i<parts; ++i) {
                int a = cut(n,i,parts), b = cut(n,i+1,parts);
                Wide key = fingerprint(n,i,word.text+a,b-a);
                U& head = heads[key & (buckets-1)];
                links.push_back(Posting{key,id,head});
                head = U(links.size()-1);
            }
        }
    }
    Wide index_bytes() const {
        return sizeof(U)*(heads.capacity()+seen.capacity()) + sizeof(Posting)*links.capacity();
    }
    U lower(int n) const {
        auto it = groups.lower_bound(n);
        return it==groups.end() ? U(rows.size()) : it->second.start;
    }

    void search(const U *q, int m, int requested, bool nearest, int method, Wide *stats) {
        // method 0 chooses the index if useful, 1 uses the symbol filter,
        // and 2 scores every eligible row without a symbol filter.
        int cap = requested<0 ? LIMIT : requested;
        bool indexed = method==0 && radius>=0 && (nearest || cap<=radius) && !links.empty();
        std::fill(stats, stats+COUNT, 0);
        stats[ELIGIBLE] = lower(m+cap+1)-lower(m-cap);
        stats[INDEXED] = indexed;
        result.clear();
        Scorer scorer(q,m);
        auto pass = [&](bool use_index, int bound) {
            if (use_index && ++generation==0) {
                std::fill(seen.begin(),seen.end(),0);
                ++generation;
            }
            auto consider = [&](const Row& row) {
                ++stats[CANDIDATES];
                int delta = m-row.length;
                if (std::abs(delta)>bound || (method!=2 &&
                    (pop(row.symbols & ~scorer.mask)+std::max(delta,0)>bound ||
                     pop(scorer.mask & ~row.symbols)+std::max(-delta,0)>bound))) {
                    ++stats[REJECTED];
                    return;
                }
                ++stats[SCORED];
                int d = scorer.distance(row,bound,stats);
                if (d>bound) return;
                if (nearest && d<bound) {
                    bound=d;
                    result.clear();
                }
                result.push_back(Hit{U(d),row.id});
            };
            // Visit exact lengths first so a good neighbor tightens the cutoff early.
            auto right = groups.lower_bound(m);
            auto left = right;
            while (left!=groups.begin() || right!=groups.end()) {
                bool take_left = left!=groups.begin() &&
                    (right==groups.end() || m-std::prev(left)->first <= right->first-m);
                auto it = take_left ? --left : right++;
                int n = it->first, delta = m-n;
                if (std::abs(delta)>bound) break;
                Group g = it->second;
                if (!use_index || n<=radius) {
                    for (U id=g.start; id<g.end; ++id) consider(rows[id]);
                    continue;
                }
                // i edits in the prefix and at most k-i in the suffix
                // are enough to cover at least one undamaged segment.
                const int k = bound, parts = radius+1;
                for (int i=0; i<=k; ++i) {
                    int a = cut(n,i,parts), b = cut(n,i+1,parts);
                    int lo = std::max({-i,delta-(k-i),-a});
                    int hi = std::min({ i,delta+(k-i),m-b});
                    for (int d=lo; d<=hi; ++d) {
                        ++stats[PROBES];
                        Wide key = fingerprint(n,i,q+(a+d),b-a);
                        U first = heads[key & (heads.size()-1)];
                        for (U h=first; h!=NONE; h=links[h].next) {
                            const Posting& entry = links[h];
                            if (entry.key!=key) continue;
                            ++stats[POSTINGS];
                            U id = entry.row;
                            if (rows[id].length!=n || seen[id]==generation) continue;
                            seen[id] = generation;
                            consider(rows[id]);
                        }
                    }
                }
            }
        };
        if (indexed) {
            pass(true,std::min(cap,radius));
            stats[FIRST_CANDIDATES] = stats[CANDIDATES];
            stats[FIRST_SCORED] = stats[SCORED];
            if (nearest && result.empty() && cap>radius) {
                stats[FALLBACK] = 1;
                pass(false,cap);
            }
        } else pass(false,cap);
        std::sort(result.begin(),result.end(),[](Hit a,Hit b) {
            return a.distance<b.distance || (a.distance==b.distance && a.index<b.index);
        });
    }
};
}

extern "C" {
void* ed_build(const U *text, Wide n, const Wide *offset, U count, int radius, Wide *bytes) {
    try {
        auto *p = new Catalog(text,n,offset,count,radius);
        *bytes = p->index_bytes();
        return p;
    } catch (...) { return nullptr; }
}
void ed_drop(void *p) { delete static_cast<Catalog*>(p); }
int ed_search(void *p, const U *query, int length, int cap, int nearest, int method,
              const Hit **out, Wide *size, Wide *stats) {
    if (!p || length<0 || length>LIMIT || (length && !query) || cap < -1 || cap>LIMIT ||
        method<0 || method>2 || !out || !size || !stats) return 1;
    try {
        auto *cat = static_cast<Catalog*>(p);
        cat->search(query,length,cap,nearest!=0,method,stats);
        *size = cat->result.size();
        *out = cat->result.data();
        return 0;
    } catch (...) { return 2; }
}
}
