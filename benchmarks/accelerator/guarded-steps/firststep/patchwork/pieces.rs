//! A bounded list of exact periodic runs. The search may miss opportunities.
//! Neither probe displacements nor candidate boundaries authorize any skips.

const MIN: usize = 8192;
const MAX_P: usize = 1024;
const WINDOW: usize = 2 * MAX_P;
const LIMIT: usize = 32;
type Piece = (usize, usize, usize);

// Every possible period has a multiple in 513..=1024. Test eight
// displacements at once. A zero byte in diff means four matching samples.
fn plausible(s: &[u8]) -> bool {
    const LO: u64 = 0x7f7f_7f7f_7f7f_7f7f;
    let splat = |x| u64::from_ne_bytes([x; 8]);
    let (a, b, c, d) = (splat(s[0]), splat(s[232]), splat(s[512]), splat(s[1016]));
    let (words, _) = s[513..2041].as_chunks::<8>();
    // Each byte adds up to at most 254, with no inter-byte carry.
    let has_zero = |x: u64| ((x & LO) + LO) | x | LO != u64::MAX;
    (0..64).any(|i| {
        let diff = (u64::from_ne_bytes(words[i]) ^ a) | (u64::from_ne_bytes(words[i + 64]) ^ c);
        has_zero(diff)
            && has_zero(
                diff | (u64::from_ne_bytes(words[i + 29]) ^ b)
                    | (u64::from_ne_bytes(words[i + 127]) ^ d),
            )
    })
}

// For padded rows, avoid repeated long comparisons. The longest proper
// border is exactly the overlap for the shortest positive displacement.
#[cold]
fn border_period(s: &[u8]) -> usize {
    let mut lengths = [0u16; WINDOW];
    let mut k = 0;
    for i in 1..s.len() {
        while k > 0 && s[i] != s[k] {
            k = lengths[k - 1] as usize;
        }
        if s[i] == s[k] {
            k += 1;
        }
        lengths[i] = k as u16;
    }
    s.len() - k
}

fn period(s: &[u8]) -> Option<usize> {
    if !plausible(s) {
        return None;
    }
    let mut failures = 0;
    for p in 1..=MAX_P {
        if s[..8] != s[p..p + 8] || s[MAX_P - 8..MAX_P] != s[p + MAX_P - 8..p + MAX_P] {
            continue;
        }
        if s[..WINDOW - p] == s[p..] {
            return Some(p);
        }
        failures += 1;
        if failures == 4 {
            let d = border_period(s);
            return (d <= MAX_P).then_some(d);
        }
    }
    None
}

// Double the comparison length on long stretches. On a mismatch, bisect
// only the failing slice. An accepted slice is never compared again.
fn extend(limit: usize, equal: impl Fn(usize, usize) -> bool) -> usize {
    let mut done = 0;
    let mut step = WINDOW;
    while done < limit {
        let k = step.min(limit - done);
        if !equal(done, k) {
            let mut left = k - 1;
            while left != 0 {
                let n = left.div_ceil(2);
                if equal(done, n) {
                    done += n;
                    left -= n;
                } else {
                    left = n - 1;
                }
            }
            break;
        }
        done += k;
        step = k * 2;
    }
    done
}

fn minimum(p: usize) -> usize {
    MIN.div_ceil(p).max(12) * p
}

fn size((_, p, c): Piece) -> usize {
    p * c
}

// Earlier pieces are final. Keep only the largest LIMIT by covered length.
fn retain(out: &mut Vec<Piece>, r: Piece) {
    if out.len() < LIMIT {
        out.push(r);
    } else if let Some(short) = out.iter_mut().min_by_key(|x| size(**x)) {
        if size(*short) < size(r) {
            *short = r;
        }
    }
}

// If motifs share padding, the latest feasible cut can needlessly lose
// almost an entire copy on the right. Move left in whole copies to minimize
// the gap plus the right remainder. The remainders repeat after p moves.
fn seam((a, q, c): Piece, start: usize, end: usize, p: usize) -> (Piece, usize) {
    let mut keep = c.min((end - minimum(p) - a) / q);
    let mut cut = a + q * keep;
    let mut best = keep;
    let mut loss = (end - start.max(cut)) % p;
    for _ in 0..p {
        if cut <= start || loss == 0 {
            break;
        }
        // start >= a + minimum(q), itself aligned to q.
        keep -= 1;
        cut -= q;
        let cost = start.saturating_sub(cut) + (end - start.max(cut)) % p;
        if cost < loss {
            loss = cost;
            best = keep;
        }
    }
    ((a, q, best), start.max(a + q * best))
}

/// Absolute (start, period, copies), in order. Only complete copies count.
/// After a mismatch, try the very next byte so one bad byte can cost just
/// one partial copy. Both sides of a change of pattern can share padding.
pub fn find(input: &[u8]) -> Vec<(usize, usize, usize)> {
    let n = input.len();
    if n < MIN {
        return Vec::new();
    }
    let probe = |i: usize| period(&input[i..i + WINDOW]);
    // A run with h complete windows on a grid of stride d has length
    // < (h+1)*d + WINDOW-1. At most two hits across LIMIT runs would
    // therefore cover < (LIMIT+2)*(d+WINDOW-1) <= n/2. Even a repeated
    // header alone need not trigger a detailed scan over a large file.
    if n >= 2 * LIMIT * MIN {
        let coarse = n / (2 * (LIMIT + 2)) - WINDOW + 1;
        if (0..=n - WINDOW)
            .step_by(coarse)
            .filter(|&i| plausible(&input[i..i + WINDOW]))
            .nth(2)
            .is_none()
        {
            return Vec::new();
        }
    }

    let mut out = Vec::new();
    let mut pending: Option<Piece> = None;
    let mut i = 0;
    while i <= n - WINDOW {
        let Some(p) = probe(i) else {
            // Every interval of length MIN has this many window starts.
            i += MIN - WINDOW + 1;
            continue;
        };
        let right = i + WINDOW;
        let end = right
            + extend(n - right, |seen, k| {
                let j = right + seen;
                input[j..j + k] == input[j - p..j - p + k]
            });
        let floor = pending.map_or(0, |(a, q, _)| a + minimum(q));
        let mut start = i - extend(i - floor, |seen, k| {
            let j = i - seen;
            input[j - k..j] == input[j - k + p..j + p]
        });
        if end - start < minimum(p) {
            i += MIN - WINDOW + 1;
            continue;
        }
        if let Some(prev) = pending {
            let (left, right_start) = seam(prev, start, end, p);
            retain(&mut out, left);
            start = right_start;
        }
        pending = Some((start, p, (end - start) / p));
        i = end + 1;
    }
    if let Some(r) = pending {
        retain(&mut out, r);
    }
    if out.iter().copied().map(size).sum::<usize>() < n.div_ceil(2) {
        return Vec::new();
    }
    out.sort_unstable();
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn checked(data: &[u8]) -> Vec<Piece> {
        let runs = find(data);
        let mut end = 0;
        let mut total = 0;
        assert!(runs.len() <= LIMIT);
        for &(a, p, c) in &runs {
            assert!(a >= end && (1..=MAX_P).contains(&p));
            assert!(c >= 12 && p * c >= MIN);
            end = a + p * c;
            total += p * c;
            for row in data[a..end].chunks_exact(p) {
                assert_eq!(row, &data[a..a + p]);
            }
        }
        assert!(runs.is_empty() || total >= data.len().div_ceil(2));
        runs
    }

    #[test]
    fn damage_inside_rows() {
        let mut data: Vec<u8> = (0..65539).map(|i| (i % 16) as u8).collect();
        for i in [16384, 32769, 49154] {
            data[i] = 255;
        }
        assert_eq!(
            checked(&data),
            vec![
                (0, 16, 1024),
                (16385, 16, 1024),
                (32770, 16, 1024),
                (49155, 16, 1024)
            ]
        );
    }

    #[test]
    fn partial_rows_between_bad_bytes() {
        let mut row = [4; 997];
        row[27] = 5;
        let mut data = vec![89; 337];
        data.extend(row.repeat(45));
        data.extend([88; 47]);
        let (x, y) = (337 + 14 * 997 + 37, 337 + 28 * 997 + 20);
        data[x] = 99;
        data[y] = 99;
        assert_eq!(
            checked(&data),
            vec![(337, 997, 14), (x + 1, 997, 13), (y + 1, 997, 16)]
        );
    }

    #[test]
    fn adjacent_padded_rows_and_ends() {
        let mut data = vec![88; 173];
        data.extend([1, 2, 3].repeat(3000));
        let mut row = [5; MAX_P];
        row[511] = 0;
        data.extend(row.repeat(12));
        data.extend([61; 57]);
        assert_eq!(checked(&data), vec![(173, 3, 3000), (9173, 1024, 12)]);
        let mut shared = vec![7; 10000];
        shared.extend([7, 8].repeat(4096));
        assert_eq!(checked(&shared), vec![(0, 1, 10000), (10000, 2, 4096)]);
        shared.truncate(10000);
        shared.extend([7, 7, 9].repeat(4000));
        assert_eq!(checked(&shared), vec![(0, 1, 10000), (10000, 3, 4000)]);
    }

    #[test]
    fn cutoffs_and_late_large_piece() {
        assert!(checked(&[]).is_empty());
        assert!(checked(&vec![1; MIN - 1]).is_empty());
        assert_eq!(checked(&vec![1; MIN]), vec![(0, 1, MIN)]);
        let mut row = [0; 1024];
        row[37] = 7;
        assert!(checked(&row.repeat(11)).is_empty());
        let mut wide = [0; 1025];
        wide[37] = 7;
        assert!(checked(&wide.repeat(25)).is_empty());
        let mut data = vec![0; MIN];
        data.extend([1; MIN / 2]);
        data.extend([2; MIN / 2]);
        assert_eq!(checked(&data), vec![(0, 1, MIN)]);
        data.push(3);
        assert!(checked(&data).is_empty());
        let mut many = Vec::new();
        for x in 0u8..65 {
            many.extend([x; MIN]);
        }
        assert!(checked(&many).is_empty());
        many.extend([255; MIN * 10]);
        let runs = checked(&many);
        assert_eq!(runs.len(), LIMIT);
        assert_eq!(runs.last(), Some(&(65 * MIN, 1, 10 * MIN)));
    }
}
