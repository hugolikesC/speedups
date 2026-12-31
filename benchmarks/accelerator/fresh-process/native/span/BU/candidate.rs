#[inline]
fn stats(mut window: &[i32]) -> (i32, i32, i64) {
    const LANES: usize = 8;
    let (mut low, mut high, mut sum) = (i32::MAX, i32::MIN, 0_i64);

    if window.len() >= 2 * LANES {
        let mut lows = [low; LANES];
        let mut highs = [high; LANES];
        let mut sums = [sum; LANES];
        let mut blocks = window.chunks_exact(LANES);
        for block in &mut blocks {
            for lane in 0..LANES {
                let x = block[lane];
                lows[lane] = lows[lane].min(x);
                highs[lane] = highs[lane].max(x);
                // Every partial sum has magnitude at most 2^48.
                sums[lane] = sums[lane].wrapping_add(i64::from(x));
            }
        }
        for lane in 0..LANES {
            low = low.min(lows[lane]);
            high = high.max(highs[lane]);
            sum = sum.wrapping_add(sums[lane]);
        }
        window = blocks.remainder();
    }

    for &x in window {
        low = low.min(x);
        high = high.max(x);
        sum = sum.wrapping_add(i64::from(x));
    }
    (low, high, sum)
}

pub fn solve(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
    requests
        .iter()
        .map(|&(l, r)| stats(&values[l..r]))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn reference(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
        requests
            .iter()
            .map(|&(l, r)| {
                let slice = &values[l..r];
                (
                    slice.iter().min().copied().unwrap_or(i32::MAX),
                    slice.iter().max().copied().unwrap_or(i32::MIN),
                    slice.iter().map(|&x| i64::from(x)).sum(),
                )
            })
            .collect()
    }

    #[test]
    fn ordered_examples() {
        assert!(solve(&[], &[]).is_empty());
        let empty = (i32::MAX, i32::MIN, 0);
        assert_eq!(solve(&[], &[(0, 0)]), vec![empty]);
        let data = [-9, 4, 3, 13, -6, 4];
        let requests = [(1, 4), (2, 2), (4, 5), (0, 6), (1, 4), (6, 6)];
        assert_eq!(
            solve(&data, &requests),
            vec![
                (3, 13, 20),
                empty,
                (-6, -6, -6),
                (-9, 13, 9),
                (3, 13, 20),
                empty
            ]
        );
    }

    #[test]
    fn wide_sums() {
        let n = 131072;
        for x in [i32::MIN, i32::MAX] {
            let values = vec![x; n];
            assert_eq!(
                solve(&values, &[(0, n)]),
                vec![(x, x, i64::from(x) * n as i64)]
            );
        }
    }

    #[test]
    fn every_alignment_and_tail() {
        let mut data = [0; 49];
        for (i, v) in data.iter_mut().enumerate() {
            *v = match i % 17 {
                0 => i32::MIN,
                16 => i32::MAX,
                _ => i as i32 - 20,
            };
        }
        let requests: Vec<_> = (0..=data.len())
            .flat_map(|l| (l..=data.len()).map(move |r| (l, r)))
            .collect();
        assert_eq!(solve(&data, &requests), reference(&data, &requests));
    }

    #[test]
    fn seeded_cases() {
        for seed in 1..=256_u32 {
            let mut state = seed;
            let mut next = || {
                state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                state
            };
            let n = (next() >> 16) as usize % 193;
            let data: Vec<i32> = (0..n).map(|_| next() as i32).collect();
            let mut requests = vec![(0, n), (n, n), (0, 0)];
            for _ in 0..32 {
                let a = next() as usize % (n + 1);
                let b = next() as usize % (n + 1);
                requests.push((a.min(b), a.max(b)));
            }
            assert_eq!(
                solve(&data, &requests),
                reference(&data, &requests),
                "seed {seed}"
            );
        }
    }
}
