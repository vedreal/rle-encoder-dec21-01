# Notes

## Approach

No per-letter or per-run Python loop. The line is loaded as one big
integer; XOR with itself shifted by one byte marks every run start
(nonzero byte) versus continuation (zero byte). From the continuation
mask `z` (byte 1 at continuations), the masks
`c_k = c_1 & (c_{k-1} << 8)` have byte 1 exactly where the next `k`
letters continue the current run, so summing `c_1..c_9` gives
`min(run length, 10) - 1` at each run start. Letters and digits are
kept only at run starts, interleaved with stride assignment, and the
zero bytes at continuations are deleted with one `translate` pass.
Runs of 10 or more carry a `:` placeholder digit, replaced afterwards
with the exact length (distance to the next run start, found with
`bytes.find`). Fast paths: a single run (sampled, then verified in
bulk) and all runs of length 1 (no zero byte in the XOR). Mask setup
uses `translate` tables up to 300,000 letters and pure SWAR mask
arithmetic above that; both were benchmarked and each wins in its
range. Only `os` is imported; file I/O uses `os.open`/`os.read`/
`os.write`.

## Local benchmarks

Python 3.12 on this machine, mean of 30 runs of `encode()` only, on
inputs simulated from the published hidden-test descriptions (same
sizes and run distributions, own seeds). Totals over the 10 cases:
this entry about 98 ms, versus about 348 ms for a plain per-letter
Python loop with pre-rendered pieces, about 250 ms for a bulk
`bytes.replace` digit-increment variant, and about 671 ms for an
`itertools.groupby` loop with pre-rendered pieces.

Per case (ms): single letter 0.00, one run of 900,000 0.06,
alternating 205,000 1.12, alphabet cycle 200,000 1.05, random a/b
378,000 12.62, random a-z 212,000 4.09, short+long runs 900,000
21.90, digit-boundary runs about 936,735 23.02, a/b/c runs 601,354
22.00, x/y/z geometric runs 376,857 12.06.

## Tests

- Public examples: `aaabbc -> a3b2c1`, `abcd -> a1b1c1d1`,
  `zzzzzzzzzz -> z10`, run through the real file I/O path.
- Differential fuzzing against a naive reference encoder: 400+
  random/adversarial cases (alphabets of 2, 3 and 26 letters; run
  lengths 1, 2, 3, 8, 9, 10, 11, 17, 99, 100, 1000, 5000; sizes
  crossing the 300,000-letter setup threshold up to 900,000), plus
  every digit-boundary length 1..100,000. All matched.
- CRLF line ending is stripped before encoding.
