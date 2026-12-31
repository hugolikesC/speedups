// An offline weighted wavelet matrix over the bands between requested cuts.

fn scan(rows: &[(i32, i32)], lo: i32, hi: i32) -> (u32, i64) {
    let mut count = 0;
    let mut sum = 0;
    for &(key, weight) in rows {
        let keep = (key >= lo) & (key < hi);
        count += u32::from(keep);
        sum += if keep { i64::from(weight) } else { 0 };
    }
    (count, sum)
}

struct Probe {
    left: usize,
    right: usize,
    cut: u32,
    count: u32,
    sum: i64,
}

impl Probe {
    // Accumulate the counts and weights strictly below one cut.
    fn advance(&mut self, bit: u32, zeros: usize, prefix: &[(usize, i64)]) {
        if self.cut == 0 || self.left == self.right {
            return;
        }
        let (a, wa) = prefix[self.left];
        let (b, wb) = prefix[self.right];
        if self.cut & bit == 0 {
            self.left = a;
            self.right = b;
        } else {
            self.cut -= bit;
            self.count += (b - a) as u32;
            self.sum += wb - wa;
            self.left += zeros - a;
            self.right += zeros - b;
        }
    }
}

pub fn solve(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
    let mut answers = vec![(0, 0); requests.len()];
    let mut todo = Vec::new();
    let (mut base, mut end, mut visits) = (rows.len(), 0, 0u64);
    for (id, &(l, r, lo, hi)) in requests.iter().enumerate() {
        if l == r || lo >= hi {
            continue;
        }
        if r - l <= 16 {
            answers[id] = scan(&rows[l..r], lo, hi);
        } else {
            todo.push(id);
            base = base.min(l);
            end = end.max(r);
            visits += (r - l) as u64;
        }
    }
    if todo.is_empty() {
        return answers;
    }
    // Avoid matrix setup when a few passes cover all requested windows.
    if visits <= 12 * (end - base) as u64 {
        for id in todo {
            let (l, r, lo, hi) = requests[id];
            answers[id] = scan(&rows[l..r], lo, hi);
        }
        return answers;
    }

    let rows = &rows[base..end];
    let mut prefix = vec![(0usize, 0i64); rows.len() + 1];
    let (mut min, mut max) = (i32::MAX, i32::MIN);
    let mut total = 0i64;
    for (&(key, weight), slot) in rows.iter().zip(&mut prefix[1..]) {
        min = min.min(key);
        max = max.max(key);
        total += i64::from(weight);
        slot.1 = total;
    }

    let mut endpoints = Vec::with_capacity(2 * todo.len());
    let mut probes = Vec::with_capacity(2 * todo.len());
    let mut ids = Vec::with_capacity(todo.len());
    for id in todo {
        let (l, r, lo, hi) = requests[id];
        if hi <= min || lo > max {
            continue;
        }
        if lo <= min && hi > max {
            answers[id] = ((r - l) as u32, prefix[r - base].1 - prefix[l - base].1);
            continue;
        }
        ids.push(id);
        // No legal exclusive upper bound exceeds i32::MAX.
        for cut in [lo.max(min), hi.min(max.saturating_add(1))] {
            endpoints.push((cut, probes.len()));
            probes.push(Probe {
                left: l - base,
                right: r - base,
                cut: 0,
                count: 0,
                sum: 0,
            });
        }
    }
    if ids.is_empty() {
        return answers;
    }

    run_matrix(rows, endpoints, &mut probes, &mut prefix);
    for (id, pair) in ids.into_iter().zip(probes.chunks_exact(2)) {
        answers[id] = (pair[1].count - pair[0].count, pair[1].sum - pair[0].sum);
    }
    answers
}

fn run_matrix(
    rows: &[(i32, i32)],
    mut endpoints: Vec<(i32, usize)>,
    probes: &mut [Probe],
    prefix: &mut [(usize, i64)],
) {
    let (first, last) = endpoints
        .iter()
        .fold((i32::MAX, i32::MIN), |(a, b), &(k, _)| (a.min(k), b.max(k)));
    // The two outside regions are never selected. Both share the last code.
    let outside;
    let span = (i64::from(last) - i64::from(first)) as usize;
    let mut lookup = Vec::new();
    let mut cuts = Vec::new();
    if span <= rows.len() {
        // Mark distinct cuts, then sum the marks to get zero-based codes.
        lookup.resize(span + 1, 0u32);
        for &(key, _) in &endpoints {
            lookup[(key - first) as usize] = 1;
        }
        lookup[0] = 0;
        for i in 1..=span {
            lookup[i] += lookup[i - 1];
        }
        for (key, i) in endpoints {
            probes[i].cut = lookup[(key - first) as usize];
        }
        outside = lookup[span];
    } else {
        endpoints.sort_unstable_by_key(|p| p.0);
        for (key, i) in endpoints {
            if cuts.last() != Some(&key) {
                cuts.push(key);
            }
            probes[i].cut = (cuts.len() - 1) as u32;
        }
        outside = (cuts.len() - 1) as u32;
    }
    // Each remaining request has two distinct cuts, so outside is positive.
    let mut bit = 1u32 << (31 - outside.leading_zeros());
    let mut zeros = 0;
    let mut current = Vec::with_capacity(rows.len());
    for &(key, weight) in rows {
        let rank = if key < first || key >= last {
            outside
        } else if !lookup.is_empty() {
            lookup[(key - first) as usize]
        } else {
            (cuts.partition_point(|&cut| cut <= key) - 1) as u32
        };
        current.push((rank, weight));
        zeros += usize::from(rank & bit == 0);
    }

    // Consume a level immediately. Count next-level zeros while scattering
    // this level so both stable output buckets have known starting offsets.
    let mut next = vec![(0, 0); current.len()];
    while bit != 0 {
        let (mut z, mut w, mut next_zeros) = (0usize, 0i64, 0usize);
        for (i, (&row, slot)) in current.iter().zip(&mut prefix[1..]).enumerate() {
            let left = row.0 & bit == 0;
            if bit != 1 {
                let dest = if left { z } else { zeros + i - z };
                next[dest] = row;
                next_zeros += usize::from(row.0 & (bit >> 1) == 0);
            }
            z += usize::from(left);
            w += if left { i64::from(row.1) } else { 0 };
            *slot = (z, w);
        }
        for q in probes.iter_mut() {
            q.advance(bit, zeros, prefix);
        }
        std::mem::swap(&mut current, &mut next);
        zeros = next_zeros;
        bit >>= 1;
    }
}

#[cfg(test)]
mod tests {
    use super::solve;

    type Request = (usize, usize, i32, i32);

    fn oracle(rows: &[(i32, i32)], requests: &[Request]) -> Vec<(u32, i64)> {
        requests
            .iter()
            .map(|&(l, r, lo, hi)| {
                let mut result = (0u32, 0i64);
                for &(k, w) in &rows[l..r] {
                    if (lo..hi).contains(&k) {
                        result.0 += 1;
                        result.1 += i64::from(w);
                    }
                }
                result
            })
            .collect()
    }

    #[test]
    fn half_open_ranges() {
        let rows = [(-2, 7), (3, -5), (-2, 9), (1, 2), (i32::MAX, 100)];
        let requests = [
            (0, 5, -2, 3),
            (1, 4, -2, 4),
            (2, 5, 3, i32::MAX),
            (0, 5, 1, 4),
            (0, 2, 3, 3),
            (3, 3, -1, 2),
            (0, 5, 4, 3),
        ];
        assert_eq!(
            solve(&rows, &requests),
            [(3, 18), (3, 6), (0, 0), (2, -3), (0, 0), (0, 0), (0, 0)]
        );
        assert_eq!(solve(&[], &[(0, 0, -1, 1)]), [(0, 0)]);
        assert!(solve(&rows, &[]).is_empty());
    }

    #[test]
    fn constant_rows_and_wide_sums() {
        let rows = [(7, i32::MAX); 96];
        let requests = [(0, 96, 7, 8); 20];
        assert_eq!(
            solve(&rows, &requests),
            [(96, 96 * i64::from(i32::MAX)); 20]
        );
        assert_eq!(solve(&rows, &[(0, 96, 6, 7); 20]), [(0, 0); 20]);
        assert_eq!(
            solve(&[(i32::MAX, 5); 96], &[(0, 96, i32::MIN, i32::MAX); 20]),
            [(0, 0); 20]
        );
        assert_eq!(
            solve(&[(0, i32::MIN); 96], &[(0, 96, -1, 1)]),
            [(96, 96 * i64::from(i32::MIN))]
        );
    }

    #[test]
    fn sparse_signed_keys_with_trimmed_positions() {
        let keys = [i32::MIN, i32::MIN + 1, -9, 0, 42, i32::MAX - 1, i32::MAX];
        let rows: Vec<_> = (0..125)
            .map(|i| {
                (
                    keys[i % keys.len()],
                    if i % 3 == 0 { i32::MAX } else { i32::MIN },
                )
            })
            .collect();
        let mut requests = Vec::new();
        for (i, &lo) in keys.iter().enumerate() {
            for (j, &hi) in keys.iter().enumerate() {
                requests.push((3 + i, 120 - j, lo, hi));
            }
        }
        requests.extend([(1, 2, i32::MIN, 0), (2, 100, 0, 1), (0, 125, 2, -1)]);
        assert_eq!(solve(&rows, &requests), oracle(&rows, &requests));
    }

    #[test]
    fn adjacent_band_counts_and_both_outside_regions() {
        let rows: Vec<_> = (-12..136).map(|k| (k, k - 42)).collect();
        for size in [2, 3, 4, 7, 8, 9, 15, 16, 17, 31, 32, 33, 64, 65, 128, 129] {
            let requests: Vec<_> = (0..156)
                .map(|j| (j % 6, 148 - j % 7, 0, 1 + (j as i32 % (size - 1))))
                .collect();
            assert_eq!(
                solve(&rows, &requests),
                oracle(&rows, &requests),
                "cuts {size}"
            );
        }
    }

    #[test]
    fn scan_and_lookup_boundaries() {
        // Canceling weights must still contribute two rows.
        for n in [16, 17, 24] {
            for span in [n as i32, n as i32 + 1] {
                let first = i32::MAX - span;
                let rows: Vec<_> = [(first - 1, 1), (first, -7), (first + 1, 7), (i32::MAX, 5)]
                    .into_iter()
                    .cycle()
                    .take(n)
                    .collect();
                for copies in [12, 13] {
                    let requests = vec![(0, n, first, i32::MAX); copies];
                    assert_eq!(solve(&rows, &requests), oracle(&rows, &requests));
                }
            }
        }
    }

    #[test]
    fn differential_256_seeds() {
        for seed in 1..=256u64 {
            let mut state = seed;
            let mut next = || {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                (state >> 32) as u32
            };
            let key = |bits: u32| match seed % 4 {
                0 => (bits % 23) as i32 - 11,
                1 => bits as i32,
                2 => i32::MIN + (bits % 12) as i32,
                _ => [i32::MIN, -1, 0, 0, 19, i32::MAX - 1, i32::MAX][bits as usize % 7],
            };
            let n = next() as usize % 161;
            let rows: Vec<_> = (0..n).map(|_| (key(next()), next() as i32)).collect();
            let mut requests = Vec::new();
            for j in 0..96 {
                let (a, b) = (next() as usize, next() as usize);
                let (x, y) = (key(next()), key(next()));
                if j % 2 == 0 {
                    let width = n / 4 + 1;
                    requests.push((a % width, n - b % width, x.min(y), x.max(y)));
                } else {
                    let (l, r) = (a % (n + 1), b % (n + 1));
                    requests.push((l.min(r), l.max(r), x, y));
                }
            }
            assert_eq!(
                solve(&rows, &requests),
                oracle(&rows, &requests),
                "seed {seed}"
            );
        }
    }
}
