/// Prove exactly `blocks` additional copies of one nonempty byte sequence.
///
/// Include this function in the polynomial proof module. The caller supplies
/// a validated scan step, verifies that the unread input consists of the
/// requested copies, and supplies six state vectors, oldest first. Only the
/// last vector must be the actual state. Earlier vectors suggest a polynomial.
///
/// For every copy index t in 0..blocks, symbolic execution of one motif must
/// map P(t) to P(t+1). Every byte is a fixed input at its own phase. The
/// checked arithmetic and path guards must hold for the entire domain, so
/// induction from the checked P(0) proves the endpoint. Never return a prefix.
pub fn bytes(rule: &Rule, samples: &[Vec<i64>], motif: &[u8], blocks: usize) -> Option<Vec<i64>> {
    let (input, fields) = rule.params.split_last()?;
    let width = fields.len();
    if !(1..=16).contains(&width)
        || samples.len() != 6
        || samples.iter().any(|s| s.len() != width)
        || motif.is_empty()
        || motif.len() > VISITS / width
        || blocks == 0
        || blocks.checked_mul(motif.len()).is_none()
    {
        return None;
    }
    let (Stmt::Return(output), body) = rule.body.split_last()? else {
        return None;
    };
    if output.len() != width {
        return None;
    }

    let mut proof = Proof {
        blocks,
        end: weights(blocks - 1),
        budget: VISITS,
    };
    let mut start = [Poly::ZERO; 16];
    for (i, slot) in start[..width].iter_mut().enumerate() {
        *slot = proof.integer(Poly::fit(samples, i)?)?;
        if slot.0[0] != i128::from(samples[5][i]) || proof.blocks != blocks {
            return None;
        }
    }

    let mut state = start;
    let mut env = Locals::with_capacity(width + 8);
    for &byte in motif {
        env.clear();
        env.extend(
            fields
                .iter()
                .map(String::as_str)
                .zip(state[..width].iter().copied()),
        );
        env.push((input.as_str(), Poly::scalar(i128::from(byte))));
        proof.suite(body, &mut env)?;
        // The environment owns copies, so all outputs see the same snapshot.
        for (slot, term) in state.iter_mut().zip(output) {
            *slot = proof.value(term, &env)?;
        }
        if proof.blocks != blocks {
            return None;
        }
    }
    for i in 0..width {
        if state[i] != start[i].shifted()? {
            return None;
        }
    }
    // The state after the motif already represents P(t+1).
    state[..width]
        .iter()
        .map(|p| i64::try_from(p.at(&proof.end)?).ok())
        .collect()
}

#[cfg(test)]
mod motif_tests {
    use super::{bytes, Rule, Stmt};
    use crate::interpreter::Interpreter;
    use crate::reader::read_rules;

    fn scan(fields: &str, body: &str) -> Rule {
        // Parse the ordinary equal-width form, then remove the input byte
        // from the output tuple, as in a scan.
        let zeros = "0,".repeat(fields.split(',').count() + 1);
        let source = format!(
            "def initial(seed):\n    return {zeros}\ndef step({fields},byte):\n    {},byte\n",
            body.replace('\n', "\n    ")
        );
        let mut rule = read_rules(&source).unwrap().step;
        let Some(Stmt::Return(out)) = rule.body.last_mut() else {
            panic!()
        };
        out.pop().unwrap();
        rule
    }

    fn compare(rule: Rule, mut state: Vec<i64>, motif: &[u8]) {
        let mut vm = Interpreter::new(&rule, state.len() + 1, state.len()).unwrap();
        let mut samples = vec![state.clone()];
        for group in 1..=102 {
            for &byte in motif {
                state.push(i64::from(byte));
                state = vm.run(&state).unwrap();
            }
            if group < 6 {
                samples.push(state.clone());
            } else if matches!(group, 6 | 7 | 102) {
                assert_eq!(
                    bytes(&rule, &samples, motif, group - 5),
                    Some(state.clone())
                );
            }
        }
    }

    #[test]
    fn quadratic_swaps_and_signed_remainders() {
        compare(
            scan(
                "a,s",
                "if byte == 255:\n    a -= 3\nelse:\n    a += byte\nreturn a,s+a",
            ),
            vec![4, -7],
            &[7, 255, 0, 3],
        );
        compare(scan("a,b", "return b,a+byte"), vec![100, -23], &[3, 5]);
        compare(
            scan("a,s", "a = (a+byte) % -5\nreturn a,s+a"),
            vec![-2, 0],
            &[1, 4],
        );
    }

    #[test]
    fn intermediate_overflow_even_when_final_would_fit() {
        let rule = scan(
            "s",
            "if byte == 2:\n    s += 2\nelse:\n    s -= 1\nreturn s",
        );
        let hi = i64::MAX;
        let hints: Vec<_> = (0..6).map(|i| vec![hi - 8 + i]).collect();
        assert_eq!(bytes(&rule, &hints, &[2, 1], 2), Some(vec![hi - 1]));
        assert_eq!(bytes(&rule, &hints, &[2, 1], 3), None);
    }

    #[test]
    fn guard_shrinkage_and_unobserved_failures_decline() {
        let hints: Vec<_> = (0..6).map(|i| vec![i]).collect();
        let ratio = scan("s", "if byte == 5:\n    unused = 0 // (s-7)\nreturn s+1");
        assert_eq!(bytes(&ratio, &hints, &[5], 2), Some(vec![7]));
        assert_eq!(bytes(&ratio, &hints, &[5], 3), None);
        assert_eq!(bytes(&ratio, &hints, &[6], 3), Some(vec![8]));
        let turn = scan("s", "return s+1 if s < 7 else 0");
        assert_eq!(bytes(&turn, &hints, &[0], 3), None);
    }

    #[test]
    fn observations_are_only_hints() {
        let rule = scan("s", "return s + byte");
        let samples = vec![vec![7]; 6];
        assert_eq!(bytes(&rule, &samples, &[1], 800), None);
        assert_eq!(bytes(&rule, &samples, &[0], 800), Some(vec![7]));
        assert_eq!(bytes(&rule, &samples[..5], &[0], 800), None);
        assert_eq!(bytes(&rule, &samples, &[], 800), None);
        assert_eq!(bytes(&rule, &samples, &[0], 0), None);
        assert_eq!(bytes(&rule, &samples, &[0, 0], usize::MAX), None);
        assert_eq!(bytes(&rule, &vec![vec![]; 6], &[0], 1), None);
    }
}
