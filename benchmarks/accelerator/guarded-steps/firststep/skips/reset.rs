//! Sparse scan for tables with a common reset transition. Use only after
//! the caller's prefix-overflow proof, just like the full table collector.
//! Returned visits preserve the weighted totals, not per-label frequencies.
//! Each omitted byte is charged once to an edge with identical effects.

type ResultRow = (usize, Vec<u32>);

/// A candidate common edge must dominate the first nine columns of row
/// zero when at most four byte labels are exceptional. Verify it against
/// every cell, including rows that the input sample never visits.
pub fn collect(
    data: &[u8],
    next: &[u16],
    weights: &[i64],
    width: usize,
) -> Option<(usize, Vec<u32>)> {
    if !(4096..=100_000_000).contains(&data.len())
        || !(256..=8 * 256).contains(&next.len())
        || next.len() % 256 != 0
        || width > 16
        || weights.len() != next.len() * width
    {
        return None;
    }
    let effect = |i: usize| &weights[i * width..(i + 1) * width];
    let same = |i: usize, j: usize| next[i] == next[j] && effect(i) == effect(j);
    let anchor = (0..5).find(|&i| (0..9).filter(|&j| same(i, j)).count() >= 5)?;
    let mut keys = Vec::with_capacity(4);
    for (i, &to) in next.iter().enumerate() {
        if to as usize >= next.len() || to % 256 != 0 {
            return None;
        }
        let key = (i % 256) as u8;
        if !same(i, anchor) && !keys.contains(&key) {
            if keys.len() == 4 {
                return None;
            }
            keys.push(key);
        }
    }
    // Pick an actual common column. The row-zero anchor itself could
    // belong to an exceptional column that differs only in another row.
    let common = (0..5).find(|k| !keys.contains(k))? as usize;
    if keys.is_empty() {
        let mut visits = vec![0; next.len()];
        visits[common] = data.len() as u32;
        return Some((next[common] as usize / 256, visits));
    }
    // This sample can only decline the optimization. The scan below is
    // exact even if all the remaining bytes turn out to be exceptional.
    let dense = data
        .chunks(data.len().div_ceil(8))
        .flat_map(|chunk| chunk.iter().take(32))
        .filter(|x| keys.contains(x))
        .count()
        > 32;
    if dense {
        return None;
    }
    Some(match keys.as_slice() {
        &[a] => run(data, next, common, [a]),
        &[a, b] => run(data, next, common, [a, b]),
        &[a, b, c] => run(data, next, common, [a, b, c]),
        &[a, b, c, d] => run(data, next, common, [a, b, c, d]),
        _ => return None,
    })
}

// Same lane test as sieve.rs, kept local for standalone builds. Seven-bit
// sums cannot carry into a neighbour, including adjacent 0 and 1 bytes.
fn zeroes(x: u64) -> u64 {
    const TOP: u64 = 0x8080_8080_8080_8080;
    !(((x & !TOP) + !TOP) | x) & TOP
}

fn run<const N: usize>(data: &[u8], next: &[u16], common: usize, keys: [u8; N]) -> ResultRow {
    let repeated = keys.map(|key| u64::from_le_bytes([key; 8]));
    let reset = next[common] as usize;
    let mut visits = vec![0u32; next.len()];
    let mut base = 0;
    let mut cursor = 0;
    let (words, tail) = data.as_chunks::<8>();
    let aligned = data.len() - tail.len();
    let mut skipped = aligned;
    for (i, word) in words.iter().enumerate() {
        let x = u64::from_le_bytes(*word);
        let mut hits = 0;
        for &needle in &repeated {
            hits |= zeroes(x ^ needle);
        }
        while hits != 0 {
            let lane = hits.trailing_zeros() as usize / 8;
            let pos = 8 * i + lane;
            // A nonempty gap resets exactly once for control flow. Adjacent
            // hits keep their predecessor even across a word boundary.
            if pos != cursor {
                base = reset;
            }
            let edge = base + word[lane] as usize;
            visits[edge] += 1;
            base = next[edge] as usize;
            skipped -= 1;
            cursor = pos + 1;
            hits &= hits - 1;
        }
    }
    if cursor != aligned {
        base = reset;
    }
    // Preserve a constant vector of increments, including nonzero ones,
    // by assigning the entire skipped count to the representative edge.
    visits[common] += skipped as u32;
    for &byte in tail {
        let edge = base + byte as usize;
        visits[edge] += 1;
        base = next[edge] as usize;
    }
    (base / 256, visits)
}

#[cfg(test)]
mod tests {
    use super::collect;

    fn check(data: &[u8], keys: &[u8], reset: usize, delta: [i64; 2]) {
        let mut next = vec![(reset * 256) as u16; 4 * 256];
        let mut weights = delta.repeat(next.len());
        for row in 0..4 {
            for &key in keys {
                // Column zero looks common in the first row only.
                if key == 0 && row == 0 {
                    continue;
                }
                let i = row * 256 + key as usize;
                next[i] = (((row + 1 + key as usize) % 4) * 256) as u16;
                weights[2 * i + 1] = 23 - i as i64;
            }
        }
        let mut want = vec![0u32; next.len()];
        let mut base = 0;
        for &x in data {
            let edge = base + x as usize;
            want[edge] += 1;
            base = next[edge] as usize;
        }
        let (end, got) = collect(data, &next, &weights, 2).unwrap();
        assert_eq!(end * 256, base);
        assert_eq!(got.iter().sum::<u32>() as usize, data.len());
        for col in 0..2 {
            let total = |counts: &[u32]| {
                counts
                    .iter()
                    .enumerate()
                    .map(|(i, &v)| i128::from(v) * i128::from(weights[2 * i + col]))
                    .sum::<i128>()
            };
            assert_eq!(total(&got), total(&want));
        }
        for i in 0..next.len() {
            if keys.contains(&(i as u8)) {
                assert_eq!(got[i], want[i]);
            }
        }
    }

    #[test]
    fn boundaries_and_gaps() {
        for keys in [&[97u8][..], &[254, 255], &[2, 3, 4], &[0, 1, 128, 255]] {
            for tail in 0..8 {
                let mut data = vec![46; 4096 + tail];
                for (j, pos) in [0, 1, 6, 7, 8, 9, 32, 34, 63, 64, 4094, 4095]
                    .into_iter()
                    .enumerate()
                {
                    data[pos] = keys[j % keys.len()];
                }
                check(&data, keys, 0, [0, 0]);
                check(&data, keys, 3, [4, -7]);
                data[4094..].fill(keys[0]);
                check(&data, keys, 2, [0, 1]);
                data[4095..].fill(46);
                check(&data, keys, 1, [0, 0]);
            }
        }
    }

    #[test]
    fn changing_density_and_rejections() {
        let mut data = vec![33; 8192];
        check(&data, &[], 2, [-2, 4]);
        data[7300..].fill(0);
        check(&data, &[0, 1], 3, [0, 0]);
        let next = vec![0; 512];
        let mut weights = vec![0; 512];
        weights[256] = 1;
        assert!(collect(&vec![0; 8192], &next, &weights, 1).is_none());
        weights[257..261].fill(1);
        assert!(collect(&data, &next, &weights, 1).is_none());
        assert!(collect(&data, &next, &weights, 2).is_none());
        assert!(collect(&data, &[1; 512], &[], 0).is_none());
    }
}
