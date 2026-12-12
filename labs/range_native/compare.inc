// Benchmark baselines. Compiled only with -DRANGE_COMPARE.
namespace {
I choose(const std::vector<Rank> &counts, Rank k, I lo) {
    size_t d = 0;
    while (k >= counts[d]) k -= counts[d++];
    return lo + I(d);
}

// Direct counting, either one bank or four independent banks.
template<unsigned Banks>
void histogram(const I *a, const I *queries, size_t m, I *out, Bounds bounds) {
    const size_t bins = size_t(bounds.span()) + 1;
    std::vector<Rank> counts(bins * Banks);
    for (size_t t = 0; t < m; ++t) {
        const I *q = queries + 3 * t;
        std::fill(counts.begin(), counts.end(), 0);
        size_t i = size_t(q[0]), j = size_t(q[1]);
        for (; j - i >= Banks; i += Banks) {
            for (unsigned b = 0; b < Banks; ++b)
                ++counts[b * bins + bounds.key(a[i + b])];
        }
        for (; i < j; ++i) ++counts[bounds.key(a[i])];
        Rank k = Rank(q[2]);
        for (size_t d = 0; d < bins; ++d) {
            Rank sum = 0;
            for (unsigned b = 0; b < Banks; ++b) sum += counts[b * bins + d];
            if (k < sum) {
                out[t] = bounds.lo + I(d);
                break;
            }
            k -= sum;
        }
    }
}

// Dense prefix histogram at block boundaries. A query uses two prefix
// rows and directly counts the two tails. Limit the table to 64 MiB.
void blocked(const I *a, size_t n, const I *queries, size_t m, I *out, Bounds bounds) {
    const size_t bins = size_t(bounds.span()) + 1;
    size_t stride = 512;
    while (n / stride + 1 > (1u << 24) / bins) stride *= 2;
    std::vector<Rank> prefix((n / stride + 1) * bins);
    for (size_t r = 1; r <= n / stride; ++r) {
        auto row = prefix.data() + r * bins;
        std::copy_n(row - bins, bins, row);
        for (size_t i = (r - 1) * stride; i < r * stride; ++i)
            ++row[bounds.key(a[i])];
    }
    std::vector<Rank> counts(bins);
    for (size_t t = 0; t < m; ++t) {
        const I *q = queries + 3 * t;
        const size_t i = size_t(q[0]), j = size_t(q[1]);
        const size_t left = (i + stride - 1) / stride, right = j / stride;
        if (left < right) {
            const auto l = prefix.data() + left * bins;
            const auto r = prefix.data() + right * bins;
            for (size_t d = 0; d < bins; ++d) counts[d] = r[d] - l[d];
            for (size_t p = i; p < left * stride; ++p) ++counts[bounds.key(a[p])];
            for (size_t p = right * stride; p < j; ++p) ++counts[bounds.key(a[p])];
        } else {
            std::fill(counts.begin(), counts.end(), 0);
            for (size_t p = i; p < j; ++p) ++counts[bounds.key(a[p])];
        }
        out[t] = choose(counts, Rank(q[2]), bounds.lo);
    }
}
}  // namespace

extern "C" int rn_direct(const I *a, size_t n, const I *queries, size_t m,
                         int method, I *out) noexcept {
    if ((!a && n) || !valid_size(n) || (m && (!queries || !out)) ||
        m > SIZE_MAX / (3 * sizeof(I))) return TooLarge;
    if (!m) return Ok;
    for (size_t t = 0; t < m; ++t)
        if (!valid_query(queries + t * 3, n)) return BadRange;
    try {
        if (method == 0) {
            std::vector<I> scratch;
            for (size_t t = 0; t < m; ++t) {
                const I *q = queries + t * 3;
                scratch.assign(a + q[0], a + q[1]);
                auto place = scratch.begin() + q[2];
                std::nth_element(scratch.begin(), place, scratch.end());
                out[t] = *place;
            }
        } else {
            const Bounds bounds(a, n);
            if (bounds.span() > DenseLimit) return WideSpan;
            if (method == 1) histogram<1>(a, queries, m, out, bounds);
            else if (method == 2) histogram<4>(a, queries, m, out, bounds);
            else if (method == 3) blocked(a, n, queries, m, out, bounds);
            else return BadRange;
        }
        return Ok;
    } catch (const std::bad_alloc &) { return NoMemory; }
    catch (...) { return TooLarge; }
}
