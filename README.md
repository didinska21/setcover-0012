# Exact Set Cover Benchmark (Python)

[![make.fun](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/didinska21/setcover-0012/rank.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/didinska21/setcover-0012/reward.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set cover for batches of up to 64 instances (universe
U ≤ 40, up to 64 subsets each), Python standard library only, no
network. For every instance it prints the minimum number of subsets
whose union is the whole universe, or `-1` when some element belongs
to no subset. Scoring is exactness first, then CPU time, so the solver
is built to prove optimality with as few search nodes as possible.

## How it works

- **Bitmask representation.** Every subset is a Python `int` mask;
  the search state is a single "uncovered" mask (a used set can never
  cover a still-uncovered element, so no used-set tracking is needed).
- **Preprocessing.** Duplicate and empty subsets are dropped, subsets
  contained in another subset are removed, and elements are permuted
  by ascending degree. After the permutation the lowest uncovered bit
  is always a rarest uncovered element, giving MRV branching for free.
- **Bounds.** Lower bound = max(ceil(uncovered / largest set),
  greedy element-packing bound: elements no two of which share a set
  each need a distinct set). Upper bound = best of three greedy runs
  (max gain, rarity-weighted gain, rarest-element-first).
- **Search.** Iterative-deepening DFS from the lower bound: decide
  "coverable within k sets?" for k = LB, LB+1, ... Branching picks
  the rarest uncovered element, tries its sets by descending gain,
  drops dominated gains and gains too small to finish within the
  remaining budget, forces degree-1 elements, and memoizes failed
  masks (largest budget proven impossible, kept across k).
- **I/O.** Reads the single `/input/<id>.in` file and writes
  `/output/<id>.out` (grader contract); with no `/input` file it
  falls back to stdin → stdout for local testing. Parsing is one
  `map(int, data.split())` pass; imports are just `os` and `sys`.

## Run

```sh
python3 main.py < input.in > output.out   # local stdin/stdout mode
python3 main.py                           # grader mode: /input -> /output
```

Input format: `T`, then per instance `U M` followed by `M` lines
`k e1 ... ek`. Output: one integer per line.

## Verification & benchmark

Measured on the build VM (shared/throttled CPU, so treat these as
upper bounds; subprocess wall time including Python startup, median
of 5 runs):

| case | instances | result | median |
|---|---|---|---|
| kit `ex1-brief` | 2 | exact match | ~30 ms |
| kit `ex2-edges` | 40 | exact match | ~100 ms |
| kit `p1-practice` | 61 | exact match | ~289 ms |
| kit `p2-large` | 60 | exact match | ~253 ms |
| synthetic uniform-5, U=40 M=64 | 64 | cross-checked | ~631 ms |
| synthetic uniform-6, U=40 M=64 | 64 | cross-checked | ~689 ms |
| synthetic mixed sizes 1–12, U=40 M=64 | 64 | cross-checked | ~150 ms |

All four kit examples match the reference output exactly. Correctness
was also fuzz-tested against brute-force subset enumeration on 3,000
random small instances (U ≤ 13, including empty/duplicate subsets and
uncoverable universes): 0 mismatches. Edge cases covered: U = 0,
empty subsets, duplicate elements inside a subset, uncoverable
element (`-1`). The house reference solver is quoted at ≤ 0.105 s per
run on the grader's machine; on this slower shared VM the practice
batch takes ~0.29 s wall including interpreter startup, comfortably
inside the 1.7 s limit either way.
