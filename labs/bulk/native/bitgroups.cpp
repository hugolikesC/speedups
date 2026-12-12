// Exact counts and sums for many conjunctions over the same record columns.
// All arrays are owned, sized and range checked by bitgroups.py.
#include <cstddef>
#include <cstdint>

using Word = std::uint64_t;
using Size = std::size_t;

struct Panel {
    Size words, queries, groups, planes;
    Word constant;
    const Word *columns, *terms, *offset, *group, *plane, *scale;
};

namespace {
inline unsigned population(Word x) {
#if (defined(__clang__) || defined(__GNUC__)) && !defined(BITGROUPS_PORTABLE)
    return unsigned(__builtin_popcountll(x));
#else
    x -= (x >> 1) & 0x5555555555555555ULL;
    x = (x & 0x3333333333333333ULL) + ((x >> 2) & 0x3333333333333333ULL);
    x = (x + (x >> 4)) & 0x0f0f0f0f0f0f0f0fULL;
    return unsigned((x * 0x0101010101010101ULL) >> 56);
#endif
}

// Intersect columns in bounded contiguous blocks. A sparse group scans
// only the selected words. For a dense group, count matches plane by plane.
void aggregate(const Panel& p, Size start, Size end, Word* out) {
    constexpr Size block = 64;
    alignas(64) Word selected[block], subset[block];
    for (Size pos = 0; pos < p.words; pos += block) {
        Size len = p.words-pos < block ? p.words-pos : block;
        for (Size i = 0; i < len; ++i) selected[i] = ~Word(0);
        for (Size t = start; t < end; ++t) {
            const Word* col = p.columns + p.terms[t]*p.words + pos;
            for (Size i = 0; i < len; ++i) selected[i] &= col[i];
        }
        for (Size g = 0; g < p.groups; ++g) {
            const Word* group = p.group + g*p.words + pos;
            Word count = 0;
            for (Size i = 0; i < len; ++i) {
                subset[i] = selected[i] & group[i];
                count += population(subset[i]);
            }
            if (!count) continue;
            Word total = count * p.constant;
            if (p.planes >= 2 && 24*count <= len) {
                for (Size i = 0; i < len; ++i) if (subset[i]) {
                    for (Size b = 0; b < p.planes; ++b) {
                        Word hit = subset[i] & p.plane[b*p.words + pos + i];
                        total += population(hit) * p.scale[b];
                    }
                }
            } else {
                for (Size b = 0; b < p.planes; ++b) {
                    const Word* plane = p.plane + b*p.words + pos;
                    Word hits = 0;
                    for (Size i = 0; i < len; ++i)
                        hits += population(subset[i] & plane[i]);
                    total += hits * p.scale[b];
                }
            }
            out[2*g] += count;
            out[2*g+1] += total;
        }
    }
}

// Fixed small intersections are common when a record has constant weight.
// Hoist column addresses and let the compiler vectorize a contiguous scan.
template<unsigned K>
Word intersection(const Panel& p, Size start) {
    const Word* column[K];
    for (unsigned k = 0; k < K; ++k)
        column[k] = p.columns + p.terms[start+k] * p.words;
    Word n = 0;
    for (Size i = 0; i < p.words; ++i) {
        Word selected = column[0][i];
        for (unsigned k = 1; k < K; ++k) selected &= column[k][i];
        n += population(selected);
    }
    return n;
}

Word constant_count(const Panel& p, Size start, Size end) {
    switch (end-start) {
        case 1: return intersection<1>(p,start);
        case 2: return intersection<2>(p,start);
        case 3: return intersection<3>(p,start);
        case 4: return intersection<4>(p,start);
        case 5: return intersection<5>(p,start);
    }
    Word n = 0;
    for (Size i = 0; i < p.words; ++i) {
        Word selected = p.group[i];
        for (Size t = start; t < end && selected; ++t)
            selected &= p.columns[p.terms[t]*p.words+i];
        n += population(selected);
    }
    return n;
}
} // namespace

extern "C" void bitgroups_block_v1_run(const Panel* panel, Word* result) {
    const Panel& p = *panel;
    for (Size q = 0; q < p.queries; ++q) {
        Word* out = result + 2*q*p.groups;
        for (Size g = 0; g < 2*p.groups; ++g) out[g] = 0;
        const Size start = p.offset[q], end = p.offset[q+1];
        if (!p.words) continue;
        if (!p.planes && p.groups == 1) {
            out[0] = constant_count(p,start,end);
            out[1] = p.constant*out[0];
        } else {
            aggregate(p,start,end,out);
        }
    }
}
