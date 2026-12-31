// Independent factorized algorithms, same parser and calling convention.
#[path = "BT/candidate.rs"]
mod bt;
#[path = "BU/candidate.rs"]
mod bu;
#[path = "BW/candidate.rs"]
mod bw;
#[path = "BY/candidate.rs"]
mod by;
#[path = "CI/candidate.rs"]
mod ci;
#[path = "CJ/candidate.rs"]
mod cj;
#[path = "CO/candidate.rs"]
mod co;
#[path = "CR/candidate.rs"]
mod cr;

pub type Edge = (usize, usize, usize);
pub type Table = Vec<[i32; 4]>;
pub type Answer = Vec<(i32, u128, i128)>;
pub type Method = fn(&[Table], &[Edge], usize) -> Answer;

pub const METHODS: [(&str, Method); 8] = [
    ("BT", bt::solve),
    ("BU", bu::solve),
    ("BW", bw::solve),
    ("BY", by::solve),
    ("CI", ci::solve),
    ("CJ", cj::solve),
    ("CO", co::solve),
    ("CR", cr::solve),
];
