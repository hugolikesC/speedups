use std::collections::VecDeque;

type Stats = (i32, i32, i64);
const EMPTY: Stats = (i32::MAX, i32::MIN, 0);
const BLOCK: usize = 16;
const SHORT: usize = 2 * BLOCK;

#[inline]
fn scan(xs: &[i32]) -> Stats {
    let (mut low, mut high, mut sum) = EMPTY;
    for &x in xs {
        low = low.min(x);
        high = high.max(x);
        sum += i64::from(x);
    }
    (low, high, sum)
}

// Sparse table over whole blocks. The two fixed-size end scans may overlap
// those blocks, so only the independent prefix array contributes to the sum.
fn indexed(values: &[i32], requests: &[(usize, usize)]) -> Vec<Stats> {
    let mut prefix = Vec::with_capacity(values.len() + 1);
    let mut sum = 0;
    prefix.push(sum);
    for &v in values {
        sum += i64::from(v);
        prefix.push(sum);
    }

    let blocks: Vec<_> = values
        .chunks_exact(BLOCK)
        .map(|xs| {
            let (lo, hi, _) = scan(xs);
            (lo, hi)
        })
        .collect();
    let mut levels = vec![blocks];
    let mut gap = 1;
    while 2 * gap <= levels[0].len() {
        let prev = levels.last().unwrap();
        let next = prev
            .iter()
            .zip(&prev[gap..])
            .map(|(&(a, b), &(c, d))| (a.min(c), b.max(d)))
            .collect();
        levels.push(next);
        gap *= 2;
    }

    requests
        .iter()
        .map(|&(l, r)| {
            if r - l <= SHORT {
                return scan(&values[l..r]);
            }
            // A range longer than two blocks contains a complete aligned block.
            let left = l.div_ceil(BLOCK);
            let right = r / BLOCK;
            let k = (right - left).ilog2() as usize;
            let (a, b) = levels[k][left];
            let (c, d) = levels[k][right - (1 << k)];
            let (e, f, _) = scan(&values[l..l + BLOCK]);
            let (g, h, _) = scan(&values[r - BLOCK..r]);
            (
                a.min(c).min(e).min(g),
                b.max(d).max(f).max(h),
                prefix[r] - prefix[l],
            )
        })
        .collect()
}

#[derive(Clone, Copy)]
struct Window {
    left: usize,
    right: usize,
    id: usize,
}

fn sliding(values: &[i32], requests: &[(usize, usize)], reverse: bool) -> Vec<Stats> {
    let mut jobs = Vec::with_capacity(requests.len());
    let mut out = Vec::with_capacity(requests.len());
    for (id, &(left, right)) in requests.iter().enumerate() {
        if right - left <= SHORT {
            out.push(scan(&values[left..right]));
        } else {
            jobs.push(Window { left, right, id });
            out.push(EMPTY);
        }
    }
    if reverse {
        jobs.reverse();
    }

    let mut lows = VecDeque::<(usize, i32)>::new();
    let mut highs = VecDeque::<(usize, i32)>::new();
    let mut pending = jobs.as_slice();
    while !pending.is_empty() {
        let count = pending
            .windows(2)
            .position(|p| p[0].left > p[1].left || p[0].right > p[1].right)
            .map_or(pending.len(), |i| i + 1);
        let (run, rest) = pending.split_at(count);
        pending = rest;
        if let [w] = run {
            out[w.id] = scan(&values[w.left..w.right]);
            continue;
        }
        lows.clear();
        highs.clear();

        // Merge the two sorted endpoint lists. No window can split a chunk
        // between consecutive endpoints. Skip gaps with no open window.
        let (mut opened, mut closed, mut pos, mut sum) = (0, 0, 0, 0);
        while closed < run.len() {
            let Window { left, right, id } = run[closed];
            let start = run.get(opened).map_or(usize::MAX, |w| w.left);
            let end = start.min(right);
            if opened > closed && pos < end {
                let (lo, hi, add) = scan(&values[pos..end]);
                sum += add;
                while lows.back().is_some_and(|&(_, x)| x >= lo) {
                    lows.pop_back();
                }
                while highs.back().is_some_and(|&(_, x)| x <= hi) {
                    highs.pop_back();
                }
                lows.push_back((end, lo));
                highs.push_back((end, hi));
            }
            pos = end;
            if start < right {
                // Temporarily use the answer slot for its starting prefix.
                out[run[opened].id].2 = sum;
                opened += 1;
            } else {
                while lows.front().is_some_and(|&(e, _)| e <= left) {
                    lows.pop_front();
                }
                while highs.front().is_some_and(|&(e, _)| e <= left) {
                    highs.pop_front();
                }
                out[id] = (lows[0].1, highs[0].1, sum - out[id].2);
                closed += 1;
            }
        }
    }
    out
}

pub fn solve(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
    // For either direction, each adjacent pair in a monotone run saves
    // exactly its overlap. Once both scan budgets overflow, stop planning.
    let (mut raw, mut forward, mut backward) = (0u64, 0u64, 0u64);
    let (mut a, mut b) = (0usize, 0usize);
    for &(l, r) in requests {
        if r - l <= SHORT {
            continue;
        }
        let width = (r - l) as u64;
        let overlap = b.min(r).saturating_sub(a.max(l)) as u64;
        raw += width;
        forward += if a <= l && b <= r {
            width - overlap
        } else {
            width
        };
        backward += if a >= l && b >= r {
            width - overlap
        } else {
            width
        };
        if forward.min(backward) > 6 * values.len() as u64 {
            return indexed(values, requests);
        }
        (a, b) = (l, r);
    }
    if raw <= 2 * forward.min(backward) {
        requests.iter().map(|&(l, r)| scan(&values[l..r])).collect()
    } else {
        sliding(values, requests, backward < forward)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn compare(xs: &[i32], requests: &[(usize, usize)]) {
        let expected: Vec<_> = requests
            .iter()
            .map(|&(l, r)| {
                let part = &xs[l..r];
                (
                    part.iter().copied().min().unwrap_or(i32::MAX),
                    part.iter().copied().max().unwrap_or(i32::MIN),
                    part.iter().copied().map(i64::from).sum::<i64>(),
                )
            })
            .collect();
        assert_eq!(solve(xs, requests), expected);
        // Exercise all layouts even when the planner chooses a different one.
        assert_eq!(indexed(xs, requests), expected);
        assert_eq!(sliding(xs, requests, false), expected);
        assert_eq!(sliding(xs, requests, true), expected);
    }

    #[test]
    fn boundaries_and_signed_totals() {
        compare(&[], &[]);
        compare(&[], &[(0, 0)]);
        let (a, b) = (i32::MIN, i32::MAX);
        assert_eq!(
            solve(&[a, a, b, b], &[(0, 4), (0, 2), (2, 4), (4, 4), (1, 2)]),
            vec![
                (a, b, -2),
                (a, a, -4294967296),
                (b, b, 4294967294),
                (b, a, 0),
                (a, a, i64::from(a))
            ]
        );
        for v in [a, b] {
            let xs = vec![v; 131072];
            let full = (v, v, i64::from(v) * xs.len() as i64);
            // Aggregate request widths can reach 2^32.
            let repeated = vec![(0, xs.len()); 32768];
            assert_eq!(solve(&xs, &repeated), vec![full; repeated.len()]);
            // Alternating nested ranges force the largest sparse table level.
            let nested = [(0, xs.len()), (1, xs.len() - 1)].repeat(4);
            let inner = (v, v, full.2 - 2 * i64::from(v));
            assert_eq!(solve(&xs, &nested), [full, inner].repeat(4));
        }
    }

    #[test]
    fn touching_windows_gaps_ties_and_restarts() {
        let xs: Vec<_> = (0..320).map(|i| i % 11 - 6).collect();
        let mut qs = [
            (5, 50),
            (5, 50),
            (7, 50),
            (7, 85),
            (8, 8),
            (50, 85),
            (85, 130),
            (145, 196),
            (150, 220),
            (145, 196),
            (170, 220),
            (214, 311),
            (214, 320),
            (320, 320),
        ];
        compare(&xs, &qs);
        qs.reverse();
        compare(&xs, &qs);
    }

    #[test]
    fn all_block_alignments() {
        let xs: Vec<_> = (0..103).map(|i| (i * 37) % 103 - 51).collect();
        let qs: Vec<_> = (0..=xs.len())
            .flat_map(|l| (l..=xs.len()).map(move |r| (l, r)))
            .collect();
        compare(&xs, &qs);
    }

    #[test]
    fn seeded_differential() {
        for seed in 1..=192u32 {
            let mut state = seed;
            let mut next = || {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                state
            };
            let n = 65 + next() as usize % 161;
            let xs: Vec<_> = (0..n)
                .map(|i| match seed % 5 {
                    0 => i as i32,
                    1 => -(i as i32),
                    2 => (next() % 4) as i32,
                    3 if i % 13 == 0 => i32::MIN,
                    3 if i % 11 == 0 => i32::MAX,
                    _ => next() as i32,
                })
                .collect();
            let width = n / 2 + 1;
            let mut qs = Vec::new();
            for i in 0..80 {
                let j = (n - width) * i / 79;
                let a = next() as usize % (n + 1);
                let b = next() as usize % (n + 1);
                qs.push(match seed % 6 {
                    0 => (j, j + width),
                    1 => (n - j - width, n - j),
                    2 if i % 19 != 0 => (j, j + width),
                    3 => (j, n - j),
                    4 if i % 3 != 0 => (0, n),
                    _ => (a.min(b), a.max(b)),
                });
            }
            compare(&xs, &qs);
        }
    }
}
