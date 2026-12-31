// Offline range counts and weights, partitioned at requested key boundaries.

type Row = (i32, i32);
type Total = (i32, i64);

// Each query contributes two signed prefix predicates. Counts can temporarily
// be negative. The input bounds allow 32-bit positions and 16-bit query IDs.
struct Cut {
    key: i32,
    left: u32,
    right: u32,
    id: u16,
    sign: i16,
}

impl Cut {
    fn record(&self, answers: &mut [Total], (count, weight): Total) {
        let answer = &mut answers[self.id as usize];
        answer.0 += count * i32::from(self.sign);
        answer.1 += weight * i64::from(self.sign);
    }
}

#[inline]
fn scan(rows: &[Row], lo: i32, hi: i32) -> Total {
    let mut count = 0;
    let mut sum = 0;
    for &(key, weight) in rows {
        let hit = (key >= lo) & (key < hi);
        count += i32::from(hit);
        sum += if hit { i64::from(weight) } else { 0 };
    }
    (count, sum)
}

// Stop projecting when the remaining windows cost only a few linear scans.
fn small(cuts: &[Cut], n: usize) -> bool {
    if n <= 16 || cuts.len() <= 4 {
        return true;
    }
    let mut budget = n * 4;
    for cut in cuts {
        let width = (cut.right - cut.left) as usize;
        if width > budget {
            return false;
        }
        budget -= width;
    }
    true
}

fn project(
    rows: &mut [Row],
    scratch: &mut [Row],
    cuts: &mut [Cut],
    prefix: &mut [Total],
    answers: &mut [Total],
) {
    if small(cuts, rows.len()) {
        for cut in cuts {
            let slice = &rows[cut.left as usize..cut.right as usize];
            cut.record(answers, scan(slice, i32::MIN, cut.key));
        }
        return;
    }

    let pivot = cuts[cuts.len() / 2].key;
    let (mut left, mut right) = (0, rows.len());
    let (mut lower_max, mut upper_min) = (i32::MIN, i32::MAX);
    let mut weight = 0;
    // Fill from opposite ends so no preliminary count pass is needed.
    for (&row, cell) in rows.iter().zip(&mut prefix[1..]) {
        // Both slots are free. Only advance the appropriate end. This avoids
        // selecting the store address by an unpredictable key comparison.
        scratch[left] = row;
        scratch[right - 1] = row;
        let below = row.0 < pivot;
        left += usize::from(below);
        right -= usize::from(!below);
        weight += if below { i64::from(row.1) } else { 0 };
        lower_max = if below {
            lower_max.max(row.0)
        } else {
            lower_max
        };
        upper_min = if below {
            upper_min
        } else {
            upper_min.min(row.0)
        };
        *cell = (left as i32, weight);
    }
    debug_assert_eq!(left, right);

    // All cuts in (lower_max, upper_min] select exactly the same rows.
    let a = cuts.partition_point(|cut| cut.key <= lower_max);
    let b = cuts.partition_point(|cut| cut.key <= upper_min);
    debug_assert!(a <= cuts.len() / 2 && cuts.len() / 2 < b);
    let (low, rest) = cuts.split_at_mut(a);
    for cut in low.iter_mut() {
        cut.left = prefix[cut.left as usize].0 as u32;
        cut.right = prefix[cut.right as usize].0 as u32;
    }
    let size = (rows.len() - left) as u32;
    for cut in rest.iter_mut() {
        let (before, x) = prefix[cut.left as usize];
        let (after, y) = prefix[cut.right as usize];
        cut.record(answers, (after - before, y - x));
        if cut.key > upper_min {
            // Upper rows are reversed, so reflect both projected endpoints.
            let start = cut.left - before as u32;
            let stop = cut.right - after as u32;
            cut.left = size - stop;
            cut.right = size - start;
        }
    }

    let (lower, upper) = scratch.split_at_mut(left);
    let (work_l, work_r) = rows.split_at_mut(left);
    project(lower, work_l, low, prefix, answers);
    project(upper, work_r, &mut rest[b - a..], prefix, answers);
}

pub fn solve(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
    let mut answers = vec![(0i32, 0i64); requests.len()];
    let mut cuts = Vec::new();
    let (mut first, mut end) = (rows.len(), 0);
    for (i, &(l, r, lo, hi)) in requests.iter().enumerate() {
        if l == r || hi <= lo {
            continue;
        }
        if r - l <= 32 || requests.len() <= 6 {
            answers[i] = scan(&rows[l..r], lo, hi);
            continue;
        }
        if cuts.is_empty() {
            cuts.reserve(2 * (requests.len() - i));
        }
        first = first.min(l);
        end = end.max(r);
        for (key, sign) in [(lo, -1), (hi, 1)] {
            // No integer is strictly below this boundary.
            if key != i32::MIN {
                cuts.push(Cut {
                    key,
                    left: l as u32,
                    right: r as u32,
                    id: i as u16,
                    sign,
                });
            }
        }
    }
    if small(&cuts, end.saturating_sub(first)) {
        // Sparse requests need neither a sort nor a copy of the covered span.
        // Each pending request has exactly one upper cut.
        for cut in cuts.iter().filter(|c| c.sign > 0) {
            let id = cut.id as usize;
            let (l, r, lo, hi) = requests[id];
            answers[id] = scan(&rows[l..r], lo, hi);
        }
    } else {
        cuts.sort_unstable_by_key(|cut| cut.key);
        for cut in &mut cuts {
            cut.left -= first as u32;
            cut.right -= first as u32;
        }
        let mut data = rows[first..end].to_vec();
        let mut scratch = vec![(0, 0); data.len()];
        let mut prefix = vec![(0, 0); data.len() + 1];
        project(
            &mut data,
            &mut scratch,
            &mut cuts,
            &mut prefix,
            &mut answers,
        );
    }
    answers
        .into_iter()
        .map(|(count, sum)| (count as u32, sum))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
        requests
            .iter()
            .map(|&(l, r, lo, hi)| {
                let mut result = (0, 0);
                for &(key, weight) in &rows[l..r] {
                    if lo <= key && key < hi {
                        result.0 += 1;
                        result.1 += i64::from(weight);
                    }
                }
                result
            })
            .collect()
    }

    #[test]
    fn hand_examples() {
        let rows = [(4, 6), (-2, 7), (4, -10), (7, 8), (0, -3)];
        let queries = [
            (0, 5, -2, 7),
            (1, 4, 4, 8),
            (1, 3, -3, 4),
            (3, 5, 0, 1),
            (2, 2, -4, 3),
            (0, 5, 8, 4),
            (1, 4, 4, 4),
            (1, 4, 4, 8),
        ];
        assert_eq!(
            solve(&rows, &queries),
            vec![
                (4, 0),
                (2, -2),
                (1, 7),
                (1, -3),
                (0, 0),
                (0, 0),
                (0, 0),
                (2, -2)
            ]
        );
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0, -2, 1)]), vec![(0, 0)]);
        assert_eq!(solve(&[(3, -7)], &[(0, 1, 3, 4)]), vec![(1, -7)]);
    }

    #[test]
    fn extreme_bounds_and_large_sums() {
        let (lo, hi) = (i32::MIN, i32::MAX);
        let rows = [(lo, hi), (hi, lo), (-1, hi), (hi - 1, lo), (lo, lo)];
        assert_eq!(
            solve(&rows, &[(0, 5, lo, hi), (0, 5, lo, -1), (0, 5, hi - 1, hi)]),
            vec![(4, -2), (2, -1), (1, i64::from(lo))]
        );
        let requests = [
            (0, 129, lo, hi),
            (1, 89, lo, 0),
            (11, 90, -1, hi),
            (7, 119, hi - 1, hi),
            (0, 120, lo, lo + 1),
        ]
        .repeat(5);
        for key in [lo, -1, 0, hi - 1, hi] {
            for w in [lo, hi] {
                let rows = [(key, w); 129];
                assert_eq!(solve(&rows, &requests), oracle(&rows, &requests));
            }
        }
    }

    #[test]
    fn repeated_and_sparse_thresholds() {
        let rows: Vec<_> = (0..203)
            .map(|i| ((i * 31) % 17 - 8, i * 103 - 9001))
            .collect();
        let mut queries = vec![(0, 0, 0, 0); 32768];
        for i in 0..80 {
            queries[32767 - i] = (7 + i % 33, 197 - i % 25, (i % 9) as i32 - 8, (i % 6) as i32);
        }
        assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
        let same = [(5, 186, -5, 1); 90];
        assert_eq!(solve(&rows, &same), oracle(&rows, &same));
    }

    #[test]
    fn reflected_ranges_at_high_positions() {
        // Exercise both sides of many consecutive splits, including a final
        // endpoint one past the largest valid record position.
        let mut rows = vec![(0, 0); 131072];
        let base = rows.len() - 1024;
        for (i, row) in rows[base..].iter_mut().enumerate() {
            let key = (i as i32 * 593 % 1024) - 512;
            *row = (key, if i % 3 == 0 { i32::MIN } else { i32::MAX });
        }
        let queries: Vec<_> = (0..512)
            .map(|i| {
                (
                    base + i % 71,
                    rows.len() - i % 53,
                    i as i32 - 512,
                    512 - i as i32,
                )
            })
            .collect();
        assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
        let scattered: Vec<_> = (0..32).map(|i| (i * 4096, i * 4096 + 40, -4, 9)).collect();
        assert_eq!(solve(&rows, &scattered), oracle(&rows, &scattered));
    }

    #[test]
    fn seeded_differential() {
        for seed in 1u64..=256 {
            let mut state = seed;
            let mut next = || {
                state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
                (state >> 32) as u32
            };
            let n = next() as usize % 171 + 1;
            let q = next() as usize % 107 + 8;
            let key = |v: u32| match seed % 5 {
                0 => (v % 5) as i32 - 2,
                1 => [i32::MIN, -1, 0, 1, i32::MAX][v as usize % 5],
                2 => (v % 199) as i32 - 80,
                _ => v as i32,
            };
            let mut rows: Vec<_> = (0..n).map(|_| (key(next()), next() as i32)).collect();
            if seed % 7 == 0 {
                rows.sort_unstable();
            }
            let mut queries = Vec::new();
            for i in 0..q {
                let l = next() as usize % (n + 1);
                let r = next() as usize % (n + 1);
                let (l, r) = match i % 4 {
                    0 => (0, n),
                    1 => (l.min(r) / 2, n - l.min(r) / 2),
                    _ => (l.min(r), l.max(r)),
                };
                let (mut lo, mut hi) = (key(next()), key(next()));
                if i % 5 != 0 && lo > hi {
                    std::mem::swap(&mut lo, &mut hi);
                }
                if i % 13 == 0 {
                    lo = i32::MIN;
                }
                if i % 17 == 0 {
                    hi = i32::MAX;
                }
                queries.push((l, r, lo, hi));
            }
            assert_eq!(
                solve(&rows, &queries),
                oracle(&rows, &queries),
                "seed {seed}"
            );
        }
    }
}
