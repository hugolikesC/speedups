// Exact sparse BM25 scoring. The caller owns every buffer in this C interface.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>

using std::uint32_t;
using std::uint64_t;

static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559 &&
              std::numeric_limits<double>::digits == 53,
              "Exact scoring requires IEEE 754 binary64 doubles");

struct Index {
    uint32_t documents;
    uint32_t terms;
    uint64_t entries;
    const uint64_t* starts;
    const uint32_t* ids;
    const double* impacts;
    uint64_t heads;
    const uint64_t* head_starts;
    const uint32_t* positions;
};

struct Hit {
    double score;
    uint32_t id;
};

extern "C" int retrieval_abi_version() noexcept { return 2; }

// Validate once before sharing an immutable posting snapshot between threads.
extern "C" int retrieval_validate(const Index* p) noexcept {
    if (!p || !p->starts || p->starts[0] != 0 ||
        p->starts[p->terms] != p->entries ||
        (p->entries && (!p->ids || !p->impacts)) ||
        !p->head_starts || p->head_starts[0] ||
        p->head_starts[p->terms] != p->heads ||
        (p->heads && !p->positions)) return 0;
    for (uint32_t t = 0; t < p->terms; ++t) {
        const auto first = p->starts[t], end = p->starts[t + 1];
        if (first >= end || end > p->entries) return 0;
        const auto h = p->head_starts[t], limit = p->head_starts[t + 1];
        if (h > limit || limit > p->heads) return 0;
        for (auto j = h; j < limit; ++j)
            if (p->positions[j] >= end - first) return 0;
        for (auto i = first; i < end; ++i) {
            if (p->ids[i] >= p->documents ||
                (i > first && p->ids[i] <= p->ids[i - 1]) ||
                !(p->impacts[i] > 0.0) || !std::isfinite(p->impacts[i]))
                return 0;
        }
    }
    return 1;
}

namespace {
inline bool better(Hit a, Hit b) noexcept {
    return a.score > b.score || (a.score == b.score && a.id < b.id);
}

// Keep the worst winner at the root. Most candidates need only one comparison.
struct Winners {
    Hit* data;
    uint32_t k, size = 0;

    void offer(uint32_t id, double score) noexcept {
        const Hit item{score, id};
        if (size < k) {
            data[size++] = item;
            if (size == k) std::make_heap(data, data + k, better);
        } else if (better(item, data[0])) {
            std::pop_heap(data, data + k, better);
            data[k - 1] = item;
            std::push_heap(data, data + k, better);
        }
    }

    void finish(double* scores) noexcept {
        std::sort(data, data + size, better);
        if (size == k) return;
        // All positive hits fit. Use the clean score buffer as a bitmap.
        for (uint32_t i = 0; i < size; ++i) scores[data[i].id] = 1.0;
        auto next = size;
        for (uint32_t id = 0; next < k; ++id)
            if (scores[id] == 0.0) data[next++] = Hit{0.0, id};
        for (uint32_t i = 0; i < size; ++i) scores[data[i].id] = 0.0;
    }
};

void score_one(const Index& p, const uint32_t* terms, uint64_t first,
               uint64_t end, uint32_t k, double* scores, uint32_t* touched,
               Hit* output) noexcept {
    Winners top{output, k};
    uint32_t count = 0;
    for (auto j = first; j < end; ++j) {
        const auto term = terms[j];
        const auto start = p.starts[term], stop = p.starts[term + 1];
        if (j + 1 == end) {
            // Outside the touched set, a hit below rank k of the last term
            // cannot win. Its k predecessors only gain from the other terms.
            const auto h = p.head_starts[term], length = stop - start;
            const bool full = length == p.documents;
            if (p.head_starts[term + 1] - h >= k &&
                (full ? count * 2ULL : count * 32ULL) < length) {
                for (uint32_t i = 0; i < count; ++i) {
                    const auto id = touched[i];
                    auto score = scores[id];
                    if (full) {
                        score += p.impacts[start + id];
                    } else {
                        const auto it = std::lower_bound(p.ids + start, p.ids + stop, id);
                        if (it != p.ids + stop && *it == id)
                            score += p.impacts[it - p.ids];
                    }
                    top.offer(id, score);
                }
                for (auto rank = h; rank < h + k; ++rank) {
                    const auto pos = start + p.positions[rank];
                    if (scores[p.ids[pos]] == 0.0) top.offer(p.ids[pos], p.impacts[pos]);
                }
                for (uint32_t i = 0; i < count; ++i) scores[touched[i]] = 0.0;
                top.finish(scores);
                return;
            }
            // Merge the longest posting directly into the winners. Documents
            // occurring only in this posting require no scratch writes.
            for (auto i = start; i < stop; ++i) {
                const auto id = p.ids[i];
                const auto previous = scores[id];
                if (previous != 0.0) scores[id] = 0.0;
                top.offer(id, previous + p.impacts[i]);
            }
        } else {
            for (auto i = start; i < stop; ++i) {
                const auto id = p.ids[i];
                if (scores[id] == 0.0) touched[count++] = id;
                scores[id] += p.impacts[i];
            }
        }
    }
    for (uint32_t i = 0; i < count; ++i) {
        const auto id = touched[i];
        if (scores[id] != 0.0) {
            top.offer(id, scores[id]);
            scores[id] = 0.0;
        }
    }
    top.finish(scores);
}

// Reference path. Accumulate exactly the same terms into a dense score
// array, then give every document, including every zero, to the same heap.
void score_scan(const Index& p, const uint32_t* terms, uint64_t first,
                uint64_t end, uint32_t k, double* scores, uint32_t*,
                Hit* output) noexcept {
    for (auto j = first; j < end; ++j) {
        const auto term = terms[j];
        const auto stop = p.starts[term + 1];
        for (auto i = p.starts[term]; i < stop; ++i)
            scores[p.ids[i]] += p.impacts[i];
    }
    Winners top{output, k};
    for (uint32_t id = 0; id < p.documents; ++id) {
        top.offer(id, scores[id]);
        scores[id] = 0.0;
    }
    top.finish(scores);
}

void score_adaptive(const Index& p, const uint32_t* terms, uint64_t first,
                    uint64_t end, uint32_t k, double* scores, uint32_t* touched,
                    Hit* output) noexcept {
    // The longest posting alone can be handled cheaply with ranked heads.
    // Use the volume of the other postings to estimate the work of keeping
    // a sparse touched set. This threshold affects runtime only.
    uint64_t prefix = 0;
    for (auto j = first; j + 1 < end; ++j) {
        const auto t = terms[j];
        prefix += p.starts[t + 1] - p.starts[t];
        if (2 * prefix >= p.documents) break;
    }
    if (2 * prefix < p.documents)
        return score_one(p, terms, first, end, k, scores, touched, output);

    const auto last = terms[end - 1];
    const auto start = p.starts[last];
    if (p.starts[last + 1] - start != p.documents)
        return score_scan(p, terms, first, end, k, scores, touched, output);

    // A full column has ID i at offset i. Add it in the final traversal to
    // avoid another pass over the dense score array and an ID load per hit.
    for (auto j = first; j + 1 < end; ++j) {
        const auto term = terms[j];
        const auto stop = p.starts[term + 1];
        for (auto i = p.starts[term]; i < stop; ++i)
            scores[p.ids[i]] += p.impacts[i];
    }
    Winners top{output, k};
    for (uint32_t id = 0; id < p.documents; ++id) {
        const auto score = scores[id] + p.impacts[start + id];
        // Equal scores cannot beat an earlier ID in this traversal.
        if (top.size < k || score > output[0].score) top.offer(id, score);
        scores[id] = 0.0;
    }
    top.finish(scores);
}

template <auto score>
int rank_many(const Index* p, uint64_t queries, const uint64_t* starts,
              uint64_t term_count, const uint32_t* terms, uint32_t k,
              double* scores, uint32_t* touched, Hit* output) noexcept {
    if (!p || !starts || starts[0] || starts[queries] != term_count ||
        (term_count && !terms) || !k || k > p->documents ||
        !scores || !touched || !output) return 0;
    for (uint64_t j = 0; j < term_count; ++j)
        if (terms[j] >= p->terms) return 0;
    for (uint64_t q = 0; q < queries; ++q) {
        if (starts[q] > starts[q + 1] || starts[q + 1] > term_count) return 0;
        auto* row = output + q * k;
        if (starts[q] == starts[q + 1]) {
            for (uint32_t i = 0; i < k; ++i) row[i] = Hit{0.0, i};
        } else {
            score(*p, terms, starts[q], starts[q + 1], k, scores, touched, row);
        }
    }
    return 1;
}
}  // namespace

// Each query occupies [starts[q], starts[q+1]) in the ordered term ID array.
// Supply separate scratch per call: documents doubles (zero initially and on
// return), documents uint32_t IDs, and space for queries * k output hits.
extern "C" int retrieval_many(const Index* p, uint64_t queries,
                              const uint64_t* starts, uint64_t term_count,
                              const uint32_t* terms, uint32_t k,
                              double* scores, uint32_t* touched,
                              Hit* output) noexcept {
    return rank_many<score_adaptive>(p, queries, starts, term_count, terms, k,
                                     scores, touched, output);
}

extern "C" int retrieval_many_scan(const Index* p, uint64_t queries,
                                   const uint64_t* starts, uint64_t term_count,
                                   const uint32_t* terms, uint32_t k,
                                   double* scores, uint32_t* touched,
                                   Hit* output) noexcept {
    return rank_many<score_scan>(p, queries, starts, term_count, terms, k,
                                 scores, touched, output);
}
