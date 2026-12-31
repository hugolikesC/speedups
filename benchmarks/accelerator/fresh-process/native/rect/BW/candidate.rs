/// Count matching rows and sum their weights in each half-open window.
pub fn solve(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
    requests
        .iter()
        .map(|&(left, right, lo, hi)| {
            if left == right || lo >= hi {
                return (0, 0);
            }

            // Unsigned offsets from lo compare correctly across the sign boundary.
            let width = hi.wrapping_sub(lo) as u32;
            let mut count = 0u32;
            let mut sum = 0i64;
            for &(key, weight) in &rows[left..right] {
                let hit = (key.wrapping_sub(lo) as u32) < width;
                count += hit as u32;
                sum += i64::from(weight & -(hit as i32));
            }
            (count, sum)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::solve;

    fn oracle(rows: &[(i32, i32)], requests: &[(usize, usize, i32, i32)]) -> Vec<(u32, i64)> {
        let mut answers = Vec::new();
        for &(left, right, lo, hi) in requests {
            let mut answer = (0, 0);
            for (i, &(key, weight)) in rows.iter().enumerate() {
                if left <= i && i < right && lo <= key && key < hi {
                    answer.0 += 1;
                    answer.1 += i64::from(weight);
                }
            }
            answers.push(answer);
        }
        answers
    }

    #[test]
    fn hand_examples() {
        let min = i32::MIN;
        let max = i32::MAX;
        let rows = [
            (min, max),
            (-1, min),
            (0, 1),
            (0, max),
            (max - 1, -7),
            (max, 19),
        ];
        let queries = [
            (0, 6, min, max),
            (0, 4, -1, 1),
            (2, 4, 0, 1),
            (0, 2, min, 0),
            (5, 6, max - 1, max),
            (4, 5, max - 1, max),
            (1, 5, 1, -1),
            (0, 6, min, min),
            (6, 6, min, max),
            (2, 4, 0, 1),
        ];
        assert_eq!(
            solve(&rows, &queries),
            vec![
                (5, 2_147_483_640),
                (3, 0),
                (2, 2_147_483_648),
                (2, -1),
                (0, 0),
                (1, -7),
                (0, 0),
                (0, 0),
                (0, 0),
                (2, 2_147_483_648),
            ]
        );
        assert!(solve(&rows, &[]).is_empty());
        assert_eq!(solve(&[], &[(0, 0, min, max)]), vec![(0, 0)]);
    }

    #[test]
    fn endpoint_grid() {
        let keys = [i32::MIN, i32::MIN + 1, -1, 0, 1, i32::MAX - 1, i32::MAX];
        let rows = keys.map(|key| (key, key));
        let mut queries = Vec::new();
        for left in 0..=rows.len() {
            for right in left..=rows.len() {
                for lo in keys {
                    for hi in keys {
                        queries.push((left, right, lo, hi));
                    }
                }
            }
        }
        assert_eq!(solve(&rows, &queries), oracle(&rows, &queries));
    }

    #[test]
    fn wide_sums_and_repeated_queries() {
        for weight in [i32::MIN, i32::MAX] {
            let rows = vec![(0, weight); 131072];
            assert_eq!(
                solve(&rows, &[(0, rows.len(), 0, 1)]),
                vec![(131072, 131072 * i64::from(weight))]
            );
        }
        let queries = vec![(0, 1, -1, 1); 32768];
        assert_eq!(solve(&[(0, -2)], &queries), vec![(1, -2); queries.len()]);
    }

    fn draw(state: &mut u64) -> u32 {
        *state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
        (*state >> 32) as u32
    }

    fn value(state: &mut u64) -> i32 {
        let x = draw(state);
        match x % 16 {
            0 => i32::MIN,
            1 => i32::MAX,
            2..=7 => ((x >> 4) % 9) as i32 - 4,
            _ => x as i32,
        }
    }

    #[test]
    fn seeded_differential() {
        for seed in 1..=256u64 {
            let mut state = seed;
            let n = draw(&mut state) as usize % 65;
            let rows: Vec<_> = (0..n)
                .map(|_| (value(&mut state), value(&mut state)))
                .collect();
            let mut queries = Vec::new();
            for _ in 0..32 {
                let a = draw(&mut state) as usize % (n + 1);
                let b = draw(&mut state) as usize % (n + 1);
                queries.push((a.min(b), a.max(b), value(&mut state), value(&mut state)));
            }
            assert_eq!(
                solve(&rows, &queries),
                oracle(&rows, &queries),
                "seed {seed}"
            );
        }
    }
}
