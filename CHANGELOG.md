# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [1.6.2] — 2027-01-01 — the notices of fdlibm, from which ganita's hyperbolic functions, pow, tan and fmod are ported

One filing closed, nidhi's. Comments, one text file and a check: no code changes, and every program compiles to the same
bytes as with 1.6.1, on x86_64 (plain and optimized), aarch64, riscv64, Windows and agnos.
- **Assertions:** 11,428, as in 1.6.1. **Public functions:** 191, as in 1.6.1. **Toolchain:** 6.8.8, as in 1.6.1.

### Added

- **Sun's notices in `src/math_advanced.cyr`**, and with it in `dist/ganita.cyr`. fdlibm asks that its notice is
  preserved, and it was nowhere in the repository. Each now stands above the code that is ported from its file, as the
  file has it in FreeBSD's msun: the expm1 and log1p kernels with the hyperbolic functions on them, the pow core, the
  tangent, and fmod.
- **`LICENSE-THIRD-PARTY`**, beside `LICENSE`. It has the same notices, with the file and the function of each. It also
  names the source of `ganita_f64_tanh_fast`'s six coefficients, Cephes, whose readme lets them be used freely and names
  no notice to keep. A GitHub release carries the file, and `SHA256SUMS` lists it.

### CI

- One new step: `scripts/notice_check.py` holds the notices in `src/` and in `dist/` to `LICENSE-THIRD-PARTY`, word for
  word, each above its function.

## [1.6.1] — 2027-01-01 — public names for the steps with two and three f64s; cyrius 6.8.8

One filing closed, joshua's request for public names for what the correctly rounded tier works with inside. A formula
made of several functions can now be rounded once, at its end. Nothing that 1.6.0 had changes: no result, no name.
- **Assertions:** **11,428** (was 11,002): 426 in the new `tests/crmath_wide.tcyr`, 2,508 in `tests/ganita.tcyr`, 8,493
  in `tests/crmath.tcyr` and 1 raw-include. Green on x86_64 (plain, optimized, poison and bounds-checked), and on
  aarch64 and riscv64 (qemu). The suites build for Windows and agnos. Not run on hardware other than x86_64 Linux, nor
  on Windows or macOS.
- **Public functions:** 170 → **191**, all 21 in the new module, plus the 55 aliases (`cyrius coverage` 246/246).
  Word-boundary coverage **370/370**.
- **Bits:** none change. The fuzz digest is 1.6.0's on x86_64, aarch64 and riscv64.
- **Toolchain:** pin **6.8.6 → 6.8.8**, the latest release. No library change was needed for it.

### Added

- **21 names for the steps with two and three f64s** (`src/crmath_wide.cyr`,
  [ADR 0010](docs/adr/0010-the-steps-below-the-rounding-have-names.md)). Each has an error bound and its special values
  in its comment, and gives the same bits on every target.
  - *Without error:* `ganita_f64_two_sum`, `ganita_f64_fast_two_sum` and `ganita_f64_two_prod` give a sum or a product
    and what its rounding lost. `ganita_f64_sum3_cr` is the f64 nearest to a + b + c, for every a, b and c.
    `ganita_f64_sum2_odd` rounds a sum so that it can be rounded again.
  - *Arithmetic with three f64s:* `ganita_td_norm`, `_add`, `_add_f64`, `_mul`, `_mul_f64`, `_div` and `_sqrt`, within
    2^-150 to 2^-157.
  - *Functions before they are rounded:* `ganita_f64_ln_dd`, `_exp_dd`, `_sin_dd` and `_cos_dd` in two parts, within
    2^-66 to 2^-69, and `ganita_f64_ln_td`, `_log2_td`, `_exp_td`, `_expm1_td` and `_sincos_td` in three, within
    2^-135. exp, sin and cos take their argument in parts too.
  - A standard normal number, √(−2 ln u) · cos 2πv, made of `_cr` functions is up to 3 ulp off. Made of these it was
    the nearest f64 in 1,000,000 of 1,000,000 draws, with a sixth more instructions and in about the same time.
  - They are names over the vendored kernels, with guards where a kernel answers wrongly in silence outside its own
    callers' arguments (the logarithm of 0 was a number, expm1 was wrong below −708.4, a wrong second part of an angle
    read past a table). The archived filing has a table of which private name each one replaces. The private names
    stay.
  - ⚠ What is promised is the bound, not the bits of a later release. `ganita_f64_sum3_cr` is correctly rounded, and
    its bits never move.
- **`scripts/oracle/wide_verify.py`** reads the bounds from the comments and holds every function to them, over its
  whole range, against whole numbers of any length and MPFR: 1,000,000 calls a target on x86_64, plain and optimized,
  aarch64 and riscv64 (qemu), none wrong, the same bits on each. The suite has the edges: each special value, each
  guard, and what the kernels do without it. 440 single-change mutants of the module, 420 of which compile: the two
  catch 368. Of the other 52, 51 keep every promise, and one makes an array on the stack a word too short, which
  nothing here sees.
- **The fuzz harness** compares the new functions with their correctly rounded twins on any pattern of bits, and gives
  them second and third parts that are none. 48 seeds: 13,992,254 calls, 59,687,236 checks, no failure, the same plain,
  optimized and with redzones. Bench rows in `tests/crmath.bcyr`. Example 08 is the normal number, line by line.

### Changed

- **cyrius 6.8.6 → 6.8.8.** `lib/` is the 129-file 6.8.8 snapshot (43 files changed) and `cyrius.lock` is re-locked.
  1.6.0's own source passed every suite on it. None of what 6.8.8 refuses or answers differently meets ganita. The
  bundle still compiles without a warning from cyrius 6.7.8 on, with the same results.
- **ganita in an optimized build.** `cyrius build --release`, new in cyrius 6.8.8, is your program's own switch: it
  writes ganita's functions a second time with the rest of the program, their values in registers. The results are the
  same, bit for bit. It does so on x86_64 Linux, Intel macOS and agnos; elsewhere the switch gives the plain build. On
  x86_64 Linux, one core, per call, the smallest of five runs in turns:

  | | 1.6.0, cyrius 6.8.6 | 1.6.1, cyrius 6.8.8 | 1.6.1, `--release` |
  |---|---:|---:|---:|
  | `mat_mul_into`, 60×60 | 7,519,000 instr · 589 µs | 5,515,000 · 582 µs | 2,435,000 · 172 µs |
  | `mat_lu`, 40×40 | 864,700 · 34.5 µs | 548,600 · 25.0 µs | 254,200 · 9.4 µs |
  | `mat_svd_into`, 20×20 | 8,023,000 · 404 µs | 5,330,000 · 328 µs | 2,920,000 · 222 µs |
  | `mat_inv_into`, 3×3 | 4,222 · 221 ns | 2,665 · 178 ns | 1,401 · 141 ns |
  | `f64_pow` | 966 · 120 ns | 847 · 105 ns | 566 · 67 ns |
  | `f64_tanh` | 466 · 61 ns | 426 · 48 ns | 290 · 36 ns |
  | `f64_exp_cr` | 313 · 17.3 ns | 268 · 14.8 ns | 222 · 12.0 ns |
  | `f64_sin_cr` | 559 · 36 ns | 484 · 34 ns | 393 · 27 ns |
  | `sum64`, one add and one comparison | 1,056 · 53 ns | 699 · 35 ns | 435 · 26 ns |
  | `f32_hypot` | 155 · 6.9 ns | 132 · 5.8 ns | 81 · 4.3 ns |
  | all of `tests/ganita.bcyr` | 43.19 G | 31.16 G | 19.22 G |
  | all of `tests/crmath.bcyr` of 1.6.0 | 1.499 G | 1.308 G | 1.039 G |

  The instructions are exact; other work ran on the machine, so a time can be a few percent high. Each row has the loop
  around the call in it.
- **The vendoring script's roots are every name that ganita's own files read**, constants too, and `--check` holds the
  list to that. Before, a new tag of a sibling could have dropped one. Nothing that the script writes changes
  ([ADR 0006](docs/adr/0006-correctly-rounded-tier-is-opt-in.md)'s 1.6.1 amendment).

### CI

- Two new steps: the suites and the fuzz harness in the optimized build, and `wide_verify.py` with 200,000 calls, plain
  and optimized.

## [1.6.0] — 2026-12-29 — exact running sums; a typed f32 tanh_fast; hypot_cr at a signalling NaN; cyrius 6.8.6

One filing closed, kiran's request for running sums that lose nothing, and the 1.6.x line of the roadmap done.
**`ganita_f64_tanh` changes its bits in 1.7.0**, announced here (G-7, *Announced* below).
- **Assertions:** **11,002** (was 10,903): 2,508 in `tests/ganita.tcyr`, 8,493 in `tests/crmath.tcyr` and 1
  raw-include (2,493 in `tests/ganita.tcyr` on Windows). Green on x86_64 (plain, poison and bounds-checked), and on
  aarch64 and riscv64 (qemu) and as Windows PE (wine). Not run on hardware other than x86_64 Linux, nor on macOS.
- **Public functions:** 151 → **170**, all 19 in the new module, plus the 55 aliases (`cyrius coverage` 225/225).
  Word-boundary coverage **343/343**.
- **Bits:** two documented cases change, `hypot_cr` of an infinity and a signalling NaN and `ganita_f32_tanh_fast` of a
  typed f64 (*Changed*). 12,000,000 `hypot_cr` pairs hash the same as 1.5.3's outside the first. The fuzz digest
  hashes `hypot_cr`, so it is new on every target.
- **Toolchain:** pin **6.8.3 → 6.8.6**, the latest release. No library change was needed for it.

### Added

- **Exact running sums** (`src/exact_sum.cyr`, [ADR 0009](docs/adr/0009-exact-sums-are-fixed-width-integers.md)):
  `GanitaSum32` for binary32 values, `GanitaSumProducts` for products of two of them and `GanitaSum64` for binary64
  values. A sum is a whole number wide enough for every value it can be given, so adding, taking away and comparing are
  exact, and it is rounded once, where it is read. In f64, 1/144 added 518,400 times is 3599.999999964119; the sum
  reads 3600.0, and says that it is still just below it.
  - Each has `_clear`, `_add`, `_sub`, `_cmp` (−1, 0, 1, or −2 for a NaN: `>= 0` asks whether a number is reached),
    `_f32` and `_f64`; `ganita_sum64_add_times` adds a value n times at once, for any i64 n.
  - An infinity, a NaN or a null sum is refused with −2 and changes nothing. A sum allocates nothing (48, 80 and 280
    bytes, a struct that can stand in a caller's own), needs no stdlib leaf, and has the same bits on every target.
  - A clock's frame, one add, one comparison and one read, takes about 65 ns in a `GanitaSum32`, 75 in a
    `GanitaSumProducts` and 90 to 100 in a `GanitaSum64`.
- **`scripts/oracle/sum_verify.py`** checks them against Python's whole numbers: 3,000,005 calls on each of x86_64,
  aarch64, riscv64 and Windows PE, none wrong. 56 single-change mutants of the module: the oracle catches 55 and the
  suite 55, and the one that both pass is equivalent. CI runs it with 200,000 calls.
- **Tests:** 82 rows for the sums, the filing's three cases among them, and every private helper called by name. The
  fuzz harness holds the same numbers in sums of two widths and compares every answer, on heap blocks of exactly a
  sum's size. Example 07 is a clock, a blend and a distance.

### Changed

- **`hypot_cr` of an infinity and a signalling NaN is that NaN, quieted** (roadmap G-19), in both formats; it was +∞.
  IEEE 754-2019 §9.2.1 gives +∞ beside a quiet NaN only, glibc's `hypot` agrees, and 1.5.1 settled the same question
  for `pow_cr` this way. Plain `ganita_f64_hypot` and `ganita_f32_hypot` keep +∞ (C99 Annex F).
- **`ganita_f32_tanh_fast` takes `x: f32`** (roadmap G-13), as `ganita_f32_tanh_cr` does. A binary32 pattern or a typed
  f32 gives the bits it gave. **A typed f64 is narrowed**, where it was read by its low 32 bits: tanh_fast of an f64
  0.75 was +0 and is RN32(tanh 0.75). An integer literal in the call now draws a compiler warning, unless it is 0 or
  the pattern of an infinity or a NaN: pass a variable.
- **`ganita_mat_is_symmetric` and its alias return a `bool`.** It reads as the 1 or 0 it was, so no test of it changes,
  and it can now be bound to a `bool`.
- **Inside:** the private NaN and infinity tests are `bool`s, and 19 branches that only chose a value are
  if-expressions. No result changes: the fuzz digest is the same before and after.
- **cyrius 6.8.3 → 6.8.6.** `lib/` is the 129-file 6.8.6 snapshot (60 files changed, 3 new) and `cyrius.lock` is
  re-locked. 1.5.3's own source passed every suite on it. The bundle still compiles without a warning from cyrius
  6.7.8 on, with the same results.

### Announced

- **From 1.7.0 `ganita_f64_tanh`, and its alias `f64_tanh`, return `ganita_f64_tanh_fast`'s bits** (roadmap G-7, decided
  2026-12-29; [ADR 0007](docs/adr/0007-tanh-fast-is-opt-in.md)). Nothing changes in 1.6.0.
  - **What moves:** the last bit or two of 43 % of results for |x| in [0.001, 0.625), of 15 % in [0.625, 2) and of under
    0.1 % from 2 to 20. tanh_fast is within 1 ulp of the correctly rounded value (its error at most 1.35 ulp, against
    2.18), and takes 0.55 of the time over [-3, 3].
  - **What a consumer does:** one that pins tanh's bits, or must agree with another program bit for bit, as attn11 and
    rupantara must, takes 1.7.0 together with it. One that wants the new bits now calls `ganita_f64_tanh_fast`, which
    keeps its name and its bits in 1.7.0. The 1.6.0 bits have no name of their own afterwards.
  - **What does not move:** `ganita_f32_tanh`. It already gives the correctly rounded value, as the new form will, at
    every one of 35,067,132 binary32 arguments compared (every 61st positive pattern).

### CI

- A new step runs `scripts/oracle/sum_verify.py`.

## [1.5.3] — 2026-12-25 — ganita_mat_print says when the text did not go out; cyrius 6.8.3

One defect: `ganita_mat_print` returned 0 whatever became of its text. Nothing else in ganita writes anything, and no
result's bits change.
- **Assertions:** **10,903** on Linux (was 10,886): 2,414 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. `tests/ganita.tcyr` has 2,403 on macOS and 2,399 on Windows, where fewer of the new rows can run. Green
  on x86_64 (plain, poison and bounds-checked), and on hardware on aarch64 Linux, riscv64 Linux (a first), macOS arm64,
  macOS x86_64 and Windows.
- **Public functions:** 151, unchanged, plus the 55 aliases (`cyrius coverage` 206/206). Word-boundary coverage
  **310/310**: one new private helper, `_ganita_mat_write`, called by name.
- **Bits:** none change. The fuzz digest is 1.5.2's on every target.
- **Toolchain:** pin **6.8.0 → 6.8.3**, the latest release. No library change was needed for it.

### Fixed

- **`ganita_mat_print` answers the first failed write's errno.** It dropped what `write(2)` answered, so a matrix
  printed onto a full disk, to a closed stdout or into a pipe that takes no more was reported as printed. It returns
  that write's negative errno now: -28 on a full disk, -9 on a closed stdout, -11 (macOS -35) when a non-blocking one
  takes no more, -1 for any failure on agnos, whose kernel gives no reason. It writes nothing after it; what went out
  before it stays. `0` still means that all of it went out and `-2` still means a null matrix. cyrius's own print
  helpers follow the same rule since 6.8.3. The alias `mat_print` answers the same.
- **Text cut short by a signal, or by a write that took a part, is completed.** `ganita_mat_print` made each write once.
  One that a signal the program handles ended before it wrote (-4) is made again, and one that took a part goes on
  with the rest.

### Changed

- **A caller that tests the answer now sees lost text.** A test for `!= 0` or `< 0` that could only mean a null matrix
  is also true for a failed write; a null matrix is `== -2`. A caller that ignores the answer sees one difference:
  after a failed write the rest of the matrix is not tried.
- **cyrius 6.8.0 → 6.8.3.** `lib/` is the 126-file 6.8.3 snapshot (87 files changed, 1 new) and `cyrius.lock` is
  re-locked. 1.5.2's own source passed every suite on it. The bundle still compiles without a warning from cyrius
  6.7.8 on, with the same library results.
- **CI:** `actions/checkout` v4 → v7 and `softprops/action-gh-release` v2 → v3, their latest majors. Both run on
  Node 24.

### Added

- **Tests.** 17 rows: a stdout that is closed, opened for reading only, `/dev/null` and `/dev/full`; a pipe with room
  for `[ ` and not for the entry after it, where nothing more may go in; one with room for all but the last `]`; and a
  waiting write that a signal ends, before it wrote and after a part. Seven of them are red on 1.5.2's source, where
  the rows that name the new helper cannot compile. The rows for a full disk, the pipes and the signals run on Linux;
  on Windows, which has no `dup`, a program with a closed stdout was run by hand: 0 on 1.5.2, -9 now.
- **`scripts/consumer-check.sh` builds and runs one program more:** it includes the bundle alone and has an `is_err`
  and a `sys_write` of its own. `ganita_mat_print` writes with a raw system call for the sake of such programs:
  `sys_write` would have made `lib/syscalls.cyr` a fourth leaf, and a program's function named like one there then
  stops the build or takes its place.

### Documentation

- [ADR 0001](docs/adr/0001-failure-vocabulary.md)'s 1.5.3 amendment: this function's negatives, but for -2, are the
  system's codes and not the failure vocabulary's.
- state.md's line counts per module are counted again (they were 1.5.0's), and riscv64's fuzz digest is recorded.

## [1.5.2] — 2026-12-22 — a watched solve keeps every term and every row's scale; cyrius 6.8.0

Two defects in 1.4.1's watched substitution, found by a review of the code no audit had read. Each returned a **finite
wrong component with a success status** from `lu_solve`, `cholesky_solve`, `inv` / `inv_into`, `gaussian_elim` and
`least_squares`. Both need a system in which some component, or a row's sum, passes 2^1024 beside ordinary ones: a
solve that overflows nowhere keeps its bits.
- **Assertions:** **10,886** (was 10,856): 2,397 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64 (plain, poison and bounds-checked), and on hardware on aarch64 Linux, macOS arm64, macOS
  x86_64 and Windows.
- **Public functions:** 151, unchanged, plus the 55 aliases (`cyrius coverage` 206/206). Word-boundary coverage
  **309/309**: one new private helper, `_linalg_tri_prod`, called by name.
- **Bits:** only the solves the two defects reached (the differential below). The fuzz digest is unchanged on every
  target.
- **Toolchain:** pin **6.7.21 → 6.8.0**, the latest release. No library change was needed for it.

### Fixed

- **A term lost between two scales.** A watched solve holds each component at a scale of its own, x·2^(-64·level), and
  takes a product c·x_j from x_j's level to the row's. Where c·x_j overflowed, x_j was taken down first; where x_j taken
  up overflowed, the product was formed first. Either second order can underflow: the term became 0 and the row
  finished without it. U = [[2^-1060, 2^1023], [0, 1]] with b = (0, 2) gave x_0 = 0 with status 0, for an exact −2^2084
  (now −∞). At the default `LINALG_EPS` a 62×62 with a unit diagonal and superdiagonal entries from 2^-900 to −2^39
  gave 2^-1000 for a finite −2^142 from `lu_solve`, `gaussian_elim` and `least_squares`. The product is now formed with
  its exponent apart in those two cases, and rounded once.
- **A row solved at another row's scale.** A watched solve recorded its level changes in 96 words, and with 63 of them
  used no longer took a row back down. Every later row was then solved at the highest level yet, where an ordinary
  component underflows to 0: 150 equations alternating 1·x = 1 with 2^-1060·x = 2^1000 answered 0 to 44 of the 75
  1·x = 1, and a 160×160 with a unit diagonal lost 28 components at the default `LINALG_EPS`. It now keeps a level for
  every row, one byte each, so there is no limit.

### Changed

- **Some solves that returned a wrong answer are now refused.** Where the lost term belonged to a component, or a row's
  sum, past about 2^3072, the solve now reaches the documented end of its range: −2 from `lu_solve`, `cholesky_solve`
  and `least_squares`, 0 from `inv_into` and `gaussian_elim`, null from `inv`. 16 of the 720,000 systems below.
- **Stack:** the watch of `lu_solve`, `cholesky_solve` and `inv` takes 11.6 KB of stack (was 1.5 KB), and only once a
  row has overflowed; `gaussian_elim` and `least_squares` hold 5.8 KB in their own frame (was 0.8 KB).
- **cyrius 6.7.21 → 6.8.0.** `lib/` is the 125-file 6.8.0 snapshot (77 files changed, 9 new) and `cyrius.lock` is
  re-locked. 1.5.1's own source passed every suite on it but one row: from cyrius 6.7.23 **a typed `f32` given to a
  binary64 `_cr` function is widened**, so `ganita_f64_exp_cr` of a typed f32 0.75 is RN(e^0.75), where through 6.7.22
  its bits were read and the result was 1. ganita's signatures did not change; `f32_to` first is right on every
  toolchain. The bundle still compiles without a warning from cyrius 6.7.8 on, with the same library results.
- An archived repro binds a bit pattern to a variable: as a literal it draws a warning from cyrius 6.7.23.

### Added

- **Tests.** 30 rows: both defects through all five solvers, at `LINALG_EPS` 0 and at its default, the new helper, the
  level record's size against `GANITA_MAT_MAX_ELEMS`, its last byte and the refusal past it, and the last component the
  32 levels hold (2^3071, with 2^3072 refused). Twelve of the solvers' rows fail on 1.5.1's code. The rows that read
  the old record were rewritten for the new one.
- **Differential against 1.5.1**, and against the same solves in 53-bit arithmetic with an unbounded exponent: 720,000
  random systems (n ≤ 12, exponents over the whole binary64 range, `LINALG_EPS` = 0) through the five solvers. 87
  results move, each changed solution to within 2 ulps of the unbounded solve's, almost all exactly; 16 are refused,
  each of which 1.5.1 had answered wrongly; no component moves away. At n = 70 to 220, 12 of 1,000 move, none away.
- **Differential against a model** that solves each row at the lowest scale that holds it finite: 2,033,000 random
  systems (n ≤ 250, exponents uniform or crowded at the ends of the range) through `lu_solve` and `cholesky_solve`. Every solution
  and every refusal is the model's, bit for bit. What is left is the bottom of the range, as in 1.5.1: a component below
  2^-1022 is rounded there, and a later row that multiplies it by a large coefficient takes that error with it, under a
  success status. Where 1.5.1 was wrong for that reason too, the two releases can give different wrong digits.

### Documentation

- The calling convention (`src/crmath_api.cyr`, [ADR 0006](docs/adr/0006-correctly-rounded-tier-is-opt-in.md)'s 1.5.2
  amendment, example 06 and the examples README) says how a typed f32 crosses into a binary64 function on each
  toolchain, and which integer literals draw a warning.
- Two of the roadmap's *Upstream* items are done (the f32 widening; cyrius carries ganita 1.5.1 from 6.7.22). A new item,
  G-19, asks whether `hypot_cr` of an infinity and a signalling NaN should be a quiet NaN, as IEEE 754-2019 has it; it
  stays +∞ here, now stated in the doc.

## [1.5.1] — 2026-12-18 — pow_cr gives a quiet NaN for a signalling one; cyrius 6.7.21

One filing closed: `ganita_f64_pow_cr` and `ganita_f32_pow_cr` answered 1 for pow(sNaN, ±0) and pow(+1, sNaN), where
IEEE 754-2019 §9.2.1 gives a quiet NaN.
- **Assertions:** **10,856** (was 10,829): 2,367 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64, on aarch64 (qemu) and as Windows PE, and the same counts pass in poison and
  bounds-checked mode on x86_64.
- **Public functions:** 151, unchanged, plus the 55 aliases (`cyrius coverage` 206/206). Word-boundary coverage
  **308/308**: one new private helper, `_gcr_api_quiet32`, called by name.
- **Bits:** only those two cases of the two `pow_cr` functions change. Every other result keeps 1.5.0's bits (the
  differential below).
- **Toolchain:** pin **6.7.18 → 6.7.21**, the latest release.

### Fixed

- **`pow_cr` no longer turns a signalling NaN into 1.** pow(x, ±0) = 1 and pow(+1, y) = 1 hold for a quiet NaN
  operand; a signalling one gives a quiet NaN (IEEE 754-2019 §9.2.1, as glibc's `pow` does). The vendored kernel
  answers both rules before it tests for a NaN, so 1.3.2's quieting of the kernel's result (roadmap G-17) never saw
  one. `ganita_f64_pow_cr` now looks for a signalling operand under a result of 1, the only result that can hide it,
  and returns that operand quieted, sign and payload kept: pow_cr(0x7FF0000000000001, +0) is 0x7FF8000000000001, was
  0x3FF0000000000000. `ganita_f32_pow_cr` makes the same test on the binary32 bits, because widening quiets the NaN
  before the binary64 pow could see it: pow_cr(0x7F800001, +0) is 0x7FC00001, was 0x3F800000. A quiet NaN still gives
  1 there. Plain `ganita_f64_pow` and `ganita_f32_pow` do not change: they follow C99 Annex F, 1 for every NaN.
  `src/crmath.cyr` and `src/crmath_data.cyr` do not change either. Filed as
  `2026-12-09-pow-cr-gives-1-for-a-signaling-nan`, now archived; its repro went 5 → 0.
- **`scripts/oracle/cr_verify.py` runs again.** From 1.3.2 it stopped at its first step, looking for `var` constants
  that G-14 had made `const`; past that, it took the quieting of a signalling NaN, which the public names do and the
  kernels under them do not, for a fast path that disagrees. Not shipped in `dist/`.

### Added

- **Tests.** 27 rows: both rules in both formats with exact bits, quiet NaNs and infinities as controls, two NaN
  operands, typed binary32 arguments, the helper, and plain pow unchanged. Ten of them fail without the fix. The 1.3.2
  rows that pinned pow_cr(1, sNaN) = 1 now pin the quiet NaN's 1. The fuzz harness holds `pow_cr` to a NaN for every
  signalling operand, in both formats, and fails without the fix too (8 seeds: 2,236,163 calls, 9,311,752 checks,
  digest 0xac13c72f1048557f, all unchanged). `mpfr_ref.py`'s `pow` follows the same rule, since MPFR has no signalling
  NaN.
- **Differential against 1.5.0.** 14,012,596 calls of both `pow_cr` forms, each with its plain twin (random patterns,
  moderate pairs, results of exactly 1, and a signed grid of special values), hash the same before and after; the 204
  calls inside the two rules went from 1 to a NaN, every one. A smaller run of the same program (1,062,596 calls) gives
  one hash on x86_64, aarch64 and PE.

### Changed

- **cyrius 6.7.18 → 6.7.21.** `lib/` is the 116-file 6.7.21 snapshot (74 files changed; `alloc_scope.cyr`, `heap.cyr`
  and `sort.cyr` are new) and `cyrius.lock` is re-locked. No source change was needed: 1.5.0's own source passes its
  suites, format and lint checks on 6.7.21 with no warning. `lib/ganita.cyr`, the toolchain's fold, is now 1.5.0 (from
  cyrius 6.7.19; it was 1.2.15).

### Documentation

- The NaN rules in `src/crmath_api.cyr`'s header and both `pow_cr` docs, an amendment to
  [ADR 0006](docs/adr/0006-correctly-rounded-tier-is-opt-in.md), and the G-17 entries of the roadmap and `state.md` say
  what a signalling NaN gives. README, the roadmap and `state.md` no longer say the toolchain folds 1.2.15.
- README's *Status* line names the current release and its toolchain; it had read 1.3.1 and 6.7.18 since 1.3.1.

## [1.5.0] — 2026-12-07 — an allocation-free form for everything that allocates

The 1.5.x line, roadmap G-8 (F048): every linalg function that took working memory on each call, and `mul`, now
has an `_into` form that runs the same code on caller-held memory and takes 0 bytes per call. The bump heap never
gets a block back, so a solver that diagonalises, decomposes or multiplies once per step no longer grows it
without bound. A size function per family says how much scratch to hold. The 1.5.x line is done.
- **Assertions:** **10,829** (was 10,764): 2,340 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64 and on aarch64 (qemu), and the same counts pass in poison and bounds-checked mode.
- **Public functions:** 137 → **151**, plus the 55 aliases (`cyrius coverage` 206/206). Word-boundary coverage
  **307/307**.
- **Bits:** none change. Each allocating function now calls a private core with scratch 0 (it allocates as
  before), and its `_into` twin calls the same core with the caller's scratch.
- **Toolchain:** pin unchanged at cyrius 6.7.18; `lib/` and `cyrius.lock` unchanged.

### Added

- **Nine `_into` forms**, each returning its twin's result bit for bit and never `-1`:
  - `ganita_mat_eigen_sym_into(m, out_vals, out_vecs, scratch)`;
  - `ganita_mat_svd_into(m, out_u, out_sigma, out_vt, scratch)`;
  - `ganita_mat_singular_values_into(m, out_sigma, scratch)`;
  - `ganita_mat_rank_into(m, tol, scratch)`;
  - `ganita_mat_condition_into(m, scratch)`;
  - `ganita_mat_pseudo_inv_into(m, out, scratch)`: out is n×m and may be m itself (square);
  - `ganita_mat_qr_into(m, out_q, out_r, scratch)`;
  - `ganita_mat_least_squares_into(a, b, out_x, scratch)`: out_x may still be b;
  - `ganita_mat_mul_into(a, b, out)`, the public face of the private `_ganita_mat_mul_into` kernel, which
    checks nothing; mul_into checks the shapes and refuses an out over a or b.

  Each refuses a null scratch, or one that overlaps an input or an out-param, in its own failure shape, before
  anything is written. `mul_into` and `pseudo_inv_into` return a status (0, −2, and −3 for an SVD that does not
  converge) where `mul` and `pseudo_inv` return a matrix or null ([ADR 0001](docs/adr/0001-failure-vocabulary.md)'s
  1.5.0 amendment).
- **Five size functions**, each 0 for a shape no call can have, as `inv_scratch_bytes`:
  - `ganita_mat_eigen_sym_scratch_bytes(n)`: 16 + 8n² + 8n;
  - `ganita_mat_svd_scratch_bytes(m, n, want_uv)`: with p = max(m, n) and q = min(m, n), want_uv = 1 for
    svd_into, 8(2pq + 3q² + 8q); want_uv = 0 for singular_values_into, rank_into and condition_into,
    8(pq + 2q² + 8q) + 8q;
  - `ganita_mat_pseudo_inv_scratch_bytes(m, n)`: the SVD's, plus U, sigma and V^T;
  - `ganita_mat_qr_scratch_bytes(m)`: 8m;
  - `ganita_mat_least_squares_scratch_bytes(m, n)`: 16 + 8mn + 16m.
- **Tests.** A group of 65 rows: every size, every `_into` form against its twin's bits, 100 calls of each
  taking 0 bytes (`alloc_used`), the in-place forms, each refusal leaving its out-params untouched, and the
  seven private cores called by name. The fuzz harness runs every `_into` form beside its twin, each from a
  scratch allocated at exactly its documented size, so under `--poison` a write past that size fails at once.
  8 seeds: 2,236,163 calls, 9,311,752 checks, digest 0xac13c72f1048557f (unchanged: the new calls draw no random
  numbers); 48 seeds (13,416,254 calls, 55,866,572 checks, digest 0x2928aab79a648762) are clean under
  `--poison=ab`.
- **Bench rows.** Each pair of allocating form and `_into` twin at 3×3 (and the SVD at 20×20). The time is the
  same within noise, since a bump allocation is cheap; mul_into is about 8 % faster at 3×3. What changes is the
  memory: 0 bytes a call where the suite's cases (a 3×3 S and a 4×3 A) take 112 (eigen_sym), 600 (svd), 32 (qr),
  176 (least_squares) and 144 (A·A^T) bytes.

### Changed

- `eigen_sym`, the SVD family, `qr`, `least_squares` and `pseudo_inv` are each a thin wrapper over a private core
  that takes the scratch (`_linalg_eigen_sym`, `_linalg_svd_impl`, `_linalg_rank`, `_linalg_condition`,
  `_linalg_pinv`, `_linalg_qr`, `_linalg_least_squares`); `svd`'s argument checks are `_linalg_svd_checks`,
  shared with svd_into. No result, status or allocation of theirs changes.

### Documentation

- Every allocating function's MEMORY line names its `_into` twin; SECURITY.md lists the new scratch and overlap
  contracts and the one-call-at-a-time rule for every held scratch; `state.md`'s Known gap 12 is closed; the
  roadmap records 1.5.0 and closes the 1.5.x line.

## [1.4.1] — 2026-12-07 — the range work finished: a level per row, the inverse lifted, eigen_sym's exits pinned

The rest of the 1.4.x line: G-18, G-10's output lift and G-16. Every watched substitution now solves each row at
the lowest scale that holds it finite and loses nothing a lower one keeps, so what 1.3.1 – 1.4.0 rounded away into
the subnormals of a moved scale is kept. gaussian_elim and least_squares now share lu_solve's watched pass, so they
also get its 32 levels of room: systems they refused with a representable solution now solve. The 1.4.x line is
done.
- **Assertions:** **10,764** (was 10,732): 2,275 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64 and on aarch64 (qemu), and the same counts pass in poison and bounds-checked mode.
- **Public functions:** 137, unchanged, plus the 55 aliases (`cyrius coverage` 192/192). Word-boundary coverage
  **286/286**: four new private helpers, each called by name; `_linalg_ls_level` is gone.
- **Bits:** a result moves only where 1.4.0's watched substitutions moved a row (that row, and those after it that
  the moved scale cost something), where 1.4.0 refused a solution past about 2^1088 (gaussian_elim 0,
  least_squares −2: now solved, a component above DBL_MAX ±inf), and in an unmoved inverse's column with an entry
  below 2^-1022 from a nonzero sum. Everywhere else every result keeps 1.4.0's bits (the differential below).
- **Toolchain:** pin unchanged at cyrius 6.7.18; `lib/` and `cyrius.lock` unchanged.

### Fixed

- **A watched row is solved at its own level** (roadmap G-18). From a row that overflows, `_linalg_tri_pass` solves
  each row at a level x·2^(-64·level) of its own: it starts at the previous row's level and goes one up when the
  result is not finite. It goes one down when the row lost something at its level that a lower one keeps: a term
  or the right-hand side taken into the subnormals, a subnormal product, or a subnormal result. Through 1.4.0 (and
  1.3.1 for gaussian_elim and least_squares) the level only rose, so every row after a move was solved 2^64 down
  and what that took into the subnormals was lost. Under LINALG_EPS = 0, U = [[1, 2^1023, 0], [0, 1, 0],
  [0, 0, 2^-30]] with b = (1, 2^-1011, 2^1000) gave (1, 0, +inf) for the exact (−4095, 2^-1011, 2^1030), from
  lu_solve and gaussian_elim alike; it now gives (−4095, 2^-1011, +inf). diag(1, 2^-30) with b = (2^-1011,
  2^1000) gives (2^-1011, +inf), not (0, +inf); cholesky_solve on diag(2^-30, 1) with b = (2^1000, 2^-1011)
  gives (+inf, 2^-1011), not (+inf, 0). A pass records its levels as changes, one word each, in a 96-word stack
  array per pass; a change made only for precision is not taken once the array is within 33 words of full, so
  the changes the overflow forces always fit.
- **gaussian_elim and least_squares substitute through the same pass** (G-18). They keep 1.3.0's loop until a row
  overflows, then hand the rest to `_linalg_tri_pass`, with its 32 levels where they had one move (gaussian_elim)
  or three (least_squares). They refuse only a component past about 2^3072, where 1.3.1 – 1.4.0 refused one past
  about 2^1088 and a strongly graded U with a representable x: 2^-600·I with b = (2^-600, 2^1005) now gives
  (1, +inf); U = [[2^984, 2^1023, 0], [0, 2^984, 2^1023], [0, 0, 2^984]] with b = (0, 0, 2^1023) now gives
  the exact (2^117, −2^78, 2^39); least_squares' 5×5 bidiagonal gives the exact (2^195, …, 2^39).
  gaussian_elim's move of b's column during the elimination still rounds an entry below 2^-958, once
  (documented).
- **The inverse of an unmoved factor is lifted where it needs it** (G-10's second half). A column with an entry
  that came out below 2^-1022 from a nonzero sum is solved again as 2^64·m^-1·e_k (`_linalg_inv_lift`) and
  stored times 2^-64, so what fell into the subnormals keeps 53 bits, and so does every entry computed from it.
  Under LINALG_EPS = 0, [[2^-20, 2^1000], [0, 1.5·2^1022]] gave inv[0][1] = −1/6 one ulp off (0xBFC5555555555556),
  through a subnormal inv[1][1]; it is now correctly rounded. A subnormal entry whose sum the 2^-64 leaves exact
  is that quotient rounded once (1/u_kk keeps its correctly rounded bits); elsewhere it is the up-scaled value
  rounded again, within one subnormal ulp. A column that overflows, in m's scale or 2^64 up, goes through the
  watched passes 2^64 up. One test per entry, `((x + 2^52) & 0x7FE…) == 0`, finds both exponent ends, so a
  column that needs neither costs one integer add more than 1.4.0.
- **eigen_sym's two unreachable paths are reachable** (G-16). Its per-row maxima (8n bytes) are now allocated
  before its working copy (16 + 8n²), so an `ALLOC_MAX` between the two sizes fails the second allocation after
  the first succeeded: the suite pins that this −1 writes nothing. A private `_linalg_eigen_sym(m, out_vals,
  out_vecs, budget)` takes the rotation budget the public function fixes at 100·n², and the suite reaches both
  −3 exits near DBL_MAX, pinning that each scales out_vals back from the working scale.

### Changed

- **gaussian_elim's 0 and least_squares' −2 for range** now mean a component past about 2^3072 (gaussian_elim
  also: b's column overflowing again after its move, as before), not past about 2^1088.
  [ADR 0001](docs/adr/0001-failure-vocabulary.md) records it.

### Added

- A test group of 33 rows: the per-row levels through lu_solve, cholesky_solve and the pass itself, one row
  evaluated by hand at two levels, the lift's −1/6, the lift giving up to the watch, eigen_sym's two −1s and two
  −3s; and the re-pinned rows of 1.3.1's documented losses and refusals, each now its exact answer.
- **The fuzz harness holds gaussian_elim to lu's verdict** wherever A is moderate (TIGHTENED AT 1.4.1), with no
  allowance for a range refusal. 8 seeds: 2,166,537 calls, 9,198,607 checks, digest 0xac13c72f1048557f; 48 seeds
  (12,998,196 calls, 55,186,971 checks, digest 0x2928aab79a648762) are clean under `--poison=ab`.
- **Verified against exact arithmetic.** A differential against 1.4.0 used 3 seeds × 3,000 systems, n = 1 to 6,
  across ten kinds (moderate, near DBL_MAX, graded, ill-conditioned triangles, wide-spread triangles under
  LINALG_EPS = 0 with right-hand sides from 2^-1060 to 2^1023, inverses near DBL_MAX, and others). Each result
  below is checked bit for bit against an emulation with 53-bit rounding, unbounded exponent range and gradual
  underflow at the true scale:
  - lu_solve: 7,893 solves, equal in every case;
  - cholesky_solve: 2,792 solves, equal in every case;
  - gaussian_elim: 7,895 runs, emulated through the whole elimination, equal in every case;
  - least_squares: 3,098 triangular systems, emulated through its working scales, equal in every case;
  - the inverse: 7,923 inverses, emulated with the lift, equal in every case.

  Where 1.4.0 solved, gaussian_elim and least_squares kept 1.4.0's bits in 6,432 and 6,845 runs; one run of
  each, an ill-conditioned system, differs in its last bits. 1,462 gaussian_elim and 1,292 least_squares systems
  that 1.4.0 refused now solve, with no NaN anywhere.

### Performance

- Best of 7 against 1.4.0, x86_64: `inv_into` within 2 % at 3×3 and 40×40; `gaussian_elim` about 10 % faster at
  3×3 (its substitution no longer keeps 1.3.1's per-row move records) and level at 40×40; `least_squares` about
  2 % faster; `lu_solve` and `cholesky_solve` unchanged within noise.

### Documentation

- [ADR 0001](docs/adr/0001-failure-vocabulary.md) and [ADR 0004](docs/adr/0004-non-finite-input.md) gain 1.4.1
  amendments; `state.md`'s Known gaps 9, 18 and 19 and the roadmap follow (the 1.4.x line is done).

## [1.4.0] — 2026-12-07 — linear algebra range work: lu_solve, cholesky_solve and the inverse watched; qr to rounding

The first release of the 1.4.x line: four of its six items, G-9, G-10's overflow half, G-11 and G-12. No linalg
function now returns a NaN with a success status for finite input, and qr's Q·R matches A to rounding in every
column. G-18, G-10's output lift and G-16 stay in the 1.4.x line.
- **Assertions:** **10,732** (was 10,683): 2,243 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64 and on aarch64 (qemu), and the same counts pass in poison and bounds-checked mode.
- **Public functions:** 137, unchanged, plus the 55 aliases (`cyrius coverage` 192/192). Word-boundary coverage
  **283/283** (six new private helpers, each called by name; the floor stays 100).
- **Bits:** `lu_solve`, `cholesky_solve`, `inv` and `inv_into` keep 1.3.2's bits wherever 1.3.2 returned a
  finite result; they change only where 1.3.2 returned a ±inf or NaN with success. `qr` stores +0.0 below R's
  diagonal (1.3.2 stored a reflector's rounding residue there), reflects the columns 1.3.2 skipped as negligible,
  and past 2^1000 scales by 2^-1 to 2^-24 instead of 2^-64, which moves bits only where the 2^-64 scale took an
  entry into the subnormals. `least_squares` is unchanged: bit-identical, status and x, on the differential corpus
  below.
- **Toolchain:** pin unchanged at cyrius 6.7.18; `lib/` and `cyrius.lock` unchanged.

### Fixed

- **`lu_solve` and `cholesky_solve` watch their substitutions** (roadmap G-9, the remainder of the 1.3.1 audit's
  F010). Through 1.3.2 they solved with the caller's factor unwatched: near DBL_MAX a product u_ij·x_j could
  overflow although x is representable, and 0·inf and inf − inf then turned other components NaN, all with status
  0 (lu's factor of 2^1022·[[1, 1], [1, 1 + 2^-27]] with b = (2^999, 1.5·2^999) gave x = (−inf, 8) for an exact
  (−7.99999988, 8); [[1, 0], [−1, 4]] with b = (DBL_MAX, DBL_MAX) gave (NaN, +inf) for (DBL_MAX, DBL_MAX/2)). Both
  now run 1.3.2's loops, operation for operation, until a row's result is not finite; the rest of that pass, and
  the next, run through a new private watched pass (`_linalg_tri_pass`), which solves the overflowing row again
  one level, 2^-64, further down, keeps each component at the level it was solved at, and applies each
  component's 2^(64·level) once at the end. A component whose exact value is above DBL_MAX is ±inf, correctly
  signed, and none is NaN; the others are exact or rounded once (once more where a move takes a term into the
  subnormals, as in gaussian_elim, G-18). Past 32 levels (a component past about 2^3072) the solve is refused:
  −2, with `out_x` holding no solution (and `b` too when solved in place).
- **The inverse of a factor that never moved is watched** (G-10, its overflow half). The unmoved inverse kept
  1.3.0's unwatched solve: an entry above DBL_MAX was ±inf and could turn others in its column NaN
  (diag(2^-1000, 2^-1030) gave [[2^1000, NaN], [0, +inf]], now [[2^1000, 0], [0, +inf]]). A column that comes
  out with a ±inf or NaN is now solved again through the same watched passes; the others keep 1.3.0's loop and
  bits, inline (a per-column check flag, not a scan). A column past the watch's room refuses the inverse: `inv`
  null, `inv_into` 0, with the earlier columns of `out` already written (the moved factor's refusal, 1.3.1,
  still writes nothing).
- **qr near DBL_MAX: the smallest top shift** (G-11, F014). Past 2^1000 qr factored A·2^-64, which took an entry
  below about 2^-958 into the subnormals: [[−6.4e-308, 0], [−1.78e-301, DBL_MAX]] lost its small column and
  returned R_01 = −inf for an exact −DBL_MAX·(1 − 6.5e-14), with Q·R off A. It now scales by 2^-(E − 999), E the
  exponent of max|a_ij| (1 to 24 binades): R_01 is finite, Q·R matches A to 3.3e-16 of max|A| and Q is
  orthogonal to 4e-16 (checked in exact arithmetic). `least_squares` keeps 2^-64.
- **qr reflects every column with a nonzero tail, and R is exactly upper triangular** (G-12, F017). qr skipped
  the reflector of a column whose tail was negligible at LINALG_EPS against its own column, so Q·R matched A
  there only to 1e-12 relative, not to rounding, and it stored a reflector's rounding residue below the
  diagonal. It now skips only an exactly zero tail, as LAPACK's dlarfg does, and stores the zeros each reflector
  makes. `least_squares` shares the step but keeps its LINALG_EPS skip, which is its −2 rank verdict. A
  differential against 1.3.2 (6 seeds × 4,000 random 1×1 to 8×8 matrices: moderate, integer, near DBL_MAX, near
  the subnormals, nearly dependent columns; LINALG_EPS at its default and 0, checked in exact arithmetic) found
  R's lower triangle all zero in every case and least_squares identical; of the 24,000, 5,446 keep 1.3.2's Q and
  R exactly, 16,281 change only below R's diagonal, and in the 2,273 others Q·R − A is within 2.6e-15 of max|A|
  (1.3.2: up to 1.4e-12 on the same matrices) and Q^T·Q − I within 2.5e-15 (1.3.2: 2.5e-15).

### Changed

- **`lu_solve` and `cholesky_solve`'s −2** also means a solution past the watch's room, found during the solve:
  out_x then holds no solution. Every other −2 still writes nothing.
- **`inv`'s null and `inv_into`'s 0** also mean an unmoved factor's column past the watch's room, the one
  refusal that comes with `out` partly written (in place, `m` partly overwritten).

### Added

- Three test groups (49 rows): the watched solves and inverse against exact answers, including in place and the
  refusals past 2^3072; qr's minimal shift and exact triangular R, with the DBL_MAX edge's Q and R pinned; and the
  six new private helpers called by name (`_linalg_tri_level`, `_linalg_tri_pass`, `_linalg_tri_unscale`,
  `_linalg_lu_solve_watch`, `_linalg_chol_solve_watch`, `_linalg_inv_watch`) on hand-worked cases.
- **The fuzz harness is tighter.** qr's residual is held to rounding (its LINALG_EPS skip allowance is gone) and
  its R to exact triangularity; a success from `lu_solve`, `cholesky_solve` and the inverse must carry no NaN;
  `cholesky_solve` may refuse its own L only off [2^-60, 2^60], and a range refusal may write `out_x`, `out`
  only for an unmoved factor's inverse. 8 seeds: 2,166,538 calls, 9,198,592 checks, digest 0x4c2ca2b19834aec3;
  48 seeds (12,998,214 calls, 55,186,839 checks, digest 0xcbade3b6cff07d78) are clean plain and under
  `--poison=ab`.

### Performance

- The watch costs a check per row where 1.3.2 had none (best of 7 against 1.3.2, x86_64): `lu_solve` and
  `inv_into` within 1–4 % at 3×3, `cholesky_solve` 7–10 % slower at 3×3 (114 ns against 107), and all three
  within 2 % at 40×40.

### Documentation

- [ADR 0001](docs/adr/0001-failure-vocabulary.md) and [ADR 0004](docs/adr/0004-non-finite-input.md) gain 1.4.0
  amendments: the refusals above, and ADR 0004's two open exceptions (the unwatched solves and the unmoved
  inverse; qr's ±inf for a finite R entry) closed. `state.md`'s Known gaps 9, 10, 11, 18 and 19 and the roadmap
  follow.

## [1.3.2] — 2026-12-07 — quick roadmap items: coverage to 277/277, standalone tests, quiet NaNs from the `_cr` tier

Four small, self-contained items off the 1.3.1 roadmap, none changing a result except to quiet a signalling NaN, and
the roadmap reorganized into release lines from 1.4.x to the freeze.
- **Assertions:** **10,683** (was 10,605): 2,194 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64 and on aarch64 (qemu), and the same counts pass in poison and bounds-checked mode.
- **Public functions:** 137, unchanged, plus the 55 aliases (`cyrius coverage` 192/192). Word-boundary coverage
  267/276 → **277/277** (the nine dark helpers and 1.3.2's own `_gcr_api_quiet`, each called by name); its CI floor
  96 → **100**.
- **Bits:** a binary64 `_cr` function, or `ganita_f64_tanh_fast`, given a signalling NaN now returns it quieted;
  nothing else changes. Every `_cr` result hashes the same over a million arguments per function before and after
  the `const` change, and the suites pin the rest.
- **Toolchain:** pin unchanged at cyrius 6.7.18; `lib/` and `cyrius.lock` unchanged.

### Changed

- **A NaN argument comes back quiet from the correctly rounded tier and `tanh_fast`** (roadmap G-17). The binary64
  `_cr` functions pass their kernel's result through a private check, `_gcr_api_quiet`, that sets bit 51 of a
  signalling NaN and returns every other result as it is, so each kernel's special-value rules stand (pow(+1, NaN)
  = 1, atan2 and pow return the NaN their kernel picks); `ganita_f64_tanh_fast` quiets its NaN argument. Through
  1.3.1 all of them (hypot_cr aside, guarded at 1.3.1) returned a signalling NaN as it was, the same on x86_64 and
  aarch64. The binary32 forms already returned it quiet: they widen their arguments, which quiets. 48 rows pin every
  form in both formats, sign and payload kept.
- **`cyrius test` compiles each suite with its own includes** (G-15): `cyrius.cyml` sets
  `[build] test_standalone = true`, so a test file's missing include fails its build instead of hiding behind the
  prepended `[deps].stdlib`. The three suites and the `[build].test` stub already carried complete lists.
- **The vendored scalar constants are `const`** (G-14, F079's generator part). `scripts/vendor_crmath.py` writes the
  57 untyped scalars of `src/crmath_data.cyr` as `const`; the 8 tables stay `var`s (a const has no storage, and the
  kernels index them through their addresses), and so do `src/crmath.cyr`'s 3 typed `_GCR_CR_INVLN2_*: f64` scalars
  (a const takes no type annotation). `src/crmath.cyr` regenerates byte-identical; the sha256 record and the data
  file's header ("8 tables and 57 constants") follow.

### Added

- **Direct rows for the last nine private helpers reached only through their callers** (G-4): the pow core's five
  pieces (`_gn_pow_log2`, `_gn_pow_lpoly`, `_gn_pow_ppoly`, `_gn_pow_exp2`, `_gn_pow_pos`), `_linalg_mat_scale`,
  `_linalg_norm2`, `_linalg_row_max_col` and `_ganita_mat_new_raw`. 30 rows, each exact (log2(8) = 3, 2^-1074 from
  pow(2, −1074), norm2 of two subnormals 6072 and 8096 ulps = 10120 ulps, a tie in the pivot search going to the
  lowest column) or the helper's own bits beside the correctly rounded value (fdlibm's pow tail gives √2 one ulp
  below RN). The word-boundary count is 277/277, and the v1.0-freeze coverage criterion is met.

### CI

- The word-boundary coverage floor is **100** (`./scripts/coverage-honest.sh 100`), as the tool's has been since
  1.2.10.

### Documentation

- **The roadmap is reorganized into release lines** and keeps every G-number: 1.4.x finishes the linear-algebra
  range work (G-9, G-10, G-11, G-12, G-16, G-18), 1.5.x adds an allocation-free form for everything that allocates
  (G-8), 1.6.x settles the typed idioms and the decisions that change bits (G-13, G-7, `: bool`), 1.7.x grows the
  correctly rounded tier (G-6, after the generated suite splits for room), and the last 1.x line is the freeze
  (G-2, G-3, the re-fold). Special functions and G-5 are gated and unscheduled; the upstream items and the pin
  history carry over.
- `state.md`, CONTRIBUTING's gate list, the test files' header comments and the CI comments follow.

## [1.3.1] — 2026-12-07 — deep audit: 84 findings fixed, a few in part; linalg out-params checked, overflow watched; a real fuzz harness

A deep audit of 1.3.0 recorded 84 findings: 41 confirmed (2 high, 5 medium, 32 low, 2 info) and 43 uncertain
(7 medium, 27 low, 9 info), none refuted, and 171 areas clean. Every finding is fixed, or partly fixed with the
remainder documented; Known gaps, below, lists what is left. The two high ones: `ganita_mat_lu` and
`ganita_mat_cholesky` wrote past an undersized out-param and returned success, and `ganita_mat_least_squares`
answered a rank-deficient design with status 0. The report is
[`docs/audit/2026-12-07-v1.3.1-audit.md`](docs/audit/2026-12-07-v1.3.1-audit.md); the ids in parentheses below are
its finding numbers. All 22 archived repros build warning-free and exit 0.
- **Assertions:** **10,605** (was 9,134): 2,116 in `tests/ganita.tcyr`, 8,488 in `tests/crmath.tcyr` and 1
  raw-include. Green on x86_64 and on aarch64 (qemu), and the same counts pass in poison (`-D CYRIUS_POISON`) and
  bounds-checked (`--bounds`) mode.
- **Public functions:** 125 → 137, plus the 55 aliases (`cyrius coverage` 192/192). Word-boundary coverage
  267/276; its CI floor 93 → 96.
- **Bits:** results move only in the classes below; every other result keeps 1.3.0's bits, checked differentially
  (each section says on what). The audit report's whole-API differential of 1.3.1 against 1.3.0 (the 125 public
  functions the two share, about 57.75 million calls, x86_64) found changes in these classes and nowhere else, but
  not every moved result is closer to the exact one (the last item but one). It ran on the merged tree; the fixes
  to the range code that followed a second review (see the lu family, back-substitution, det and subnormal-end items
  under Fixed) change results only inside these classes, checked against 1.3.0 on that review's corpora.
  - **NaNs.** On x86_64 the NaN ganita creates in these cases is 0x7FF8000000000000 where it was
    0xFFF8000000000000 (aarch64 already gave it): the failure value of trace, det and condition; asin and acos
    outside [−1, 1], acosh below 1, atanh outside [−1, 1], tan(±∞) and pow of a negative base to a non-integer
    (the f32 forms give 0x7FC00000, where f32 tan and pow gave 0xFFC00000; f32 sqrt, ln and log2 of a negative
    number and f32 sin and cos of ±∞ now give it too, after the differential). A signalling NaN argument now comes
    back quieted from sinh, cosh, tanh, acos, acosh, atanh, cbrt, atan2 and hypot (asin, asinh and tan already
    quieted it), and from f32 exp, exp2, cbrt, sign, clamp, min and max; pow returns its NaN argument, quieted,
    instead of a fresh one, and so does f32 pow; and `ganita_f64_hypot_cr` of a quiet NaN x and a signalling NaN y
    returns x's NaN on aarch64 too.
  - **Linear algebra.** The lu family (lu, det, inv, inv_into) and gaussian_elim only where 1.3.0's elimination
    overflowed; gaussian_elim and least_squares where 1.3.0's x was not finite; det where a partial product left
    the normal range; eigen_sym when it is scaled (max|a| past 2^(1022 − ⌈log₂ n⌉)) and wherever 1.3.0's θ²
    overflowed (values, vectors and the rotation count); qr and least_squares on a matrix with a column 1.3.0
    skipped and 1.3.1 reflects, or below 2^-900 (least_squares also for a b below 2^-900); least_squares' new −2;
    pseudo_inv, rank and condition of a wide A. Statuses change otherwise only for misuse (mis-shaped, overlapping
    or null arguments, an invalid `LINALG_EPS`, rank's tol = +∞, a submatrix window that wraps) and for cholesky in
    place, which now works. `print`'s text changes only for |v·100| ≥ 2^63.
  - **f64.** pow for |y| > 2^31 with x within 2^-20 of 1 and x − 1 of more than 29 significant bits; asinh and
    acosh on (2^26, 2^1023), nearly always to the correctly rounded value; hypot only where it returned +∞ for a
    finite answer.
  - **f32.** hypot only where 1.3.0 misrounded, each time to the correctly rounded value.
  - **Not always closer.** The differential found three outcomes these classes do not promise. Of least_squares'
    moved solutions that were not refused, 94 at the default `LINALG_EPS` (beside 5,535 more accurate and 4,643
    about as accurate) and 46 more at `LINALG_EPS` = 0 are less accurate than 1.3.0's, on row-graded,
    ill-conditioned designs: A = [[1, 0], [2^-100, 2^200]] with b = (1, 2^300) gave x₀ = 1, exact, and gives −0
    (both normwise backward stable). qr of a matrix with an entry near DBL_MAX beside a column tiny against it can
    return ±∞ in R where the exact entry is finite (94 of the differential's qr cases). And 203 acosh and 18 asinh
    results that 1.3.0 rounded correctly are one ulp off (Fixed — f64 math). Known gaps has the first two.
  - **Unchanged:** the pointer walks, fmod's ten-binade step, cosh's single exp, the inlined classification and
    helpers, and every private-constant change; f32 cbrt, trunc, min, max, clamp and the comparators (all 2^32
    patterns, or 20 million pairs and 10 million triples, signalling NaNs aside); f32 tanh_cr and tanh_fast (all
    2^32 patterns).
- **Toolchain:** pin unchanged at cyrius 6.7.18; `lib/` and `cyrius.lock` unchanged, `cyrius.cyml` only in its
  comments.

### Security and memory safety

- **`ganita_mat_lu` and `ganita_mat_cholesky` overwrote the heap and returned success** (F001, CWE-787). Through
  1.3.0 both took n from m alone: a 1×1 or 2×8 `out_lu` for a 4×4 m had factor bits written over the next
  allocation's header, and lu returned success; a 1×2 `out_l` for a 3×3 m was zero-filled for 9 words, and cholesky
  returned 1. Both now return 0, with nothing written, unless the out-param is n×n; no other matrix out-param was
  unchecked. A flat array (`out_piv`, `b`, `out_x`, `out_vals`, `out_sigma`, a scratch, the data of `from`,
  `set_row` and `set_col`, `dot`'s arrays) carries no length: its length is the caller's guarantee, as the docs
  and SECURITY.md now say.
- **Null pointers no longer fault** (F003): `frobenius`, `max_norm` and `dot` (n > 0) return NaN, `from` returns
  null before allocating, `print` returns −2, and `set_row` and `set_col` with null data return −2; each
  dereferenced it. `ganita_mat_rows` and `_cols` remain unchecked accessors, like `get` and `set` (SECURITY.md).
- **`ganita_mat_submatrix` read outside the matrix** (F020; CWE-190 into CWE-125). An inverted range was refused
  only because r1 − r0 came out non-positive, and that subtraction wraps: `submatrix(m, 2^63 − 1, 0, −2^63, 3)`
  passed with an extent of 1 and returned a well-formed 1×3 read from near m. The order of the ends is now checked.
- **Overlapping out-params are refused** (F006), each in its function's failure shape: qr's `out_q` and `out_r`,
  any two of svd's `out_u`, `out_sigma` and `out_vt`, eigen_sym's `out_vals` and `out_vecs`, lu's `out_piv` and
  `out_lu`, inv_into's scratch over `out` or m, det_into's over m, and cholesky's `out_l` partly over m. Through
  1.3.0 `qr(A, Q, Q)`, `svd(A, U, s, U)` and `inv_into(A, B, B)` returned success with a wrong answer, and
  `eigen_sym(B, v, v)` returned 9 with v's header overwritten by eigenvalue bits. The documented in-place forms,
  which SECURITY.md lists, are not overlaps.
- **`LINALG_EPS` is checked** (F005): finite, ≥ 0 and < 1. lu (and through it det, det_into, inv and inv_into),
  gaussian_elim, qr, least_squares, eigen_sym, pseudo_inv and condition refuse any other value at entry, before
  writing or allocating. Under a NaN or +∞ factor 1.3.0's qr returned 0 with R = A and Q = I and least_squares a
  wrong x with status 0; under a NaN or negative one lu called [[1, 2], [2, 4]] non-singular and a 1×1 eigen_sym
  rotated at an index past its matrix, a write out of bounds.
- **Refusals allocate and write nothing** (F078, F081): inv, pseudo_inv, rank and condition refuse non-finite
  input before allocating (a refused 8×8 cost 720, 1,120, 64 and 64 bytes), and qr and eigen_sym take their
  working memory before their first write, so a −1 leaves the out-params as the caller had them.
- **`GANITA_MAT_MAX_ELEMS` is a `const`** (F004), with the same value. As a `var`, one assignment or a second
  top-level declaration ("last definition wins") could lift the CWE-190 guard: with the cap at 2^63 − 1,
  `ganita_mat_new(2^30, 2^31)` wrapped its byte count to 16 and zero-filled off the heap. Assigning it, taking its
  address or redeclaring it is now a compile error. So a program that includes this bundle beside cyrius 6.7.18's
  own `lib/ganita.cyr` (ganita 1.2.15) no longer compiles, in either order ("'GANITA_MAT_MAX_ELEMS' is already
  declared as a top-level const"), where through 1.3.0 the two copies drew one duplicate-function warning per
  shared function and the last definition won.
- **Thread safety is documented** (F080, F043), in SECURITY.md's new section and at `LINALG_EPS`: `LINALG_EPS` is
  one process-wide variable, to be set before threads start; a held scratch or out-param belongs to one call at a
  time; matrices are not locked; and the one global written at run time is the test counter of the hypot_cr slow
  path, which no result reads.

### Fixed — linear algebra contracts

- **`ganita_mat_least_squares` has a rank verdict** (F011): −2, before `out_x` is written, when a column's part
  orthogonal to the earlier ones is at most LINALG_EPS·min(max|a_ij|, ‖a_k‖), that is when the design is
  rank-deficient or numerically so at LINALG_EPS. Through 1.3.0 it returned 0: A = 0 gave x = (NaN, +∞),
  [[1, 1], [1, 1], [1, 1]] with b = (1, 2, 3) gave (−1.1e15, 1.1e15), and an exactly full-rank but numerically
  dependent 3×3 came back with a relative error of 7. Full column rank is now a documented precondition;
  `ganita_mat_pseudo_inv(A)`·b is the minimum-norm solution.
- **`ganita_mat_cholesky(A, A)` factors in place** (F002), as LAPACK's dpotrf does, bit-identical to out of place.
  Through 1.3.0 it zeroed A before reading it and called every SPD A "not positive-definite".
- **`ganita_mat_rank(A, +∞)` is −2** (F015), as `eq` and `is_symmetric` refuse that tolerance. The idiom the docs
  recommend, LINALG_EPS·frobenius(A), overflows to +∞ for a full-rank 0.75·DBL_MAX·I₂ whose σ₁ is finite, and rank
  answered 0.
- **`pseudo_inv`, `rank` and `condition` take a wide A** (F016), through Aᵀ without forming it, bit for bit the
  transpose route; `svd` keeps −2. least_squares sent under-determined callers to pseudo_inv, which refused them.
- **The failure NaN is 0x7FF8000000000000 on every target** (F025): trace's, det's and condition's (x86_64 gave
  0xFFF8000000000000), and the new null-guard NaNs of frobenius, max_norm and dot.
- **`ganita_mat_print`** (F019) prints an entry whose hundredths overflow i64, |v| from about 9.22e16, in
  `fmt_float(v, 2)` form. 1e17 printed as 9223372036854775807/100, and so did 1e300: the text +∞ had printed
  before 1.2.12.
- **Documented** (F018, F021, F048): what "singular" means in each family, and that the families can disagree
  about one matrix; that eigen_sym's values come back unsorted, in the converged diagonal's order (diag(1, 5, 3)
  gives (1, 5, 3)); and every allocating function's bytes per call.

### Fixed — linear algebra range and accuracy

- **The lu family and gaussian_elim watch each elimination step** (F010).
  - **Before:** a step whose result passed DBL_MAX, from the input's own size or from pivot growth, overflowed.
    inv([[1e308, −1e308], [1e308, 1e308]]) was [[1e-308, 0], [−0, 0]] for an exact 5e-309·[[1, 1], [−1, 1]],
    det(1e308·[[1, −1, −1], [1, 1, 1], [1, 1, 0.5]]), condition 9, was 0.0, and gaussian_elim of the first with
    b = (0, 2e307) returned 1 with x = (0, 0) for (0.1, 0.1).
  - **Now:** a step that can overflow is first computed without storing. If it would, the factor moves into the
    working scale A·2^-64 at that step and the elimination goes on there; U comes back ±∞ only for an exact entry
    above DBL_MAX. W₂₆ (unit diagonal, −1 below it, last column 1) times 2^999 factors as times 2^1001 does: det
    +∞, its exact 2^25999 rounded, and inv exact. An elimination that overflows in the working scale too is refused
    (lu, inv_into and gaussian_elim 0, inv null, det NaN; W₉₀·2^999), and a pivot the move rounds to 0, finished or
    the step's own, makes the matrix singular (lu 0, det 0.0, inv null): that needs `LINALG_EPS` = 0, or growth
    past about 2^1995.
  - **The inverse after a move:** inv and inv_into check every column before writing. A column that overflows as
    2^64·A⁻¹ is solved again against 2^-64·e_k, in A's own scale, and one that overflows even there refuses the
    inverse (inv null, inv_into 0, nothing written, in place too) though lu factors the matrix: an entry above
    DBL_MAX, or a product past about 2^1088. Under `LINALG_EPS` = 0, blockdiag(2^1023·[[1, 1], [1, −1]], 2^-1000)
    gives inv[2][2] = 2^1000 with zeros above it, where 1.3.0 had that column right and the 2×2 block wrong.
  - **Unchanged:** an elimination that did not overflow in 1.3.0 keeps its bits, at any input scale, and so does
    an inverse from a factor that never moved (Known gaps). Moving down rounds an entry below 2^-958 once (one at
    or below 2^-1011 to 0).
- **gaussian_elim and least_squares watch their back substitution** (F010, F014). An x_i that comes out ±∞ or NaN
  moves the rest of the substitution down by 2^-64 (least_squares first back to b's own scale where A was lifted)
  and row i is solved again. The components already solved keep their values and each is scaled back once at the
  end, so a component above DBL_MAX is ±∞ and every component solved before the first move is the unwatched
  substitution's: 2^1022·[[1, 1], [1, 1 + 2^-27]] with b = (2^999, 1.5·2^999) gives (−7.99999988, 8), not
  (−∞, 8), and diag(1, 2^-30) with b = (1, 2^1000) gives (1, +∞), not (NaN, +∞). A move rounds, once, what it
  takes into the subnormals: the b entry of each row still to solve, an earlier component's product in a later
  sum, and during gaussian_elim's elimination b's column (Known gaps). The refusal (gaussian_elim 0; least_squares
  −2, `out_x` untouched) comes when the substitution, or gaussian_elim's b column after its move, overflows even
  with the 2^64 of room. A component above about 2^1088 always does — 1.3.0's least_squares returned 0 with
  (NaN, +∞) for diag(1, 2^-600) and b = (1, 2^1005) — and so can a representable solution of a strongly graded U
  or under pivot growth in b: U = [[2^984, 2^1023, 0], [0, 2^984, 2^1023], [0, 0, 2^984]] with b = (0, 0, 2^1023),
  x = (2^117, −2^78, 2^39), is refused though lu factors U, and solved exactly at 2^-100 times the system.
  lu_solve and cholesky_solve do not watch theirs (Known gaps).
- **det carries a separate exponent** (F013) once a partial product leaves the normal range: diag(1e11 ×29,
  0.2 ×20) was +∞ for a determinant near 1.05e305, and diag(2e-6 ×57, 1e6 ×3) was 0.0, "singular", for 1.44e-307,
  with lu's sign 1. A determinant whose partial products all stay normal keeps its bits, and so does one whose
  partial products were all exact (a subnormal pivot times ±1): the exponent is applied inside the last product,
  which rounds once, into the subnormals included. 0.0 and ±∞ are still what
  a determinant out of range rounds to (1e-20·I₁₇ gives 0.0): lu's sign, or condition, says whether A is singular.
- **eigen_sym near DBL_MAX** (F009): past 2^(1022 − k), k = ⌈log₂ n⌉, the working copy is scaled by 2^-s, s = k + 2
  rounded up to even, and the values are scaled back, so an eigenvalue above DBL_MAX is ±∞, never NaN. Through
  1.3.0 [[−1e308, 1e308], [1e308, 1e308]] gave NaN values with status 1 (exact ±1.414e308), [[0.5e308, 1e308],
  [1e308, 0]] values 17 % and 28 % off, and 2^1021 times the 10×10 [[0, J₅], [J₅, 0]] values 0.1 % off.
- **eigen_sym's rotation keeps its coupling for a large θ** (F012): past |θ| = 2^27, t = 1/(2θ) without forming θ²,
  and a θ that overflows takes t = a_pq/(a_qq − a_pp). Above about 2^512 θ² overflowed and t was ±0:
  [[1e200, 0.1], [0.1, 1e-200]] gave (1e200, 1e-200) for an exact 9.9e-201. The bits are 1.3.0's wherever θ² was
  finite; where it overflowed, the values, vectors and rotation count can change, which is common with
  LINALG_EPS = 0 and with widely graded matrices, not only near DBL_MAX.
- **qr and least_squares also judge a column against its own norm** (F017). A column is reflected when its tail
  exceeds LINALG_EPS·max|a_ij|, 1.3.0's test, or else LINALG_EPS·‖a_k‖. Through 1.3.0 a full-rank column whose
  entries all sat below 1e-12 of max|a_ij| was never reflected: [[1, s], [1, 2s], [1, 4s]], s = 1e-13, kept
  R[2][1] at 14 times |R[1][1]|, least_squares of it with b = (0, 0, 1) gave x = (3.52, −1.37e13) for
  (−0.5, 3.57e12), and qr([[1e-13, 1], [1e-13, 1]]) had max|Q·R − A| = 2.0e-13 (now 3.3e-16). No column 1.3.0
  reflected is skipped. Reflecting one 1.3.0 skipped is not always closer: on a row-graded, ill-conditioned design
  it can lose a component 1.3.0 solved exactly, and beside an entry near DBL_MAX it can leave ±∞ in R for a finite
  exact entry (Bits; Known gaps).
- **qr and least_squares at the subnormal end** (F014): a matrix below 2^-900 is factored as A·2^960, exactly.
  least_squares lifts b with it, by the largest 2^e ≤ 2^960 that keeps b at or below 2^1000, and Q^T·b's first n
  words again after the reflections, so its working x' stays near x: diag(2^-910, 2^-910) with b = (2^41,
  1.1·2^-1022) is exact.
  qr([[3e-320, 1e-320], [4e-320, 2e-320]]) had max|QᵀQ − I| = 7.3e-5, a deep-subnormal 3×2 had max|Q| = 1.0204
  (now below 1, with Q·R exact), and least_squares of [[2e-320, 1e-320], [1e-320, 3e-320]] with
  b = (1e-320, 2e-320) was 1.5e-4 off (0.2, 0.6).
- **Checked:** the moved results against exact arithmetic (fractions, or 3000-digit decimals). Differentials
  against 1.3.0 (163,000 seeded calls; 14,400 and 8,528 matrices across the range) found changes only in the
  classes listed under **Bits**, and a differential of 148,147 calls before and after the pointer walks found none.
  The audit report's whole-API differential, run after the merge (200,000 matrix cases, at the default
  `LINALG_EPS` and at 0, out of place and in every documented in-place form), found changes only in those classes
  too, and the two outcomes under Known gaps.

### Fixed — f64 math

- **`ganita_f64_pow` was up to ~710 ulp off for |y| > 2^31 with x within 2^-20 of 1** (F022), and some results were
  +∞ for a finite answer, or finite past overflow. fdlibm's branch takes x − 1 to have 20 trailing zeros, so that
  ivln2_h·(x − 1) is exact; the product rounds whenever x − 1 has more than 29 significant bits, and |y·log₂ x|
  carries that error into the exponent. x − 1 is now split so the product is exact. Over about 360,000
  MPFR-checked inputs from the band the largest error falls from 710 to 0.80 ulp (0.83 at an input outside that
  sample, whose bits did not move), the correctly rounded share rises from 69.4 % to 93.6 %, and the 53 spurious
  +∞ and 15 spurious finite results are gone; 2 of the 94,813 results that moved went farther from MPFR,
  subnormal ones at a rounding midpoint. Where x − 1 has at most 29 significant bits the bits are 1.3.0's.
- **`ganita_f64_hypot` no longer overflows just below DBL_MAX** (F023). Its scaled form is up to about 1.9 ulp off,
  so within about 1.4 ulp below DBL_MAX its rounding could pass the overflow threshold:
  hypot(0x7FA1FC2E756694D4, 0x7FEFFAF1BF665EB8), DBL_MAX − 0.88 ulp, was +∞. A +∞ from that form is now recomputed
  in double-double, and overflow decided exactly against DBL_MAX + ½ ulp (`_gn_hypot_top`: plain arithmetic, no
  call into the tier). Against an exact integer oracle: 0 wrong results on 99,329 rare-path pairs, and 19,085
  spurious +∞ gone among 349,759 pairs near DBL_MAX; only results that were +∞ change. A test row that called
  hypot(3e-116, 4e-116) exact now says it pins bits 0.8 ulp below the exact value.
- **`ganita_f64_asinh` and `ganita_f64_acosh` take ln(2|x|) on (2^26, 2^1023)** (F024), one rounding where
  ln|x| + ln 2 took two. They were up to about 0.98 ulp off there and stepped down an ulp across 2^26; they are
  now monotone across it, and within 0.500 ulp on the repair's MPFR sample. Not everywhere: the audit report's
  whole-API differential measured 0.5134 ulp for acosh just above 2^26, where ln(2x) leaves out acosh's −1/(4x²),
  about 1/64 ulp there, and 0.5003 for asinh; 203 acosh and 18 asinh results that 1.3.0 rounded correctly are now
  one ulp off.
- **NaN conventions** (F025, F026), stated in the module header. A NaN made from non-NaN arguments is
  0x7FF8000000000000 on every target (the f32 forms give 0x7FC00000): asin and acos outside [−1, 1], acosh below 1,
  atanh outside [−1, 1], tan(±∞), pow of a negative base to a non-integer. A NaN argument comes back quieted, sign
  and payload kept; through 1.3.0 sinh, cosh, tanh, cbrt, acos, acosh, atanh, atan2 and hypot returned a
  signalling one as it was, and pow returned a fresh NaN. With two NaN arguments pow returns its base's, atan2 y's
  and hypot x's. fmod keeps glibc's bits.
- `ganita_f64_hypot`'s doc no longer says "no overflow protection", stale since 1.2.4 (F028).
- **Checked:** everything else in math_advanced keeps 1.3.0's bits over 14 million inputs (1 million per
  function), 1.8 million f32-forwarder inputs and 1.2 million fmod pairs, and x86_64 and aarch64 agree on every NaN
  and every pure-arithmetic result.

### Fixed — f32 tier

- **`ganita_f32_hypot` is correctly rounded** (F031). The legs square exactly in binary64, one sqrt follows, and a
  value on a binary32 rounding boundary is settled exactly (TwoSum, Sterbenz). 1.3.0 narrowed `ganita_f64_hypot`
  and misrounded at and near binary32 midpoints: about 1 exact tie in 8, 11,874 of 44,903 constructed
  near-midpoint pairs and 625 of 1,350,001 MPFR rows. hypot(0x7F7FC5D0, 0x7D2C8FF8), exactly the overflow
  threshold 2^128 − 2^103, was FLT_MAX instead of +∞. It now has 0 mismatches against MPFR (those 1,350,001
  rows), against exact verdicts (633,111 constructed rows) and against `ganita_f32_hypot_cr` (30,003,267 pairs).
  The NaN and ∞ rules are unchanged.
- **Signalling NaNs come back quiet** (F027; IEEE 754 §6.2), sign and payload kept, from exp, exp2, cbrt, sign,
  clamp (for a NaN x), and min and max (when both operands are NaN). abs and neg stay sign-bit operations.
- **A domain error is 0x7FC00000 on every target** (F025, completed by the integrator): sqrt, ln and log2 of a
  negative number (−∞ included) and sin and cos of ±∞ return it themselves. Through 1.3.0 they returned the
  builtin's default NaN narrowed, 0xFFC00000 on x86_64 and 0x7FC00000 on aarch64; ±0 and NaN arguments are
  unchanged (sqrt(−0) = −0, ln(−0) = −∞). The TIER 0 operators (add, sub, mul, div, and lerp on them) keep IEEE
  arithmetic's own NaN, as C's float operators do. 17 rows pin it, the same on x86_64 and aarch64.
- **`ganita_f32_clamp`'s doc is exact about zeros** (F035). In the order −0 < +0, a zero x below a zero lo or above
  a zero hi takes the bound's sign: clamp(−0, +0, 1) = +0 and clamp(+0, −1, −0) = −0, where Rust, C++ and
  `f64_clamp` keep x. A zero x on the inner side keeps its own. lo > hi returns hi, and a NaN bound is ignored.
  The bits are 1.3.0's; 14 rows pin them, and clamp equals min(max(x, lo), hi) on all 2,744 triples of 14 edge
  values.
- **Each binary32 midpoint misround is named** (F030): ln (5 arguments), exp2 (2), atan (2), sin (2), cos (4) and
  acos (2), plus atan2's subnormal and pow's cases, each doc pointing to the `_cr` form (atan's to the new
  `ganita_f32_atan_cr`). Call examples are bit patterns: the correctly rounded exp2 is
  `ganita_f32_pow_cr(0x40000000, x)`. The bits stay: an exact fix needs the tier, or tables that rest on
  toolchain-dependent scans.
- **The native-vs-widened note says what can be observed** (F033). One + − × ÷ gives the same bits native or
  widened (50,000,000 pairs checked), so no single result shows the tier is native; rounding per call does. lerp
  differs from 1.1.x on about 1 input in 6 (15.7 % of 10^6 triples, a, b, t uniform in [0, 1)), usually by 1 ulp
  (1.2 % by more), and by far more under cancellation: lerp(1e8, 1, 1) is +0, where 1.1.x gave 1.0. New lerp rows
  fail on a widened or a fused form.

### Fixed — correctly rounded tier

- **`ganita_f64_hypot_cr` of two NaNs returns x's, quieted, on every target** (F038). impetus's kernel returns x + y
  there, and aarch64 gives a signalling NaN priority, so for a quiet x and a signalling y it returned y's (9 of 9
  such pairs under qemu). x86_64's bits are unchanged (a 64-pair NaN grid, and 20 million random pairs).
  `tests/crmath.tcyr` pins 12 rows of hypot's NaN arguments bit for bit; without the guard, 3 fail on aarch64.
- **tanh_fast's error bound is a bound** (F040): at most 0.95 ulp below 0.625, 1.35 on [0.625, 2) and 0.57 above,
  first-order bounds attained to 0.914, 1.3448 and 0.5618 ulp. 1.3.0's 0.83, 1.33 and 0.55 were the maxima of a
  sample, which 0x3FE4000000193037 exceeds at 1.3448 ulp. `gen_crmath_tests.py` checks its tanh_fast rows against
  the figures in the doc comment. No bit changed.
- **The calling convention is stated correctly** (F042): an untyped value crosses by its bits; an unannotated
  `var y = ganita_f64_<f>_cr(…)` is an f64 binding, so arithmetic and comparisons with y on the left are binary64
  (`y + 1` leaves y as it is; `load64(&y)` gives the pattern); a typed f64 given to a binary32 function is
  narrowed; a typed f32 given to a binary64 function is not widened, and nothing warns; only some integer literals
  warn. ADR 0006 matches.
- **The binary32 midpoint inventory lists asin's and atan's two each** (F044), in `src/crmath_api.cyr` and
  `scripts/oracle/f32_midpoints.py`.
- **`tests/crmath.tcyr` carries its own includes** (F075), `lib/io.cyr` among them, and builds with
  `cyrius build --no-deps`; CI builds it so.

### Added

- **`ganita_mat_det_into(m, scratch)`** (F048): det's bits with 0 bytes allocated, on a held
  `ganita_mat_inv_scratch_bytes(n)` scratch. det allocates 16 + 8n(n + 1) bytes a call, 112 B at 3×3.
- **`ganita_mat_singular_values(m, out_sigma)`** (F082): the values-only SVD for any shape, svd's σ bit for bit.
- **`ganita_f32_sinh`, `_cosh`, `_tanh`, `_asin`, `_acos`, `_asinh`, `_acosh`, `_atanh`** (F034): f32 twins of the
  f64 functions (widen, `ganita_f64_*`, narrow), so every f64 transcendental now has one. Within 1 ulp, not proven
  correctly rounded; their docs point to `ganita_f32_asin_cr`, `_acos_cr`, `_tanh_cr` and `_tanh_fast`.
- **`ganita_f64_atan_cr`, `ganita_f32_atan_cr`** (F083; the atan half of roadmap G-6): the tier's correctly rounded
  atan2 at (x, 1). 0 mismatches against MPFR on 1.2 million arguments in each format, and on 200,038 binary64 ones
  with the accurate path forced. The scan of all 2^32 binary32 arguments finds two midpoints, ±0x3D8D6B23,
  tie-broken to ±0x3D8D31C3 (`ganita_f32_atan` gives ±0x3D8D31C2). The tier is now 17 functions in both formats.
- **Example 06** (F056), `docs/examples/06-correctly-rounded-and-allocation-free.cyr`: the `_cr` tier in both
  formats, called untyped and typed; exact fmod; tanh_fast; and inv_into with held scratch beside an in-place
  lu_solve, the heap measured to show no growth.
- **Tests:** 634 new assertions in `tests/ganita.tcyr` and 737 in `tests/crmath.tcyr`. Linear algebra: out-param
  shapes, overlaps, null guards, the LINALG_EPS refusals, exact failure-NaN bits, the range and overflow watches,
  eigen_sym's phase 2 and zero-diagonal rule (F062), gaussian_elim's scale over all of A (F065), inv_into's out
  shape per dimension (F060), the zero matrix (F064), cholesky_solve's zero diagonal (F066), 1.3.0 bit-identity
  pins (F073) and pinned hashes over the pointer walks. f64: the NaN conventions, pow's band, hypot on both sides
  of the overflow threshold, asinh and acosh across 2^26, fmod's NaN x, |x| = |y|, subnormal and ten-binade paths
  (F063), pow past |y| = 2^64 and at z = 1024 (F068). f32: the twins against MPFR, hypot's 40,000 near-midpoint
  pairs judged in integers (1.3.0 misrounded 309), lerp rows a widened or fused form fails, the comparators' NaN
  guards and sign steps (F069), clamp's zeros. The tier: rows reaching every fallback site of each binary64
  function, each candidate of a two-candidate site wrong for some row (F058; 36 of 36 site mutants killed),
  tanh_fast's golden rows (F061), asin across 2^-26 (F067), atan, hypot's NaN pairs and typed-boundary canaries.
- **Benchmark rows:** 32 in `tests/ganita.bcyr` (lu, det_into, inv_into, cholesky and qr at 40×40 and
  gaussian_elim at 40×41; lu, det and det_into at 3×3; least_squares at 400×40; singular_values at 20×20; copy,
  transpose, submatrix and is_symmetric at 100×100; fmod's widest gap and random patterns; asinh, cosh, hypot and
  pow; the rewritten f32 functions beside the forms they replaced, and f32 hypot_cr), and atan_cr's in
  `tests/crmath.bcyr`.

### Changed

- **POINTER POLICY reversed** (F045; [ADR 0008](docs/adr/0008-hot-loops-walk-pointers.md)): the factor and solve
  loops walk hoisted row and column pointers after checking every shape, as the multiply has since 1.2.4
  (`src/matrix.cyr`). 1.2.4's reason for confining pointers to the multiply no longer holds (Corrections, below).
  The accessors stay for setup, cold paths and the O(n²) passes beside an O(n³) one.
- **Private constants are `const`, and private names leave stdlib's prefixes** (F079). math_advanced holds 71
  consts (its 61 vars and 10 new), renames 13 `_F64_*` / `_f64_*` names to `_GN_*` / `_gn_*`, inlines
  `_f64_is_int` and `_f64_int_is_odd` away, and reads private const copies of stdlib's F64_ONE, F64_TWO, F64_HALF,
  F64_PI, F64_PI_2, F64_PI_4 and F64_LN2, so a consumer that writes those globals no longer moves math_advanced's
  own arithmetic (the stdlib code it calls still reads them; Known gaps).
  math_f32's `_f32_key`, `_f32_is_nan` and `_f32_cmp_key` are inlined (F047), and its privates are `_gn_f32_*` /
  `_GN_F32_*`. linalg's private constants and tanh_fast's Cephes coefficients are const. No `_F64_*`, `_f64_*` or
  `_f32_*` name is defined in `src/` any more. Bit-identical.
- **`ganita_f32_tanh_cr` is `ganita_f64_tanh_fast` narrowed** (F037), x itself below 2^-27 and ±1 from 10, with the
  same bits at all 2^32 arguments: RN64(tanh x) stays at least 5 binary64 ulps from every binary32 midpoint on
  [2^-27, 10), and tanh_fast is within 1 ulp of RN64. ADRs 0006 and 0007 are amended: tanh_fast must stay within 4
  binary64 ulps of RN64 at binary32 arguments.
- **qr and least_squares share one Householder step** (F084), `_linalg_house_step`, bit-identical, without its dead
  `vnorm > tol` guard.
- **Cost and range, documented:** `lu_solve` and `cholesky_solve` re-scan a held factor for non-finite words on
  every call, about a third of a solve at n = 10 to 100 (F049), and do not watch their substitutions;
  both hypot_cr docs note the slow path's test counter (F043); `ganita_f32_hypot_cr`'s doc points to
  `ganita_f32_hypot`, which gives its bits on every pair checked (30,003,267), about 14 times faster.
- **`dist/` regenerated:** `dist/ganita.cyr` grows to 14,526 lines (was 12,451); `dist/ganita.deps` lists the same
  three leaves, now as alloc, fmt, math.

### Performance

Bit-identical, except where a fix above says otherwise.
- **The factor and solve loops** (F045), best of 5 interleaved runs on one core, two runs, against the get/set form:
  lu 1.7–1.9× at 3×3 and 4.6–5.0× at 40×40; det and det_into 1.6–1.7× at 3×3 and 4.5–5.0× at 40×40; inv_into
  1.6–1.7× and 3.0–3.4×; inv 3.4× at 60×60; cholesky 3.2–3.4× at 40×40; gaussian_elim 5.0–5.2× at 40×41; qr
  3.4× at 40×40; least_squares 1.8–1.9× at 1000×3 and 3.3–3.5× at 400×40; lu_solve 1.9–2.0× and
  cholesky_solve 2.0–2.2× at n = 40; eigen_sym 2.5× at n = 20, 2.9–3.5× at 40 and 2.9–3.0× at 80. Control rows
  of untouched code (mat_mul, rank, svd, copy) read 0.97–1.06×. A 148,147-call differential found 0 differences.
- **The whole-matrix walks** (F020): copy, neg and submatrix skip the zero fill, and mat_new's fill, from, add, sub,
  scale, transpose, copy, neg, submatrix, max_norm and is_symmetric walk pointers. Best of 10 interleaved runs at
  100×100 against 1.3.0: submatrix 6.5×, transpose 5.7×, max_norm 4.1×, is_symmetric 3.4×, copy 2.9×, neg 2.5×,
  mat_new 1.7×, from 1.6×, add 1.4×, scale 1.25×. pseudo_inv's raw allocation measured 0.97–1.03× and was not
  taken.
- **f64**, on x86_64, interleaved against the 1.3.0 bodies:
  - `ganita_f64_fmod` (F007) takes one exact `(mx << 10) % my` per ten binades of exponent gap where 1.3.0 stepped
    one binade at a time. In thread CPU time on Zen 3, best of 25: fmod(DBL_MAX, 2^-1074) 4.4 → 0.67 µs (6.6×)
    with the core's SMT sibling idle, 9.1 → 0.79 µs (12×) with it busy; random finite bit patterns 0.77 →
    0.13 µs. A gap of 10 binades or fewer is up to 8 % slower (one more compare). Bit-identical to 1.3.0 and to
    glibc on 1.2 million pairs covering every gap from 0 to 2097.
  - asinh 1.33–1.35× above 1e8 (99 → 74 ns), cosh 1.17–1.20× on [22, 500) and 1.32× on [500, 709) (95 → 71 ns)
    (F029); hypot 1.49× (68 → 46 ns) and pow 1.17–1.19× (342 → 292 ns), classifying their arguments inline on the
    magnitude bits (F046).
- **f32**, the bench rows, pinned, three runs, ns a call against the 1.3.0 form (F031, F032, F036, F047): hypot
  14–16 vs 40, and about 14× faster than hypot_cr's 200–208; cbrt 59–61 vs 131–136, deciding its own binary32
  rounding; trunc 3.2–3.7 vs 14.0–14.3 on negative inputs, now one f64_trunc; clamp to [0, 1] 10.1–10.4 vs 43–48
  and min 8.1–9.2 vs 20.0–20.7, with the NaN test and ordering key inline.
- **`ganita_f32_tanh_cr`** about 2× faster on [−3, 3] (F037).

### CI, fuzzing and tooling

- **A real fuzz harness** (F008; roadmap G-1). `tests/ganita.fcyr` was a `cyrius init` scaffold that passed by doing
  nothing. It is now seeded and deterministic: 8 seeds × 15,000 iterations, 2,166,538 calls and 9,180,156 contract
  checks over 14 families of calls, round-robin in 15 slots (the LU family takes two), with n = 1..8, valid shapes
  with adversarial values (range ends, subnormals, ±0, NaN payloads, ±∞, singular and graded matrices). It checks
  ADR 0001's vocabularies, ADR 0004's refusals with nothing written, backward-error bounds, the documented
  bit-identities, fmod against an exact integer reference, the f64 functions against the `_cr` tier and the f32
  arithmetic against the same operations in f64; it asserts a floor of 5 million checks and prints a digest. CI runs
  it as `cyrius fuzz --poison`, which redzones every heap block, and the harness sweeps the redzones after every
  call: 0 failures, and 0 over 48 seeds (12,998,214 calls, 55,077,417 checks), plain and poisoned.
  - Its bounds tightened as 1.3.1's fixes landed: Q's entries at every scale (F014), pow within 1 ulp of pow_cr for
    every y (F022), hypot within 2 ulp everywhere (F023), rank(A, +∞) = −2 (F015), and no NaN in a success from
    gaussian_elim or least_squares. qr's and least_squares' residual bounds keep a LINALG_EPS term by design.
    gaussian_elim's verdict is lu's, except that it may refuse a system whose substitution, or b's column, overflows
    even with 2^64 of room, which the harness accepts only where lu_solve of the same b gives a non-finite component
    or one of at least 2^1000; inv_into's refusal of an inverse that overflows after a move is accepted only where
    lu_solve of a unit vector does the same.
- **New CI steps:** the suites in poison and bounds-checked mode; the fuzz harness under `--poison`, in place of the
  plain run; every archived repro built and run to exit 0 (F071); the MPFR oracle's self-checks;
  `gen_crmath_tests.py --check`, which now ignores the MPFR version its header names, and
  `vendor_crmath.py --check`; `cyrius audit`; a `--no-deps` build of `tests/crmath.tcyr` (F075); a self-test that
  the warning gate still fires; and a guard against tracked Python bytecode (F039). The examples build with
  `--no-deps` (F052).
- **The warning gate missed a build's first warning** (F057), which `cyrius build` prints on its progress line. CI
  and `scripts/consumer-check.sh` match `(^|[[:space:]])warning:` in every build-like step, the bench step now
  included (its one warning, a discarded `#must_use` result, is fixed).
- **CI installs the toolchain through `scripts/install-cyrius.sh`** (F076), which verifies the release's
  Ed25519-signed SHA256SUMS against a pinned key, checks the tarball against it, and runs the installer shipped
  inside that tarball; through 1.3.0 CI piped `main`'s install.sh into sh. Workflow tokens are read-only, only the
  release job may write, and checkouts no longer keep the token in `.git/config`.
- **Releases publish `dist/ganita.cyr`, `dist/ganita.deps` and SHA256SUMS** (F077), after checking the bundle's
  version header against the tag; through 1.3.0 they uploaded `build/*`, the smoke binary.
- **`.github/workflows/aarch64.yml`** (F070) cross-builds the suites and runs them under qemu-user, weekly and on
  demand. It is not a merge or release gate.
- **`scripts/vendor_crmath.py --check`** verifies a sha256 record of `src/crmath.cyr` and `src/crmath_data.cyr`
  first, so a hand edit fails without the sibling repos checked out, where it exited 0 "unverified" (F059).
- **Scripts:** `bench-history.sh` parses bench names that contain `: ` and appends nothing from a failed run (F072);
  `coverage-honest.sh` runs Python isolated (`-I -B`), so a stray `glob.py` no longer turns the count into 0/0, and
  its header carries no count to go stale (F074, F055). A tracked `scripts/oracle/__pycache__/*.pyc` is removed and
  Python bytecode is ignored (F039).
- **Oracles:** atan joins `mpfr_ref.py`, `cr_verify.py` and the binary32 midpoint scan, and `cr_verify.py` fails a
  binary64 function whose accurate path is never reached.
- **The suites' own hygiene:** `cyrius audit` checks `tests/` too, and seven test helpers gained the doc comments it
  requires; `t_ulps` counts values of opposite sign as far apart; a bench row no longer discards a `#must_use`
  result.

### Documentation

- **Examples check what they print** (F050): each exits 1 on a wrong result, so CI's examples step fails on a wrong
  answer, not only on a crash, and example 04's pseudo-inverse check catches a NaN its maximum used to drop.
  Example 03 shows least_squares' −2 for a rank-deficient design, with `out_x` left as it was, and the
  pseudo-inverse's minimum-norm solution instead (F011). Example 05 shows that one f32 operation gives the same bits
  native or widened, contrasts a per-call chain with an f64 accumulator, checks lerp against exact values (F033),
  and no longer writes NUL bytes into its output. The examples build with `--no-deps`.
- **README's Consuming section** (F053): vendor `dist/ganita.cyr`, which each GitHub release now attaches, and keep
  `ganita` out of `[deps].stdlib`, because the toolchain's own `lib/ganita.cyr` trails the release (cyrius 6.7.18
  carries 1.2.15), and from 1.3.1 the two copies together do not compile (F004, above). getting-started points
  there. README also points to SECURITY.md's thread-safety section.
- **CONTRIBUTING.md and docs/guides/getting-started.md list the gate as ci.yml runs it** (F051), and the guides,
  examples and test headers no longer say that `cyrius build` skips `[deps].stdlib` for a file with its own
  includes (F052).
- **docs/examples/README.md** explains how values cross the typed `_cr` boundary (F056) and names all eight `[lib]`
  modules; getting-started's module order, layout table and `_compat` claim are corrected (F028).
- **SECURITY.md:** the out-param and flat-array contract, the overlap rule and its in-place exceptions,
  `LINALG_EPS`'s valid range, the thread-safety section, rows and cols as unchecked accessors, why get and set stay
  unchecked now that ganita's own loops walk pointers, and its size example (F001, F006, F028, F045, F080).
- **ADRs:** a new one, [0008](docs/adr/0008-hot-loops-walk-pointers.md), records that the hot loops walk pointers
  after their shape checks (F045). Amended for 1.3.1:
  - 0001 for what its codes now cover (the new contract refusals, least_squares' −2, gaussian_elim's 0, det and
    det_into, one failure NaN), with its status line, its four 1/0 exceptions and its Consequences bullet
    corrected (F055);
  - 0002 for the `const` cap (F004);
  - 0004 for `LINALG_EPS` and rank's tolerance as operands, refusal before allocation and the range work, with
    `inv_into`, `det_into` and `singular_values` among its judges (F055), and for the qr case near DBL_MAX that
    breaks its rule (Known gaps);
  - 0006 for atan, the calling convention, `ganita_f32_tanh_cr`, `ganita_f32_hypot`'s changed bits, hypot_cr's
    NaN pair and counter, and the vendor check; 0007 for tanh_fast's bound, the binary32 tanh_cr built on it, and
    why both tanh_fast forms stay untyped (F037, F040, F041, F042).
- **Notes in older documents**, dated and left otherwise as written: the 1.2.3 audit report's evidence that the
  f32 tier is native (`ganita_f32_add(2^24, 1) = 2^24`, which a widened form gives too; F033), the archived
  LINALG_EPS issue's 1.2.4 banner (the least_squares half closed only in 1.3.1), the archived performance backlog
  (eigen_sym's rotations, hoisted in 1.3.1) and the archived correctly rounded tier issue's counts.
- **state.md and the roadmap** are brought to 1.3.1. The roadmap closes G-1 and atan's half of G-6, and its *Later —
  recorded at 1.3.1* lists what this release left (G-8 to G-18) and the upstream items.
- **Dead links** to issue files since moved to `issues/archived/` are fixed in src, tests, scripts and eight repros
  (F054). Two repros that called private helpers 1.3.1 renamed carry their own bit tests.

### Corrections to earlier entries

The entries below are left as written; these are the places where they are wrong.
- **[1.3.0], "Where it comes from":** `src/crmath_data.cyr` holds 8 tables and 57 constants, 65 in all, not "65
  tables" (F055).
- **[1.3.0], tanh_fast's accuracy:** "at most 1.33 ulp against MPFR over 2,000,000 arguments" was a sample maximum
  (0.83, 1.33 and 0.55 ulp in the three bands), and the tails exceed it: 1.3448 ulp at 0x3FE4000000193037. The
  bounds are 0.95, 1.35 and 0.57 ulp (F040). `ganita_f64_tanh`'s 2.09 was its maximum on the same sample; its worst
  known error is 2.18 ulp, near 0.23.
- **[1.3.0], "Signatures":** values cross by their bits only while untyped. An unannotated `var y =
  ganita_f64_<f>_cr(…)` is an f64 binding whose arithmetic and comparisons are binary64, a typed f64 given to a
  binary32 function is narrowed, and a typed f32 given to a binary64 function is not widened (F042).
- **[1.2.13], "`rank` still accepts a tolerance of +∞ (answer 0)":** reversed. rank(A, +∞) is −2, because the
  tolerance the docs recommend overflows to +∞ for ordinary full-rank input (F015).
- **[1.2.8], "`pow` is within 1 ulp everywhere":** not for |y| > 2^31 with x within 2^-20 of 1, where its fdlibm
  branch was up to about 710 ulp off from 1.2.8 through 1.3.0; the 1.2.8 sweeps never sampled the band where the
  error shows (F022).
- **[1.2.4], "The pointer rewrite is deliberately confined to that one loop — it is the only O(m·n·k) one":** the
  factorizations are O(n³) too, and walking pointers there measured 2.9–5.2× at n = 40 with the same bits. 1.3.1
  reverses the policy (F045, [ADR 0008](docs/adr/0008-hot-loops-walk-pointers.md)).
- **[1.2.3], "Fixed — the out-of-bounds class"** (its audit report: "This sweep closed the class"): lu's and
  cholesky's out-params stayed unchecked (F001), and a submatrix window whose extent wraps i64 still read outside
  the matrix (F020). Its "Null arguments were dereferenced throughout. Gated everywhere." missed frobenius,
  max_norm, dot, from, print, and set_row and set_col's data (F003).
- **[1.2.2], "the auto-prepend is skipped once a file has includes":** not at the 6.7.18 pin. `cyrius build`
  prepends `[deps].stdlib` to a file with its own includes, and `cyrius test` does too unless `[build]
  test_standalone = true`; only a `--no-deps` build proves a file's include list (F052).
- **[1.2.0], `ganita_f32_lerp`:** its results differ from 1.1.x on about 1 input in 6, sometimes by far more than
  1 ulp, not "by 1 ULP"; and neither the assertion that pins `lerp(a,b,t) == add(a, mul(sub(b,a), t))` nor the
  `add(add(2^24, 1), 1)` pair can tell native arithmetic from a form widened per call. 1.3.1 adds lerp rows that
  can (F033).

### Known gaps

The main ones. [`docs/development/state.md`](docs/development/state.md)'s Known gaps and the audit report's *New
known gaps* have the rest, and the roadmap's *Later — recorded at 1.3.1* (the G-n items below) what is planned.
- `ganita_mat_lu_solve` and `ganita_mat_cholesky_solve` do not watch their substitutions: near DBL_MAX a product
  u_ij·x_j can overflow and leave ±∞ or NaN in x with status 0, as gaussian_elim and least_squares did through
  1.3.0 (G-9). The inverse of a factor that never moved is 1.3.0's unwatched solve too: an entry above DBL_MAX is
  ±∞ and can turn others in its column NaN (diag(2^-1000, 2^-1030) gives [[2^1000, NaN], [0, +∞]]; G-10). After a
  move, inv and inv_into refuse an inverse with a column that overflows even in A's own scale, in range or not,
  where lu factors the matrix.
- After a back-substitution move, gaussian_elim and least_squares round once what the move takes into the
  subnormals, so a component solved after it carries an absolute error that a large coefficient in a later row can
  amplify: under `LINALG_EPS` = 0, U = [[1, 2^1023, 0], [0, 1, 0], [0, 0, 2^-30]] with b = (1, 2^-1011, 2^1000)
  gives (1, 0, +∞) for (−4095, 2^-1011, 2^1030), where 1.3.0 gave NaN; and diag(1, 2^-30) with
  b = (2^-1011, 2^1000) gives (0, +∞) for (2^-1011, 2^1030). Per-row scales would remove it (G-18).
- The subnormal end of lu, lu_solve, cholesky and gaussian_elim is not lifted (LAPACK dgetrf's floor), and an
  inverse entry below 2^-1022 carries subnormal rounding (an output lift for inv is G-10). qr's R keeps rounding
  residue below its diagonal, and in a column qr leaves unreflected Q·R matches A only to the skip test's bound
  (G-12).
- Two outcomes of the column-relative skip (F017), found by the audit report's whole-API differential after the
  merge and not fixed in 1.3.1. On a row-graded, ill-conditioned design least_squares can lose a component 1.3.0
  solved exactly (the x₀ = −0 under Bits; normwise backward stable either way). And qr of a matrix with an entry
  near DBL_MAX beside a column tiny against it can return ±∞ in R for a finite exact entry, and a Q·R that no
  longer matches A: in the 2^-64 working scale that column has lost bits to underflow, and 1.3.1 reflects it where
  1.3.0 skipped it. [[−6.4e-308, 0], [−1.78e-301, DBL_MAX]] gives R₀₁ = −∞ for an exact R₀₁ of about
  −DBL_MAX·(1 − 6.5e-14).
- `ganita_f64_hypot` can return DBL_MAX where the correctly rounded result is +∞, within its ~1.9-ulp bound; that is
  kept, since 1.3.1 changes only results that were +∞. `ganita_f64_hypot_cr` is correctly rounded.
- The f32 functions that narrow an f64 value misround at the binary32 midpoints their docs list (F030); the `_cr`
  forms are correctly rounded.
- `ganita_f32_tanh_fast` stays untyped, so a typed f64 given to it is read by its low 32 bits (F041); typing it is
  left for a later release (G-13).
- Upstream: stdlib's F64_* globals are writable, and the stdlib code ganita calls still reads them
  (`_f64_rem_pio2` behind tan, and the sin and cos polyfills behind the f32 sin and cos, on every target; the exp,
  exp2, ln, log2 and atan polyfills on aarch64); impetus's hypot slow path increments a test counter that is not
  thread-safe; cyrius neither widens nor warns when a typed f32 reaches an f64 parameter.
- Not yet allocation-free (G-8): eigen_sym, svd and the functions built on it, qr, least_squares and mat_mul. The
  aarch64 run, the only one that can fail hypot_cr's NaN-pair pins, is weekly, not a gate.

## [1.3.0] — 2026-12-07 — toolchain 6.7.18; every open filing closed; a correctly rounded tier, exact fmod, an opt-in fast tanh

All eleven filings of 2026-10-31 – 2026-11-16 are closed and archived, and each repro exits 0 against
`dist/ganita.cyr`. So does every archived repro back to 1.2.2. Toolchain **6.7.5 → 6.7.18**.
- **Assertions:** **9,134** (was 1,249): 1,382 in `tests/ganita.tcyr`, 7,751 in the new
  `tests/crmath.tcyr` and 1 raw-include. Green on x86_64 and on aarch64 (qemu).
- **Public functions:** 87 → 125, plus the 55 aliases (`cyrius coverage` 180/180).
- **Bits:** no existing function changes its bits except where a fix says so below.

### Changed — toolchain pin and `lib/`

- `cyrius.cyml [package].cyrius` **6.7.5 → 6.7.18**.
- `lib/` re-vendored with `cyrius deps`, then `cyrius lib sync --full --relock`: 113 files, 86 changed, none
  added or removed, byte-identical to the 6.7.18 snapshot. `cyrius.lock` re-locked.
- The local `~/.cyrius/versions/6.7.18` matched the published tarball (`lib/` and `cycc`). The gate was green on
  1.2.15's own source before any other change.
- `_f64_rem_pio2` is still a plain `fn` in 6.7.18's `lib/math.cyr` (G-5).

### Added — the correctly rounded tier ([ADR 0006](docs/adr/0006-correctly-rounded-tier-is-opt-in.md))

Closes `2026-11-09-correctly-rounded-exp-sin-cos-hypot` (repro 48 → 0). Seven consumers had written or vendored
private copies of these functions.
- **What it is:** `ganita_f64_<f>_cr` and `ganita_f32_<f>_cr` for exp, expm1, ln, log1p, log2, log10, sin, cos,
  sincos, tan, acos, asin, atan2, hypot, pow and tanh. Each is the round-to-nearest-even of the exact value for every
  argument, with the same bits on every target. It is opt-in: the existing functions keep their bits.
- **Where it comes from:** `scripts/vendor_crmath.py` copies the code from the siblings' git tags into
  `src/crmath_data.cyr` (65 tables) and `src/crmath.cyr` (139 kernels, prefix `_gcr_`):
  - kimiya 2.0.1: exp, expm1, ln, log10, pow, sin, cos, sincos, atan2, acos;
  - pramana 2.0.1: log1p, tan, log2;
  - ushma 2.0.0: tanh;
  - impetus 2.0.0: hypot;
  - sharira 2.1.1 and jantu 2.0.1: the binary32 narrowing.

  The script checks 78 sibling copies of shared helpers against kimiya's text. `--check` re-derives both files
  from the tags. `src/crmath_api.cyr` is ganita's own: the public names, asin, and the binary32 tie-breaks for
  log10, tan, hypot and asin.
- **Signatures:** the binary64 forms are typed (`x: f64` → `f64`; sincos returns `(f64, f64)`). Values cross by
  their bits, so untyped bit-pattern callers work unchanged. The binary32 forms return bits in an i64, like the
  rest of the f32 tier.
- **Verification** (`scripts/oracle/cr_verify.py`, MPFR 4.2.2, x86_64 and aarch64):
  - about 250,000 arguments per binary64 function, plus about 20,000 with the accurate path forced;
  - 112,000–121,000 per binary32 function;
  - 0 mismatches, with identical bits and fast-path flags on both targets.
- **The binary32 proof:** an exhaustive 2^32 midpoint scan of the twelve one-argument functions
  (`scripts/oracle/f32_midpoints.*`). exp, expm1, log2 and tanh have no midpoint, and every other midpoint is
  tie-broken and checked against MPFR. hypotf's tie is decided exactly. powf's and atan2f's ties rest on the
  accurate path's bound, as the module header says.
- **Cost** (x86_64, pinned, binary64): exp 49 ns, expm1 52, ln 58, log10 75, sin and cos about 93, atan2 122,
  pow 140, acos 149, hypot 173, tan 189.
- **pravash's slow paths are gone:** sin and cos cost 90 ns at fl(k·π/2), where impetus's fixed-point slow path
  took 18 µs.
- **asin is ganita's own** (soorat's binary32 ask; no sibling had a verified one).
  - **How:** it is built from the vendored pieces of kimiya's acos: the same 1 − x², √ and atan core, with
    numerator and denominator exchanged, so the core's proven bounds hold.
  - **Checked:** 249,996 binary64 arguments, plus 20,089 through the accurate path alone, and 120,194 binary32
    arguments match MPFR on both targets.
  - **Midpoints:** the 2^32 scan found two binary32 midpoints (±0.53213656); each is tie-broken and checked.
  - **Cost:** about 1.1× acos's, side by side on one core.

### Added — `ganita_f64_fmod`, `ganita_f32_fmod`

Closes `2026-11-11-no-fmod` (repro 1 → 0).
- **What it is:** C's fmod, Rust's `%`. It is exact, with C11 F.10.7.1's special values, and every NaN carries
  glibc's bits.
- **How:** a port of hisab 3.4.1's integer-only `f64_fmod` (fdlibm's `e_fmod` shape). The f32 form widens; its
  narrowing cannot round.
- **Checked:** both equal glibc 2.44's `fmod` / `fmodf` bit for bit on 1,000,000 seeded pairs, with identical
  output on aarch64.
- **Cost:** 17 ns a call on pravash's ranges.
- **No `f64_fmod` alias:** hisab exports that name, and Cyrius resolves a duplicate fn "last definition wins".

### Added — `ganita_f64_tanh_fast`, `ganita_f32_tanh_fast` ([ADR 0007](docs/adr/0007-tanh-fast-is-opt-in.md))

Closes `2026-11-09-tanh-cost-on-gelu-consumers` by its third ask. `ganita_f64_tanh` is unchanged.
- **How it works:** Cephes' rational below 0.625, then 1 − 2/(e^{2|x|} + 1) on the tier's correctly rounded exp
  up to 20, then ±1.
- **Speed:** 52–54 ns over GELU's [−3, 3], where tanh takes 96–99 ns and 1.2.4's form took 49–51; 37 ns on
  [0.001, 1); 62 ns from 1 to 20.
- **Accuracy:** at most 1.33 ulp against MPFR over 2,000,000 arguments, where `ganita_f64_tanh` reaches 2.09.
- **The f32 form** equals the correctly rounded `ganita_f32_tanh_cr` on every binary32 (checked exhaustively).
- **Measured and ruled out:** a cheaper `_gn_expm1` with the same bits is not possible (typed locals ran ~10 %
  slower), and the correctly rounded tanh costs about 1.6× the current one.

### Added — `ganita_mat_inv_into`, `ganita_mat_inv_scratch_bytes`

Closes `2026-11-11-mat-inv-allocates-per-call` (repro 1 → 0).
- **What it is:** `inv_into(m, out, scratch)` returns 1 or 0. It is `mat_inv`'s algorithm and bits, into caller
  memory, with no allocation: a 3×3 cost 248 B a call before. `out` may be `m`, and on 0 `out` is untouched.
- **Scratch size:** `ganita_mat_inv_scratch_bytes(n)` = 16 + 8·n·(n + 3).
- **`ganita_mat_inv` is now `inv_into` plus two allocations.** It allocates the same bytes as before and gives
  the same bits.
- **A fourth 1/0 status**, beside `lu`, `cholesky` and `gaussian_elim` (ADR 0001, amended).
- **Not taken:** hisab's absolute pivot test and its NaN-filled results. ganita keeps its relative test and its
  refusal of non-finite input.

### Fixed

- **`ganita_mat_lu_solve` and `ganita_mat_cholesky_solve` allocate nothing** (`2026-11-11-mat-lu-solve-allocates-per-call`,
  `2026-11-15-mat-cholesky-solve-allocates-and-sums-in-another-order`; repros 1 → 0).
  - **Where y lives now:** y is computed in `out_x`, with the back substitution in place: 320 B a solve at
    n = 40 → 0.
  - **Aliasing:** `out_x` may be `b`. For lu_solve that first permutes b in place, after checking that `piv` is
    a permutation; if it is not, the call returns −2 and writes nothing.
  - **Bits and status codes:** bit-identical to 1.2.15 (a 4,000-system differential, solving both in place and
    out of place). `−1` is no longer returned.
  - **Declined:** pramana's second ask, a term-by-term summation order for Cholesky. ganita keeps LAPACK
    `dpotf2`'s order.
- **`ganita_mat_eigen_sym` judges each coupling against its own diagonal** (`2026-10-31-eigen-sym-absolute-stop`;
  repro 2 → 0).
  - **The change:** after the classical phase, row-cyclic sweeps rotate every pair with
    |a_pq| > 2^-52·√|a_pp|·√|a_qq| (Demmel–Veselić). A pair with a zero diagonal entry uses an absolute fallback.
  - **The witnesses:** [[1, 1e-13], [1e-13, 1]] gives 1 ± 1e-13, correctly rounded; it gave (1, 1) with
    identity vectors.
  - **Ordinary matrices:** on 3,000 random symmetric matrices every eigenvalue bit is unchanged, and the worst
    residual |A·v − λ·v|/max|a| falls from 5.3e-13 to 4.5e-16.
  - **Docs:** the doc comment now states the rule the code applies.
- **`ganita_mat_qr` and `ganita_mat_least_squares` near DBL_MAX** (`2026-10-31-qr-householder-overflow-near-dbl-max`;
  repro 6 → 0).
  - **Before:** past about DBL_MAX/2 the Householder vector overflowed. Status was 0 with Q = I and R = A (finite
    and wrong), or with non-finite factors.
  - **The fix:** once max|a| passes 2^1000 they factor a copy scaled by 2^-64 and scale back. least_squares scales
    A and b independently.
  - **Results:** every witness equals its control times 2^s, bit for bit. Below 2^1000 nothing changes. An R entry
    whose exact value is above DBL_MAX is ±∞. ADR 0004's "known gap" note is closed.
- **`ganita_f64_pow(−1, y)` is 1 for |y| > 2^64**, as fdlibm gives (`2026-11-08-pow-minus-one-huge-even-exponent`;
  repro 12 → 0). It was +∞ for y > 0 and +0 for y < 0. The fix restores fdlibm's |x| = 1 guard in `_gn_pow_pos`,
  and the f32 form follows.
- **`ganita_mat_gaussian_elim` measures its singularity threshold over A alone** (`2026-11-11-gaussian-elim-pivot-scale-includes-rhs`;
  repro 1 → 0).
  - **Before:** b's magnitude decided whether A was "singular". [[1, −(1 − 1e-10)], [−1, 1]] was refused with
    b = (1000, 0).
  - **Now:** its threshold is `lu`'s, and its solution is bit-identical to `lu` + `lu_solve`.

### Decided

- **Special functions are in scope, later** (`2026-11-15-special-functions-scope-request`). lgamma, erf/erfc and
  the incomplete gamma and beta arrive from pramana's `src/special.cyr` when a second consumer needs them; see the
  roadmap's *Scope decisions*.

### Changed — gates, docs, `dist/`

- **Word-boundary coverage floor 91 → 93** (229/246).
  - `scripts/coverage-honest.sh` prints the vendored `src/crmath.cyr` / `src/crmath_data.cyr` without gating them
    (see its header).
  - The new linalg helpers are called by name.
  - The six over-long 1.2.13 test lines are wrapped, so `cyrius audit` lints clean.
- **ADRs:** 0001 and 0004 amended; new 0006 and 0007.
- **Docs:** README, the examples README's failure table and example 02 follow the new status codes. The roadmap
  records the pin, the 1.3.0 milestone (the fuzz harness, G-1, moves to 1.3.x) and the scope decision.
- **New benchmark rows:** solves from held factors, `inv_into`, fmod and tanh_fast. `tests/crmath.bcyr` times
  the tier.
- **`dist/` regenerated:**
  - `dist/ganita.cyr` grows to 12,451 lines (was 5,036), with the three tier modules after `math_f32`.
  - `dist/ganita.deps` is unchanged (`math alloc fmt`); the tier needs no stdlib leaf.

## [1.2.15] — 2026-10-08 — toolchain 6.7.5 (the W2 stdlib wave)

No source change: every function, signature and result is 1.2.14's. Toolchain **6.6.18 →
6.7.5**. **1,249 assertions**, unchanged.

### Changed — toolchain pin and `lib/`

- `cyrius.cyml [package].cyrius` **6.6.18 → 6.7.5**; `cyrius.lock` re-locked (113 rows).
- `lib/` re-vendored with `cyrius deps`, then `cyrius lib sync --full --relock`: 113 files,
  byte-identical to the 6.7.5 snapshot (written from the 6.7.5 tag). The bump needed no source
  change and surfaced no new error or warning: build, smoke, tests, fuzz, bench, both coverage
  floors (142/142 and 173/190), the consumer check, the `--no-deps` raw-include build and the five
  examples are green on 1.2.14's own source.
- `dist/ganita.cyr` regenerated: only its version header changes. `dist/ganita.deps` is unchanged
  (`math alloc fmt`).

### Noted — the stdlib-private dependency (G-5)

- `ganita_f64_tan` (and `f64_tan`, `ganita_f32_tan`) still calls stdlib math's private reducer
  `_f64_rem_pio2` ([ADR 0003](docs/adr/0003-tan-uses-stdlib-rem-pio2.md)). It is a plain `fn` in
  6.7.5's `lib/math.cyr`; a cyrius that made it `private` or renamed it would break the bundle at
  compile time. The W2 plan records that cyrius 6.7.6 keeps it callable; the roadmap carries the
  longer-term options.

## [1.2.14] — 2026-10-06 — toolchain 6.6.18; `dist/` regenerated with a compile-verified requires block

No source change: every function, signature and result is 1.2.13's. Toolchain **6.6.15 →
6.6.18**. **1,249 assertions** (was 1,248; the one new is the raw-include test below).

### Changed — toolchain pin and `lib/`

- `cyrius.cyml [package].cyrius` **6.6.15 → 6.6.18**; `cyrius.lock` re-locked.
- `lib/` re-vendored with `cyrius lib sync --relock --full`: 113 files, 0 differ from the 6.6.18
  snapshot. 25 changed against 6.6.15, and `poison.cyr` is new (`alloc.cyr` includes it).

### Changed — `dist/` regenerated by the 6.6.18 `cyrius distlib`

- **`dist/ganita.deps` now lists exactly the leaves the compile-verify fixpoint proves the bundle
  needs: `math alloc fmt`** (was `syscalls string alloc fmt vec str math io assert bench`).
  Dropped: `syscalls`, `string`, `vec`, `str`, `io`, `assert`, `bench`. `assert` and `bench` are
  test-and-bench leaves, `str` and `io` were never needed, and `syscalls`, `string` and `vec`
  still arrive through `alloc` and `fmt`, which include them.
- **`dist/ganita.cyr` opens with a compile-verified `# Requires` include block** (`lib/math.cyr`,
  `lib/alloc.cyr`, `lib/fmt.cyr`), so `include "dist/ganita.cyr"` alone compiles. Before it, a
  consumer had to name the sidecar's leaves itself, and the 1.2.13 bundle on its own fails with
  `undefined variable 'F64_HALF'`.

### Added — the raw-include test

- `tests/ganita_raw_include.tcyr` includes only `dist/ganita.cyr` and the test framework, and
  checks `ganita_binomial(10, 3) == 120`. `cyrius test` runs it, but it prepends the manifest's
  stdlib leaves and would hide a bundle without the block. So CI also builds it with
  `cyrius build --no-deps`, where the bundle's own includes are the only stdlib in scope. The
  1.2.13 bundle fails that build; the 1.2.14 bundle passes.

## [1.2.13] — 2026-10-04 — `pseudo_inv` and `condition` right at the ends of the double range

One filing closed: `2026-10-04-svd-derived-functions-at-the-range-ends`, from the 1.2.12
verification. Its repro goes from 5 wrong checks to 0. No public signature changed, and no result
changed for any matrix whose singular values neither under- nor overflow (the 1.2.6 test that
rebuilds pseudo_inv's arithmetic bit for bit still passes). Toolchain stays at **6.6.15**.
**1,248 assertions** (was 1,235).

### Fixed — `pseudo_inv` NaN entries, and `pseudo_inv` / `condition` when σ₁ overflows

Both functions took σ already unscaled to A's own magnitude, then did arithmetic on it that the
SVD's working scale would have kept in range:
- **A kept σ below 2^-1024**: 1/σ was +∞ and met Vᵀ's zeros as NaN. diag(2^-1060, 2^-1060) gave
  four NaN entries; it now gives diag(+∞, +∞), the exact pseudo-inverse rounded once.
  diag(2^-1000, 2^-1030) gives diag(2^1000, +∞).
- **σ₁ above DBL_MAX**: σ₁ was +∞, so 1e-12·σ₁ was +∞ and every σ was "negligible". `condition`
  answered −1.0 ("singular") for DBL_MAX·[[1, 1], [1, −1]], whose condition number is exactly 1,
  and `pseudo_inv` answered zeros. They now give 1 and [[1, 1], [1, −1]]/(2·DBL_MAX), subnormal
  entries correctly rounded. DBL_MAX·[[1, 1], [1, ½]] gives 6.3423292192132454 to 2 ulps.

`_linalg_svd_impl` takes a sixth argument, `out_sh`. When it is non-zero the singular values
come back in the working scale, σ_j·2^sh, with σ₁ near 2^1020, and sh is stored there. `condition`
takes the ratio there, where the power of two cancels. `pseudo_inv` forms each kept reciprocal as
2^t/σ_j′, with t = ⌊log₂ σ₁′⌋. It applies the one remaining factor, 2^(sh−t), to each entry at the
end, rounded once. An entry above DBL_MAX is ±∞, as IEEE arithmetic rounds it, and no entry is
NaN. `ganita_mat_svd` and `rank` pass 0, so their bits are unchanged. The svdh harness drivers
follow the new arity.

`rank` still accepts a tolerance of +∞ (answer 0). The filing raised it as a question, not as a
defect, and it stays as documented.

## [1.2.12] — 2026-10-04 — the SVD rewritten; NaN and infinite input refused across linalg; toolchain 6.6.15

Three filings closed: two from hisab 3.3.3 and one from the audit that followed them. Each
repro now exits 0 on x86_64 and on aarch64 (qemu), and stays in
`docs/development/issues/repros/` as a regression witness. **`ganita_mat_svd` is a new
algorithm** — one-sided Jacobi on a column- and row-pivoted QR — so every SVD's bits change
([ADR 0005](docs/adr/0005-svd-is-jacobi-on-a-pivoted-qr.md)). **Return codes a caller can see
change:**
- the SVD's non-convergence is −3, not −1;
- a NaN or infinite input is refused across linalg
  ([ADR 0004](docs/adr/0004-non-finite-input.md));
- `rank` passes the SVD's −2 and −3 through;
- `eigen_sym`'s allocation failure is −1, not −2.

No public signature changed and no public function was added. Toolchain **6.6.12 → 6.6.15**.
**1,235 assertions** (was 844).

### Fixed — `ganita_mat_svd` refused finite matrices that have an SVD

Through 1.2.11 the SVD was one-sided Jacobi on A divided by its largest entry. hisab 3.3.3 found
it returning −1, "did not converge", for three classes of finite input:
- square matrices with a zero or a repeated row: 499 or 500 of 500 random ones at every n from 3
  to 10;
- column pairs that needed a very small rotation: A(t) = [[1, t], [t, t], [t, −t]] for every
  t ≤ 2^-513;
- a full-rank 5×4 that two-cycled at rounding level.

rank, condition and pseudo_inv inherited it, answering −1 ("allocation failed"), NaN and null for
[[1, 2, 3], [1, 2, 3], [4, 5, 6]]. The filing traced four branches. Patching them one by one could
not reach the null column, which unpreconditioned Jacobi wears down to a residue still parallel to
its partner. The SVD is now Drmač and Veselić's preconditioned Jacobi (LAPACK dgejsv / dgesvj):
1. A is scaled by a power of two so its largest entry sits near the top of the range (exact).
2. Householder QR with column pivoting and Powell–Reid row pivoting: A·P1 = Q1·R1.
3. For n ≥ 4 the same factorisation of R1ᵀ, and X = R2ᵀ; for n ≤ 3, X = R1ᵀ.
4. One-sided Jacobi on X's columns. Each column is scaled by the power of two of its own largest
   entry, so the test is a cosine at every magnitude, against tol = √n·2^-52, with DGESVJ's second
   stopping test. The test gains an absolute floor near the subnormal range. t = 1/(2ζ) replaces
   squaring ζ past 2^27, and a pair more than 500 binades apart is a projection.

Every sum over m rows is pairwise. After the 60-sweep cap the status is −3. −1 is the single
allocation. Nothing is written to an out-param on any non-zero status. `ganita_mat_svd`'s comment
lists every deviation from the reference, each measured.

Measured against an exact oracle (Python `Fraction` and mpmath, every σ certified correctly
rounded):
- **No finite input is known to reach −3.** This is a measurement, not a proof, so the cap stays.
  - A 20,622-matrix corpus built for the filing passes 20,622/20,622, the 18 non-finite ones as
    −2, in at most 7 sweeps (mean 2.3).
  - 3,809 adversarial matrices built against three candidate repairs pass, in at most 10 sweeps.
  - 819,998 hunted matrices are all status 0.
- **Accuracy** on the corpus:
  - σ within 7.8 u·σ₁ of exact, and U·Σ·Vᵀ = A to 6.9 u·σ₁;
  - U orthonormal to 5.9 u over every non-zero σ, and Vᵀ to 17.7 u;
  - graded matrices (spans up to 600 binades) have every σ within 25 ulps relatively. 1.2.11 was
    off by up to 4.4e19 ulps, and returned one graded 5×4 with two U columns at cosine 0.99999999.
- **x86_64 and aarch64 are bit-identical** on every set.
- **Faster from 8×8 up.** Medians of three interleaved runs pinned to one core, against 1.2.11:
  - 20×20 takes 0.40× the time, 40×40 0.36×, rank 40×40 0.41×;
  - a zero-row 10×10 takes 70 µs, where 1.2.11 spent 726 µs returning −1;
  - 3×3 is unchanged in full (1.00×), and 1.15× in values-only (rank, condition).

The design was chosen by a panel. Three independent repairs ran on a shared harness, an adversary
built inputs against each, and two judges with different lenses scored them. Both judges chose
this one. The other two still returned −3 on inputs that have an SVD: a DGESVJ port without the
QR, and 1.2.11 kept bit for bit with a robust fallback phase. ADR 0005 records why.

**Found by the final verification, and fixed before release.** When A's largest entry is near
DBL_MAX the working copy is scaled down. A column of X whose σ lies within a few binades above
2^-1022 then becomes all subnormal, and the subnormal floor leaves it orthogonal to the others only
to its absolute rounding. For n ≥ 4, U is built from X's columns. It came out 530 u from
orthonormal on a 4096×4 that 1.2.11 passed (by returning σ₂..σ₄ = 0), and 5e4 u on a 2^20×5.

Such a column is now made orthonormal to the others: two Gram–Schmidt passes, with a
coordinate-axis restart if it collapses (private `_linalg_svd_reorth`). Those U columns now come
out to 1.4 u. The fix changes no σ, no V and no other U column:
- the corpus and adv2 are bit-identical with and without it;
- on 12 adversarial matrices the U columns of subnormal σ go from up to 1.7e6 u to 1.3 u;
- a 2,275-matrix hunt aimed at it goes from up to 3.2e15 u to 5.2 u.

The comments' measured numbers that the verifiers re-measured (a floor count, a sweep bound,
descriptions of three adversarial matrices) are corrected.

### Fixed — the SVD family accepted NaN and infinite input

`_linalg_svd_impl` never asked whether A was finite, and a NaN disappeared on the way. The scale
and the column norms are ordered maxima, which a NaN never wins. A NaN cosine fails the
orthogonality test, so its pair counted as converged. An all-NaN 2×2 came back as status 0 with
σ = (0, 0); [[NaN, 0], [0, 2]] as status 0 with the finite σ = (2, 0). rank, condition and
pseudo_inv followed with rank 0 or 1, −1.0 ("singular") and a matrix of zeros.

Now one exponent-bit scan (`_linalg_all_finite`) refuses a NaN or infinite entry with −2 before
any work. rank passes the −2 through, condition gives NaN and pseudo_inv null. The repro goes from
18 to 0.

### Fixed — the rest of linalg accepted NaN and infinite input

The audit that followed found the same defect in 22 silent cases across eigen_sym, qr,
least_squares, lu_solve, cholesky_solve, cholesky, det, max_norm, eq and is_symmetric. Two
mechanisms caused nearly all of them:
- an infinite entry made every relative threshold +∞, so qr returned Q = I and R = A, and
  eigen_sym the raw diagonal, with status 0;
- an ordered comparison dropped a NaN. least_squares fitted x from a single row of A, and eq
  accepted any two matrices under a NaN tolerance.

lu, inv and gaussian_elim refused an infinity only through the same accident, and only while
`LINALG_EPS > 0`.

[ADR 0004](docs/adr/0004-non-finite-input.md) records the rule now applied. **Every function that
judges a matrix refuses a NaN or infinite entry in its own failure shape, before it writes
anything. Every function that only carries values propagates it.**
- `_linalg_all_finite` guards eigen_sym, qr, least_squares (A and b), lu and inv, det (NaN, not
  +0.0), gaussian_elim (the whole augmented matrix, so a NaN right-hand side refuses too),
  cholesky, lu_solve and cholesky_solve (the factor and b).
- `_linalg_tol_ok` refuses a NaN, infinite or negative tolerance in eq and is_symmetric. Both
  fail closed on infinities, which compared equal only because |∞ − ∞| is NaN. is_symmetric also
  reads the diagonal now, as its doc always said.
- max_norm, a carrier, no longer drops a row whose sum is NaN.
- frobenius recomputes with the largest magnitude scaled out only when the plain sum is +∞ or
  below 2^-969, so [[1e200, 1e200]] has a finite norm and every other input keeps its bits.
- `ganita_mat_print` shows NaN, inf and -inf (was 0/100 and ±INT64_MAX/100).

Also fixed, outside the 22 cases:
- lu_solve refuses a pivot index outside [0, n), a zero pivot and a non-square factor (the index
  and the shape read out of bounds);
- cholesky_solve refuses a non-square factor, and checks before its `alloc`;
- eigen_sym returns −1, not −2, when its working copy cannot be allocated.

The repro goes from 22 to 0. Each scan costs one O(m·n) pass ahead of an O(n³) function.

### Changed — the failure codes follow ADR 0001 (amended)

- **cholesky and gaussian_elim are listed as exceptions next to lu.** They return 1 on success
  and 0 on any failure. The rule is `< 0` on every status function except those three, and
  `== 0` on them. They stay 1/0 so that no caller's `== 0` test breaks.
- **SVD non-convergence is −3**, not −1, which ADR 0001 reserves for allocation failure. No finite
  input is known to reach it.
- **rank passes the SVD's status through.** It mapped every SVD failure to −1, which is how a
  singular matrix read as "out of memory".

### Tests

**844 → 1,235 assertions**, green on x86_64 and on aarch64 (qemu), with output byte-identical.
Four new groups:
- SVD family, non-finite input: 19;
- linalg, non-finite input: 87, including the two predicates called directly;
- the SVD: 225. Every row is checked against the exact σ under bounds about twice what 1.2.12
  measures; the measures use TwoSum and TwoProduct, so the test's own rounding does not count.
  The rows:
  - A(t) at four t, B1 and B2;
  - the zero- and repeated-row squares, and W54 at two scales;
  - graded and row-graded matrices, asked for relative accuracy;
  - the tall 512×2, and the 8×4 and 4096×4 of the U fix;
  - every special branch end to end;
  - rank, condition and pseudo_inv on the textbook singular matrices;
  - the guards no input reaches, tested on the helpers directly.

  The U check covers every non-zero σ, not only normal ones.
- the SVD's building blocks, called directly: 60.

Mutation runs against the suite:
- 22 of 25 SVD mutants fail it. The 3 survivors are equivalent.
- 27 of 29 non-finite guard mutants fail it. The survivors are an equivalent pair in eq: either
  check alone refuses the case.
- 4 of 5 mutants of the U re-orthonormalisation fail it. The survivor, one Gram–Schmidt pass
  instead of two, stays within about 2 u because only a column that keeps half its length is
  accepted.

Word-boundary coverage is 173/190 (91 %; was 152/170): every new helper is called by name. CI's
floor for it rises **89 → 91**. Tool coverage is 142/142. Bench: four `mat_svd` rows in
`tests/ganita.bcyr` (3×3, 20×20, 40×40, and a 10×10 with a zero row).

### Added — `scripts/svdh/`, the SVD's evaluation harness

The measurements above come from a harness that now ships with the repo: the corpus generator
and its exact oracle (Python `Fraction` and mpmath, every σ certified correctly rounded), the
scorer, the Cyrius drivers (full and values-only SVD; rank, condition and pseudo_inv), the
adversarial sets, both hunts, the D1-family hunt, and a bench. Every generator rebuilds its data
byte for byte, and its README lists the reference checksums and scores for 1.2.12 and for 1.2.11
(`tree-at.sh` exports any revision's `src/`), so a later change to the SVD can be measured the
same way. It is a manual tool, not a CI step: it needs Python with mpmath and numpy
(`scripts/svdh/requirements.txt`), and it writes only under `build/svdh/`. The sweep and branch
counts quoted in the source comments came from temporary instrumentation, and the row-graded
study and the 2^20×5 run from one-off scripts; neither is carried.

### Changed

- **Toolchain pin 6.6.12 → 6.6.15**, moved and gated before any `src/` change (844/844 on the
  1.2.11 source). `lib/` was re-vendored with `cyrius lib sync --full`: 112 files, 16 changed and
  `tls_hostid.cyr` new, `diff -rq` clean against the published 6.6.15 tarball. That tarball was
  the source, not the local install: on 2026-10-03 the local `~/.cyrius/versions/6.6.15` was an
  in-flight build reporting the same version, with a different `cycc` and 6 different `lib/`
  files. `cyrius.lock` re-locked, `dist/` regenerated.
  - In `lib/math.cyr`, `f64_le`, `f64_ge` and `f64_trunc` became compiler builtins at 6.6.13,
    and NaN still gives 0 for the two comparisons. ganita's nine `f64_le` / `f64_ge` call sites
    compile to them unchanged. `_f64_rem_pio2`, behind tan, is byte-identical.
  - `lib/ganita.cyr`, ganita's own fold vendored back, is 1.2.11 at this pin (6.6.12 carried
    1.2.9).
- ADR 0001 is amended, and ADRs 0004 and 0005 are new. README, the examples' failure table,
  `docs/development/state.md` and the roadmap are refreshed. Two archived filings, from 1.2.11
  and 1.2.4, linked to the ADR and audit folders one directory short; fixed.

### Known

- **σ₁ within a few ulps of DBL_MAX can come back +∞.** 7 of 563 matrices built for it do; 1.2.11
  kept 4 of those finite. The cause is the final rounding, which any floating-point SVD has. It is
  documented at `ganita_mat_svd`.
- **pseudo_inv and condition go wrong at the two ends of the range** (pre-existing). A kept σ
  below 2^-1024 gives NaN entries. A σ₁ that overflows makes condition call DBL_MAX·[[1, 1], [1,
  −1]] singular, and pseudo_inv return zeros. Filed as
  [`2026-10-04-svd-derived-functions-at-the-range-ends`](docs/development/issues/archived/2026-10-04-svd-derived-functions-at-the-range-ends.md);
  its repro gives 5 on both 1.2.11 and 1.2.12.

### Consumers

cyrius 6.6.15 carries ganita 1.2.11. 1.2.12 is built and gated on cyrius 6.6.15 for the next
cyrius fold, and changes no public signature. A caller that pinned SVD bits, or read −1 from the
SVD as "did not converge", sees the changes above.

## [1.2.11] — 2026-10-01 — the six 2026-09-30 filings closed; `tan` in f64 and f32; toolchain 6.6.12

Six filings closed: four from abaco (2.4.8 – 2.4.11), one from hisab, one from abaco's final
review. Each one's repro now exits 0 on x86_64 and on aarch64 (qemu), and stays in
`docs/development/issues/repros/` as a regression witness. **New public functions:**
`ganita_f64_tan`, `ganita_f32_tan` and the alias `f64_tan`. **Requirement:** the three tangent
functions need stdlib `math` from cyrius **6.6.9** or later
([ADR 0003](docs/adr/0003-tan-uses-stdlib-rem-pio2.md)). Toolchain **6.6.11 → 6.6.12**.
**844 assertions** (was 597).

All accuracy figures below are worst errors against mpmath (≥ 320 bits, worst points rechecked at
1000), on dense grids plus targeted hunts, on both architectures. "Bit-identical across targets"
is claimed only for the new kernels and for tan. sinh/cosh from 22, asinh/acosh from 2, asin
and atan2 call target builtins, and those differed by target before 1.2.11 too.

### Fixed — `ganita_binomial` refused C(n, k) that fit in i64

Its contract says −1 means "the true value does not fit in i64". Since 1.2.3 it actually meant
"`min(k, n−k)·C(n, k)` does not fit". So `binomial(62, 31)`, `(66, 33)`,
`(2^32, 2)` and every other value above `i64_MAX / min(k, n−k)` came back −1. Every value it did
return was exact; abaco 2.4.8 hit the refusals. Now it multiplies first while `C(n, i)·(n − i)`
fits, the 1.2.10 arithmetic. Otherwise it divides through `gcd(C(n, i), i + 1)` first
(private `_gn_gcd`), so the only product formed is `C(n, i + 1)` itself. It returns −1
**exactly** when C(n, k) > i64_MAX. Over 30,040 cases against Python's exact `math.comb` there
are 0 mismatches on either architecture; 1.2.10 misses 3,848. The CWE-834 loop bound still
holds: it refuses by the 34th iteration. `binomial(66, 33)` now takes ~230 ns to answer, where
1.2.10 took 99 ns to refuse; `(61, 30)` is unchanged at ~128 ns.

### Fixed — `ganita_f64_atan2`: signed zeros, a NaN `y` at `x = ±0`, and two infinities

`atan2` decided its quadrant with `f64_eq` / `f64_gt`, which cannot see the sign of a zero. It
tested nothing for infinity, so:
- `atan2(−0, +0)`, `(+0, −0)`, `(−0, −0)` and `(−0, x < 0)` lost the sign or the ±π;
- `atan2(NaN, ±0)` fell through to −π/2;
- all four `(±∞, ±∞)` were `∞/∞ = NaN`.

hisab found the signed-zero rows through `cx_arg(cx_conj(z))`, which cyrius 6.6.8's IEEE
`f64_neg` made reachable. abaco found the NaN and infinity rows.

Now NaN is handled first, zeros are decided on their sign bits, and both-infinite returns
±π/4 or ±3π/4. On the full C99 F.10.1.4 table (289 pairs from 17 values) every special row
is bit-exact; 1.2.10 fails 19. Every finite non-zero pair keeps the 1.2.10 arithmetic **bit for
bit** (1,000,000 random pairs, both architectures). Cost: about 4 ns per call (57 vs 53 ns).

**One deliberate choice:** a NaN argument returns **the NaN operand** (y first), payload kept,
as `ganita_f64_hypot` and every one-argument function in the module do. C99 asks only for a NaN.
`ganita_f32_atan2` follows: `(±inf, ±inf)` gives `0x3F490FDB` / `0xBF490FDB` /
`0x4016CBE4` / `0xC016CBE4`, and `atan2(−0, −1)` gives `0xC0490FDB`.

### Fixed — sinh / tanh / atanh / asinh / acosh / asin cancelled just above their cutoffs

1.2.4's small-|x| guards return `x` below 2^-26 (1e-8 for asinh). Just above the guard, each
function still evaluated a form that differences two numbers near 1, losing about eps/|x|
relative. acosh lost the same way in x − 1 near 1, and asin near ±1 formed `1 − x·x`.
Two private fdlibm 5.3 ports now carry the band: `_gn_expm1` (`s_expm1.c`) and `_gn_log1p`
(`s_log1p.c`). Each was re-checked constant by constant; their worst errors are 0.83 and
0.84 ulp, bit-identical on both architectures. The reroutes:
- sinh, for |x| < 22, and tanh, for 2^-26 ≤ |x| ≤ 20, go through expm1;
- atanh, asinh (1e-8 ≤ |x| < 2) and acosh (1 ≤ x < 2) go through log1p;
- asin forms `1 − x²` as `(1 − |x|)(1 + |x|)` from |x| = ½ up.

sinh, tanh and atanh now compute on |x| and re-sign, so all five odd functions are **odd bit for
bit**. Worst error, 1.2.10 → 1.2.11:

| function | band | 1.2.10 | 1.2.11 |
|---|---|---|---|
| sinh | 2^-26 ≤ \|x\| < 1 | 3.98e7 ulp | 1.77 |
| tanh | 2^-26 ≤ \|x\| < 1 | 3.36e7 | **2.18** (see below) |
| atanh | 2^-26 ≤ \|x\| < 1 | 3.17e7 | 1.70 |
| asinh | 1e-8 ≤ \|x\| < 1 | 1.33e8 | 1.61 |
| acosh | 1 < x < 2 | 2.52e7 | 2.12 |
| asin | ½ ≤ \|x\| < 1 | 1,021 | 1.38 |
| tanh | 1 ≤ \|x\| ≤ 20 | 2.43 | 0.81 |
| sinh | 1 ≤ \|x\| < 22 | 1.86 | 1.17 |

The new code has the lower worst error in every sub-window of every band. **tanh and acosh are
not within 2 ulp:** fdlibm's forms reach 2.18 and 2.12. About 0.08% of tanh on [0.21, 0.26] is
over 2 ulp, and 3 of 200,000 dense acosh points. None is more than 2 bit patterns from correctly
rounded. No bound is proven. Cost: about 20–25 ns more per call in the band (sinh(1e-3)
56 → ~80 ns), and sinh / tanh roughly double at 1 ≤ |x| < 22 (55 → ~110 ns).

### Fixed — sinh / cosh were up to 496 ulp off for 709 < |x| ≤ 710.4759

Past exp's overflow, both returned `exp(|x| − ln 2)`. Rounding `|x| − ln 2` near 709 cost up to
half an ulp of 709, and exp amplified that to ~500 ulp. The filing's `(w/2)·w`, w = exp(|x|/2),
was still 3 bit patterns off on aarch64, so a different form shipped: the private
`_gn_exp_half`.
- Up to exp's own threshold it is 0.5·exp(|x|).
- Above it, it is FreeBSD `k_exp.c`'s exp(|x| − c)·2^1023·2^1019, with c the double nearest
  2043·ln 2. |x| − c is exact, and the multiplies can only overflow.
- 2043 is the k in 512..2047 whose k·ln 2 lies nearest a double.

Over 242,000 band points the worst is 1.04 ulp on x86_64 and 0.96 on aarch64, never more than
1 bit pattern from correctly rounded. The largest finite argument still gives
`0x7FEFFFFFFFFFFD3B`.

### Fixed — `cosh` was not even

`ganita_f64_cosh` evaluated `exp(x)` on the signed argument, so a negative x formed e^|x| as the
rounded `1/exp(x)`. About one argument in six came back an ulp from its mirror, the same defect
this release fixes in sinh. It now computes on |x|. Found by the merged-tree mutation review.

### Added — `ganita_f64_tan`, `f64_tan`, `ganita_f32_tan`

There was no tangent, so consumers divided `f64_sin(x)` by `f64_cos(x)`: up to 2 ulp off,
correctly rounded at ~68% of arguments. abaco 2.4.10 carried its own kernel.

`ganita_f64_tan` ports fdlibm 5.3 `s_tan.c` + `k_tan.c`
(private `_gn_k_tan`) and reduces through stdlib math's `_f64_rem_pio2`, the reducer
`f64_sin` / `f64_cos` use. It is within 1 ulp everywhere measured (worst found 0.940 ulp). On
[−π/2, π/2] the worst is 0.77 ulp with 96.4% correctly rounded; the quotient gives 1.84 ulp
and 68.4%. It is 5–24% faster than the quotient.

`ganita_f32_tan` widens onto it and is **correctly rounded for every f32**. All 2^31
non-negative finite f32 values were scanned on both architectures. 45 lie within 16 double-ulps
of an f32 midpoint, and every one rounds correctly by mpmath.

`f64_tan` joins `_compat` (55 aliases), as `f64_cbrt` did at 1.2.6: under the
stdlib-style name the consumer reaches for.

⚠ `_f64_rem_pio2` is stdlib-private and first shipped in **cyrius 6.6.9**. On a 6.6.0 – 6.6.8
stdlib, the bundle still builds and every other function is unchanged. x86_64 builds print
`warning: undefined function '_f64_rem_pio2'`, and calling a tangent function is a
compile-time error. [ADR 0003](docs/adr/0003-tan-uses-stdlib-rem-pio2.md) records why.

### Tests

**597 → 844 assertions**, green on x86_64 and on aarch64 (qemu). Five new groups:
- binomial: 37, including an in-suite Pascal sweep of every n ≤ 70;
- atan2's C99 table: 65;
- the cancellation band: 58;
- the overflow band: 13;
- tan in f64 and f32: 73.

There is also one row in the alias group. Every expected f64/f32 value is a correctly rounded
bit pattern.

Each unit was verified by an independent adversarial agent: its own oracle sweeps on both
architectures, and mutation tests. A 180-mutant campaign on the merged tree then left 45 real
survivors, among them sinh's 22 cut, which could move down to 5 and give 1.4e11 ulp at
sinh(5.5) with the suite green. 30 rows were added and every survivor now fails. The 53 that
remain are equivalent, by proof or exhaustive check.

Tool coverage is 142/142. Word-boundary coverage is 152/170 (89.4%; was 144/162), so CI's floor
for it rises **88 → 89**. Bench: 16 new rows in `tests/ganita.bcyr` (binomial, atan2, the
hyperbolic band, tan versus sin/cos).

### Changed

- **Toolchain pin 6.6.11 → 6.6.12**, moved and gated before any `src/` change. `lib/` was
  re-vendored with `cyrius lib sync --full`: 111 files, 22 changed, `lib/math.cyr` not among them,
  `diff -rq` clean against the snapshot. `cyrius.lock` re-locked, `dist/` regenerated. Verified
  against the published 6.6.12 tarball in an isolated `CYRIUS_HOME`.
- **`cyrius audit` docs are complete again.** The 1.2.8 pow helper `t_pw1` had no doc comment,
  so audit reported one undocumented fn. CI does not run audit.
- `cyrius.cyml`, `scripts/consumer-check.sh` and the module header no longer say x86_64 needs no
  `math` at build time. That was already false in 1.2.10 (`F64_LN2`).
- **Records corrected.** `archived/2026-09-07-f64-transcendental-accuracy.md` said "all four
  groups closed" at 1.2.4. Its §1 band, §2 overflow accuracy, §3 acosh near 1 and §4 atan2
  stayed open until now, and an addendum says so. `archived/2026-09-07-f32-nan-inf-edges.md` §2
  blamed `exp` for f32 atan2's NaN.
- README, getting-started, roadmap and `docs/development/state.md` are refreshed. ADR 0003 is new.

### Consumers

abaco and hisab get these fixes when cyrius next folds ganita: 6.6.12 ships `lib/ganita.cyr`
1.2.9. abaco can then drop `abaco_binomial` and `_eval_k_tan`, and hisab can test `cx_arg` on
the signed-zero branch cut.

## [1.2.10] — 2026-09-30 — toolchain 6.6.11; the tool coverage floor is 100

CI only. Toolchain **6.6.10 → 6.6.11** (the vendored `lib/` is the full 6.6.11 snapshot).
No source or public signature changed; **597 assertions**, unchanged.

### Changed — `cyrius coverage --min 98` → `--min 100`

The floor sat at 98 because the ≤ 6.6.10 tool counted the two entry points —
`src/main.cyr` and `src/test.cyr` `main` — which nothing can call: 139/141. cyrius 6.6.11
excludes an entry point from the count, and at that pin ganita is 139/139 (100 %). The rise
lands in the same commit as the pin move, because the wrapper runs the manifest-pinned CLI:
with this `ci.yml` and the pin left at 6.6.10 the step fails (`coverage gate FAILED: 98% <
--min 100%`, the two `main`s listed as unreferenced). The comment above the step is
rewritten to say so. The word-boundary floor (`scripts/coverage-honest.sh 88`) is a separate
count and is unchanged.

### Changed

- **Toolchain pin 6.6.10 → 6.6.11.** `lib/` re-vendored with `cyrius lib sync --full`
  (111 files, `diff -rq` clean against the 6.6.11 snapshot; 21 files changed, including the
  `lib/ganita.cyr` fold of 1.2.9); `cyrius.lock` re-locked; `dist/` regenerated with
  `cyrius distlib --all` (version header only; the `.deps` sidecar is unchanged).
- README, `docs/development/state.md` and `docs/development/roadmap.md` name the 6.6.11 pin
  and the 100 % floor.

## [1.2.9] — 2026-09-29 — f32 `sin` / `cos` are correct past 2^63

Toolchain **6.6.9 → 6.6.10** (the vendored `lib/` is the full 6.6.10 snapshot). No
public signature changed. **597 assertions** (was 589). Reported by cyrius 6.6.11 bite 14;
re-vendored into cyrius 6.6.11 as `lib/ganita.cyr`.

### Fixed — `ganita_f32_sin` / `ganita_f32_cos` returned NaN for |x| ≥ 2^63

The 1.2.x guard returned NaN at and above 2^63 because stdlib's `f64_sin` / `f64_cos`
used to reduce only within the i64 range and returned the argument past it. cyrius
6.6.9 made both within 1 ulp for every finite argument on every target, so the guard
now threw away a correct value: `ganita_f32_sin(2^70)` was NaN where the answer is
-0.99817944 (`0xBF7F88AF`). The guard (`_F32_TRIG_LIMIT`, `_f32_trig_limit`) is gone and
both are `f32_from(f64_sin|cos(f32_to(x)))` again. Roughly a quarter of the finite f32
exponent range is above 2^63. ±inf and NaN still give NaN.

### Changed — the matrix / linalg headers named retired stdlib files

`src/matrix.cyr` said `Usage: include "lib/matrix.cyr"` and `src/linalg.cyr` said
`include "lib/linalg.cyr"` / `Requires: … matrix.cyr`. Neither file has existed in
cyrius's `lib/` since the carve; a consumer gets both layers through `lib/ganita.cyr`.
The headers say so now. Comment only (the text is carried into the fold, which is why
it is fixed here and not in cyrius's copy).

### Tests

- The two rows that pinned NaN for `sin` / `cos` of 2^70 now assert the correctly rounded
  f32 (reference: libm on the exact f32 input, rounded to f32), plus rows for -2^70, the
  old boundary 2^63 and `FLT_MAX`, an in-[-1, 1] row, and ±inf → NaN. Against 1.2.8's
  `math_f32.cyr` 8 of them fail. Same results on aarch64 (qemu).

### Changed

- **Toolchain pin 6.6.9 → 6.6.10.** `lib/` re-vendored with `cyrius lib sync --full`
  (111 files, `diff -rq` clean against the 6.6.10 snapshot); `dist/` regenerated with
  `cyrius distlib --all` (reproducible; the `.deps` sidecar is unchanged).

## [1.2.8] — 2026-09-28 — `pow` is within 1 ulp everywhere

Toolchain **6.6.7 → 6.6.9** (the vendored `lib/` is the full 6.6.9 snapshot). No
public signature changed. **531 assertions** (was 521; one of the new ones folds 108
reference rows).

### Fixed — `ganita_f64_pow` (and `f64_pow`, `ganita_f32_pow`) was hundreds of ulp out

Both finite paths lost accuracy, silently:

- the general path `exp(y·ln x)` turns the rounding of `y·ln x` into a relative error
  of about |y·ln x| ulp — **909 ulp** at |y·ln x| = 667, and only 46 % of 20,000
  log-uniform inputs came back correctly rounded;
- the 1.2.4 binary-exponentiation path (integral |y| ≤ 1024) doubles its relative
  error at every squaring — **772 ulp** for `pow(1.0000144, -916)`, 1 % correctly
  rounded. It was exact only when every intermediate square was.

Every finite case now goes through `_gn_pow_pos`, a port of fdlibm's `e_pow.c` core:
`log2(x)` and `y·log2(x)` carried in about 70 bits, then `2^(p_h + p_l)` by an integer
plus a rational approximation, with subnormal results scaled in one rounding. Measured
against a correctly rounded reference: **≤ 1 ulp** on both 20,000-input premise sweeps
(was 909 / 772; 94 % / 90 % exact), with bit-identical results on x86_64 and aarch64 (qemu);
a bit-exact model of the same algorithm is ≤ 1 ulp on 200,000 inputs over the whole exponent
range, subnormals included. An integer power that is representable is
still exact (`pow(7, 2)`, `pow(10, 15)`, `pow(10, 22)`, `pow(3, 33)`, `pow(2, -1074)`).
The C99 Annex F special cases (1.2.7) are answered first, unchanged.

Every f64 operation in the new code is an `f64_*` call and every word manipulation is
integer arithmetic on bit patterns: no builtin's result is an operand of `+ - * /`,
because cyrius 6.6.10 makes that a float operation, and the fold must mean the same on
every toolchain.

### Tests

- `math: f64 pow — within 1 ulp of the correctly rounded value, everywhere (1.2.8)`:
  108 reference rows (glibc `pow`, each re-checked against an 80-digit decimal power) —
  56 across the exponent range, 12 with `x` within 1e-7 of 1 and |y| up to 3e9, 10
  subnormal bases, 10 subnormal results, and the 20 worst inputs of the two old paths —
  plus 8 exactness / range rows. **1.2.7 fails 94 of the 108.**

### Changed

- **Toolchain pin 6.6.7 → 6.6.9.** `lib/` re-vendored with `cyrius lib sync --full`
  (111 files, `diff -rq` clean against the 6.6.9 snapshot); `dist/` regenerated with
  `cyrius distlib --all` (`--check` current, `consumer-check.sh` clean).

### Tests — every back-compat alias is exercised (CI coverage floor)

- cyrius 6.6.8's `cyrius coverage` counts a REFERENCE, not a substring, and every `_compat` alias name
  is a substring of the canonical it forwards to — so the old counter credited all 54 aliases while
  this suite called five. Under the 6.6.9 pin the real figure was **60%** against CI's **94%** floor,
  and CI went red. The floor was not lowered: a new group checks every alias against its `ganita_*`
  twin on the same inputs (which also pins that each forwards to the right function), and a second
  covers the five canonicals no row called (`ganita_mat_scale` / `_dot` / `_print`,
  `ganita_f64_asin` / `_atan2`). Suite **589/0** (was 531). Coverage **98%** (139/141; the two
  unreferenced are `main` entry points); the word-boundary count **88%**. Both CI floors were
  RAISED to the measured values (94 -> 98, 58 -> 88). No `src/` or `dist/` change.

## [1.2.7] — 2026-09-27 — `pow` follows the C99 Annex F table

Toolchain **6.6.4 → 6.6.7** (the vendored `lib/` is the full 6.6.7 snapshot). No
public signature changed. **521 assertions** (was 491).

### Fixed — `ganita_f64_pow` (and `f64_pow`, `ganita_f32_pow`) on infinities, NaN and ±0

`pow` returned NaN for every infinite base or exponent that missed the integral fast
path, and the NaN check ran ahead of the `pow(1, y) = 1` rule. Silently: a defined
IEEE-754 result replaced by NaN, no diagnostic. Found by the cyrius 6.6.8 audit
(filed there as `audit:ganita-pow-infinity-and-nan-semantics`).

| call | before | C99 Annex F |
|---|---|---|
| `pow(+inf, 0.5)`, `pow(-inf, 0.5)` | NaN | +inf |
| `pow(2, +inf)`, `pow(0.5, -inf)` | NaN | +inf |
| `pow(0.5, +inf)`, `pow(2, -inf)`, `pow(inf, -0.5)` | NaN | +0 |
| `pow(1, NaN)`, `pow(1, ±inf)`, `pow(-1, ±inf)` | NaN | 1 |
| `pow(-0, 3)` / `pow(-0, -3)` | +0 / +inf | -0 / -inf |

`ganita_f64_pow` now answers the whole table explicitly before the `exp(y·ln x)`
path: `pow(x, ±0) = 1` and `pow(+1, y) = 1` for every x and y (NaN included), then
NaN, then a zero base (its sign survives an odd integral exponent), an infinite
exponent (only `|x|` against 1 matters), and an infinite base (the sign of `y` picks
inf or 0; an odd integral `y` keeps `-inf`'s sign). The 1.1.4 comment that called
the `-0` rows untestable was wrong: a bit-pattern literal always produced `-0`.

On aarch64, `pow(2, 1100)` returned **-1.5e-285** and `pow(2, -1100)` -2^948: past
the integral path's 1024 bound the general path calls `f64_exp`, whose aarch64
polyfill wrapped the `2^n` exponent into the sign bit. That half is fixed in the
toolchain (cyrius 6.6.8's fdlibm `exp`/`ln`); the rows here pin it on x86, and
cyrius's `tests/tcyr/crossos/f64_pow_domain.tcyr` pins it on the ARM hosts.

### Changed

- Three stale comments said the stdlib's `f64_exp` returns NaN for an infinite
  argument (the `math_advanced` header's INFINITY policy, sinh, `ganita_f32_exp`),
  the header calling its guards "a workaround, not a fix". It has not since cyrius
  6.6.1; the guards stay, the comments now say why.

## [1.2.6] — 2026-09-16 — a correctly rounded cube root, and the backlog closed

Closes both open filings. tanmatra's filing asked for an f64 cube root. The 1.2.3
performance backlog had carried three items since 1.2.4, two thought to need a
public API change and one a policy decision. Toolchain **6.6.2 → 6.6.4**. No public
signature changed. **491 assertions** (was 433).

### Added — `ganita_f64_cbrt`, correctly rounded for every f64

⭐ ganita and the stdlib had no f64 cube root, so a consumer wrote `pow(x, 1/3)`,
which is wrong in the last bits for structural reasons. `1/3` rounds **down**, so
perfect cubes came back low: `cbrt(8) = 1.9999999999999998`, `cbrt(1728) =
11.999999999999995`. And `exp(y·ln x)` turns half an ulp of error in the exponent
into a relative error that grows with `|ln x|`: 137 ulps at 1e-300. Filed by
**tanmatra** ahead of its Rust → Cyrius port, whose golden values come from Rust's
`libm::cbrt`. The filing's repro, run with its candidate swapped as it specified:

| Group | guarded `pow` workaround | `ganita_f64_cbrt` |
|---|---|---|
| A: ±0, ±inf, NaN, sign-exact | 0 / 5 wrong | 0 / 5 |
| B: `cbrt(±k³) = ±k`, k = 1..1000 | **1752 / 2000** wrong | **0 / 2000** |
| C: correctly rounded rows | **6 / 12** wrong | **0 / 12** |

The filing's contract allowed "correctly rounded, or a stated bound under 1 ulp".
This delivers the first. The result is odd and sign-exact, handles `±0`, `±inf` and
NaN, and never forms an intermediate that can overflow or underflow:

- **Split** — `|x| = m·2^(3k)` with `m` in `[1, 8)`, a subnormal scaled by 2^54
  first. The `2^k` is a bit operation, which is the whole far-from-1 error class
  gone.
- **Approximate** — a Chebyshev line for `cbrt` on `[1, 2)`, then two Halley steps
  on `y³ = m`. That lands within 1.17 ulp.
- **Round, exactly** — the root is above the midpoint `(2Y+1)·2^-53` iff
  `(2Y+1)³ < mant·2^(107+r)`. Both sides are integers, compared in 26-bit limbs
  (`_f64_cbrt_cmp`). The approximation only decides *how many* comparisons run: two
  for ~92% of inputs, three for the rest. The walk is capped and hands over to
  bisection (`_f64_cbrt_bisect`), so termination does not rest on the bound either.

Checked against an exact integer oracle on **5,838,393 inputs**: every perfect cube
below 2^53 with its ±1 neighbours, every power of two with its neighbours,
3,000,000 random bit patterns, 1,000,000 random subnormals and 1,000,000 random
significands in `[1, 8)`. **0 mismatches.**
Cost: ~105 ns per call, **1.1–1.15×** the guarded `pow` form it replaces.
`f64_cbrt` joins `_compat.cyr` beside `f64_pow`, as the filing asked.

### Changed — `ganita_f32_cbrt` widens onto `ganita_f64_cbrt`

It was `sign(x)·pow(|x|, 1/3)`. It is now the narrowed f64 root, and so **correctly
rounded for every f32**. That was checked **exhaustively**: over all 2,139,095,039
positive finite f32 values, no f64 result lands exactly on an f32 midpoint, so
narrowing cannot misround, and every negative input mirrors its positive bit for bit.
The filing expected the f32 tests to stay green, and they did — its perfect cubes
never moved. The same sweep found the pow form **one ulp out on exactly 13 inputs**
(26 with negatives), all at the small and large ends where pow's error grows. Those
are the only f32 results that change, and four of them are now assertions. The
guards for zero, NaN and infinity stay; they are cheaper than the call.

### Optimized — the performance backlog, closed without an API change

Measured against 1.2.5 in one process on identical inputs. Old and new ran side by
side on 400 random cases — square, tall, singular and rank-deficient — with **0 bit
differences** in any result, and each comparison was mutation-verified.

| | time | bytes taken from the allocator per call |
|---|---|---|
| `mat_inv` 60×60 | **1.17–1.20×** | 87,872 → 59,072 |
| `mat_inv` 120×120 | **1.18×** | 348,512 → 233,312 |
| `mat_qr` 120×120 | unchanged (±1%) | **116,176 → 960** |
| `mat_qr` 200×40 | unchanged | **321,616 → 1,600** |
| `pseudo_inv` 40×40 | unchanged | 90,352 → 64,720 |
| `pseudo_inv` 200×40 | unchanged | 296,432 → 219,600 |
| `mat_mul` 120×120 | unchanged (±1%) | unchanged |

The allocator never frees, so bytes a call throws away are bytes the process never
gets back. That is the whole cost `qr` and `pseudo_inv` were paying.

- **`ganita_mat_inv`** no longer calls `ganita_mat_lu_solve` n times, each call
  allocating its own scratch — 8n² bytes discarded per inverse. One scratch column
  serves every column. Forward substitution starts at the row where `P·e_k` keeps its
  1, since every entry above it is exactly zero; the old code substituted densely
  against the unit vector. Back substitution runs in place. **Also fixed:** the old
  loop ignored `lu_solve`'s return, so a failed scratch allocation copied a stale
  solution into the inverse and returned success.
- **`ganita_mat_qr`** transposes its square Q **in place**. It used to build a whole
  transposed copy, copy it back and discard it — a second m×m allocation, and an
  allocation-failure return for what is only a permutation.
- **`ganita_mat_pseudo_inv`** forms neither V nor Uᵀ. It scales V^T's rows, which are
  V's columns, and the multiply kernel stores `(U·Σ⁺V^T)^T` directly. The products
  and their summation order match the old path's exactly.
- `ganita_mat_mul`'s pointer walk moved into **`_ganita_mat_mul_into(a, b, c,
  transposed)`**, so the library's one open-coded row-and-column pointer walk still
  exists exactly once. The output stride is chosen per row, and the plain
  multiply pays nothing per element for the transposed form.

No `ganita_mat_transpose` call is left in `linalg.cyr`.

### Decided — `GANITA_MAT_MAX_ELEMS` stays a policy limit (ADR 0002)

The third backlog item was a policy question, and
[ADR 0002](docs/adr/0002-element-cap-is-policy.md) answers it. The cap **stays at
33,554,430** (256 MiB of elements), one eighth of what one allocation can hold.
Nothing here can finish on a matrix that size anyway: a square at the cap is ~9.5
minutes of `mat_mul` and ~11 hours of `eigen_sym`. The allocator never frees, so a
decomposition's working set is a multiple of it. And no consumer has asked for
more. Two assertions pin it: the value, and `GANITA_MAT_MAX_ELEMS <= (ALLOC_MAX -
16) / 8`, so a future stdlib that shrinks the allocator fails the pin bump instead
of silently becoming the binding limit. The ADR also says when to revisit it.

### Changed — toolchain 6.6.2 → 6.6.4

`lib/` re-vendored with `cyrius lib sync --full`: 110 files, 22 changed, 0 differ from
the snapshot. The pin bump alone was green before any source change. The finished
release was then gated twice: once on the installed toolchain, and once on the
published 6.6.4 release tarball (sha256 matching its `.sha256`), unpacked into an
isolated `CYRIUS_HOME`. Both runs were green, the second on the whole gate including
`lib/` against the tarball's snapshot.

The `f64_exp(±inf) = NaN` defect ganita filed upstream was fixed at cyrius 6.6.1. The
guards in `sinh`/`cosh` and the f32 `exp`/`exp2` stay: they cost one compare, and
`dist/ganita.cyr` is also consumed under stdlib pins older than the fix.

### Tests and gates

- **433 → 491 assertions**: the filing's groups A–C; the ends of the range; the carry
  that rounds `cbrt(8 − ulp)` up to exactly 2.0; bit-exact oddness over 4096 patterns;
  direct checks of the limb comparison (both signs, equality, top of contract) and
  the bisection fallback; every f32 cube; the f32 rows the pow form misrounded; and,
  for the backlog, `inv(P) = P^T` bit for bit, the bytes `inv` and `qr` take,
  `pseudo_inv` bit-identical to the old composition, and the kernel's transposed
  mode.
- **Mutation-verified**: 15 mutations across cube root, f32 root, inverse, QR,
  pseudo-inverse and kernel, and **14 caught**. The survivor is equivalent by design:
  forcing the bisection fallback returns the same answers.
- Word-boundary coverage **56% → 58%** (92/158) and the CI floor ratchets with it;
  the tool's figure is 94% (133/141).
- `tests/ganita.bcyr` gains `mat_inv 60x60` and a cube-root pair: the new function
  against the pow baseline.

### Closed

Both filings moved to `docs/development/issues/archived/` with resolution banners,
and `docs/development/issues/` has no open items. The cbrt repro stays in `repros/`
as a regression witness: it exits 0, and still reports the guarded and bare `pow`
forms for the record.

## [1.2.5] - 2026-09-12

### Changed

- **Toolchain `6.6.0` → `6.6.2`.** No source change: this repo was already on the
  value form, so the flip cost it nothing. Re-verified on every surface it ships —
  build, tests, and any bench/fuzz/distlib target, including every
  `[lib.<profile>]` bundle.

## [1.2.4] — 2026-09-08 — the P(-1) backlog, repaired

Closes four of the five filings the 1.2.3 sweep opened, and five of six items in
the fifth. Everything here was deferred from 1.2.3 because it needed a design
decision, an algorithm replacement, or a consumer-visible change that a hardening
patch should not make unilaterally. **433 assertions** (was 322).

### Fixed — tolerances are RELATIVE, so verdicts are scale-invariant

⭐ `LINALG_EPS` was compared **directly** against pivots, norms and singular
values, so "is this matrix singular?" depended on the caller's **units**. A 2×2
identity scaled by 1e-20 is still perfectly conditioned — cond = 1 — but:

| | 1.2.3 | 1.2.4 |
|---|---|---|
| `det(I·1e-20)` | **0.0 (singular)** | not singular |
| `inv(I·1e-20)` | **null** | succeeds |
| `condition(I·1e-20)` | **−1.0 (singular)** | 1.0 |
| `rank(I·1e-20)` | 2 | 2 |

The library contradicted **itself** about one matrix. `LINALG_EPS` is now a
relative *factor*, multiplied by a magnitude taken from the data at each site:
the matrix scale for the pivot tests, the input's largest entry for the reflector
tests, the initial off-diagonal magnitude for Jacobi convergence, the largest
singular value for the rank tests. Verified in **both** directions — a
well-conditioned matrix is not called singular at any scale, and `[1 2; 2 4]`
stays singular scaled up by 1e9.

It is also **eager** — a literal bit pattern, not a lazily-initialised global — so
no call depends on what ran before it. That was a real hazard: `mat_eq`'s doc told
callers to pass `LINALG_EPS`, which read `0` until some decomposition had run.

- **The two-norm is scaled.** `qr` and `least_squares` summed squares directly, so
  a large-magnitude matrix produced a **NaN norm** and both still returned
  success. `_linalg_norm2` scales out the largest magnitude first.
- **The reflector skip test is relative.** Against an absolute 1e-12, a matrix
  whose entries were merely *small* had every Householder reflector skipped,
  leaving R non-triangular and a plausible-looking wrong answer with `rc = 0`.

### Fixed — SVD no longer forms AᵀA

⭐ `ganita_mat_svd` is now a **one-sided Jacobi** SVD: it orthogonalises A's
columns in place, accumulating V, and never squares A. Forming AᵀA squares the
condition number, spending half the available precision before the eigensolver
starts.

On `A = [[1, 1], [1, 1+e]]` — entries all O(1), det = e — the invariant
`σ₁·σ₂ = |det A|` gives:

| e | 1.2.3 | 1.2.4 |
|---|---|---|
| 1e-6 | 1.000045 | **1.000000** |
| 1e-9 | **0.000000 — σ₂ collapsed to exactly zero** | **1.000000** |
| 1e-11 | **0.000000** | 1.000008 |

At e=1e-9 the old path reported σ₂ = 0 for a matrix `det` and `inv` handle
correctly, so `rank` said 1 and `condition` said "singular" for an invertible
matrix. A **diagonal** matrix does not discriminate here — AᵀA is exact for one —
which is why this was easy to under-read.

### Fixed — f64 transcendental accuracy

- ⭐ **`hypot` scales before squaring.** `hypot(3e116, 4e116) = 5e116` and
  `hypot(3e-116, 4e-116) = 5e-116` are now exact; they were `+inf` and `0`. Not
  overflowing is the entire reason this function exists rather than callers
  writing `sqrt(x*x + y*y)`. `hypot(inf, NaN) = +inf` — infinity outranks NaN
  propagation, which is ordering-sensitive and pinned by a test.
- ⭐ **`acos` is no longer `π/2 − asin(x)`.** That differences two quantities near
  π/2 to produce an answer near 0, losing ~6 digits exactly where `acos(dot)` for
  near-parallel unit vectors lands. The half-angle form's error now **shrinks**
  toward the ends where the old one's grew: at 1 − 2⁻⁵⁰, ~0 against 1.3e-9.
- ⭐ **`pow` on an integral exponent is binary exponentiation.** `pow(7,2)` is
  exactly **49** — it was 48.99999999999999296, which *floors to 48* — and
  `pow(10,15)` is exactly 1e15, not ...005.875. It gets infinite bases right for
  free, because it takes no logarithm.
- **Small-|x| series** for `sinh`, `tanh`, `atanh`: below 2⁻²⁶ each returns `x`,
  which *is* the correctly-rounded answer. They returned exactly `0.0` below
  ~1e-17.
- **Overflow bands**: `acosh` is finite at 1e192 (was `+inf`); `sinh`/`cosh` cover
  the (709.783, 710.476] band.
- **Infinities**: `sinh(±inf) = ±inf`, `cosh(±inf) = +inf`. ⚠ These are *guards* —
  the root cause is stdlib's `f64_exp(±inf) = NaN`, which is not ganita's to fix.
  **Filed upstream 2026-09-08** as
  `cyrius/docs/development/issues/2026-09-08-f64-exp-nan-for-infinite-argument.md`
  with a repro. Scope there is exactly `f64_exp` and `f64_exp2` at both signs of
  infinity — every other f64 builtin already matches C. The guards come out when
  it lands and ganita re-pins.
- **Domains**: `acos`, `acosh`, `atanh` return NaN outside their domains.
  `_f64_is_int` no longer calls an infinity an integer.

### Fixed — f32 NaN and infinity semantics

- ⭐ **`min`/`max` are IEEE-754 minNum/maxNum**: a NaN operand is ignored, NaN
  returns only if both are. Previously `_f32_key` ordered NaNs like any other
  pattern, so whether a NaN won or lost depended on its **sign bit**.
- **`clamp` propagates a NaN x**, deliberately unlike min/max: it transforms one
  value and a NaN has no clamped form, where min/max choose between two and
  skipping an absent one is meaningful. Composing them returned `hi`.
- **`sign(NaN)` is NaN** (was ±1.0f — turning a NaN into a finite value);
  **`cbrt(±inf)` is ±inf**; **`exp`/`exp2`** handle infinities.

### Added — `ganita_f32_lt` / `_le` / `_gt` / `_ge`

The only correct f32 comparator (`_f32_key`) was **private**, so a consumer
needing to compare fell back to the raw integer compare the module's own header
spends a paragraph calling a trap. All four are false on a NaN operand, and they
**normalise the zeros** — `_f32_key` is a *total order* that ranks −0.0 below
+0.0, correct for sorting and wrong for comparison, where IEEE says the zeros are
equal. That distinction is why these are four functions rather than an exported
`_f32_key`, and it was caught by a failing assertion rather than by inspection.

### Optimized — all measured against 1.2.3 in one process

| | speedup |
|---|---|
| `mat_mul` 120×120 — raw row/column pointers in the accumulation loop | **3.34×** |
| `rank` 40×40 — values-only SVD path | **1.61×** |
| `pseudo_inv` 40×40 — column scaling instead of a dense diagonal multiply | 1.12× |

`ganita_mat_get` re-reads the header and recomputes the offset on every call, and
`mat_mul`'s loop calls it *twice per multiply-accumulate*. The pointer rewrite is
deliberately confined to that one loop — it is the only O(m·n·k) one, and a
per-element saving nobody can measure is not worth an off-by-one that writes out
of bounds. Also: `_ganita_mat_new_raw` keeps the CWE-190 guard and skips only the
zero fill for callers that overwrite every element; `qr`'s reflector allocation is
hoisted out of its k-loop; `sinh`/`cosh` evaluate one `exp` instead of two.

### Still open

[`performance-backlog`](docs/development/issues/archived/2026-09-07-performance-backlog.md)
stays in `issues/` rather than `archived/` — an open item in an archived folder is
how a backlog quietly disappears. What remains: `mat_inv`'s per-column scratch and
the discarded transposes both need a **public API change**, and raising
`GANITA_MAT_MAX_ELEMS` is still the policy question the 1.2.3 audit deferred, for
reasons that have not changed.


## [1.2.3] — 2026-09-07 — P(-1) hardening sweep

A full audit / refactor / hardening / optimization / security pass per the AGNOS
first-party P(-1) process. Seven independent audit lenses over `src/`, each
adversarially verified by a second pass whose default posture was *refuted*, and
**every finding reproduced by a program that was built and run**: 90 confirmed,
0 refuted outright, 6 downgraded, 3 upgraded. The full report, including
everything deliberately NOT fixed and why, is
[`docs/audit/2026-09-07-v1.2.3-audit.md`](docs/audit/2026-09-07-v1.2.3-audit.md).

**260 → 322 assertions.** No public signature changed. Two return codes moved
(below), and roughly twenty functions that used to accept an illegal argument now
reject it.

### Fixed — the out-of-bounds class

ganita's defect profile turned out to be one sentence repeated across the API:
**a function derives its loop bounds from one argument and never looks at the
others.** In every case both arguments were matrices `ganita_mat_new` had
accepted. At small sizes the result was a well-formed matrix containing a
neighbouring allocation's bytes reinterpreted as f64 — no null, no error code,
nothing to notice. At large sizes, SIGSEGV. That combination does not fail in
testing and does fail in production.

- **`ganita_mat_mul`** took its inner dimension from `cols(A)` and never read
  `rows(B)`. Now `0` when they disagree.
- **`ganita_mat_add` / `_sub`** took their shape from A and read B for
  `rows(a)*cols(a)` words regardless of B's real size. Now `0` on a mismatch.
- **`ganita_mat_set_row` / `_set_col`** accepted any index — an out-of-bounds
  **write**: `r == rows` landed on the next allocation's `{rows, cols}` header,
  and a negative index walked back into the target's own. Now `-2`.
- **`ganita_mat_row` / `_col`** likewise, for reads. Now `0`.
- **`ganita_mat_submatrix`** checked the *sign* of the extent but never the window
  against the source. Now `0` for a window past the end or a negative origin.
- **`ganita_mat_trace` / `_lu` / `_det` / `_inv` / `_cholesky`** took `n` from the
  **row** count and indexed an `n × n` region of a store holding `rows*cols`. All
  now require square input.
- **`ganita_mat_gaussian_elim`** indexes column `n`; an `n × n` argument — the
  shape a caller most plausibly reaches for, since every other solver here takes
  one — wrote one element past the store on every row and returned `1`. Now
  requires `n × (n+1)`.
- **`ganita_mat_least_squares`** back-substitutes from row `cols-1`, so a wide
  design read past `qtb` and `R` and returned **0 (success) with `out_x` full of
  NaN**. Now `-2` for `m < n`.
- **`ganita_mat_eigen_sym`** wrote `rows - cols` elements past its working copy for
  a non-square input. Now `-2`.
- **`ganita_mat_svd` / `_rank` / `_condition` / `_pseudo_inv`** documented
  `m >= n` and enforced nothing. All now enforce it.
- Null arguments were dereferenced throughout. Gated everywhere.

Adding these preconditions makes most of 1.2.2's cap-driven allocation failures
*structurally unreachable* — the only inputs that produced them are exactly the
inputs now rejected. The allocation checks remain and still guard genuine OOM.

### Fixed — correctness

- ⭐ **`ganita_mat_eq` reported NaN as EQUAL, and it is the test suite's own
  oracle.** Every f64 comparison is false against a NaN, so `if (diff > tol)
  return 0;` never fired and the loop fell through to `return 1`: an all-NaN matrix
  compared **equal to the identity**. A solver that returned NaN would have been
  certified correct by the suite that exists to catch it. `ganita_mat_is_symmetric`
  had the same shape. Both now fail closed.
- ⭐ **`ganita_mat_cholesky` accepted positive-*semi*-definite input.** The guard
  was `diag < 0`, strictly less than, so a zero pivot passed, `sqrt(0)` went onto
  L's diagonal, and every later off-diagonal divided by it. `[1 2; 2 4]` returned
  `1`, produced `L = [1 0; 2 0]`, and `cholesky_solve` then returned **0 (success)
  having written NaN into every slot**. Now `<= 0`, NaN rejected explicitly, and
  `cholesky_solve` additionally refuses a factor with a zero diagonal.
- ⭐ **`ganita_f64_asinh` was only correct for `x >= 0`.** asinh is odd, but
  `ln(x + sqrt(x²+1))` at negative `x` cancels catastrophically. Below `-2^26` it
  returned `-inf`; below `-1.34e154` the `x*x` overflowed first and it returned
  **`+inf` — wrong in sign as well as magnitude**. It also returned exactly `0.0`
  for `|x| <= 1e-17`. Now computed on `|x|` and re-signed, with small- and
  large-argument regimes; oddness holds **bit-exactly** in all three.
- ⭐ **`ganita_binomial` wrapped i64 silently from `n = 62`**, while its own comment
  claimed to "avoid overflow". Now returns `-1` rather than a plausible wrong
  count; `binomial(61,30)` is exact. The same test bounds the loop —
  `binomial(2^62, 2^61)` used to iterate 2.3 × 10¹⁸ times, about **560 years**
  (CWE-834). `binomial` and `ganita_fibonacci` also rejected negative arguments,
  which used to return `1`.
- ⭐ **`ganita_f32_sin` / `_cos` returned their argument for `|x| >= 2^63`** —
  roughly a quarter of the finite f32 exponent range. Sine is bounded to `[-1,1]`
  by definition, so that is a category error, not an approximation. Now NaN.
- **`ganita_mat_svd` discarded a non-convergent eigendecomposition** and reported
  success on singular values from a matrix that was never diagonalised.
- **`ganita_mat_rank`** rejects a negative or NaN tolerance.

### Changed — one failure vocabulary

Stated once at the top of `linalg.cyr` and recorded in
[ADR 0001](docs/adr/0001-failure-vocabulary.md): null for matrix/array returns;
negative for status returns (`-1` allocation, `-2` contract violation, `-3`
non-convergence); **NaN** for f64 returns, because `det`'s `0.0` and
`condition`'s `-1.0` are real answers about the matrix. `ganita_mat_lu` is the
documented exception — its successes are `+1`/`-1`, so it has no negative to
spend.

⚠ **`ganita_mat_eigen_sym`'s non-convergence code moved `-1` → `-3`.** Safe to do
now: the `-2` allocation code was itself only introduced at 1.2.2, the idiom
everywhere is `>= 0` rather than a specific code, and the `dist/` fold had not yet
been refolded downstream.

### Optimized

- ⚡ **`ganita_mat_eigen_sym` is O(n³), was O(n⁴).** It rescanned the whole upper
  triangle before **every** rotation. A per-row maximum index makes the global
  search one O(n) pass, with rows `p` and `q` recomputed after a rotation and
  every other row repaired from its two changed entries. Ties break identically,
  so the **pivot sequence is unchanged** — verified by running both
  implementations in one process on identical matrices: same rotation count,
  **bit-identical eigenvalues**, at every size.

  | n | 1.2.2 | 1.2.3 | |
  |---|---|---|---|
  | 8 | 109 µs | 118 µs | 0.9× — bookkeeping exceeds the scan below n ≈ 20 |
  | 40 | 25.4 ms | 13.7 ms | 1.9× |
  | 120 | 1.55 s | 0.36 s | 4.3× |
  | 200 | 11.53 s | 1.76 s | **6.5×** |

  `rank`, `condition` and `pseudo_inv` all route through it, so the win is not
  confined to callers who wanted eigenvalues.

### Fixed — contracts and hygiene

- **`ganita_mat_dot`'s doc blessed a shape it cannot read** — "Nx1 matrices or
  flat arrays", while the body reads the pointer directly, so an `N×1` matrix had
  its 16-byte header read as data. Doc corrected.
- **`src/main.cyr` omitted `src/math_f32.cyr`** while calling itself the full
  bundle, so the build gate and `cyrius vet` never saw 27 public functions. `vet`
  now reports 12 deps, was 11.
- **`GANITA_MAT_MAX_ELEMS`'s derivation comment was false** — it claimed to track
  `ALLOC_MAX`, which cyrius v6.4.51 raised from 256 MiB to **2 GiB**. That drift is
  why `least_squares`' internal Q hit the cap at `m = 5793` rather than 16383. The
  cap was **not** raised (see the audit for why, including what happened when the
  sweep tried); the comment now says it is a policy limit, not a derivation.
- **`ganita_mat_eq`'s doc told callers to pass `LINALG_EPS`**, which reads `0`
  until some decomposition lazily initialises it — so the same call answered
  differently depending on history.
- **`ganita_mat_get` / `_set` are now documented as unchecked by design**, with the
  consequences named (CWE-125, CWE-787, and `r*cols + c` can itself wrap).

### ⚠ The coverage figure was inflated and CI gated on it

`cyrius coverage` credits a function whose name appears as a raw **substring**
anywhere in the scanned text, **comments included**. Every `_compat` alias name is
a substring of the canonical name it forwards to. Reproduced: appending **one
comment line** naming an uncalled function moved the reported figure from
**80 % to 82 %** — and `ci.yml` gated on `--min 80` with zero margin. The honest
word-boundary count at 1.2.2 was **72/135 (53 %)**, and `_compat.cyr` was **4/53**,
not the published 40/53.

`scripts/coverage-honest.sh` now counts on word boundaries with comments
stripped, and CI gates on **both** numbers — the tool's as a ratchet, the honest
one as the figure to plan against. Neither was lowered to make a build green.

### Added

- **Five runnable examples** in [`docs/examples/`](docs/examples/), built and run
  by CI on every push, so documentation that stops being true fails the gate
  instead of quietly becoming a lie. Writing them found two of the findings above
  independently.
- `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` — required by the
  first-party layout, all absent.
- `scripts/bench-history.sh` and the first `bench-history.csv` rows, with the
  regime/floor discipline that keeps pre- and post-6.5.19 instrument readings from
  being averaged together — which matters here, where f32 rows report 2–5 ns
  against a ~1.3 µs measured timer floor.
- Three `eigen_sym` sizes in `tests/ganita.bcyr`, so a regression to O(n⁴) shows up
  as the largest size pulling away.
- [ADR 0001](docs/adr/0001-failure-vocabulary.md), the audit report, and five issue
  filings for what was deliberately deferred.

### Documentation

`README.md` claimed **"Status: 1.0.0"** and omitted the entire 27-function f32
tier, so its documented consumption path pointed at a fold that SIGSEGVs on the
case 1.2.2 fixed. `docs/guides/getting-started.md` told readers to add features by
editing `src/main.cyr`, a 38-line smoke test. `docs/development/roadmap.md` was
untouched `cyrius init` scaffold (`M1 — _Title_ (v0.2.0)`) at version 1.2.2. All
three rewritten; the roadmap now carries real M0–M4 milestones, a v1.0-freeze
checklist, and an explicit out-of-scope list.

### Deferred, with reasons — see the audit

`LINALG_EPS`'s absolute tolerance (HIGH — the library contradicts itself about
whether a scaled matrix is singular); SVD via `AᵀA` squaring the condition number;
QR skipping reflectors on small-magnitude matrices; f64 transcendental accuracy;
f32 NaN/infinity semantics; the remaining performance items; and raising
`GANITA_MAT_MAX_ELEMS`. Each is filed in
[`docs/development/issues/`](docs/development/issues/) with its reproduction.


## [1.2.2] — 2026-09-07 — the least-squares SIGSEGV, and every unchecked allocation behind it

Closes both open filings in `docs/development/issues/`. One was a **High**-severity
null-pointer write reachable from a public API with in-contract arguments; the other
turned out to be already fixed by 1.2.1's toolchain bump. 260 assertions (was 243).

### Fixed

- **`ganita_mat_least_squares` no longer forms an `m × m` Q — the SIGSEGV is gone,
  and so is the ceiling.** Filed by naad's 2.1.3 hardening sweep after a public DSP
  function faulted on ordinary input.

  A degree-2 fit over 5793 samples is a `5793 × 3` design: 17,379 elements, **0.05 %**
  of `GANITA_MAT_MAX_ELEMS`, which `ganita_mat_new` accepts without complaint. But the
  function reached the solution through `ganita_mat_qr`, whose contract is an *explicit
  `m × m` orthogonal Q* — and `5793² = 33,558,849` is just **over** the cap. `mat_new`
  returned `0`, nothing checked it, and `ganita_mat_qr`'s Q-initialisation loop stored
  through the null. Nothing in the signature, the doc comment or the guard's own error
  surface said that `m` was bounded at ≈ 5792, and it was bounded there by a square
  matrix the algorithm never needed.

  ⚠ **The 1.0.4 CWE-190 guard is not the bug — the unchecked caller is.** Giving a
  constructor a failure return converts every unchecked call site from "allocates and
  works" to "nulls and faults". That is what happened, and it is why the sweep below
  matters more than this one function.

  The reflectors are now applied to `b` in the same sweep that reduces A to R, which
  **is** `Q^T·b`: `R = H_{n-1}···H_0·A`, so `Q^T = H_{n-1}···H_0`, and each `H` is its
  own inverse. Peak memory is **O(m·n)** instead of **O(m²)** — an `m × n` working copy
  plus two length-`m` vectors. The 5793 case needs **231 KB** where it needed 268 MB,
  and a degree-2 fit over **100,000 samples** — impossible before at any cap — costs
  4 MB and returns its coefficients exactly.

  **Not thin Gram-Schmidt.** The report preferred thin MGS, as ported by hisab 1.4.0.
  Householder-applied-to-`b` reaches the same O(m·n) bound and is kept instead because
  it is unconditionally stable where MGS is not, and because it is the *same arithmetic
  1.1.4 through 1.2.1 already shipped* — only the accumulation of Q and its transpose
  are gone. Results are strictly more accurate: the reflectors now reach `b` directly
  rather than through a materialised Q.

  `ganita_mat_qr` is unchanged and keeps its explicit `m × m` `out_q`. That is its
  documented contract, and a caller who wants Q must still budget for it. What changed
  is that *solving* no longer goes through it.

- **Every internal allocation in `matrix.cyr` and `linalg.cyr` is now checked** — the
  sweep the report asked for, and the durable half of the fix. Twenty functions:
  `mat_add` · `mat_sub` · `mat_scale` · `mat_mul` · `mat_transpose` · `mat_copy` ·
  `mat_neg` · `mat_row` · `mat_col` · `mat_submatrix` · `mat_lu_solve` · `mat_det` ·
  `mat_inv` · `mat_cholesky_solve` · `mat_qr` · `mat_least_squares` · `mat_eigen_sym` ·
  `mat_svd` · `mat_pseudo_inv` · `mat_rank` · `mat_condition`.

  Failure is reported in **each function's own vocabulary**, which is the part worth
  reading before upgrading:

  | Return shape | On allocation failure | Functions |
  |---|---|---|
  | matrix | `0` (null), as `ganita_mat_new` already did | `copy` `neg` `submatrix` `add` `sub` `scale` `mul` `transpose` `inv` `pseudo_inv` |
  | flat array | `0` | `row` `col` |
  | status | `-1` | `lu_solve` `cholesky_solve` `qr` `least_squares` `svd` |
  | status, `-1` taken | `-2` | `eigen_sym` (`-1` still means max-iterations) |
  | count | `-1` | `rank` — a rank is never negative |
  | **f64** | **NaN** | `det` `condition` |

  The f64 row is the one that is not merely bookkeeping. `det` already returns `0.0`
  for a singular matrix and `condition` already returns `-1.0` for one — both are real
  answers *about the matrix*. Overloading either to also mean "the run failed" would
  report a perfectly invertible matrix as singular. NaN says the thing that is true.

  Several of these failures are reachable with matrices that are themselves well inside
  the cap, because the working factor is *derived and larger* — the same shape as the
  original report. `det` and `inv` take `n` from the **row** count, so a tall non-square
  asks for an `n × n` factor; `rank`, `condition` and `pseudo_inv` build `cols × cols`
  factors, so a wide input does it; and `mat_mul` can be handed two legal operands whose
  product is not (`8000×1 · 1×8000` is 64 M elements).

- **`fmt_float`'s dropped carry — closed, fixed upstream.** ganita filed it from the
  1.1.3 linalg pass, where every near-integer solver result printed wrong while being
  numerically correct. cyrius fixed it at **6.5.30** with the exact change proposed
  (compute the fraction first, fold the carry into `whole`), and it reached ganita at
  1.2.1 with the 6.6.0 re-vendor. Verified against 6.6.0: every row of the filing's
  table now prints its expected value, and `10 - 1e-7` prints `10.000000` — the case
  that proves the carry propagates through a change in integer digit count. No ganita
  change was needed.

### Added

- **17 assertions** (243 → **260**), in two groups.

  The regression itself: the `5793 × 3` fit that used to SIGSEGV now solves, and is
  asserted on the *fitted coefficients* rather than on not-crashing — the design samples
  `2 + 3x - 4x²`, which lies exactly in the column space, so the least-squares answer is
  the exact one at any `m`. **Mutation-verified**: restoring the `m × m` Q kills the
  suite with the report's own SIGSEGV.

  And the reachable allocation failures, one per return shape above, each paired with an
  assertion that the *input* was legal — which is the whole point of the filing.
  Mutation-verified: removing any single null check kills the suite with a SIGSEGV.

### Changed

- Both filings moved to `docs/development/issues/archived/` with resolution banners.
  `docs/development/issues/` is now empty of open items.
  `repros/2026-08-23-least-squares-unchecked-q-alloc.cyr` stays as a regression witness —
  it exits 139 on 1.1.4 … 1.2.1 and 0 from 1.2.2 on.


### Fixed

- **`cyrius bench` runs with zero warnings again.** Every run printed
  `warning: undefined function 'ganita_f64_pow' / 'ganita_f64_atan2' /
  'ganita_f64_hypot'`. `tests/ganita.bcyr` carries its own include list — the
  auto-prepend is skipped once a file has includes — and it included
  `src/math_f32.cyr` **without** `src/math_advanced.cyr`, but `math_f32`'s
  `pow` / `atan2` / `hypot` / `cbrt` forward to the `ganita_f64_*` fns that live
  there. Fixed by adding `include "src/math_advanced.cyr"` ahead of the
  `math_f32` include, matching the order `tests/ganita.tcyr` already uses (the
  compiler is single-pass, so definition order matters).

  Harmless until now only because no benchmark called those four — the first one
  that did would have linked against nothing. No `src/` change, no behavioural
  change: 243/243 assertions, `audit` exits 0, `fmt --check` clean.

## [1.2.1] — 2026-09-07 — toolchain 6.6.0, and the docs audit that came with it

Maintenance. Cyrius pin `6.5.36` → **6.6.0**, `lib/` re-vendored to an exact match
(108 → 109 files), `dist/` regenerated. **No `src/` change and no behavioural
change** — the 243 assertions are the same 243, green on 6.6.0.

### Changed

- **Cyrius pin `6.5.36` → `6.6.0`.** `cyrius version` reports
  `manifest-pin: 6.6.0` with no drift line. The whole CI gate was re-run locally
  against it: format · lint · `vet` (11 deps, 0 untrusted, 0 missing) · build with
  zero compiler warnings · smoke exits 42 · **243/243 assertions** · fuzz · bench ·
  `coverage --min 80` (109/135 fns, 7/7 files) · `distlib --all --check` ·
  regeneration byte-identical · consumer-check clean from 10 declared leaves.

- **`lib/` re-synced to the 6.6.0 snapshot — 109 files, 0 differ** (was 108).
  37 files changed and one is new: `hashseed.cyr`. None of them is in
  `[deps].stdlib`; they ride along because `cyrius lib sync --full` vendors the
  whole snapshot. Verified by comparing the trees against
  `~/.cyrius/versions/6.6.0/lib`, not by trusting the sync's exit code.

- **`dist/ganita.cyr` regenerated** — 1,690 lines, header `Version: 1.2.1`. The
  bundle is otherwise byte-identical to 1.2.0's: only the version line moves,
  because `src/` did not change.

### Fixed

- **`cyrius audit` exits 0 again.** 6.6.0 applies the docs check across the whole
  audit scope — which is `src` **and** `tests` — so the bump turned 1.2.0's green
  audit into `15 undocumented public fns`. Every one is a test-harness helper that
  had simply never been in scope before: 10 in `tests/ganita.tcyr` (`t_tol`,
  `t_dclose`, `t_m2`, `t_m3`, `t_arr2`, `t_arr3`, `t_f32div`, `t_f64_is_nan`,
  `t_f64_is_pos_inf`, `t_is_nan`), 3 in `tests/ganita.bcyr` (`bench_noop`,
  `bench_f32_lerp_widened`, `main`) and 2 in `tests/ganita.fcyr` (`fuzz_main`,
  `main`).

  **The rule is positional**: the doc comment must sit on the line *immediately*
  above `fn`. A section banner (`# --- linalg test helpers ---`) documents only the
  first fn beneath it, which is why files that read as thoroughly commented still
  counted 15 — `t_d` and `t_f32` passed solely because they happened to be first
  under their banners. Each of the 15 now carries its own line. No test logic
  changed: 243 assertions before, 243 after.

  This was never a CI failure — `ci.yml` does not run `cyrius audit`. It is a
  regression against what 1.2.0 recorded as shipped, which is why it is fixed here
  rather than deferred.


## [1.2.0] — 2026-09-01 — the f32 arithmetic tier that 1.1.0 said could not be written

Adds `ganita_f32_add` / `_sub` / `_mul` / `_div` in **native single precision**, and
rewrites `ganita_f32_lerp` to use them. Minor, not patch: four new public functions.
243 assertions (was 227); `cyrius audit` exits 0 for the first time (docs were the
blocker — see below).

### Added

- **TIER 0 — `ganita_f32_add`, `ganita_f32_sub`, `ganita_f32_mul`, `ganita_f32_div`.**
  Real `addss` / `subss` / `mulss` / `divss`: **one rounding, in f32, per operation.**

  1.1.0 shipped tiers 1-3 and recorded that this tier was impossible. The module
  header said so, `ganita_f32_lerp`'s comment said so, and the closing note on
  [the filing](https://github.com/MacCracken/cyrius) listed it as a remaining
  cyrius-side gap: *"there is no callable `f32_add`/`f32_sub`/`f32_mul`, so no f32
  tier can be written in native single-precision arithmetic today."*

  **The reasoning had one wrong clause.** It is true that `f32_add(...)` is not a
  builtin and that cyrius reaches f32 arithmetic only through the operators on an
  `F32_TYID`-typed value. The wrong part was the conclusion drawn from *"and these
  params arrive as untyped i64 bit patterns"* — a parameter can simply **be typed**:

  ```
  fn ganita_f32_mul(a: f32, b: f32): i64 {
      var s: f32 = a * b;
      return s;
  }
  ```

  The typed params put the incoming patterns in xmm lanes as singles, the `var s: f32`
  binding emits the single-precision op, and returning `s` as `i64` hands the pattern
  back. Callers pass and receive exactly the same bit patterns as the rest of the tier —
  no signature change to anything that already existed.

  Only the **return** type is still barred (`fn f(): f32` is rejected with *"fn return
  type must be struct or i8/i16/i32/i64/Result/Option/Tagged/cstring/f64/f64v2/f64v4"*),
  and that costs nothing here because the bit pattern is the interchange form anyway.
  That one remains a genuine cyrius-side gap, as does the `sqrtss` intrinsic.

### Fixed

- **`ganita_f32_lerp` no longer widens.** It computed `a + (b - a) * t` as a single f64
  expression rounded once at the end; it now rounds three times, in single, exactly as
  the same expression does in Rust or C. **Results can differ from 1.1.x by 1 ULP — the
  new ones are the single-precision answers.** A new assertion pins
  `lerp(a,b,t) == add(a, mul(sub(b,a), t))` rounding for rounding, which the widened
  form did not guarantee.

### Fixed (docs)

- **`cyrius audit` now exits 0.** It was failing on `70 undocumented public fns` —
  every one of `_compat.cyr`'s 53 deprecated aliases, 15 of `math_f32.cyr`'s own tier
  (including three the change above had just added), and both `main` entry points.
  All 70 now carry a doc line, so the gate is green rather than permanently red, and
  a genuinely new undocumented function will be visible instead of lost in the count.

### Changed (toolchain)

- **Cyrius pin `6.5.29` → `6.5.36`**, with `cyrius lib sync --full` (108 files). This
  clears the drift warning *and* the `./lib/ shadows version-pinned .../6.5.29/lib — 7
  bundled lib(s) differ` warning that 1.1.4 shipped with. It also retires 1.1.4's
  blocker: that release pinned a version whose GitHub tarball did not exist, so CI
  failed at the install step. 6.5.36 is published.

### Notes on what this is NOT

- **It is not a speedup, and the benchmark says so.** `tests/ganita.bcyr` now measures
  the native tier against the 1.1.x widen-compute-narrow shape at 1M iterations:
  `f32_mul` 3 ns vs 3 ns, `f32_lerp` 5 ns vs 4 ns — indistinguishable, and on the
  `lerp` row the widened shape came out marginally *ahead* on one run, which is the
  spread rather than a result. The `cvtss2sd`/`cvtsd2ss` pair is free at this
  granularity. **The tier is about semantics, not cost — do not sell it as a speedup.**
- **For a SINGLE operation the old shape was already correct.** f64 carries 53 mantissa
  bits against f32's 24, more than 2·24+2, so widen-compute-narrow is correctly rounded
  for one `+ - * /` and double rounding cannot bite. The difference appears when a
  consumer **chains** operations and an f64 intermediate keeps precision f32 does not
  have. `add(add(2^24, 1), 1)` is 2^24 natively and 2^24+2 through an f64 accumulator;
  that pair is the test that pins these as native.
- `ganita_f32_sqrt` still widens — `sqrtss` needs a new cyrius intrinsic, which is a
  compiler change. It is correctly rounded, per the same 53-bit argument.


## [1.1.4] — 2026-08-19 — `f64_pow` domain

### Changed (toolchain)

- **Cyrius pin `6.5.28` → `6.5.29`**, with `cyrius lib sync --full` run against
  it; `lib/` matches the snapshot exactly (108 files, 0 differ). 6.5.29 carries
  the `distlib` profile-sidecar fix that made ganita's own artifacts
  irreproducible on CI at 1.1.1 — ganita's single-bundle sidecar is unchanged by
  it (`syscalls string alloc fmt vec str math`), since the defect only bit
  `[lib.X]` profiles.

  ⚠ **The 6.5.29 GitHub release is not published yet.** Both workflows install
  by handing the pin to the upstream `scripts/install.sh`, which downloads
  `cyrius-<pin>-x86_64-linux.tar.gz` — that asset currently 404s, so CI fails at
  the install step until the release goes out. Everything below was verified
  against the **locally installed** 6.5.29, not a release tarball; re-verify
  once it ships, per the standing rule in `state.md`.

### Fixed

- **`ganita_f64_pow` returned NaN for a zero or negative base.** It was
  `exp(y · ln base)` and nothing else, and that identity only holds for
  `base > 0` — `ln(0)` is `-inf`, `ln(negative)` is NaN, and the NaN propagated
  out silently. `pow(0, 2)` and `pow(-2, 3)` are ordinary defined operations;
  both came back NaN with no diagnostic. Filed at 1.1.2, fixed here.

  The domain is now handled ahead of the exp/ln path, following C's `pow`:

  | call | before | after |
  |---|---|---|
  | `pow(0, 2)` / `pow(0, 3)` / `pow(0, 0.5)` | NaN | `0.0` |
  | `pow(0, -2)` | NaN | `+inf` |
  | `pow(0, 0)` | `1.0` ✅ | `1.0` |
  | `pow(-2, 2)` | NaN | `4.0` |
  | `pow(-2, 3)` | NaN | `-8.0` |
  | `pow(-2, 10)` | NaN | `1024.0` |
  | `pow(-3, 0.5)` | NaN | **NaN, deliberately** |
  | `pow(2, 10)` / `pow(9, 0.5)` / `pow(2, -2)` | correct | unchanged |

  **A non-integral exponent on a negative base stays NaN** — there is no real
  result, so NaN is the right answer and is left alone rather than papered over.
  That is also why `ganita_f32_cbrt` keeps its sign split: `cbrt` needs
  `pow(x, 1/3)`, which remains out of domain for negative `x`.

  Sign comes from the exponent's parity, computed on the magnitude, so
  `pow(-x, odd)` is **bit-identical** to `-pow(x, odd)` — the negative path adds
  no error of its own. Parity treats every `|y| >= 2^53` as even, which is not a
  shortcut: at that magnitude consecutive f64 values are 2 apart, so no odd
  integer is representable.

  **Deliberately not done:** C distinguishes `pow(-0, odd) = -0` from
  `pow(+0, odd) = +0`. cyrius's `f64_neg(f64_from(0))` yields `+0`, so a negative
  zero cannot be produced or asserted against through the f64 helper surface —
  a branch for it would have been untestable dead code. Zero of either sign
  returns `+0`, and the reasoning is recorded at the call site.

- **`ganita_f32_pow` inherits the fix**, being a widen-compute-narrow wrapper.
  f32 rounding absorbs the exp/ln core's ~2e-15 error, so `f32_pow(-2, 3)` is
  now exactly `-8.0f`.

### Changed — tests

The **self-expiring** `f32: known domain gaps` group added at 1.1.2 did exactly
what it was for: it asserted the old NaN behaviour, failed the moment the gap
closed, and has been rewritten to the real answers. 227 assertions (was 210),
including a new f64-level `pow` domain group covering zero, negative, integral
and non-integral exponents, `+inf`, `x^0`, the bit-identity of the negative
path, and the positive-path regressions.

**Mutation-verified**: deleting the zero-base branch fails 5 assertions,
dropping the parity sign flip fails 3, and treating every negative-base exponent
as integral fails 3 — the last being the check that a genuinely undefined
operation is still reported as NaN.

### Note for cyrius

cyrius ships this defect under the plain stdlib name `f64_pow` (the `_compat`
alias in the folded `lib/ganita.cyr:1538`), so a consumer who never heard of
ganita hits it. cyrius's fold is at **1.1.1**; a refold picks up this fix plus
1.1.2's `cbrt(±0)` guard and the 1.1.2/1.1.3 test suites. Upstream filing:
`cyrius/docs/development/issues/2026-08-19-f64-pow-nan-for-zero-and-negative-base.md`.

### Verified on 6.5.29 (local install — see the toolchain note above)

All 15 CI gates green. `cyrius test` — **227 passed, 0 failed**. Build clean
with zero warnings, smoke exits 42, fmt + lint clean, `distlib --all --check`
current and idempotent, consumer-check clean, coverage 80%.

## [1.1.3] — 2026-08-19 — linalg gets a test suite

`linalg.cyr` was the largest untested surface in the repo at **2/26** — every
decomposition and solver (LU, Cholesky, QR, SVD, Jacobi eigen, least squares,
pseudo-inverse) shipped unverified. Now **26/26**, with 90 new assertions.
Repo-wide reference coverage 37% → **80%** (105/131), and the exercise pulled
`matrix.cyr` to 10/14 and `_compat.cyr` to 40/53 along the way.

### Added — `tests/ganita.tcyr`

Assertions are **properties**, not transcribed outputs, so they stay valid if an
algorithm is reimplemented and they cannot be satisfied by a plausible-looking
wrong answer:

| Routine | Pinned by |
|---|---|
| `lu` / `det` | pivot sign after one swap; `det = -6` and `-306` by hand; `det(A^T) = det(A)`; singular → `lu` returns 0 and `det` is 0 |
| `lu_solve` | 2x2 and a 3x3 round trip (solve `M·[1,2,3]`, recover `[1,2,3]`) |
| `inv` | `A·A⁻¹ = I` **and** `A⁻¹·A = I`; `inv(inv(A)) = A`; singular → returns 0, not garbage |
| `cholesky` | `L·Lᵀ = A`; `L` lower triangular; rejects a symmetric **non**-positive-definite matrix |
| `qr` | `Q·R = A`; **`Qᵀ·Q = I`**; `R` upper triangular — square *and* 3x2 |
| `gaussian_elim` | solution in the last column, agreeing with `lu_solve` on the same system; singular → 0 |
| `least_squares` | consistent overdetermined system, so the exact answer is assertable |
| `eigen_sym` | eigenvalues; **Σλ = trace** and **Πλ = det**; `A·v = λ·v`; eigenvectors orthonormal; diagonal input left alone |
| `svd` | `U·Σ·Vᵀ = A` (diagonal and non-diagonal); σ sorted descending; **Πσ = \|det\|** |
| `pseudo_inv` | equals `inv` when invertible; Moore–Penrose `A·A⁺·A = A` |
| `rank` / `condition` | rank of full-rank vs rank-deficient; `cond(I) = 1`; `cond ≥ 1`; singular → the documented `-1` sentinel |

`mat_eq` is the comparison tool for most of the above, so **both its polarities
are pinned first** — an `eq` that always returned 1 would make the rest vacuous.
Utilities (`copy` deep-not-aliased, `neg` involution, row/col accessors,
`set_row`/`set_col` isolation, half-open `submatrix`, Frobenius, max-norm as max
*row sum*, trace, symmetry incl. non-square) are covered too.

**Mutation-verified.** Forcing the LU pivot sign to `+1` fails 2 assertions;
deleting Cholesky's positive-definite check fails 1; making QR return an
identity `Q` fails 6, including both least-squares assertions — which is the
suite noticing that `least_squares` is built on QR.

### Changed

- CI coverage floor raised `37` → **`80`**.

### Found, not fixed — `fmt_float` drops the carry when a fraction rounds to 1.0

`fmt_float(2.9999999, 6)` prints `2.1000000` — seven fraction digits, carry
dropped — and `1.0 - 1e-8` prints `0.1000000`. Display only; the values are
correct. It surfaced here because near-integer results are routine after a
decomposition: a correct `cholesky_solve` result of `3.0` printed as `2.1000000`
and a correct `least_squares` result of `1.0` printed as `0.1000000`, both of
which read as solver bugs. This is cyrius stdlib (`lib/fmt.cyr`), vendored, so
it is **filed rather than changed**:
[2026-08-19](docs/development/issues/archived/2026-08-19-fmt-float-missing-carry-on-round-up.md).
The suite is unaffected — it asserts numerically, never on printed text.

### Verified on released 6.5.28

`cyrius test` — **210 passed, 0 failed** (was 120). Build clean with zero
warnings, smoke exits 42, `distlib --all --check` current, consumer-check clean.

## [1.1.2] — 2026-08-19 — f32 tier gets a test suite, and it found two bugs

1.1.0 shipped 23 `ganita_f32_*` helpers with **no test at all** (`math_f32.cyr`
was 0/23 referenced — the module was never even included by
`tests/ganita.tcyr`). This closes that: **23/23 functions covered, 95 new
assertions**, and overall reference coverage 16% → **37%** with 7/7 files
referenced.

### Fixed

- **`ganita_f32_cbrt(0)` returned NaN.** Zero fell through to `pow`, `pow` is
  `exp(y·ln x)`, and `ln(0)` is `-inf` — so the cube root of zero was NaN.
  Guarded explicitly, `±0 -> ±0`, preserving the sign of zero. The failure was
  invisible to any test that only tried positive non-zero inputs.

### Added — `tests/ganita.tcyr`

**The `_f32_key` sign-magnitude story is now pinned, and mutation-verified.**
1.1.0 called it "the whole correctness story" and named the trap precisely:
IEEE-754 is sign-magnitude, so raw bit patterns order correctly only among
non-negatives — and pixel data *is* non-negative, so a naive unsigned compare
passes every plausible test. The suite states the trap as an assertion
(`-1.0f` sorts *below* `-2.0f`; every negative sorts *above* every positive),
then checks the cases that discriminate:

| Case | Correct | A bare unsigned compare gives |
|---|---|---|
| `min(-1,-2)` | `-2` | `-1` |
| `max(-1,-2)` | `-1` | `-2` |
| `min(-1, 1)` | `-1` | `1` |
| `max(-1, 1)` | `1` | `-1` |

Replacing `_f32_key` with the naive `b & 0xFFFFFFFF` fails **12** assertions
across min/max/clamp and the hygiene group. Removing `cbrt`'s sign split fails
exactly 2 — both negative-input cases, while every positive still passes, which
is the shape of bug a positives-only suite misses.

Also covered: signed zeros (`min(+0,-0) = -0`), infinities, commutativity;
`clamp` including an all-negative range; `abs`/`neg`/`sign` on zeros and
infinities with their involution and idempotence laws; **high-32 hygiene** —
every entry point masks, so an operand with a dirty high half still yields a
clean 32-bit result; `floor`/`ceil`/`trunc` at `±2.5` where all three differ,
plus `trunc(-0.5) = -0`; `lerp` endpoints and a sign-spanning midpoint;
`sqrt(2) = 0x3FB504F3`, the correctly-rounded single (f64's 53 mantissa bits
exceed 2·24+2, so double-rounding cannot bite); and exact identities for every
tier-3 function.

**`round` is half-to-EVEN, not half-away-from-zero** — pinned explicitly with a
note, because C's `roundf(2.5)` is `3.0` while this gives `2.0`. A consumer
porting from C is otherwise quietly off by one on every tie.

### Found, not fixed — `ganita_f64_pow` domain gap

`pow` is `exp(y·ln base)`, valid only for `base > 0`. So `pow(0, 2)` is NaN
(should be `0`) and `pow(-2, 2)` is NaN (should be `4`); `ganita_f32_pow`
inherits both. This is the f64 tier, out of scope for an f32 test pass, so it is
**filed rather than changed**:
[2026-08-19](docs/development/issues/archived/2026-08-19-f64-pow-zero-and-negative-base.md).

The suite carries a **self-expiring** `f32: known domain gaps` group asserting
the current NaN behaviour, so the gap is measured rather than merely known —
those two assertions **fail when the issue is fixed**, which is the signal to
rewrite them to the correct answers.

### Changed

- CI coverage floor raised `16` → **`37`**, matching the new measurement. It
  ratchets up, never down.

### Verified on released 6.5.28

`cyrius test` — **120 passed, 0 failed** (was 25). Build clean with zero
warnings, smoke exits 42, `distlib --all --check` current, consumer-check clean.

## [1.1.1] — 2026-08-19

Toolchain + CI release. No behavioural change — the only `src/` edits are
whitespace and one comment. What changed is that the project now *checks*
considerably more of itself.

### Changed (toolchain)

- **Cyrius pin `6.5.23` → `6.5.28`**, with `cyrius lib sync --full` run against
  it. `lib/` matches the pinned snapshot **exactly — 0 of 108 files differ**,
  confirmed by comparing the trees rather than trusting the sync's exit code.
  `lib/` had been left in a half-bumped state: seventeen `[deps].stdlib`
  modules already carried 6.5.28 content (from a `cyrius deps` run) while the
  pin still said `6.5.23`. The full sync completes it.
- **`lib/` grew 98 → 108 files** — the 6.5.28 snapshot adds `unicode/` (7 files)
  plus the macOS `async`/`thread` variants. None is in `[deps].stdlib`; they
  ride along because `--full` vendors the whole snapshot.

### Fixed

- **`src/linalg.cyr` and `tests/ganita.tcyr` are canonically formatted.**
  Continuation lines sat at column 0; `cyrius fmt` indents them to 2.
  Whitespace only — still 25 assertions, still green. It had gone unnoticed
  because there was no format gate.
- **Lint is clean across all `src/` files.** `linalg.cyr:9` carried an untracked
  deferral: the header prose "Complete pivoting is out of scope" reads to the
  scanner as a deferral marker, when it is a permanent design boundary rather
  than deferred work. Reworded to "deliberately excluded" — no `#skip-lint`
  needed, and the sentence says what it means.

### Added — CI now confirms the whole project

`.github/workflows/ci.yml` went from 4 steps (install / deps / build / test) to
a full gate: toolchain-pin drift · version consistency across
`VERSION` / manifest / CHANGELOG / dist header · `lib/`-vs-snapshot tree diff ·
format (`src/` **and** `tests/`) · lint (0 warnings, 0 untracked deferrals) ·
`cyrius vet` · build with **zero compiler warnings** · smoke exits 42 · test ·
fuzz · bench · `cyrius coverage --min 16` · and three distribution checks.

`release.yml` gains a CHANGELOG-entry check alongside the existing tag/VERSION
check.

**Both workflows now install via the upstream installer** rather than untarring
a release by hand:

```sh
curl -sSf .../cyrius/main/scripts/install.sh | CYRIUS_VERSION="$pin" sh
```

The hand-rolled step laid the toolchain down at `~/.cyrius/{bin,lib}` as real
directories. 6.5.28's `cyrius deps` requires the snapshot at
`~/.cyrius/versions/<pin>/lib` specifically and errors with *"pins version
6.5.28 but it is not installed"*. The installer creates
`versions/<pin>/{bin,lib}` and symlinks `~/.cyrius/{bin,lib}` at them; the
`lib/`-vs-snapshot gate compares against `versions/<pin>/lib` for the same
reason. The pipe carries `set -eo pipefail` — without it a failed download
pipes empty input to `sh`, `sh` exits 0, and the install silently no-ops.
(Same defect and same fix as bayan 1.4.2.)

Three gate mechanics worth knowing before editing the workflow, each verified
against a deliberately broken input rather than assumed:

- `cyrius lint` **always exits 0** — the step parses its `N warnings` /
  `N untracked deferrals` lines.
- `cyrfmt` reads only `argv[1]`, so `cyrius fmt src/*.cyr --check` checks one
  file and exits 0. The step is a per-file loop.
- `cyrius build` only *warns* on bad pointer typing, `lib/` shadowing and pin
  drift, and `--strict` does not promote them — so the step greps `^warning:`.

**`scripts/consumer-check.sh`** (new) compiles a throwaway consumer against
`dist/ganita.cyr` using **only** the seven leaves its `.deps` sidecar declares
(`syscalls string alloc fmt vec str math`). It builds with `cyrius build
--no-deps` — without that, `cyrius build` auto-prepends everything in
`[deps].stdlib` and the check passes vacuously. Verified by deleting leaves one
at a time: dropping `math`, `vec`, `fmt`, `string` or `alloc` fails the check as
it should. **ganita's sidecar is correct** — the bundle compiles clean from its
declared leaves. (`str` turns out to be over-declared, which is harmless: a
consumer including one module more than it needs still builds.)

### Verified on released 6.5.28

Checked against the **release tarball** in an isolated `CYRIUS_HOME`, not the
local `~/.cyrius` — a machine that also develops cyrius can hold an in-flight
build reporting the same version string, and artifacts generated with it are
not reproducible on CI (bayan 1.4.2 hit exactly that).

| Gate | Result |
|---|---|
| `cyrius build src/main.cyr` | OK, **0 warnings**; smoke exits 42 |
| `cyrius test` | **25 passed, 0 failed** (+ 1/1 `[build].test`) |
| `cyrius fmt --check` (src + tests) | clean |
| `cyrius lint` | 0 warnings, 0 untracked deferrals |
| `cyrius vet src/main.cyr` | 11 deps, 0 untrusted, 0 missing |
| `cyrius distlib --all --check` | current; regeneration stable across runs |
| `scripts/consumer-check.sh` | clean from 7 declared leaves |
| `cyrius fuzz` · `cyrius bench` | 1/1 · 1/1 |
| `cyrius coverage` | 22/131 fns (16%) reference coverage |

### Known, not fixed here

- `tests/ganita.fcyr` and `tests/ganita.bcyr` are still `cyrius init` scaffolds
  — the fuzz harness does no fuzzing and the bench measures a no-op. Both report
  PASS, so the two CI gates that run them are currently vacuous.
- **`src/math_f32.cyr` has no test at all** (0/23 fns referenced) — the whole
  1.1.0 f32 tier is untested in-repo, including the `_f32_key` sign-magnitude
  transform that 1.1.0 called "the whole correctness story". `linalg.cyr` is
  2/26. Reference coverage is 16% overall; the floor is set there and should
  ratchet up.
- `docs/development/state.md` had been stale since 1.0.4 (it did not mention the
  1.1.0 f32 tier); refreshed with this release.

## [1.1.0] — 2026-08-17 — f32 scalar tier (ALL THREE TIERS)

**MINOR, not a patch: new public API.** **Twenty-three** `ganita_f32_*` helpers — the FULL surface the filing enumerated, all three tiers, so f32 consumers stop
paying a widen-op-narrow round trip for shape-level operations. Requested from the ranga
(image processing) Rust->Cyrius port, whose pixel loops are f32 throughout — `f32_abs` was
`f32_from(f64_abs(f32_to(x)))`, three ops for a bit-clear.

### Added — `src/math_f32.cyr`

* Pure bit ops, exact, no widening: `ganita_f32_abs`, `_neg`, `_sign`.
* One signed compare on a monotone key: `ganita_f32_min`, `_max`, `_clamp`.
* `ganita_f32_lerp` — widens, and NOT by choice: there is no callable `f32_add`/`f32_sub`/
  `f32_mul`. cyrius dispatches f32 arithmetic through the OPERATORS on an `F32_TYID`-typed
  value (`EMIT_F32_BINOP`), reachable only from a `var x: f32` binding, and these params
  arrive as untyped bit patterns. A first cut called `f32_add(...)` as a builtin and
  `cyrius distlib` caught it (`undefined function`). Widening is exact on the inputs.
* Exact widening (see below): `ganita_f32_floor`, `_ceil`, `_trunc`.

⚠ **min/max/clamp are NOT a bare unsigned compare, and that distinction is the whole
correctness story.** IEEE-754 is SIGN-MAGNITUDE. Raw patterns order correctly only among
NON-NEGATIVE values: for two negatives the order REVERSES (-2.0 has the larger magnitude
field), and any negative compares HIGH against every positive because bit 31 is set. The
filing observed that "for non-negative finite f32 the raw pattern orders identically to an
unsigned integer" — true, and exactly the trap, because pixel data IS non-negative, so a
naive version passes every plausible test and breaks the first time a consumer subtracts.
`_f32_key` applies the standard monotone transform (invert all bits when negative, else set
the sign bit) so one signed compare is correct across the full range. Verified on the
both-negative and mixed-sign cases, not just the easy one.

⭐ **floor/ceil/trunc widen deliberately, and it costs no accuracy.** f32 -> f64 is exact
(every f32 is representable), the f64 rounding intrinsic is exact on it, and an
integer-valued result narrows back exactly. Hand-rolled exponent twiddling would need NaN
and infinity special-cases for zero accuracy gain; the win this tier is about is
min/max/clamp/abs/neg becoming branch-and-mask.

### Changed

* Toolchain pin `cyrius` **6.4.69 -> 6.5.23** (was 15 patches behind; the drift warning
  was live).

### Added — tier 2: `ganita_f32_sqrt`

⚠ The filing asks for `sqrtss` (direct single-precision, no widening). That needs a NEW
cyrius intrinsic — a compiler change, not a library one — so this widens instead, and it
is **correctly rounded rather than approximate**: f64 carries 53 mantissa bits against
f32's 24, more than 2*24 + 2, so computing in double and rounding once to single yields
exactly the single-precision result. Double-rounding cannot bite. The `sqrtss` intrinsic
is recorded as a cyrius-side follow-up.

### Added — tier 3: transcendentals

`ganita_f32_exp`, `_ln`, `_log2`, `_exp2`, `_sin`, `_cos`, `_atan`, `_round`, `_pow`,
`_atan2`, `_hypot`, `_cbrt`. Widen-compute-narrow, which the filing explicitly blesses
here: the win is that the conversions stop being the consumer's problem and the naming
stays symmetric with the f64 tier.

⚠ **`ganita_f32_cbrt` splits on sign, and that is required rather than decorative.** There
is no f64 cbrt in ganita or the stdlib, so it is built from `pow` — which routes through
`exp(y * ln x)`, and `ln` of a negative is undefined. A bare `pow` returns garbage for
every negative input while looking correct for the positives a naive test would use.
Verified on -8 -> -2.

### Process note

An earlier cut of this release shipped **tier 1 only** and recorded tiers 2-3 as "interleaved
fold-ins". That was a silent deferral of a consumer filing's enumerated surface, not a plan —
the filing's tiering was labelled *suggested, cheapest first*, not an instruction to ship a
third. Corrected before release: all three tiers are in this version.

## [1.0.4] — 2026-07-21

### Changed

- **Toolchain pin `6.4.26` → `6.4.69`.** Ecosystem sweep onto the current Cyrius;
  ganita compiles and tests clean on the new pin (25/25, full-bundle smoke exits
  42) with no source change beyond the security fix below, and `dist/ganita.cyr`
  is byte-identical bar that fix. Re-vendored `lib/` to the 6.4.69 full snapshot
  (`cyrius lib sync --full`) so the committed `lib/` is byte-identical to the
  pinned snapshot (99 files) — clearing the stale-6.4.26 shadow/drift build
  warnings — and pruned 10 vendored modules the old snapshot carried that 6.4.69
  no longer ships and ganita never referenced (incl. the standalone
  `matrix`/`linalg`, superseded upstream by the folded `ganita.cyr`).

### Security

- **`ganita_mat_new` integer overflow → heap overflow (CWE-190).** The size
  computation `16 + rows*cols*8` was unguarded: a large `rows*cols` wraps i64 to
  a small (or negative) value, so `alloc` handed back an undersized buffer while
  the following zero-fill loop still ran the full `rows*cols` iterations —
  writing far past the allocation. With attacker-influenced dimensions that is a
  heap-corruption primitive. `ganita_mat_new` now validates dimensions **before**
  allocating: it returns `0` (null) for non-positive dims, for an element count
  above the largest allocatable matrix (`GANITA_MAT_MAX_ELEMS = (ALLOC_MAX − 16)
  / 8 = 33_554_430`, checked via a division that cannot itself overflow), and on
  `alloc` failure. The derived dimension-taking constructors `ganita_mat_identity`
  and `ganita_mat_from` — and their `_compat` aliases `mat_new` / `mat_identity`
  / `mat_from` — propagate the null. **Contract change:** these constructors may
  now return null, so a caller sizing a matrix from untrusted input MUST check
  the result; the fast path is byte-for-byte unchanged for valid dimensions, and
  every internal caller passes dims from already-allocated matrices. Regression
  tests added (`tests/ganita.tcyr`: negative/zero dims, wrap-inducing dims,
  over-cap rejection, valid-8×8 control → 16 → **25** assertions). Downstream
  hisab has shipped a `mat_new_guarded` work-around for this since its 2.5.3;
  this upstream fix lets that fold back into a plain `mat_new` once the cyrius
  pin picks up this ganita.

## [1.0.3] — 2026-07-08

### Fixed

- **Inverse trig (`ganita_f64_asin`/`acos`/`atan2`) un-guarded on aarch64.** They were
  `#ifdef CYRIUS_ARCH_X86` in `src/math_advanced.cyr` because they build on `f64_atan`,
  which was x86-only — while the `_compat.cyr` `f64_asin`/`acos`/`atan2` wrappers sat
  OUTSIDE the guard (a latent undefined-fn on aarch64). Cyrius v6.4.25 added
  `_f64_atan_polyfill`, so the guard is removed; the family now works on x86 (native x87
  `fpatan`) and aarch64 (an aarch64 consumer must `include "lib/math.cyr"` for the
  polyfill). Verified: `ganita_f64_atan2(1,1)` = π/4 on both arches (aarch64 via qemu).

## [1.0.2] — 2026-07-02

### Fixed

- **`ganita_f64_tanh` no longer returns NaN for large |x|.** The
  `(e^x − e^-x)/(e^x + e^-x)` form overflowed to `inf/inf = NaN` once
  `f64_exp(x)` hit +inf (|x| > ~709). Now saturates to ±1 for |x| > 20 — which is
  **bit-exact** (for |x| ≥ ~19, `tanh(x)` already rounds to exactly ±1.0 in f64,
  so no correctly-computed value changes) and NaN-safe. Surfaced by importing a
  real GPT-2-small checkpoint: its GELU `tanh(c·(x + a·x³))` overflows on the
  model's massive-activation outliers, NaN-poisoning the forward. Fixes GELU for
  every downstream consumer (rupantara `ru_gelu_fwd`, attn11 `gelu_fwd`, …).
  Regression tests added (`tests/ganita.tcyr`: `tanh(±1000)` → ±1, boundary
  bit-exactness). No API change.

## [1.0.1] — 2026-06-12

### Changed

- `cyrius` pin bumped 6.1.25 → 6.2.1 (ecosystem-wide stdlib pin sweep onto the
  current toolchain). No source changes — ganita's `[deps]` carries no carved-out
  modules. Verified green on 6.2.1: `cyrius deps` resolves cleanly, `.tcyr` suite
  11/11, bench 1/1, `dist/ganita.cyr` regenerated via `cyrius distlib`.

## [1.0.0] — 2026-06-10

**Initial carve out of the Cyrius stdlib** (cyrius v6.1.26, second half of
Phase E — the bayan/ganita data/math split). ganita becomes the upstream
source of truth for the linear-algebra & advanced-math modules; cyrius folds
`dist/ganita.cyr` byte-identical into `lib/ganita.cyr` (sandhi pattern).

### Added
- **`matrix` + `linalg` carved whole from cyrius stdlib** — the `mat_*`
  dense-matrix base API (14 fns) + the decomposition/solver suite (26 fns:
  LU / det / inverse / Cholesky / QR / Gaussian-elim / least-squares /
  eigen-sym / SVD / pseudo-inverse / rank / condition). Renamed `mat_*` →
  `ganita_mat_*`.
- **`math_advanced`** — the 13 advanced fns SPLIT out of `lib/math.cyr`:
  transcendental (`sinh`/`cosh`/`tanh`/`pow`/`asin`/`acos`/`atan2`/`asinh`/
  `acosh`/`atanh`/`hypot`) + `fibonacci`/`binomial`. Renamed `ganita_*`.
  Self-contained over f64 builtins; the `f64_exp`/`f64_ln` polyfills + F64
  constants stay in stdlib `math.cyr` (primitives), supplied by the consumer.
- **`src/_compat.cyr`** — 53 forwarding aliases exporting the legacy names
  (`mat_mul`, `f64_pow`, `binomial`, …). Deprecated; migration window only.
- **`[lib]` distlib config** — `cyrius distlib` bundles matrix + linalg +
  math_advanced + aliases into `dist/ganita.cyr` (1,358 lines), for the fold.
- Smoke entry (`src/main.cyr`, exits 42) + `tests/ganita.tcyr` (matrix +
  advanced-math + alias parity). Deep coverage stays in cyrius's
  matrix/linalg/math `.tcyr` suite.
- CI: `ci.yml` made reusable (`workflow_call`) so `release.yml` parses
  (the scaffold-template fix from cyrius v6.1.25).
