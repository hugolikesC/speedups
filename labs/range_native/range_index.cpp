// Static signed range selection. Only the rn_* functions form the C ABI.
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <new>
#include <numeric>
#include <vector>

namespace {
using I = long long;  // Python array('q')
using U = std::uint64_t;
using Rank = std::uint32_t;
using std::size_t;
static_assert(sizeof(I) == 8 && std::numeric_limits<I>::digits == 63,
              "64-bit signed samples required");

constexpr unsigned Width = 6;
constexpr unsigned Radix = 1u << Width;
constexpr unsigned Block = 64;
constexpr U DenseLimit = 65535;
using Counts = std::array<Rank, Radix>;
enum Status { Ok = 0, BadRange = 1, NoMemory = 2, TooLarge = 3, WideSpan = 4 };

bool valid_size(size_t n) {
    return n <= std::numeric_limits<Rank>::max() &&
           n <= std::numeric_limits<size_t>::max() / sizeof(I);
}

bool valid_query(const I *p, size_t n) {
    return p[0] >= 0 && p[0] < p[1] && U(p[1]) <= n &&
           p[2] >= 0 && p[2] < p[1] - p[0];
}

struct Bounds {
    I lo, hi;
    explicit Bounds(const I *a, size_t n) : lo(a[0]), hi(a[0]) {
        for (size_t i = 1; i < n; ++i) {
            lo = std::min(lo, a[i]);
            hi = std::max(hi, a[i]);
        }
    }

    // Signed subtraction can overflow. For x >= lo, unsigned subtraction
    // gives the true mathematical distance, even between signed extremes.
    U key(I x) const { return U(x) - U(lo); }
    U span() const { return key(hi); }
};

std::vector<Rank> encode_sparse(const I *a, size_t n, const Bounds &bounds,
                                std::vector<I> &values) {
    const U span = bounds.span();
    std::vector<Rank> codes(n);
    std::vector<Rank> order(n);
    std::iota(order.begin(), order.end(), Rank(0));
    if (n < 512) {
        std::sort(order.begin(), order.end(), [a](Rank i, Rank j) {
            return a[i] < a[j];
        });
    } else {
        // Stable LSD radix sort of positions by the monotone unsigned key.
        // 'codes' doubles as the scratch buffer for every scatter.
        for (unsigned shift = 0; shift < 64 && (span >> shift); shift += 8) {
            auto byte = [&](Rank i) { return (bounds.key(a[i]) >> shift) & 255u; };
            std::array<Rank, 256> cursor{};
            for (Rank i : order) ++cursor[byte(i)];
            Rank sum = 0;
            for (Rank &c : cursor) {
                const Rank count = c;
                c = sum;
                sum += count;
            }
            for (Rank i : order) codes[cursor[byte(i)]++] = i;
            order.swap(codes);
        }
    }
    for (Rank i : order) {
        if (values.empty() || values.back() != a[i]) values.push_back(a[i]);
        codes[i] = Rank(values.size() - 1);
    }
    return codes;
}

struct Level {
    std::vector<std::uint8_t> digits;
    std::vector<Counts> checkpoints;
    Counts offsets;

    explicit Level(size_t n) : digits(n) {
        checkpoints.reserve(n / Block + 1);
        checkpoints.push_back(Counts{});
    }

    void record(size_t i, std::uint8_t d, Counts &running) {
        digits[i] = d;
        ++running[d];
        if ((i + 1) % Block == 0) checkpoints.push_back(running);
    }

    void set_offsets(const Counts &totals) {
        Rank total = 0;
        for (unsigned d = 0; d < Radix; ++d) {
            offsets[d] = total;
            total += totals[d];
        }
    }

    Level(const std::vector<Rank> &codes, unsigned shift, std::vector<Rank> &scratch)
        : Level(codes.size()) {
        const size_t n = codes.size();
        Counts running{};
        for (size_t i = 0; i < n; ++i)
            record(i, std::uint8_t((codes[i] >> shift) & (Radix - 1)), running);
        set_offsets(running);
        if (shift) {
            // No scatter is needed after the final digit.
            auto cursor = offsets;
            for (size_t i = 0; i < n; ++i) scratch[cursor[digits[i]]++] = codes[i];
        }
    }

    Counts prefix(Rank pos) const {
        const Rank block = pos / Block;
        Counts result = checkpoints[block];
        for (Rank i = block * Block; i < pos; ++i) ++result[digits[i]];
        return result;
    }

    U bytes() const {
        return digits.size() + (U(checkpoints.size()) + 1) * sizeof(Counts);
    }
};

struct Index {
    size_t n;
    std::vector<I> values;
    std::vector<Level> levels;

    Index(const I *a, size_t n_) : n(n_) {
        if (!n) return;
        const Bounds bounds(a, n);
        const U span = bounds.span();
        std::vector<Rank> codes;
        if (span <= DenseLimit && span <= 4 * U(n) + 2048) {
            std::vector<Rank> table(size_t(span) + 1);
            for (size_t i = 0; i < n; ++i) ++table[bounds.key(a[i])];
            Counts coarse{};
            for (size_t d = 0; d < table.size(); ++d) {
                if (!table[d]) continue;
                const Rank rank = Rank(values.size());
                if (rank < Radix * Radix) coarse[rank >> Width] += table[d];
                table[d] = rank;
                values.push_back(bounds.lo + I(d));  // present, hence representable
            }
            if (values.size() == 1) return;
            if (values.size() <= Radix * Radix) {
                build_dense(a, bounds, table, coarse);
                return;
            }
            codes.resize(n);
            for (size_t i = 0; i < n; ++i) codes[i] = table[bounds.key(a[i])];
        } else {
            codes = encode_sparse(a, n, bounds, values);
        }
        unsigned count = 0;
        for (size_t top = values.size() - 1; top; top >>= Width) ++count;
        levels.reserve(count);
        std::vector<Rank> scratch(count > 1 ? n : 0);
        while (count) {
            const unsigned shift = --count * Width;
            levels.emplace_back(codes, shift, scratch);
            if (shift) codes.swap(scratch);
        }
    }

    // For one or two digits, the initial histogram already determines
    // every high-digit offset. Emit both digit streams in a single pass
    // over samples, with no n-element scratch buffers of rank codes.
    void build_dense(const I *a, const Bounds &bounds, const std::vector<Rank> &table,
                     const Counts &coarse) {
        levels.reserve(2);
        levels.emplace_back(n);
        auto &first = levels.front();
        Counts running{};
        if (values.size() <= Radix) {
            for (size_t i = 0; i < n; ++i)
                first.record(i, std::uint8_t(table[bounds.key(a[i])]), running);
            first.set_offsets(running);
            return;
        }
        levels.emplace_back(n);
        auto &last = levels.back();
        first.set_offsets(coarse);
        auto cursor = first.offsets;
        for (size_t i = 0; i < n; ++i) {
            const Rank code = table[bounds.key(a[i])];
            const auto high = std::uint8_t(code >> Width);
            first.record(i, high, running);
            last.digits[cursor[high]++] = std::uint8_t(code & (Radix - 1));
        }
        Counts tail{};
        for (size_t i = 0; i < n; ++i) last.record(i, last.digits[i], tail);
        last.set_offsets(tail);
    }

    I select(Rank i, Rank j, Rank k) const {
        Rank code = 0;
        for (const auto &level : levels) {
            const auto left = level.prefix(i), right = level.prefix(j);
            unsigned d = 0;
            for (; d < Radix; ++d) {
                const Rank size = right[d] - left[d];
                if (k < size) break;
                k -= size;
            }
            // Valid k and the nonempty range guarantee d < Radix.
            code = (code << Width) | d;
            i = level.offsets[d] + left[d];
            j = level.offsets[d] + right[d];
        }
        return values[code];
    }

    Rank less(Rank i, Rank j, I threshold) const {
        auto it = std::lower_bound(values.begin(), values.end(), threshold);
        if (it == values.end()) return j - i;
        if (it == values.begin()) return 0;
        Rank code = Rank(it - values.begin()), total = 0;
        unsigned shift = unsigned(levels.size()) * Width;
        for (const auto &level : levels) {
            shift -= Width;
            unsigned d = (code >> shift) & (Radix - 1);
            const auto left = level.prefix(i), right = level.prefix(j);
            for (unsigned c = 0; c < d; ++c) total += right[c] - left[c];
            i = level.offsets[d] + left[d];
            j = level.offsets[d] + right[d];
            if (i == j) break;
        }
        return total;
    }
};
}  // namespace

extern "C" {
int rn_create(const I *data, size_t n, void **out) noexcept {
    if (!out || (!data && n) || !valid_size(n)) return TooLarge;
    *out = nullptr;
    try {
        *out = new Index(data, n);
        return Ok;
    } catch (const std::bad_alloc &) { return NoMemory; }
    catch (...) { return TooLarge; }
}

void rn_free(void *p) noexcept { delete static_cast<Index *>(p); }

U rn_distinct(const void *p) noexcept {
    return static_cast<const Index *>(p)->values.size();
}

U rn_routing_bytes(const void *p) noexcept {
    U total = 0;
    for (const auto &level : static_cast<const Index *>(p)->levels) total += level.bytes();
    return total;
}

int rn_select(const void *p, const I *queries, size_t m, I *out) noexcept {
    if (!p || (m && (!queries || !out)) || m > SIZE_MAX / (3 * sizeof(I))) return TooLarge;
    const auto &index = *static_cast<const Index *>(p);
    for (size_t t = 0; t < m; ++t) {
        const I *q = queries + t * 3;
        if (!valid_query(q, index.n)) return BadRange;
        out[t] = index.select(Rank(q[0]), Rank(q[1]), Rank(q[2]));
    }
    return Ok;
}

int rn_less(const void *p, I start, I stop, I value, I *out) noexcept {
    if (!p || !out) return TooLarge;
    const auto &index = *static_cast<const Index *>(p);
    if (start < 0 || start > stop || U(stop) > index.n) return BadRange;
    *out = index.less(Rank(start), Rank(stop), value);
    return Ok;
}
}  // extern "C"

#ifdef RANGE_COMPARE
#include "compare.inc"
#endif
