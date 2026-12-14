use std::collections::VecDeque;
use std::time::{Duration, Instant as Clock};

struct Network { received: u64, transmitted: u64 }
struct Snapshot { sampled_at_ms: Option<u64>, networks: Vec<Network> }
#[derive(Default)]
struct Client {
    last_net_totals: Option<(u64, u64, Clock)>,
    last_net_sampled_at_ms: Option<u64>,
    rx_hist: VecDeque<u64>,
    tx_hist: VecDeque<u64>,
}
fn push_capped(history: &mut VecDeque<u64>, value: u64, limit: usize) {
    if history.len() >= limit { history.pop_front(); }
    history.push_back(value);
}
impl Client {
    fn sample(&mut self, now: Clock, m: Snapshot) -> (u64, u64) {
        // TIME_AND_RATES
        (rx_kb, tx_kb)
    }
}
fn main() {
    let start = Clock::now();
    for rate in 1..=20u64 {
        for stamped in [true, false] {
            let mut client = Client::default();
            let mut send = |ms: u64, seq: u64| client.sample(start + Duration::from_millis(ms), Snapshot {
                sampled_at_ms: stamped.then_some(seq * 1000),
                networks: vec![Network { received: rate * 1024 * seq, transmitted: rate * 2048 * seq }]
            });
            assert_eq!(send(0, 0), (0, 0));
            assert_eq!(send(1000, 1), (rate, 2*rate));
            assert_eq!(send(1500, 1), if stamped {(rate, 2*rate)} else {(0, 0)});
            assert_eq!(send(2000, 2), if stamped {(rate, 2*rate)} else {(2*rate, 4*rate)});
            assert_eq!(send(62000, 2), if stamped {(rate, 2*rate)} else {(0, 0)});
            assert_eq!(send(63000, 0), (0, 0));
        }
    }
    println!("EVIDENCE RATES cases=20 stamped_exact=20 legacy_zero_double=20 stale_60s_repeated=20 reset_pairs=20");
}
