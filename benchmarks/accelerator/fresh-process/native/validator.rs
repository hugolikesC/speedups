//! Untimed cross-check. Standard input contains a sequence of framed test pairs.
#![forbid(unsafe_code)]
#[allow(dead_code)]
mod codec;
mod engines;
mod planner;

use std::io::{self, Read};

fn word(src: &mut impl Read) -> u32 {
    let mut b = [0; 4];
    src.read_exact(&mut b).expect("incomplete test length");
    u32::from_le_bytes(b)
}
fn blob(src: &mut impl Read, length: usize) -> Vec<u8> {
    assert!(length <= 3 * 1024 * 1024);
    let mut b = vec![0; length];
    src.read_exact(&mut b).expect("incomplete test bytes");
    b
}

fn main() {
    let mut input = io::stdin().lock();
    let mut count = 0usize;
    loop {
        let n = word(&mut input);
        if n == 0 {
            break;
        }
        let m = word(&mut input);
        let wire = blob(&mut input, n as usize);
        let expected = blob(&mut input, m as usize);
        let job = codec::decode(&wire).expect("test case was invalid");
        for i in 0..6 {
            let packed = engines::run(&job, i).pack();
            if packed != expected {
                let off = packed.iter().zip(&expected).position(|(a, b)| a != b);
                panic!(
                    "case {count}, method {i}, byte {off:?}, sizes {} and {}",
                    packed.len(),
                    expected.len()
                );
            }
        }
        if planner::solve(&job).pack() != expected {
            panic!("case {count}, automatic selection");
        }
        count += 1;
    }
    let mut end = [0; 1];
    assert_eq!(input.read(&mut end).unwrap(), 0);
    println!("Verified all six methods and automatic selection on {count} batches.");
}
