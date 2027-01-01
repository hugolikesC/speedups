//! Collapse gaps between rare byte labels in a checked transition table.
//! Use after the original prefix-overflow proof. Visits are equivalent for
//! the weighted totals and exact for exceptional labels, not raw byte counts.

/// In each row every common label must have the same successor AND the
/// same entire vector of increments. Both may differ between rows.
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
        || next
            .iter()
            .any(|&to| to % 256 != 0 || to as usize >= next.len())
    {
        return None;
    }
    let rows = (0..next.len()).step_by(256);
    let effect = |i: usize| &weights[i * width..(i + 1) * width];
    let same = |a: usize, b: usize| {
        rows.clone()
            .all(|r| next[r + a] == next[r + b] && effect(r + a) == effect(r + b))
    };
    // With <=4 exceptions some common label is in the first five and
    // at least five of the first nine are common. Verify all 256 columns.
    let key = (0..5).find(|&a| (0..9).filter(|&b| same(a, b)).count() >= 5)?;
    let mut rare = Vec::with_capacity(4);
    for b in 0..256 {
        if !same(key, b) {
            if rare.len() == 4 {
                return None;
            }
            rare.push(b as u8);
        }
    }
    // Sampling selects a strategy only. The retained scan handles arbitrary
    // clustering, with no list of positions and no allocation per gap.
    if data
        .chunks(data.len().div_ceil(8))
        .flat_map(|s| s.iter().take(32))
        .filter(|x| rare.contains(x))
        .count()
        > 32
    {
        return None;
    }

    let mut visits = vec![0u32; next.len()];
    let mut base = 0;
    let mut cursor = 0;
    // Common self-loops need just one addition. Only build routes if a
    // common transition changes rows. A route has at most eight entries.
    let routes: Vec<_> = if rows.clone().all(|r| next[r + key] as usize == r) {
        vec![]
    } else {
        rows.map(|r| Route::new(r, key, next)).collect()
    };
    let gap = |base: usize, n: usize, counts: &mut [u32]| {
        if routes.is_empty() {
            counts[base + key] += n as u32;
            base
        } else {
            routes[base / 256].charge(n, counts)
        }
    };
    let hit = |pos: usize, byte: u8| {
        if pos != cursor {
            base = gap(base, pos - cursor, &mut visits);
        }
        let edge = base + byte as usize;
        visits[edge] += 1;
        base = next[edge] as usize;
        cursor = pos + 1;
    };
    match rare.as_slice() {
        &[] => (),
        &[a] => scan(data, [a], hit),
        &[a, b] => scan(data, [a, b], hit),
        &[a, b, c] => scan(data, [a, b, c], hit),
        &[a, b, c, d] => scan(data, [a, b, c, d], hit),
        _ => return None,
    }
    if cursor < data.len() {
        base = gap(base, data.len() - cursor, &mut visits);
    }
    Some((base / 256, visits))
}

// A deterministic walk consists of a simple prefix followed by a cycle.
// Store representative edge indices so each increment goes to its own row.
struct Route {
    edges: [u16; 8],
    prefix: usize,
    size: usize,
}

impl Route {
    fn new(base: usize, key: usize, next: &[u16]) -> Self {
        let mut edges = [0; 8];
        let mut size = 0;
        let mut edge = (base + key) as u16;
        loop {
            if let Some(prefix) = edges[..size].iter().position(|&e| e == edge) {
                return Self {
                    edges,
                    prefix,
                    size,
                };
            }
            edges[size] = edge;
            size += 1;
            edge = next[edge as usize] + key as u16;
        }
    }

    fn charge(&self, n: usize, counts: &mut [u32]) -> usize {
        for &edge in &self.edges[..n.min(self.prefix)] {
            counts[edge as usize] += 1;
        }
        if n < self.prefix {
            return self.edges[n] as usize / 256 * 256;
        }
        let length = self.size - self.prefix;
        let rounds = (n - self.prefix) / length;
        let stop = self.prefix + (n - self.prefix) % length;
        for j in self.prefix..self.size {
            counts[self.edges[j] as usize] += rounds as u32 + u32::from(j < stop);
        }
        self.edges[stop] as usize / 256 * 256
    }
}

fn scan<const N: usize>(data: &[u8], keys: [u8; N], mut hit: impl FnMut(usize, u8)) {
    const HIGH: u64 = 0x8080_8080_8080_8080;
    let needles = keys.map(|x| u64::from_le_bytes([x; 8]));
    let (words, tail) = data.as_chunks::<8>();
    for (i, word) in words.iter().enumerate() {
        let x = u64::from_le_bytes(*word);
        let mut mask = 0;
        for &needle in &needles {
            // Only equal lanes have zero difference. Seven-bit addition
            // cannot carry across a byte boundary.
            let d = x ^ needle;
            mask |= !(((d & !HIGH) + !HIGH) | d) & HIGH;
        }
        while mask != 0 {
            let lane = mask.trailing_zeros() as usize / 8;
            hit(8 * i + lane, word[lane]);
            mask &= mask - 1;
        }
    }
    for (j, &x) in tail.iter().enumerate() {
        if keys.contains(&x) {
            hit(8 * words.len() + j, x);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::collect;

    fn compare(data: &[u8], common: [u16; 8], rare: &[u8]) {
        let mut next = Vec::new();
        let mut weights = Vec::new();
        for (r, to) in common.into_iter().enumerate() {
            for byte in 0u8..=255 {
                let mut dest = to;
                let mut delta = 37 * r as i64 - 81;
                // Some letters are exceptional only on later rows or
                // only in the second component of their increment.
                if rare.contains(&byte) && (r != 0 || byte != 0) {
                    if byte == 0 {
                        delta += 13;
                    } else {
                        dest = (r as u16 + u16::from(byte)) % 8;
                        delta -= 257;
                    }
                }
                next.push(dest * 256);
                weights.extend([r as i64, delta]);
            }
        }
        let mut base = 0;
        let mut want = vec![0u32; next.len()];
        for &x in data {
            let edge = base + x as usize;
            want[edge] += 1;
            base = next[edge] as usize;
        }
        let (end, got) = collect(data, &next, &weights, 2).unwrap();
        assert_eq!(end, base / 256);
        assert_eq!(got.iter().sum::<u32>() as usize, data.len());
        for row in 0..8 {
            let range = row * 256..(row + 1) * 256;
            assert_eq!(
                got[range.clone()].iter().sum::<u32>(),
                want[range].iter().sum::<u32>()
            );
            for &key in rare {
                let edge = row * 256 + key as usize;
                assert_eq!(got[edge], want[edge]);
            }
        }
        for k in 0..2 {
            let sum = |hist: &[u32]| {
                hist.iter()
                    .enumerate()
                    .map(|(i, &c)| i128::from(c) * i128::from(weights[i * 2 + k]))
                    .sum::<i128>()
            };
            assert_eq!(sum(&got), sum(&want));
        }
    }

    #[test]
    fn boundaries_and_orbits() {
        for rows in [
            [0, 1, 2, 3, 4, 5, 6, 7],
            [1, 2, 3, 4, 5, 6, 7, 0],
            [1, 2, 3, 4, 5, 6, 7, 7],
            [1, 2, 3, 4, 5, 6, 7, 4],
            [1, 2, 2, 5, 3, 4, 7, 6],
        ] {
            compare(&[255; 4099], rows, &[]);
            for keys in [&[1u8][..], &[80, 81], &[0, 1, 255], &[0, 1, 2, 3]] {
                for tail in 0..8 {
                    let mut data = vec![12; 4096 + tail];
                    for (i, j) in [
                        0, 1, 6, 7, 8, 9, 11, 16, 32, 57, 58, 120, 511, 512, 1025, 4094,
                    ]
                    .into_iter()
                    .enumerate()
                    {
                        data[j] = keys[i % keys.len()];
                    }
                    compare(&data, rows, keys);
                    data[4095..].fill(keys[0]);
                    compare(&data, rows, keys);
                }
            }
        }
    }

    #[test]
    fn density_changes_and_invalid_tables() {
        let mut data = vec![0; 8192];
        data[7312..].fill(1);
        compare(&data, [2, 3, 4, 5, 6, 7, 0, 1], &[1]);
        let mut next = vec![0; 512];
        next[256] = 256;
        assert!(collect(&data, &next, &[], 0).is_none());
        next[257..261].fill(256);
        assert!(collect(&[99; 4096], &next, &[], 0).is_none());
        assert!(collect(&data, &[0; 512], &[1; 513], 1).is_none());
        assert!(collect(&data, &[512; 512], &[], 0).is_none());
        assert!(collect(&data, &[1; 512], &[], 0).is_none());
    }
}
