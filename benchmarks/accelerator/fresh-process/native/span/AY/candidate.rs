const BLOCK: usize = 16;
type Bounds = (i32, i32);

#[inline]
fn merge(a: Bounds, b: Bounds) -> Bounds {
    (a.0.min(b.0), a.1.max(b.1))
}

#[inline]
fn bounds(block: &[i32]) -> Bounds {
    block
        .iter()
        .fold((i32::MAX, i32::MIN), |acc, &x| merge(acc, (x, x)))
}

fn scan(window: &[i32]) -> (i32, i32, i64) {
    let mut result = (i32::MAX, i32::MIN, 0_i64);
    for &x in window {
        result.0 = result.0.min(x);
        result.1 = result.1.max(x);
        result.2 += i64::from(x);
    }
    result
}

pub fn solve(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
    // Only long queries need an index. Count the visits beyond their two ends.
    let (mut start, mut end, mut longest) = (values.len(), 0, 0);
    let mut interior = 0_u64;
    for &(l, r) in requests {
        if r - l > 2 * BLOCK {
            start = start.min(l);
            end = end.max(r);
            longest = longest.max(r - l);
            interior += (r - l - 2 * BLOCK) as u64;
        }
    }
    if longest == 0 || interior <= (2 * (end - start)) as u64 {
        return requests.iter().map(|&(l, r)| scan(&values[l..r])).collect();
    }

    let region = &values[start..end];
    let mut prefix = Vec::with_capacity(region.len() + 1);
    let mut sum = 0_i64;
    prefix.push(sum);
    for &x in region {
        sum += i64::from(x);
        prefix.push(sum);
    }

    // Each level doubles the number of full blocks in a summary.
    let mut table: Vec<Vec<Bounds>> = vec![region.chunks_exact(BLOCK).map(bounds).collect()];
    let mut span = 1;
    while 2 * span <= longest / BLOCK {
        let prev = table.last().unwrap();
        let next = prev
            .iter()
            .zip(&prev[span..])
            .map(|(&a, &b)| merge(a, b))
            .collect();
        table.push(next);
        span *= 2;
    }

    requests
        .iter()
        .map(|&(l, r)| {
            let window = &values[l..r];
            if window.len() <= 2 * BLOCK {
                return scan(window);
            }

            let left = l - start;
            let right = r - start;
            let i = left.div_ceil(BLOCK);
            let j = right / BLOCK;
            // At least one whole block fits. Only extrema tolerate overlap.
            let k = (j - i).ilog2() as usize;
            let row = &table[k];
            let middle = merge(row[i], row[j - (1 << k)]);
            let edges = merge(
                bounds(&window[..BLOCK]),
                bounds(&window[window.len() - BLOCK..]),
            );
            let (lo, hi) = merge(middle, edges);
            (lo, hi, prefix[right] - prefix[left])
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(values: &[i32], requests: &[(usize, usize)]) -> Vec<(i32, i32, i64)> {
        requests
            .iter()
            .map(|&(l, r)| {
                let s = &values[l..r];
                let lo = s.iter().copied().min().unwrap_or(i32::MAX);
                let hi = s.iter().copied().max().unwrap_or(i32::MIN);
                let sum = s.iter().map(|&x| i64::from(x)).sum();
                (lo, hi, sum)
            })
            .collect()
    }

    #[test]
    fn hand_examples() {
        let empty = (i32::MAX, i32::MIN, 0);
        assert!(solve(&[], &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0)]), vec![empty]);
        let values = [i32::MAX, -2, -2, 9, i32::MIN];
        let requests = [(1, 4), (0, 5), (4, 5), (5, 5), (1, 4)];
        assert_eq!(
            solve(&values, &requests),
            vec![
                (-2, 9, 5),
                (i32::MIN, i32::MAX, 4),
                (i32::MIN, i32::MIN, -2147483648),
                empty,
                (-2, 9, 5),
            ]
        );
    }

    #[test]
    fn all_alignments_with_short_queries_outside_the_index() {
        let values: Vec<i32> = (0..183).map(|i| (i * 73) % 127 - 63).collect();
        let mut requests = vec![(0, 0), (0, 4), (182, 183)];
        for l in 7..=174 {
            for r in l..=174 {
                requests.push((l, r));
            }
        }
        assert_eq!(solve(&values, &requests), oracle(&values, &requests));
    }

    #[test]
    fn maximum_length_and_wide_sums() {
        let n = 131_072;
        for x in [i32::MIN, i32::MAX] {
            let values = vec![x; n];
            let expected = (x, x, i64::from(x) * n as i64);
            assert_eq!(solve(&values, &[(0, n); 4]), vec![expected; 4]);
        }
    }

    #[test]
    fn seeded_differential() {
        for seed in 0..256_u32 {
            let mut state = seed;
            let mut draw = || {
                state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                state
            };
            let n = (draw() % 257) as usize;
            let q = (draw() % 65) as usize;
            let values: Vec<i32> = (0..n)
                .map(|_| match draw() % 17 {
                    0 => i32::MIN,
                    1 => i32::MAX,
                    2..=5 => 0,
                    _ => draw() as i32,
                })
                .collect();
            let requests: Vec<_> = (0..q)
                .map(|_| {
                    let a = draw() as usize % (n + 1);
                    let b = draw() as usize % (n + 1);
                    (a.min(b), a.max(b))
                })
                .collect();
            assert_eq!(
                solve(&values, &requests),
                oracle(&values, &requests),
                "seed {seed}"
            );
        }
    }
}
