# ganita — Current State

> Refreshed every release. CLAUDE.md is preferences/process/procedures
> (durable); this file is **state** (volatile).
> Last refreshed: 2027-01-01 (1.6.2 — the notices of fdlibm; toolchain unchanged at 6.8.8).

## Version

**1.6.2** — **the notices of fdlibm** (nidhi's filing). Comments, `LICENSE-THIRD-PARTY` and a check: no code changes.
Toolchain unchanged at **6.8.8**. 11,428 assertions, 191 public functions and 370/370, as in 1.6.1.
- **The same bytes as 1.6.1:** the whole bundle for x86_64 (plain and optimized), aarch64, riscv64, Windows and agnos, and
  the smoke, the four suites, the fuzz harness and the two bench files for x86_64, plain and optimized: 22 programs. So
  1.6.1's runs on the other targets hold for it.
- **Six notices in `src/math_advanced.cyr`**, four texts, from twelve files of FreeBSD's msun, each above its code. Cephes,
  the source of `tanh_fast`'s six coefficients, asks for nothing. The rest of `src/` was looked through: the tables are
  MPFR's values, and CORE-MATH, LAPACK and the papers gave methods, not code.
- **`scripts/notice_check.py`**, a CI step: 12 planted faults of 12 found.

**1.6.1** — **public names for the steps with two and three f64s** (joshua's filing). Toolchain 6.8.6 → **6.8.8**.
**11,428 assertions** (was 11,002), green on x86_64 (plain, optimized, poison, bounds), aarch64 and riscv64 (qemu); the
suites build for Windows and agnos. **Not run for this release:** Windows, macOS, and hardware aarch64 and riscv64. Public
functions 170 → **191** (55 aliases; `cyrius coverage` 246/246), word-boundary coverage **370/370**. No result's bits
change.
- **`src/crmath_wide.cyr`** (new; [ADR 0010](../adr/0010-the-steps-below-the-rounding-have-names.md)): 21 public functions
  and 6 private helpers over the vendored kernels, which do not change. Nine are thin names, twelve have guards. Each has
  a bound and its special values in its comment.
- **`scripts/oracle/wide_verify.py`** reads the bounds from the comments and holds every function to them, against whole
  numbers and MPFR: 1,000,000 calls a target, none wrong. Worst shares of a bound: 2^-1.0 (`td_add_f64`), 2^-1.4 (the
  exponentials below 2^-900), 2^-3 to 2^-7 (the other steps and the two-part functions), 2^-13 to 2^-19 (the three-part
  ones). `--rows` writes the suite's reference rows.
- **`scripts/vendor_crmath.py`**: every vendored name that ganita's own files read is a root, and `--check` holds the
  list to that, without the siblings too.
- **The optimized build** of cyrius 6.8.8 gives the same bits as the plain one in every suite, in 48 fuzz seeds and in
  a million calls of the oracle (*Benchmarks*, below the tests). CI runs the suites and the fuzz harness in it.

**1.6.0** — **exact running sums** (kiran's filing), and the 1.6.x line of the roadmap. Toolchain 6.8.3 →
**6.8.6**. **11,002 assertions** (was 10,903; 10,987 on Windows), green on x86_64 (plain, poison, bounds), aarch64 and
riscv64 (qemu) and Windows PE (wine). **Not run for this release:** hardware aarch64, riscv64 and Windows, and macOS.
Public functions 151 → **170** (55 aliases; `cyrius coverage` 225/225), word-boundary coverage **343/343**.
- **`src/exact_sum.cyr`** (new; [ADR 0009](../adr/0009-exact-sums-are-fixed-width-integers.md)): `GanitaSum32`,
  `GanitaSumProducts` and `GanitaSum64`, whole numbers of 6, 10 and 35 words. Adding, taking away and comparing are
  exact; a read rounds once. Built from kiran's `src/sum.cyr`, the same words for the same numbers. The first structs in
  `src/`, their words fields of their own, since the bundle builds from 6.7.8 on and an array in a struct needs 6.7.22.
- **`scripts/oracle/sum_verify.py`** checks them against Python's whole numbers: 3,000,005 calls a target, none wrong.
- **G-19: `hypot_cr` of an infinity and a signalling NaN** is that NaN quieted, in both formats (was +∞), as
  IEEE 754-2019 §9.2.1 and glibc have it. Plain `hypot` keeps +∞.
- **G-13: `ganita_f32_tanh_fast` takes `x: f32`:** a typed f64 is narrowed, where its low 32 bits were read.
- **Idioms:** `ganita_mat_is_symmetric`, its alias and the private `_gn_is_inf`, `_gn_is_nan_pat` and `_linalg_is_nan`
  are `bool`s; 19 branches are if-expressions. No result moves (the fuzz digest is the same before and after).
- **G-7 is decided and announced:** `ganita_f64_tanh` returns `tanh_fast`'s bits from 1.7.0 (ADR 0007). No change here.

**1.5.3** — **`ganita_mat_print` answers the first failed write's errno** and writes nothing after
it; it returned 0 whatever became of the text. 0 (all of it went out) and -2 (a null matrix) keep
their meaning. Toolchain 6.8.0 → **6.8.3**. **10,903 assertions** on Linux (was 10,886; 10,892 on
macOS and 10,888 on Windows, where fewer of the new rows can run), green on x86_64 (plain, poison,
bounds), aarch64 (qemu and pi), riscv64 (qemu and rv, a first), macOS arm64 (ecb), macOS x86_64 (ach)
and Windows (cass, and wine). No public surface change (151 functions, 55 aliases); word-boundary
coverage **310/310**. No result's bits change.
- **`_ganita_mat_write`** writes all of its bytes to stdout: it goes on after a write that took a part
  and makes one again that a handled signal ended before it wrote (-4). It is the rule of cyrius's own
  print helpers since 6.8.3 (`lib/io.cyr`'s `print`), kept here because the bundle builds from 6.7.8 on.
- **The write is a raw system call** (`_GANITA_WRITE`: 1, on Apple silicon 64, as `lib/string.cyr` has
  it), so `dist/ganita.deps` keeps its three leaves. `sys_write` would bring `lib/syscalls.cyr`, whose
  plain names (`is_err`, `err_code`, ...) stop a program that has its own, or are replaced by them.
  `scripts/consumer-check.sh` builds and runs such a program.
- **ADR 0001's 1.5.3 amendment:** this function's negatives, but for -2, are the system's codes.

**1.5.2** — **two defects of 1.4.1's watched substitution** (a review of the code no audit had
read), each a finite wrong component with a success status from lu_solve, cholesky_solve, the unmoved
inverse, gaussian_elim and least_squares. Toolchain 6.7.21 → **6.8.0**. **10,886 assertions** (was
10,856), green on x86_64 (plain, poison, bounds), aarch64 (qemu and pi), macOS arm64 (ecb), macOS
x86_64 (ach) and Windows (cass). No public surface change (151 functions, 55 aliases); word-boundary
coverage **309/309**.
- **A lost term:** a product c·x_j crossing levels was formed in one of two orders, and where the
  first overflowed the second could underflow to 0. `_linalg_tri_prod` multiplies the significands
  and scales by the exponents' sum once, in those two cases only. U = [[2^-1060, 2^1023], [0, 1]]
  with b = (0, 2) gave x_0 = 0 for −2^2084 (now −inf).
- **A lost row:** the level record was a list of 96 changes, and past 63 no row was taken back down,
  so an ordinary component underflowed at the highest level yet (44 of 75 in a 150-row system). It is
  one byte a row now, `_LINALG_TRI_ROWS` = 5792 of them, the largest n under `GANITA_MAT_MAX_ELEMS`.
- **Differential:** 720,000 random systems against 1.5.1 and an unbounded-exponent solve: 87 results
  move, all towards it; 16 that 1.5.1 answered wrongly are refused (past 2^3072); none moves away.
  Through lu_solve and cholesky_solve, 2,033,000 more systems, uniform or crowded at the range's ends,
  equal a model that solves each row at the lowest level holding it finite, bit for bit, refusals too.
  The fuzz digests are unchanged on every target.
- **A typed f32 into a binary64 `_cr` function is widened** from cyrius 6.7.23 (the compiler's
  change; ganita's docs and one test row follow it).

**1.5.1** — **`pow_cr` gives a quiet NaN for a signalling one** (the one open filing, 2026-12-09).
Toolchain 6.7.18 → **6.7.21**. **10,856 assertions** (was 10,829), green on x86_64, aarch64 (qemu)
and Windows PE, with the same counts in poison and bounds-checked mode on x86_64. No public surface
change (151 functions, 55 aliases); word-boundary coverage **308/308**.
- **pow(sNaN, ±0) and pow(+1, sNaN)** are that NaN quieted in `ganita_f64_pow_cr` and
  `ganita_f32_pow_cr`, were 1 (IEEE 754-2019 §9.2.1: the two rules that answer 1 hold for a quiet
  NaN only). The kernel answers them before it tests for a NaN, so 1.3.2's quieting (G-17) never saw
  one; the binary32 form tests the binary32 bits, since widening quiets. A quiet NaN still gives 1,
  and plain `pow` (C99 Annex F) does not change.
- **No other bit changes:** 14,012,596 calls hash the same as 1.5.0's, and the 204 inside the two
  rules went from 1 to a NaN.
- **`scripts/oracle/cr_verify.py` runs again** (broken since 1.3.2 by G-14's `const` and G-17's
  quieting) and checks `pow_cr` against §9.2.1 at signalling operands.

**1.5.0** — **the 1.5.x line: an allocation-free form for everything that allocates** (roadmap
G-8). Toolchain unchanged at 6.7.18. **10,829 assertions** (was 10,764), green on x86_64 and
aarch64 (qemu), with the same counts in poison and bounds-checked mode. Public functions
137 → **151** (55 aliases; `cyrius coverage` 206/206), word-boundary coverage **307/307**. No
result's bits change.
- **Nine `_into` forms**, each its twin's bits on caller-held memory, 0 bytes a call, never -1:
  `eigen_sym_into`, `svd_into`, `singular_values_into`, `rank_into`, `condition_into`,
  `pseudo_inv_into`, `qr_into`, `least_squares_into` and a checked public `mul_into`. Each refuses
  a null scratch or one that overlaps an input or out-param, before writing; `mul_into` and
  `pseudo_inv_into` return a status (0, -2, -3) where their twins return a matrix or null.
- **Five size functions**, 0 for a shape no call can have: `eigen_sym_scratch_bytes(n)`,
  `svd_scratch_bytes(m, n, want_uv)`, `pseudo_inv_scratch_bytes(m, n)`, `qr_scratch_bytes(m)`,
  `least_squares_scratch_bytes(m, n)`.
- **One code path per family:** each allocating function wraps a private core that takes the
  scratch (0 to allocate as before). The fuzz harness runs every `_into` form beside its twin from a
  scratch of exactly its documented size, under `--poison`, so a size too small fails at once.

**1.4.1** — **the 1.4.x line finished** (roadmap G-18, G-10's lift, G-16). Toolchain unchanged at
6.7.18. **10,764 assertions** (was 10,732), green on x86_64 and aarch64 (qemu), with the same counts
in poison and bounds-checked mode. No public surface change (137 functions, 55 aliases);
word-boundary coverage **286/286**.
- **A level per row (G-18):** from a row that overflows, `_linalg_tri_pass` solves each row at the
  lowest scale x·2^(-64·level) that holds it finite and loses nothing a lower one keeps (it goes up
  on a non-finite result, down on a term, side, product or result lost to the subnormals), and
  records the levels as changes in a 96-word stack array (a byte a row from 1.5.2). Through 1.4.0 the
  level only rose: under
  LINALG_EPS = 0, U = [[1, 2^1023, 0], [0, 1, 0], [0, 0, 2^-30]] with b = (1, 2^-1011, 2^1000) gave
  (1, 0, +inf), now (-4095, 2^-1011, +inf).
- **gaussian_elim and least_squares on the shared pass (G-18):** they keep 1.3.0's loop until a row
  overflows, then the pass's 32 levels, where they had one move and three; they refuse only a
  component past about 2^3072 (through 1.4.0 past about 2^1088, and strongly graded systems with a
  representable x, which now solve exactly).
- **The unmoved inverse lifted where it needs it (G-10):** a column with an entry below 2^-1022
  from a nonzero sum is solved again 2^64 up (`_linalg_inv_lift`) and stored times 2^-64; a single
  quotient keeps its correctly rounded bits. One integer add per entry finds both exponent ends,
  so `inv_into` stays within 2 % of 1.4.0.
- **eigen_sym's unreachable paths pinned (G-16):** the per-row maxima are allocated before the
  working copy, so `ALLOC_MAX` reaches the second-allocation -1, and `_linalg_eigen_sym`'s budget
  reaches both -3 exits near DBL_MAX.
- **Verified** bit for bit against an exact emulation (53-bit rounding, unbounded exponent, gradual
  underflow at the true scale): 7,893 lu_solve, 2,792 cholesky_solve, 7,895 gaussian_elim, 3,098
  triangular least_squares solves and 7,923 inverses, all equal (CHANGELOG [1.4.1]).

**1.4.0** — **the first release of the 1.4.x line** (roadmap G-9, G-10's overflow half, G-11,
G-12): no linalg function now returns a NaN with a success status for finite input, and qr's Q·R
matches A to rounding. Toolchain unchanged at 6.7.18. **10,732 assertions** (was 10,683), green on
x86_64 and aarch64 (qemu), with the same counts in poison and bounds-checked mode. No public
surface change (137 functions, 55 aliases); word-boundary coverage **283/283**.
- **Watched triangular passes (G-9, G-10):** `lu_solve`, `cholesky_solve` and the inverse of a
  factor that never moved run 1.3.2's loops, bit for bit, until a row's result is not finite; the
  rest goes through `_linalg_tri_pass`, which solves that row again one level (2^-64) down, keeps
  each component at its own level and scales each back once (`_linalg_tri_unscale`). A component
  above DBL_MAX is ±inf, correctly signed, and none is NaN. Past 32 levels (about 2^3072) the
  solve is refused: −2 from the solvers with `out_x` holding no solution, null / 0 from `inv` /
  `inv_into` with `out` partly written. `cholesky_solve` is 7–10 % slower at 3×3 (a per-row flag);
  `lu_solve`, `inv_into` and the 40×40 rows are within 1–4 %.
- **qr to rounding (G-11, G-12):** past 2^1000 qr scales by 2^-(E − 999), 1 to 24 binades, not
  2^-64 (the DBL_MAX edge's R₀₁ is finite and Q·R matches A); it reflects every column with a
  nonzero tail, skipping only an exactly zero one as dlarfg does, and stores the zeros its
  reflectors make, so R is exactly upper triangular. `least_squares` keeps 2^-64 and its
  LINALG_EPS skip (its −2 rank verdict): bit-identical on a 24,000-matrix differential.
- **The fuzz harness is tighter:** qr held to rounding and exact triangularity, no NaN with a
  success from the watched solves and the inverse, and the new range refusals allowed only where
  they can occur.

**1.3.2** — **four quick items off the 1.3.1 roadmap** (G-4, G-14, G-15, G-17; the roadmap is
reorganized into release lines 1.4.x to the freeze). Toolchain unchanged at 6.7.18. **10,683
assertions** (was 10,605), green on x86_64 and aarch64 (qemu), with the same counts in poison and
bounds-checked mode. No public surface change (137 functions, 55 aliases).
- **Coverage to the surface area (G-4):** the nine private helpers reached only through their
  callers (the pow core's five pieces, `_linalg_mat_scale`, `_linalg_norm2`,
  `_linalg_row_max_col`, `_ganita_mat_new_raw`) have direct, exact rows. Word-boundary coverage
  267/276 → **277/277**, and CI's floor 96 → **100**: the v1.0-freeze coverage criterion is met.
- **Standalone test builds (G-15):** `cyrius.cyml` sets `[build] test_standalone = true`, so
  `cyrius test` compiles each suite with its own includes and a missing one fails the build.
- **A NaN argument comes back quiet from the `_cr` tier and `tanh_fast` (G-17):** the binary64
  `_cr` functions pass their kernel's result through `_gcr_api_quiet`, which sets the quiet bit of
  a signalling NaN and changes nothing else (pow(+1, NaN) = 1 stands; from 1.5.1 for a quiet NaN
  only), and `ganita_f64_tanh_fast`
  quiets its NaN argument. The binary32 forms already quieted (they widen). Bits change only for a
  signalling NaN argument, the same on both targets.
- **`const` vendored constants (G-14):** `scripts/vendor_crmath.py` writes the 57 untyped scalars
  of `src/crmath_data.cyr` as `const`; every `_cr` result is unchanged (a hash over a million
  arguments per function against the `var` file). The 8 tables and the 3 typed
  `_GCR_CR_INVLN2_*: f64` scalars stay `var`s.

**1.3.1** — **the 1.3.0 audit, repaired: 84 findings, each fixed, or fixed in part with the rest
documented** (Known gaps). Toolchain unchanged at 6.7.18. Ten audit lenses and a two-skeptic
verification found 41 confirmed (2 high, 5 medium, 32 low, 2 info) and 43 uncertain (7 medium,
27 low, 9 info), and refuted none; six repair groups, each reviewed independently, made the
repairs. Full report: [`docs/audit/2026-12-07-v1.3.1-audit.md`](../audit/2026-12-07-v1.3.1-audit.md).
**10,605 assertions** (was 9,134), green on x86_64 and aarch64 (qemu), with the same counts in
poison and bounds-checked mode. New public surface, 125 → 137 functions:
- **`ganita_mat_det_into`** (det's bits into a held scratch, 0 bytes a call) and
  **`ganita_mat_singular_values`** (the values-only SVD, any shape).
- **Eight f32 twins**, sinh, cosh, tanh, asin, acos, asinh, acosh and atanh: every f64
  transcendental now has its `ganita_f32_*` twin.
- **`ganita_f64_atan_cr` / `ganita_f32_atan_cr`**, kimiya's correctly rounded atan2 at (x, 1): the
  correctly rounded tier is seventeen functions in both formats.

Fixed, the two high-severity findings first:
- `lu` and `cholesky` never checked their out-param's shape: an undersized `out_lu` / `out_l` was a
  heap overwrite (CWE-787) returned as success, a leftover of 1.2.3's "closed the class". Every matrix
  out-param is now checked before a write, overlapping out-params are refused, null arguments are
  refused in each function's failure shape, `LINALG_EPS` must be finite, ≥ 0 and < 1, and
  `GANITA_MAT_MAX_ELEMS` is a `const`.
- `least_squares` had no rank verdict: a rank-deficient A came back status 0 with a NaN, infinite or
  huge x. It now returns −2, for a design rank-deficient or numerically so at `LINALG_EPS`, before
  writing `out_x`.
- The range ends. The lu family and `gaussian_elim` watch each elimination step, and one that would
  overflow (with every later one) runs in a 2^-64 working scale, so an elimination 1.3.0 did not
  overflow keeps its bits; `gaussian_elim` and `least_squares` watch their back substitution;
  `eigen_sym` scales near DBL_MAX; `det` carries a separate exponent; `qr` and `least_squares` judge a
  column against its own norm and lift a matrix below 2^-900. `pseudo_inv`, `rank` and `condition`
  take a wide A.
- `pow` for |y| > 2^31 with x within 2^-20 of 1 was up to ~710 ulp off; the most seen since,
  sampling against MPFR, is ~0.83 ulp. `hypot` no longer returns +inf for a finite answer just below
  DBL_MAX. `asinh` / `acosh` above 2^26: ~0.98 → about 0.51 ulp (0.500 on the repair's MPFR sample;
  the audit's whole-API differential found 0.5134 for acosh just above 2^26, and 0.5003 for asinh),
  and monotone.
- NaNs. linalg's failure NaN and the NaN an f64 function returns outside its domain are
  0x7FF8000000000000 on every target, 0x7FC00000 through the f32 forms over those functions (fmod
  keeps glibc's 0xFFF8000000000000, 0xFFC00000 in binary32, also on every target). The f32 forms
  over stdlib's sqrt, ln, log2, sin and cos return 0x7FC00000 for a domain error themselves (1.3.1;
  through 1.3.0 the target's default NaN, 0xFFC00000 on x86_64); only f32 arithmetic (the TIER 0
  operators and lerp) keeps IEEE arithmetic's own NaN. math_advanced's and math_f32's functions
  return a NaN argument quieted (f32 `abs` and `neg`, sign-bit operations, aside). The `_cr` tier
  and `tanh_fast` were not swept: `ganita_f64_exp_cr` and `ganita_f64_tanh_fast`, for two, return
  a signalling NaN as it is (1.3.2 quiets them, G-17).
- `ganita_f32_hypot` is correctly rounded (an exact binary32 method), about 2.7× faster than
  1.3.0's and 14× faster than `ganita_f32_hypot_cr`, whose bits it gives; `ganita_f64_hypot_cr` of
  two NaNs gives the same bits on every target; `tanh_fast`'s documented error is a bound (0.95 /
  1.35 / 0.57 ulp), not a sample maximum.

Result bits move only in the classes the CHANGELOG's *Bits* lists, NaN bits among them: almost
always where 1.3.0 overflowed, misrounded or lost accuracy, but not every time (a whole-API
differential against 1.3.0, in the audit report, found the exceptions in Known gaps 1 and 18).
Faster, bit for bit: the factor and solve loops walk row pointers (2.9–5.2× for the O(n³) loops at
40×40, `lu` 4.6–5.0×; about 2× for the held-factor solves at n = 40); `fmod`'s widest gap
4.4 → 0.67 µs; binary32 `cbrt` 2.2×, `trunc` and `clamp` about 4×.

CI, 20 → 28 steps: a real fuzz harness run under `--poison` (roadmap G-1), the suites in poison and
bounds-checked mode, the 22 archived repros, the generated-file checks and `cyrius audit` are gates;
the toolchain install is signature-verified; releases publish `dist/`; a weekly aarch64 workflow runs
the suites under qemu. `dist/ganita.cyr` is 14,526 lines (was 12,451). Word-boundary coverage floor
93 → 96.

**1.3.0** — **toolchain 6.7.5 → 6.7.18, and all eleven open filings closed** (each repro exits 0
against `dist/ganita.cyr`, as does every archived repro back to 1.2.2). **9,134 assertions**
(was 1,249), green on x86_64 and aarch64 (qemu). New public surface, 87 → 125 functions:
- **The correctly rounded tier** ([ADR 0006](../adr/0006-correctly-rounded-tier-is-opt-in.md)).
  - `ganita_f64_*_cr` / `ganita_f32_*_cr` for sixteen functions: exp, expm1, ln, log1p, log2, log10,
    sin, cos, sincos, tan, acos, asin, atan2, hypot, pow, tanh.
  - Vendored by `scripts/vendor_crmath.py` from kimiya 2.0.1, pramana 2.0.1, ushma 2.0.0, impetus 2.0.0,
    sharira 2.1.1 and jantu 2.0.1 tags; asin is ganita's own, from kimiya's acos pieces.
  - 0 mismatches against MPFR on both targets; binary32 proven by an exhaustive midpoint scan.
- **`ganita_f64_fmod` / `ganita_f32_fmod`:** exact, glibc's bits on 1,000,000 pairs.
- **`ganita_f64_tanh_fast` / `ganita_f32_tanh_fast`** ([ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)):
  52–54 ns over GELU's band against tanh's 96–99, and at most 1.35 ulp (an error bound; 1.3448
  attained) against tanh's 2.18 (1.3.1's figures: 1.3.0 quoted sample maxima, 1.33 against 2.09).
  The f32 form is correctly rounded.
- **`ganita_mat_inv_into` and `ganita_mat_inv_scratch_bytes`:** the inverse into caller memory, a
  fourth 1/0 status (ADR 0001 amended).

Fixed:
- `lu_solve` and `cholesky_solve` take no memory (bit-identical, in place allowed).
- `eigen_sym` judges each coupling against its own diagonal (no eigenvalue bit moved on 3,000 random
  matrices; residuals 5.3e-13 → 4.5e-16).
- `qr` / `least_squares` scale past 2^1000 (bit-exact against their controls).
- `pow(-1, |y| > 2^64)` is 1.
- `gaussian_elim` measures A alone.

Decided: special functions are in scope, later. `dist/ganita.cyr` is 12,451 lines (was 5,036).
Word-boundary coverage floor 91 → 93.

**1.2.15** — **toolchain 6.6.18 → 6.7.5** (the W2 stdlib wave, folded back by cyrius 6.7.6). No
source change; `lib/` re-vendored (**113** files, byte-identical to the 6.7.5 snapshot), and
`dist/ganita.cyr` changes only its version header. **1,249 assertions**, unchanged. ganita had no
open filing to carry; the later items are in the [roadmap](roadmap.md)'s *Later* section.

**1.2.14** — **toolchain 6.6.15 → 6.6.18; `dist/` regenerated by the 6.6.18 `cyrius distlib`.**
No source change. `dist/ganita.deps` lists the three leaves the compile-verify fixpoint proves the
bundle needs, `math alloc fmt` (was ten), and `dist/ganita.cyr` opens with a compile-verified
`# Requires` include block, so `include "dist/ganita.cyr"` alone compiles.
`tests/ganita_raw_include.tcyr` checks it, and CI builds it with `--no-deps`. `lib/` re-vendored
(**113** files). **1,249 assertions** (was 1,248).

**1.2.13** — **the one open filing closed:
`2026-10-04-svd-derived-functions-at-the-range-ends`**. Repro 5 → 0. `pseudo_inv` and `condition`
take σ in the SVD's working scale (`_linalg_svd_impl`'s new `out_sh` out-param). A kept σ below
2^-1024 no longer makes NaN entries, and an overflowing σ₁ no longer reads as "singular". Every
result is bit-identical wherever no unscaled σ under- or overflows. **1,248 assertions** (was
1,235). Toolchain unchanged at 6.6.15.

**1.2.12** — **the three 2026-10-03 filings closed: the SVD rewritten, and non-finite input
refused.** Each repro now exits 0 on x86_64 and on aarch64:
- `ganita_mat_svd` is one-sided Jacobi on a column- and row-pivoted QR (Drmač–Veselić, LAPACK
  dgejsv), [ADR 0005](../adr/0005-svd-is-jacobi-on-a-pivoted-qr.md).
  - Square matrices with a zero or repeated row, tiny rotations and the rounding two-cycle all
    decompose.
  - Non-convergence is −3 (was −1, the allocation code), and no finite input is known to reach
    it.
  - 20×20 to 40×40 take 0.36–0.41× 1.2.11's time.
  - Every SVD's bits change.
- Every linalg function that judges a matrix refuses a NaN or infinite entry in its own failure
  shape, and the carriers propagate it ([ADR 0004](../adr/0004-non-finite-input.md)). rank passes
  the SVD's status through, and eigen_sym's allocation failure is −1. cholesky and gaussian_elim
  are listed as 1/0 exceptions (ADR 0001 amended).
- For n ≥ 4, a U column whose column of X is all subnormal is re-orthonormalised. That case
  arises for a σ near DBL_MIN when A's largest entry is near DBL_MAX, and the release's own
  verification found it.

Toolchain **6.6.12 → 6.6.15**, `lib/` re-vendored (**112** files). **1,235 assertions** (was 844).
CI's word-boundary floor rose 89 → 91. One new filing, pre-existing:
`2026-10-04-svd-derived-functions-at-the-range-ends`.

**1.2.11** — **the six 2026-09-30 filings closed, and a tangent.** Fixes, each with its repro
now exiting 0 on x86_64 and on aarch64:
- `ganita_binomial` refuses exactly when C(n, k) > i64_MAX (gcd divide-first). It had been
  refusing everything above `i64_MAX / min(k, n−k)`.
- `ganita_f64_atan2` answers the whole C99 F.10.1.4 table: signed zeros, `(NaN, ±0)`,
  `(±∞, ±∞)`. A NaN argument returns that NaN.
- sinh / tanh / atanh / asinh / acosh / asin go through fdlibm `expm1` / `log1p` forms (and
  asin through `(1−|x|)(1+|x|)`) in the band where 1.2.4–1.2.10 lost up to 1.3e8 ulp. Worst
  found is now 1.6–2.2 ulp; tanh and acosh are not within 2.
- sinh / cosh past exp's overflow use `_gn_exp_half`: 496 → 1.04 ulp.
- `cosh` is even bit for bit.

New: `ganita_f64_tan` (fdlibm `k_tan` on stdlib's `_f64_rem_pio2`, within 1 ulp everywhere
measured), `f64_tan` (55 aliases) and `ganita_f32_tan`, correctly rounded for every f32. **tan
needs stdlib math ≥ cyrius 6.6.9**
([ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md)). Toolchain **6.6.11 → 6.6.12**, `lib/`
re-vendored (**111** files). **844 assertions** (was 597). CI's word-boundary floor rose 88 → 89.

**1.2.10** — **toolchain 6.6.10 → 6.6.11 and `cyrius coverage --min 100`.** CI only:
cyrius 6.6.11's `cyrius coverage` no longer counts an entry point `main`, which nothing
can call, so the figure is 139/139 (was 139/141 against the two `main`s) and the floor
rose 98 → 100 in the same commit as the pin. `lib/` re-vendored (**111** files). No
source or public signature changed. **597 assertions**.

**1.2.9** — **f32 `sin` / `cos` are correct past 2^63.** The 1.2.x guard returned NaN
for |x| ≥ 2^63, written against the old stdlib `f64_sin` that returned its argument
there; cyrius 6.6.9 reduces every finite argument within 1 ulp, so the guard is gone
(`ganita_f32_sin(2^70)` = `0xBF7F88AF`, was NaN). The matrix / linalg headers no longer
name the retired `lib/matrix.cyr` / `lib/linalg.cyr`. Toolchain **6.6.9 → 6.6.10**,
`lib/` re-vendored (**111** files). No public signature changed. **597 assertions**
(was 589).

**1.2.8** — **`pow` is within 1 ulp everywhere.** Both finite paths of `ganita_f64_pow`
were hundreds of ulp out: `exp(y·ln x)` up to 909 ulp (|y·ln x| = 667) and the 1.2.4
squaring path for integral |y| ≤ 1024 up to 772. Every finite case now runs a port of
fdlibm's `e_pow` core (≤ 1 ulp on both 20,000-input sweeps; representable integer
powers exact). Toolchain **6.6.7 → 6.6.9**, `lib/` re-vendored (**111** files). No public
signature changed. **531 assertions** (was 521). *1.3.1 addendum: not everywhere.* For |y| > 2^31
with x within 2^-20 of 1 the port's ivln2_h·(x − 1) rounded, and pow was up to ~710 ulp off
there, sometimes +inf for a finite answer, where neither sweep had sampled; 1.3.1 made that
product exact, and the most seen since is ~0.83 ulp (sampled).

**1.2.7** — **`pow` follows the C99 Annex F table.** `ganita_f64_pow` (and the
`f64_pow` / `ganita_f32_pow` names over it) returned NaN for every infinite base or
exponent that missed the integral fast path, and for `pow(1, NaN)` / `pow(±1, ±inf)`;
a zero base lost its sign. The whole special-value table is now answered before the
`exp(y·ln x)` path. Found by the cyrius 6.6.8 audit. Toolchain **6.6.4 → 6.6.7**, `lib/`
re-vendored (**111** files). No public signature changed. **521 assertions** (was 491).

**1.2.6** — **a correctly rounded cube root, and the backlog closed.** Both open
filings closed, no public signature changed. **`ganita_f64_cbrt`** (filed by
tanmatra for its Rust → Cyrius port) is correctly rounded for every f64, subnormals
included. The exponent is split exactly, a line plus two Halley steps gets within
1.17 ulp, and the rounding is decided by an exact 26-bit-limb comparison of
`(2Y±1)³` against the input — so the approximation decides only the speed. The
filing's repro went 2 → 0 failing groups, and an exact oracle agreed on 5.8M inputs.
**`ganita_f32_cbrt`** now widens onto it and is correctly rounded for every f32, checked
exhaustively over all 2^31 positive inputs; the pow form it replaced was one ulp out on
exactly 13 of them. The **performance backlog**: `mat_inv` takes one scratch column
and substitutes from the pivot row (**1.18×**, 8n² fewer bytes), `qr` transposes Q
in place (116,176 → 960 bytes at 120²), `pseudo_inv` forms no transposes (−27%
bytes) — all bit-identical to 1.2.5 — and `GANITA_MAT_MAX_ELEMS` is **settled as a
policy limit** by [ADR 0002](../adr/0002-element-cap-is-policy.md). Toolchain
**6.6.2 → 6.6.4**. 491 assertions (was 433).

**1.2.5** — toolchain. Cyrius pin 6.6.0 → **6.6.2**, `lib/` re-vendored (109 → **110**
files, `boxed.cyr` is new). No `src/` change, no behavioural change.

**1.2.4** — **the P(-1) backlog, repaired.** Four of the five 1.2.3 filings
closed, plus five of six items in the fifth. **`LINALG_EPS` is a RELATIVE factor**
now, so singularity verdicts no longer depend on the caller's units — a 2×2
identity scaled by 1e-20 read *singular / null / cond −1.0* from `det`/`inv`/
`condition` while `rank` said full rank, i.e. the library contradicted itself.
**SVD is one-sided Jacobi** and never forms AᵀA: on `[[1,1],[1,1+e]]` the
invariant σ₁σ₂ = |det| was *exactly 0* at e=1e-9 and is now 1.000000. **`pow` on
an integral exponent is exact** (`pow(7,2)` was 48.999… and floored to 48).
`hypot` scales before squaring; `acos` uses the half-angle form; sinh/tanh/atanh
get small-|x| series; f32 min/max are IEEE minNum/maxNum and the tier finally
ships `lt`/`le`/`gt`/`ge`. Measured: **mat_mul 3.34×**, rank 1.61×. 433
assertions (was 322).

**1.2.3** — **P(-1) hardening sweep.** Seven audit lenses over `src/`, each
adversarially verified, every finding reproduced by a program that was built and
run: **90 confirmed**, 0 refuted. The profile was uniform — *a function derives
its loop bounds from one argument and never looks at the others* — and it
produced out-of-bounds reads and writes across roughly twenty functions, all on
matrices `ganita_mat_new` had accepted. Closed the class. Also: `mat_eq`
reported NaN as **equal**, and it is the suite's own oracle; `cholesky` accepted
semi-definite input and then produced NaN through `cholesky_solve` while
reporting success; `asinh` was wrong in **sign** for large negative x; `binomial`
wrapped i64 from n=62 and could loop for 560 years; `f32_sin`/`_cos` returned
their argument above 2^63. `eigen_sym` is now **O(n³), was O(n⁴)** — 6.5× at
n=200 with bit-identical eigenvalues. One failure vocabulary
([ADR 0001](../adr/0001-failure-vocabulary.md)); `eigen_sym`'s non-convergence
code moved -1 → -3. 322 assertions (was 260). Full report:
[`docs/audit/2026-09-07-v1.2.3-audit.md`](../audit/2026-09-07-v1.2.3-audit.md).

**1.2.2** — the two open filings, closed. **`ganita_mat_least_squares` no longer
forms an `m × m` Q**: it reached the solution through `ganita_mat_qr`, whose
contract is an explicit square Q, so an ordinary `5793 × 3` design (0.05% of the
element cap) asked for a 33,558,849-element Q just *over* it — `mat_new` returned
0, nothing checked it, and qr stored through the null. **High severity: a null
write reachable from a public API with in-contract arguments.** The reflectors are
now applied to `b` in the same sweep that reduces A to R, which *is* `Q^T·b`, so
peak memory is O(m·n) and the ≈5792 ceiling is gone rather than reported. Every
internal allocation across `matrix.cyr` + `linalg.cyr` is now checked (20 fns),
each reporting in its own vocabulary — **NaN for `det` and `condition`**, whose
`0.0` and `-1.0` are real answers about the matrix. The `fmt_float` filing closed
with no ganita change: cyrius fixed it at 6.5.30 and 1.2.1's re-vendor brought it
in. 260 assertions (was 243).

**1.2.1** — toolchain. Cyrius pin 6.5.36 → **6.6.0**, `lib/` re-vendored to an
exact match (108 → **109** files, `hashseed.cyr` is new), `dist/` regenerated at
1.2.1. **No `src/` change, no behavioural change** — the same 243 assertions,
green on 6.6.0. One repair the bump forced: 6.6.0 applies the docs check across
the whole audit scope (`src` **and** `tests`), so `cyrius audit` went from green
to `15 undocumented public fns`, all test-harness helpers. The rule is
positional — the doc comment must sit on the line *immediately* above `fn`, so a
section banner documents only the first fn beneath it. All 15 now carry their
own line and audit exits 0 again.

**1.2.0** — the f32 arithmetic tier (`ganita_f32_add` / `_sub` / `_mul` / `_div`) in
native single precision, `ganita_f32_lerp` de-widened onto it, and every public fn
documented so `cyrius audit` exits 0. Toolchain pin 6.5.29 → **6.5.36**. 243 assertions
(was 227).

**1.1.4** — `ganita_f64_pow`'s domain. It was `exp(y·ln base)` and nothing
else, so every base ≤ 0 returned NaN: `pow(0,2)` and `pow(-2,3)` are ordinary
defined operations and both came back NaN silently. Zero, negative-with-integral
-exponent, and `x^0` are now handled ahead of the exp/ln path; a non-integral
exponent on a negative base stays NaN because that is correct. 227 assertions.

**1.1.3** — `linalg.cyr` gets a test suite. It was the largest untested surface
in the repo at **2/26** — every decomposition and solver shipped unverified —
and is now **26/26** with 90 new assertions. Repo coverage 37% → **80%**.
Found and filed, not fixed: `fmt_float` drops the carry when a fraction rounds
up to 1.0, so a correct near-integer result prints as if it were wrong.

**1.1.2** — the f32 tier gets a test suite, and it found two bugs.
`math_f32.cyr` was **0/23 referenced** — `tests/ganita.tcyr` never even included
it. Now 23/23, with 95 new assertions; overall coverage 16% → **37%**, 7/7 files
referenced. Fixed: `ganita_f32_cbrt(0)` returned NaN (zero reached `pow`, and
`ln(0)` is `-inf`). Found and filed, not fixed: `ganita_f64_pow` is NaN for a
zero or negative base.

**1.1.1** — toolchain + CI. Cyrius pin `6.5.23` → `6.5.28`, `lib/` re-synced to
an exact match, `dist/` regenerated. No behavioural change: the only `src/`
edits are whitespace and one reworded comment. CI went from 4 steps to a full
gate, including three distribution checks.

Before that: **1.1.0** (2026-08-17) added the **f32 scalar tier** — 23
`ganita_f32_*` helpers across all three tiers, so f32 consumers (the *ranga*
image-processing port) stop paying a widen-op-narrow round trip. The correctness
story there is the ordering key (`_f32_key` through 1.3.0; each comparator, min, max and
clamp builds it inline since 1.3.1): IEEE-754 is sign-magnitude, so raw bit patterns order
correctly only among non-negatives — and pixel data *is* non-negative, which is
exactly why a naive min/max passes every plausible test and breaks the first time
a consumer subtracts. 1.0.4 added the `ganita_mat_new` CWE-190 overflow guard;
1.0.3 an inverse-trig aarch64 guard; 1.0.2 `f64_tanh` saturation; 1.0.0 the
initial carve out of cyrius stdlib (2026-06-10, cyrius v6.1.26).

## Toolchain

- **Cyrius pin**: `6.8.8` (`cyrius.cyml [package].cyrius`, since 1.6.1; 6.8.6 at 1.6.0, 6.8.3 at 1.5.3, 6.8.0 at 1.5.2,
  6.7.21 at 1.5.1, 6.7.18 from 1.3.0). `cyrius version` reports `manifest-pin: 6.8.8` with no drift line. At 1.6.1
  `cyrius lib sync --full --relock` copied all 129 files of the 6.8.8 snapshot (43 changed against 6.8.6, none new); no
  library change was needed. At 1.6.0 `cyrius lib
  sync --full --relock` copied all 129 files of the 6.8.6 snapshot (60 changed against 6.8.3; `sbi.cyr`,
  `thread_chan.cyr` and `utf16.cyr` new), which equals the signed release tarball's `lib/`, as does every binary the two
  share; no library change was needed. At 1.5.3 `cyrius
  lib sync --full --relock` copied all 126 files of the 6.8.3 snapshot (87 changed against 6.8.0, 1 new,
  `syscalls_riscv64_linux.cyr`), which equals the 6.8.3 tag and the published tarball; no library change was
  needed. At 1.5.2 `cyrius lib sync
  --full --relock` copied all 125 files of the 6.8.0 snapshot, whose `SOURCE_COMMIT` records it matches
  the tag (77 changed against 6.7.21, 9 new); no library change was needed. At 1.5.1 `cyrius lib sync
  --full --relock` copied all 116 files of the 6.7.21 snapshot, whose `SOURCE_COMMIT` records it
  matches the tag (74 changed against 6.7.18; `alloc_scope.cyr`, `heap.cyr` and `sort.cyr` new); the
  bump needed no source change. At 1.3.0 `cyrius lib sync --full --relock` copied all 113 files of the 6.7.18 snapshot (86 changed
  against 6.7.5, none added or removed), and the local install matched the published tarball in
  `lib/` and `cycc`. At 1.2.15 `cyrius lib sync --full --relock` copied all 113 files of the 6.7.5
  snapshot, whose `SOURCE_COMMIT` records it was written from the 6.7.5 tag; the bump needed no
  source change. At 1.2.14 `cyrius lib sync --relock --full` copied all 113 files of the 6.6.18
  snapshot (25 changed against 6.6.15; `poison.cyr` is new, included by `alloc.cyr`). At 1.2.12:
  `cyrius lib sync --full` re-copied all 112 files from the 6.6.15 snapshot: 16 changed against
  6.6.12, and `tls_hostid.cyr` is new. The published tarball was the source. On 2026-10-03 the local
  `~/.cyrius/versions/6.6.15` was an in-flight build reporting the same version string, with a
  different `cycc` and 6 different `lib/` files. By 2026-10-04 its `cycc` and `lib/` matched the
  tarball. Every 1.2.12 gate ran from the tarball in an isolated `CYRIUS_HOME` (below).
- **`f64_le` / `f64_ge` / `f64_trunc` are compiler builtins from cyrius 6.6.13**, no longer
  `lib/math.cyr` functions. NaN still gives 0 for the two comparisons. ganita's `f64_le` /
  `f64_ge` calls (nine when this was written, eleven at 1.3.1) compile to them, and the switch
  changed no test bit; on an older stdlib they come from `math.cyr` as before. From 1.3.1
  `ganita_f32_trunc` is one `f64_trunc`. `_f64_rem_pio2` (tan) is byte-identical at 6.6.15, and
  still a plain (non-`private`) `fn` at 6.8.8.
- ⚠ **ganita now calls one stdlib-private symbol** (1.2.11): `_f64_rem_pio2`, from
  `ganita_f64_tan` (and so `f64_tan` and `ganita_f32_tan`). It exists in stdlib math from
  cyrius **6.6.9** on. On 6.6.0–6.6.8 the bundle still builds and every other function
  is bit-identical. x86_64 builds print `warning: undefined function '_f64_rem_pio2'`,
  and calling tan there is a compile-time error. A future pin that renames the symbol
  breaks the build at compile time. [ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md).
  That holds for a 1.2.x bundle only: from 1.3.0 the bundle needs **cyrius 6.7.8 or later**,
  because 6.7.7 rejects the vendored kernels' typed `f64` arrays (`cannot subscript 'buf'`).
  Rechecked for 1.6.0 with the tracked compilers and `lib/` of the cyrius tags 6.7.7, 6.7.8, 6.7.15,
  6.7.18, 6.7.21, 6.7.24, 6.8.0 and 6.8.3 to 6.8.5: 6.7.7 fails, and from 6.7.8 on the bundle compiles alone without a
  warning and the suites give the same results, but for two rows that test the compiler's own float
  typing (the f32 widening, 6.7.23; `y + 1.0` on an unannotated f64 binding, right at 6.7.18 and
  wrong at 6.7.15). For 1.6.1 the bundle, `tests/crmath_wide.tcyr` and example 08 were built with the compilers and
  `lib/` of the tags 6.7.8, 6.7.15, 6.7.22, 6.7.24, 6.8.0, 6.8.3 and 6.8.6: no warning, and every row passes but the
  f32 widening's before 6.7.23.
- **`lib/` matches the pin exactly**: 129 files, 0 differ (6.8.8). Verify by comparing
  the trees against `~/.cyrius/versions/<pin>/lib`, not by trusting
  `cyrius lib sync --full`'s exit code.
- **The `f64_exp(±inf) = NaN` defect ganita filed was fixed upstream at 6.6.1.**
  ganita's guards in `sinh`/`cosh` and the f32 `exp`/`exp2` stay: they cost a
  compare, and the 1.2.x bundles are also consumed under older stdlib pins (everything
  but tan still works there; from 1.3.0 the bundle needs 6.7.8, see the private-symbol note
  above).
- ⚠ **6.6.0 audits docs in `tests/` too.** The docs check used to reach only
  `src/`; at 6.6.0 it covers the whole audit scope, which the tool prints as
  `scope: src tests`. The pin bump alone therefore turns a green `cyrius audit`
  red on any repo whose harness helpers are undocumented — 15 of them here. The
  rule is **positional**: the comment must be the line immediately above `fn`, so
  a `# --- section banner ---` documents only the first fn under it. Through 1.3.0
  `ci.yml` did not run `cyrius audit`, so this surfaced locally, not in CI; from 1.3.1
  it is CI's last step, and the 1.3.1 merge needed seven new test helpers documented
  before it passed.
- ✅ **The 1.1.4 CI blocker is retired.** The pin is published, so the install step
  resolves. The paragraph below is kept as the record of what 1.1.4 shipped into.
- ⛔ **(1.1.4, historical) 6.5.29 was not published as a GitHub release.** CI hands the pin to
  `scripts/install.sh`, which downloads
  `cyrius-<pin>-x86_64-linux.tar.gz`; that asset 404s today, so **CI fails at
  the install step until the release ships**. 1.1.4 was verified against the
  locally installed 6.5.29. Re-verify against the tarball when it lands — a
  local install and a release can differ, which is exactly what bit bayan 1.4.2.
- **`lib/` grew 98 → 108 files** at 1.1.1's 6.5.28 bump (`unicode/`, 7 files,
  plus the macOS `async`/`thread` variants), **108 → 109** at 1.2.1's 6.6.0
  bump (`hashseed.cyr`) and **109 → 110** at 1.2.5's 6.6.2 bump (`boxed.cyr`). None is in `[deps].stdlib`; they ride along because
  `--full` vendors the whole snapshot.
- ⚠ **Verify against the RELEASE TARBALL, not `~/.cyrius`.** A machine that also
  develops cyrius can hold an in-flight build reporting the same version string;
  artifacts generated with it are not reproducible on CI. (From 1.3.1 CI installs
  through `scripts/install-cyrius.sh`, which checks the release's signature first; see
  CI.) Install the release into an isolated `CYRIUS_HOME` and put its `bin` on `PATH`:

  ```sh
  curl -sfLO https://github.com/MacCracken/cyrius/releases/download/<pin>/cyrius-<pin>-x86_64-linux.tar.gz
  tar xzf cyrius-<pin>-x86_64-linux.tar.gz
  H=/tmp/cy<pin>; mkdir -p "$H/versions/<pin>"
  cp -R cyrius-<pin>-x86_64-linux/bin cyrius-<pin>-x86_64-linux/lib "$H/versions/<pin>/"
  ln -sfn "$H/versions/<pin>/bin" "$H/bin"; ln -sfn "$H/versions/<pin>/lib" "$H/lib"
  CYRIUS_HOME=$H PATH="$H/bin:$PATH" cyrius distlib --all --check
  ```

## Source

Linear-algebra & advanced-math modules carved from cyrius stdlib, public
functions prefixed `ganita_`. Regenerated from the tree 2026-12-29 (1.6.0):

**Allocation-failure contract (1.2.2).** Every internal `ganita_mat_new` / `alloc`
is checked, and each function reports in its own return vocabulary: **null** for
the matrix- and array-returning fns, **-1** for the status ones (`eigen_sym` included
since 1.2.12, when its `-2` was corrected to match its doc and ADR 0001), and **NaN** for
`det` and `condition` — `0.0` and `-1.0` are answers those two already give about
the *matrix* and must not be overloaded to mean the run failed. Failures are
reachable with legal inputs whenever the result or a working factor is larger than
the operands: `mat_mul` of an N × 1 by a 1 × N is 2N elements of input for an N²
result (refused past the cap, but about 200 MB at N = 5000). Each linalg function that
takes working memory documents its bytes per call (1.3.1), which the bump heap never gets back,
and has an `_into` form that works in a held scratch instead: `inv_into` (1.3.0), `det_into`
(1.3.1), and from 1.5.0 `eigen_sym_into`, `svd_into`, `singular_values_into`, `rank_into`,
`condition_into`, `pseudo_inv_into`, `qr_into` and `least_squares_into`, with `mul_into` for
`mat_mul`; each family's `_scratch_bytes` function gives the size.

**Out-params (1.3.1).** A matrix out-param carries its `{rows, cols}` header, and
every function that writes one checks it against the shape it needs before writing
(through 1.3.0 `lu` and `cholesky` did not). A flat array — `out_piv`, `b`, `out_x`,
`out_vals`, `out_sigma`, every `_into` form's scratch, the `data` of `from` /
`set_row` / `set_col`, `dot`'s arrays — carries no length: the caller guarantees the
length its doc states. Out-params must not overlap one another or a scratch, and every
function that takes two refuses an overlap it can see. The documented in-place forms
are the exception: `lu`'s `out_lu`, `cholesky`'s `out_l` (it zeroed A first through
1.3.0), `inv_into`'s `out`, `qr`'s `out_q` or `out_r`, `eigen_sym`'s `out_vecs` and
`svd`'s `out_u` (or `out_vt` for a square A) may be the input matrix itself, and the
`out_x` of `lu_solve`, `cholesky_solve` and `least_squares` may be `b`. Null arguments
are refused in each function's failure shape; `ganita_mat_rows` / `_cols` and
`ganita_mat_get` / `_set` stay unchecked by design (SECURITY.md).

**Thread safety (1.3.1, SECURITY.md).** ganita takes no locks and starts no threads,
and its functions are reentrant — each call works on its own arguments and its own
allocations (the stdlib allocator serialises `alloc` itself) — with three caveats a
multi-threaded caller owns. `LINALG_EPS` is one process-wide variable, read without
synchronisation by every call that uses it: set it once, before any thread that
decomposes starts (a thread that saves, changes and restores it changes other threads'
verdicts in between). A scratch buffer or an out-param belongs to one call at a time
(two threads sharing an `inv_into` scratch get wrong answers with a success status).
Matrices are not internally locked. The one hidden mutable state is the vendored
hypot_cr counter (Known gaps).


| Module | Lines | Public fns | Canonical prefix |
|--------|-------|-----------|------------------|
| `src/linalg.cyr`        | 5206 | 43 | `ganita_mat_*` (extends matrix) |
| `src/matrix.cyr`        | 512 | 15 | `ganita_mat_*` |
| `src/math_advanced.cyr` | 1695 | 16 | `ganita_f64_*` / `ganita_fibonacci` / `ganita_binomial` |
| `src/math_f32.cyr`      | 629 | 41 | `ganita_f32_*` |
| `src/exact_sum.cyr`     | 382 | 19 | `ganita_sum32_*` / `ganita_sum_products_*` / `ganita_sum64_*` |
| `src/crmath_data.cyr`   | 1928 | 0 | generated tables (`_GCR_*`), `scripts/vendor_crmath.py` |
| `src/crmath.cyr`        | 4445 | 0 | 139 vendored kernels (`_gcr_*`), `scripts/vendor_crmath.py` |
| `src/crmath_api.cyr`    | 799 | 36 | `ganita_f64_*_cr` / `ganita_f32_*_cr` / `*_tanh_fast` |
| `src/crmath_wide.cyr`   | 383 | 21 | `ganita_f64_two_*`, `_sum3_cr`, `_sum2_odd` / `ganita_td_*` / `ganita_f64_*_dd`, `*_td` |

- `src/_compat.cyr` — 55 back-compat aliases (legacy names → `ganita_*`, plus
  `f64_cbrt`, added with its function at 1.2.6 as tanmatra's filing asked, and
  `f64_tan`, likewise at 1.2.11 for abaco). 191 public fns + 55 aliases = the tool's 246.
- **The correctly rounded tier (1.3.0)** is generated, not edited. `python3 -I -B
  scripts/vendor_crmath.py . --check` first checks `src/crmath_data.cyr` and `src/crmath.cyr`
  against the sha256 record the script keeps (1.3.1), so a hand edit fails everywhere; where the
  siblings are checked out it then re-derives both from their git tags and exits 1 on any
  difference (without them, as on CI, it says the tags were not re-read). `scripts/oracle/` holds
  its MPFR checks: `mpfr_ref.py` (MPFR through ctypes; run alone, its self-checks),
  `cr_verify.py` (the sweep, `--tamper` self-test; from 1.3.1 it fails a function whose
  accurate path is never reached), `gen_crmath_tests.py` (writes `tests/crmath.tcyr`; `--check`
  compares all but the header's MPFR version), and the binary32 midpoint scan
  `f32_midpoints.*`. All need only Python and libmpfr, and from 1.3.1 CI runs `mpfr_ref.py` and
  both `--check`s. Seventeen functions in both formats (34 names) since 1.3.1, when atan joined
  as kimiya's atan2 at (x, 1); the binary32 `tanh_cr` is now `ganita_f64_tanh_fast` narrowed
  (the same bits as before at all 2^32 arguments, about twice as fast).
- **math_advanced's private kernels (1.2.11):** `_gn_expm1` / `_gn_log1p` (fdlibm
  `s_expm1.c` / `s_log1p.c`) carry the hyperbolic family's former cancellation band,
  `_gn_exp_half` is e^a/2 past exp's overflow (FreeBSD `k_exp.c`'s scaling, k = 2043),
  `_gn_k_tan` is fdlibm's `__kernel_tan`, and `_gn_gcd` is binomial's divide-first step.
  1.3.1 adds hypot's rare path, `_gn_hypot_top` with `_gn_grow`: a double-double recompute
  whose overflow is decided exactly over a Grow-Expansion. All are plain f64 arithmetic:
  bit-identical across targets.
- **No private name in stdlib's prefixes (1.3.1).** math_advanced's 13 `_f64_*` / `_F64_*`
  names are `_gn_*` / `_GN_*` (`_gn_is_inf`, `_gn_is_nan_pat`, `_gn_cbrt_cmp`, `_gn_cbrt_bisect`,
  `_GN_TINY`, …), `_f64_is_int` and `_f64_int_is_odd` are inlined away, and math_f32's
  `_f32_key`, `_f32_is_nan` and `_f32_cmp_key` are inlined into the comparators, min, max and
  clamp. math_f32's privates are now `_gn_f32_*` / `_GN_F32_*`: hypot's exact binary32 rounding
  (`_gn_f32_submid`, `_gn_f32_hypot_tie`) and cbrt's exact product (`_gn_f32_two_prod_lo`), each
  called by name from the tests. Every private constant of ganita's own modules is a `const`
  (math_advanced's 71, seven of them copies of the stdlib `F64_*` values it used), and so is
  `GANITA_MAT_MAX_ELEMS`; `LINALG_EPS` is the one writable global. The vendored `src/crmath*.cyr`
  keep their generated names; from 1.3.2 the generator writes `src/crmath_data.cyr`'s 57 untyped
  scalars as `const`, and the 8 tables, the 3 typed `_GCR_CR_INVLN2_*: f64` scalars and impetus's
  slow-path counter stay `var`s (a const has no storage and takes no type annotation).
- **exact_sum's private helpers (1.6.0)**, each called by name from the tests: a carry through one word and the
  addition of 128 bits at any place, `_gsum_carry` and `_gsum_put`; the comparison from the highest word down,
  `_gsum_cmp`, which copies nothing (a struct copied through a pointer is no copy on cyrius 6.7.8); the one rounding,
  `_gsum_round`, on the magnitude's words as `_gsum_mag` gives them, with `_gsum_top_bit`, `_gsum_f32` and
  `_gsum_f64`; the numbers' digits, `_gsum_put32`, `_gsum_put_product`, `_gsum_put64` and `_gsum_cmp32`;
  `_gsum_cmp_special` for an infinity or a NaN; and `_gsum_zero`.
- **crmath_wide's private helpers (1.6.1)**, each called by name from the tests: `_gcr_wide_nan`, the NaN for what has no
  value; `_gcr_wide_sum3_far`, a sum of three whose partial sum is no number; `_gcr_wide_scale`, a power of two as two
  factors; `_gcr_wide_exp_special`, the ends of the exponential; and `_gcr_wide_sc` with `_gcr_wide_sc_none`, the angles
  that have to be reduced and those that have no sine.
- **linalg's private SVD helpers (1.2.12):**
  - the pivoted Householder QR: `_linalg_svd_house`, `_reflect`, `_qrcp`, `_apply_q`, `_rt`;
  - the Jacobi: `_linalg_svd_sweep`, `_rot`, `_cf`;
  - pairwise sums: `_linalg_svd_ssq`, `_dot`, `_nrm`;
  - exact power-of-two scaling, with ldexp's single rounding: `_linalg_svd_pow2`, `_expo`,
    `_ldexp`;
  - V completion for n ≤ 3: `_linalg_svd_complete`, `_cross`, `_unit`;
  - U re-orthonormalisation for n ≥ 4: `_linalg_svd_reorth`.

  `_linalg_all_finite` and `_linalg_tol_ok` are the non-finite predicates. All of it is plain f64
  arithmetic, bit-identical across targets.
- **linalg's private helpers of 1.4.0 – 1.5.2**, each called by name from the tests: the watched
  pass `_linalg_tri_pass`, its row `_linalg_tri_row`, its scaling `_linalg_tri_shift`, its product
  across levels `_linalg_tri_prod` (1.5.2), its level lookup `_linalg_tri_level` and its unscale
  `_linalg_tri_unscale`; the solvers' hand-offs to it
  `_linalg_lu_solve_watch`, `_linalg_chol_solve_watch`, `_linalg_inv_watch`; the inverse's lift
  `_linalg_inv_lift`; and eigen_sym with its rotation budget, `_linalg_eigen_sym`.
- **linalg's private helpers of 1.3.1**, each called by name from the tests:
  - the contract checks: `_linalg_eps_ok` (LINALG_EPS's range, a bit-pattern test that needs no
    NaN comparison) and `_linalg_overlap`;
  - the one LU elimination behind lu, det, det_into, inv and inv_into, `_linalg_lu_core`, with its
    overflow watch `_linalg_elim_peek`, `_linalg_lu_down` and `_linalg_ceil_log2`, the zero-pivot
    re-test after a move `_linalg_diag_zero`, and det's separate exponent, `_linalg_det_lu`, ending
    in `_linalg_det_last` (the last product, the only rounding);
  - a moved factor's inverse, checked and re-solved per column: `_linalg_inv_moved`,
    `_linalg_inv_col`;
  - gaussian_elim's working scale: `_linalg_ge_scale`, `_linalg_ge_unscale`;
  - the one Householder step qr and least_squares share, `_linalg_house_step`;
  - x·2^e rounded once for any x and e, `_linalg_ldexp_any` (the watched pass's scaling and
    unscale). least_squares' per-move scales, `_linalg_ls_level`, are gone from 1.4.1: its
    substitution runs through the watched pass.

  matrix.cyr adds `_ganita_mat_fmt_entry` and `_ganita_mat_put` (print's entry format), and from 1.5.3
  `_ganita_mat_write` (its writes: all of the bytes, or the errno).
- **Pointer walks (1.3.1).** Besides `_ganita_mat_mul_into` (matrix.cyr), which
  `ganita_mat_mul` and `ganita_mat_pseudo_inv` go through (transposed for a tall or square A,
  plain for a wide one), two groups of loops stride by raw pointer:
  - the whole-matrix walks: mat_new's fill, from, add, sub, scale, transpose, copy, neg,
    submatrix, max_norm, is_symmetric;
  - the factor and solve loops: `_linalg_lu_core`, `_linalg_inv_solve`, lu_solve, cholesky,
    cholesky_solve, gaussian_elim, `_linalg_house_step` with qr's Q update and transpose, and
    eigen_sym's rotation, pivot search, repair and phase-2 scan.

  Each does the same f64 operations on the same words in the same order as its get/set form
  (checked differentially against the accessor code, and pinned by hash guards in the suite). The
  accessors remain for setup, the cold range paths and the O(n²) passes beside an O(n³) one.
  This reverses 1.2.4's "confined to that one loop": its premise, that the multiply was the only
  O(n³) loop, was false. See POINTER POLICY in `src/matrix.cyr` and
  [ADR 0008](../adr/0008-hot-loops-walk-pointers.md).
- Single-pass order: matrix → linalg → math_advanced → math_f32 → exact_sum → crmath_data → crmath →
  crmath_api → crmath_wide → `_compat` last, since its aliases reference every `ganita_*` symbol.
- `dist/ganita.cyr` — regenerated via `cyrius distlib` at 1.6.2 on 6.8.8 (16,209 lines; 16,135 at 1.6.1, 15,749 at 1.6.0, 15,379 at 1.5.3, 15,344 at 1.5.2, 15,300 at
  1.5.1, 14,526 at 1.3.1, 12,451 at 1.3.0, 5,036 from 1.2.13 to 1.2.15). Raw-includable: `include "dist/ganita.cyr"`
  alone compiles (`tests/ganita_raw_include.tcyr`, built `--no-deps` in CI). This is the artifact
  folded into `cyrius/lib/ganita.cyr`, and from 1.3.1 a release asset. Regeneration is idempotent.
- `dist/ganita.deps` — 3 stdlib leaves, `alloc fmt math` (the same three since 1.2.14, `math`
  listed last from 1.3.1): exactly what distlib's compile-verify fixpoint (cyrius 6.6.18 on) proves
  the bundle needs (10 through 1.2.13). Verified sufficient by `scripts/consumer-check.sh`.

## Tests

- `tests/ganita.tcyr` — matrix dims + identity + **CWE-190 dimension guard** +
  binomial/fibonacci + `f64_tanh` saturation + alias parity + **the full f32
  tier** (1.1.2) + **the full linalg surface** (1.1.3) + **the least-squares
  regression and the allocation-failure contract** (1.2.2) + **the shape/range
  preconditions, NaN-fails-closed, and the math domain fixes** (1.2.3) + **relative
  tolerances, one-sided Jacobi SVD, transcendental accuracy, f32 NaN/inf and
  comparators** (1.2.4) + **the correctly rounded cube root, the element-cap policy
  pins, and the backlog's bit-identity and bytes-per-call checks** (1.2.6) + **pow
  within 1 ulp and the C99 special values** (1.2.7–1.2.8) + **every alias against its
  twin** (1.2.8) + **f32 sin/cos past 2^63** (1.2.9) + **the 1.2.11 groups: binomial up to
  i64_MAX (a Pascal sweep of every n ≤ 70), atan2's whole C99 table, the cancellation
  band, the overflow band, and tan in f64 and f32** (37 + 65 + 58 + 13 + 73 assertions) +
  **the 1.2.12 groups: non-finite input in the SVD family and the rest of linalg, the SVD against
  exact σ, and its building blocks called directly** (19 + 87 + 225 + 60 assertions) + **the 1.3.0
  groups: pow(−1, huge), gaussian_elim's scale, the scratch-free solvers and inv_into,
  eigen_sym's relative stop, qr near DBL_MAX, fmod, tanh_fast, and the new linalg helpers called
  directly, and the asin_cr building blocks** + **the 1.3.1 groups: linalg's out-param, null,
  LINALG_EPS and overlap contracts, the in-place pins, the range and overflow watches, det's
  exponent, eigen_sym near DBL_MAX, qr's column-relative skip and subnormal lift, the wide inputs,
  singular_values, the exact failure NaNs, pinned-hash guards over the pointer walks and the new
  helpers called directly; the f64 NaN conventions, the pow band, hypot just below DBL_MAX,
  asinh/acosh across 2^26 and fmod's paths; the f32 tier's hypot, cbrt, trunc, NaN quieting,
  comparators, clamp, lerp and eight twins; hypot_cr's NaN pairs, the typed boundary, f32 tanh_cr
  on tanh_fast and atan_cr** (351 + 99 + 148 + 36 assertions), then the f32 tier's created NaNs
  (17) and the repros of the second review of the range code (83) + **the 1.3.2 groups: the nine
  helpers reached only through callers, called directly, and NaN arguments quieted by the `_cr`
  tier and tanh_fast** (30 + 48 assertions) + **the 1.4.0 groups: lu_solve, cholesky_solve and the
  unmoved inverse watched for overflow, qr's minimal shift and exact triangular R, and the watched
  passes' helpers called directly** (16 + 7 + 26 assertions) + **the 1.4.1 group: per-row levels,
  the inverse's lift, eigen_sym's -1 and -3** (33 assertions) + **the 1.5.0 group: every `_into`
  form and size function** (65 assertions) + **the 1.5.1 group: pow_cr at a signalling NaN** (27
  assertions) + **the 1.5.2 groups: a watched product whose two orders both fail, and a level for
  every row** (20 + 10 assertions) + **the 1.5.3 group: ganita_mat_print's answer when a write fails**
  (17 assertions on Linux, where a pipe with a known number of bytes left and a signal handler show
  that nothing follows the failed write and that an interrupted one is completed; 6 on macOS, 2 on
  Windows) + **the 1.6.0 groups: is_symmetric as a bool, and the exact running sums** (3 + 82
  assertions; hypot_cr's group has 9 more). **2,508 assertions** on Linux, 2,493 on Windows; macOS, 11 fewer than
  Linux at 1.5.3, was not run. From 1.3.2
  `cyrius test` compiles every suite standalone (`[build] test_standalone = true`), with its own includes alone.
- `tests/crmath.tcyr` (1.3.0) — generated by `scripts/oracle/gen_crmath_tests.py`. It holds 3,653
  rows by the generator's count (3,379 at 1.3.0): MPFR's results for every `_cr` function in
  both formats, every binary64 row also through its accurate-path hook, the binary32 midpoints,
  71 tie-break helper signs, and typed and untyped calls of every `_cr` function. 1.3.1 adds
  atan; rows at which the fast path's rounding test fails, which reach every fallback site (each
  of the 36 site mutants fails the suite); 33 rows of tanh_fast's own bits, each checked against
  its documented bound; and hypot's NaN pairs bit for bit (12 rows). It carries its own includes
  and builds with `--no-deps` (CI does so from 1.3.1). **8,493 assertions** (8,488 to 1.5.3, 7,751 at 1.3.0). Its static
  data is 130,768 of the 131,072 bytes past which `cyrius test` warns: about 18 more one-argument
  rows fit. `tests/crmath.bcyr` times the tier.
- `tests/crmath_wide.tcyr` (1.6.1) — the steps with two and three f64s, held to their comments: sums, products, quotients
  and roots measured exactly in a `GanitaSum64` (2,000 draws each), 136 rows of ln, log2, exp, expm1, sine and cosine
  against MPFR in four f64s and 24 normal numbers (written by `wide_verify.py --rows`), the special values, second
  parts that are none, an infinity or a NaN in every place of every step, every guard with what the kernel does without
  it, and the private helpers. **426 assertions**, on
  every target. Of 420 single-change mutants of the module it catches 361 and `wide_verify.py` 7 more.
- `tests/ganita.fcyr` (1.3.1, roadmap G-1) — the fuzz harness, seeded and deterministic, replacing
  the `cyrius init` scaffold that fuzzed nothing. Round-robin over the LU family, Cholesky, qr,
  least_squares, gaussian_elim, eigen_sym, the SVD family, the carriers, fmod, the f64 functions
  against their `_cr` twins and identities, the `_cr` tier, the f32 tier and the integer
  functions, with n = 1..8: valid shapes, adversarial values (the range ends, subnormals, ±0, NaN
  payloads, ±inf; singular, graded, near-singular). It checks contracts and bounds, never
  transcribed result bits (an accuracy fix does not turn it red): ADR 0001 vocabularies, ADR 0004
  refusals with nothing written (out-params canary-filled), backward-error bounds, the documented
  bit-identities, fmod against an exact integer reference. CI runs it under `cyrius fuzz --poison`,
  which redzones every `alloc()` block, and the harness sweeps the redzones after every call, so a
  write past a block fails at once with the call's name (exit 86); the run asserts a floor of
  5,000,000 checks and prints a digest. At 1.5.0, 8 seeds × 15,000 iterations:
  2,236,163 calls, 9,311,752 checks, digest 0xac13c72f1048557f, 0 failures; 48 seeds (13,416,254
  calls, 55,866,572 checks, digest 0x2928aab79a648762) are clean plain and under `--poison=ab`.
  From 1.5.0 every `_into` form runs beside its twin, from a scratch of exactly its documented
  size, held to the twin's bits (the digest is unchanged: those calls draw no random numbers).
  From 1.5.1 a signalling operand must give `pow_cr` a NaN in both formats, where plain pow may
  answer 1 (calls, checks and digest unchanged).
  The digest depends on the target, because plain exp, ln, log2, exp2 and atan do. At 1.5.3 it is the
  same as for 1.5.1's and 1.5.2's code on each: 0xac13c72f1048557f on x86_64 Linux and PE under wine (AMD),
  0x55da3262ffcac343 on macOS x86_64 and Windows (both Intel CPUs; the likely cause is x87, whose last
  bits differ between the two makers, not traced function by function), 0x745bdf23e120c6bb on aarch64,
  Linux and macOS alike, and 0x0fa125c2d1dbbc51 on riscv64 Linux (first run at 1.5.3, 1.5.2's code the
  same; why it is not aarch64's was not traced). **From 1.6.0** the harness also holds the same numbers in exact
  sums of two widths (a random stream of their own, not in the digest), and G-19 changes some of the `hypot_cr`
  results that are in it: 2,260,163 calls, 9,407,596 checks, digest 0x8289129b3961e53d on x86_64 Linux and PE under
  wine, 0x9a906a8f5966442d on aarch64 and 0xdfd47408feed492b on riscv64 (both qemu). The two Intel values are to be
  taken anew. The sums alone, without G-19, left x86_64's digest as it was. **From 1.6.1** it holds the steps with two
  and three f64s to their `_cr` twins (a stream of their own, not in the digest): 2,332,163 calls, 9,948,542 checks, and
  the digests of 1.6.0 on x86_64, aarch64 and riscv64; 48 seeds are clean plain, optimized and under `--poison`
  (13,992,254 calls, 59,687,236 checks, digest 0x3acc5046eeedc4ff).
  From 1.4.0 it holds qr's residual to rounding and its R to exact triangularity, and a success
  from lu_solve, cholesky_solve or the inverse to carry no NaN; from 1.4.1, gaussian_elim to lu's
  verdict wherever A is moderate. Its
  first runs found two qr defects in 1.3.0 that 1.3.1's column-relative skip and subnormal lift fixed:
  qr([[1e-13, 1], [1e-13, 1]]) had max|Q·R − A| = 2.0e-13 (now 3.3e-16), and a deep-subnormal 3×2
  had a Q entry of 1.0204 (now every |Q| < 1, and Q·R exact).
- `tests/ganita.bcyr` — the benchmarks. CI runs them (`cyrius bench`) to prove they build and
  run, not to gate timings. The 1.3.1 rows time the rewrites, the f32 ones beside the forms they
  replaced (1.3.0's; cbrt's from 1.2.6), kept there as baselines. `tests/crmath.bcyr` has rows for the steps with two
  and three f64s from 1.6.1.
- `tests/ganita_raw_include.tcyr` (1.2.14) — includes only `dist/ganita.cyr` and the test
  framework; 1 assertion. Fails to compile against the 1.2.13 bundle under `--no-deps`.

  **The 1.2.12 SVD is measured by `scripts/svdh/`, its evaluation harness** (README there).
  The claims in `ganita_mat_svd`'s comment rest on the sets it rebuilds deterministically:
  - a 20,622-matrix corpus, every σ certified correctly rounded by Python `Fraction` and mpmath;
  - 3,809 adversarial matrices built against three candidate repairs (`adv/`);
  - 819,998 hunted matrices (`adv/hunt_all.sh`) and the exact-oracle hunt families (`hunts/`).

  It needs Python with mpmath and numpy (`scripts/svdh/requirements.txt`), so it is a manual
  tool, not a CI step; its README lists the reference checksums and scores of 1.2.12 (and of
  1.2.11, via `tree-at.sh`), so a change to the SVD can be measured against them. Generated data
  goes to `build/svdh/`. The suite's SVD rows are taken from those sets, with the exact σ, under
  bounds about twice the measurement. Mutation: 22 of 25 SVD mutants fail the suite, 27 of 29 non-finite guard mutants,
  and 4 of 5 mutants of the U re-orthonormalisation. Every survivor is equivalent or bounded (see
  the CHANGELOG).

  **The 1.2.11 additions were verified twice.** First, each fix unit was verified by an
  independent adversarial agent: its own mpmath sweeps on both architectures and its own
  mutants. Then a 180-mutant campaign ran on the merged tree. It left 45 real survivors,
  the worst being sinh's 22 cut, which could move down to 5 (1.4e11 ulp at sinh(5.5)) with
  the suite green. 30 bit-exact rows (correctly rounded, the same bits on both targets)
  were added, and every survivor now fails. The 53 still standing are equivalent, by proof
  or by exhaustive check.

  **The 1.2.6 additions are mutation-verified**: 15 mutations across the f64 and f32
  cube roots, `inv`, `qr`, `pseudo_inv` and the multiply kernel, and 14 caught. The
  survivor is equivalent by design: forcing the bisection fallback gives the same
  answers. The cube root's deep verification lives outside the suite and is recorded
  in the CHANGELOG: 5.8M inputs against an exact integer oracle, and the f32 tier
  exhaustively.

  The linalg block asserts **properties**, not transcribed outputs — `A·A⁻¹ = I`,
  `Qᵀ·Q = I`, `L·Lᵀ = A`, `U·Σ·Vᵀ = A`, `Σλ = trace`, `Πλ = det`, `Πσ = |det|`,
  Moore–Penrose `A·A⁺·A = A` — so they survive a reimplementation and cannot be
  satisfied by a plausible-looking wrong answer. `mat_eq` is the comparison tool
  for most of them, so both its polarities are pinned first; an `eq` that always
  returned 1 would make the rest vacuous. Mutation-verified: forcing the LU
  pivot sign fails 2, deleting Cholesky's positive-definite check fails 1, and
  making QR return an identity `Q` fails 6 — including both least-squares
  assertions, the suite noticing that `least_squares` is built on QR.

  **The f32 block is mutation-verified**, which matters because 1.1.0 named the
  exact trap: IEEE-754 is sign-magnitude, so raw patterns order correctly only
  among non-negatives, and pixel data *is* non-negative — a naive unsigned
  compare passes every plausible test. At 1.1.2, replacing the ordering key
  (`_f32_key` then; each comparator, min, max and clamp builds it inline since 1.3.1)
  with the naive `b & 0xFFFFFFFF` failed **12** assertions, and removing `cbrt`'s sign
  split failed exactly 2, both negative-input, while every positive still passed.
  1.3.1 extends it to the inlined code: each of the eight single-line mutants of the
  comparators' per-operand sign steps, and each of the eight of their NaN guards, fails
  the suite, and three lerp rows fail on both the widened and the fused (FMA) forms. The
  suite also states the trap directly (`-1.0f` sorts *below* `-2.0f`; negatives sort
  *above* positives) so a reader sees why those cases discriminate.

  **The 1.2.2 linalg additions are mutation-verified too.** The least-squares
  assertion is on the *fitted coefficients* of a 5793-sample quadratic that lies
  exactly in the column space, not on "did not crash" — restoring the `m × m` Q
  kills the suite with the filed SIGSEGV, and removing any single null check from
  the allocation sweep does the same. Each allocation-failure assertion is paired
  with one that the **input** was legal, which is the whole content of the report:
  the caller's matrix was never the problem.

  Also pinned: signed zeros and infinities through min/max/clamp/sign/abs/neg;
  clamp's edges (1.3.1): a zero x below a zero lo or above a zero hi takes the
  bound's sign, as min/max's total order says (`clamp(-0, +0, 1) = +0`, where Rust
  keeps x), lo > hi returns hi, a NaN bound is ignored, and clamp equals
  `min(max(x, lo), hi)` on all 2,744 triples of 14 edge values;
  high-32 hygiene (a dirty high half must not leak into a result);
  floor/ceil/trunc at `±2.5` where all three differ; `sqrt(2) = 0x3FB504F3`,
  the correctly-rounded single; and that **`round` is half-to-EVEN**, unlike
  C's `roundf` — a porting hazard worth a standing assertion.
- `src/main.cyr` — full-bundle compile smoke (exits 42).
- Deep per-module coverage stays in cyrius's `matrix`/`linalg`/`math` `.tcyr`
  suite.

### Benchmarks

1.6.1 on x86_64 Linux, one fast core, instructions and the smallest time of five runs in turns, a call with its loop. The
three builds are 1.6.0 with cyrius 6.8.6, 1.6.1 with 6.8.8, and 1.6.1 with `cyrius build --release`; no result differs.

| | 1.6.0 | 1.6.1 | 1.6.1, `--release` |
|---|---:|---:|---:|
| `mat_mul_into`, 60×60 | 7,519,000 · 589 µs | 5,515,000 · 582 µs | 2,435,000 · 172 µs |
| `mat_lu`, 40×40 | 864,700 · 34.5 µs | 548,600 · 25.0 µs | 254,200 · 9.4 µs |
| `mat_svd_into`, 20×20 | 8,023,000 · 404 µs | 5,330,000 · 328 µs | 2,920,000 · 222 µs |
| `mat_inv_into`, 3×3 | 4,222 · 221 ns | 2,665 · 178 ns | 1,401 · 141 ns |
| `f64_pow` | 966 · 120 ns | 847 · 105 ns | 566 · 67 ns |
| `f64_tanh` | 466 · 61 ns | 426 · 48 ns | 290 · 36 ns |
| `f64_exp_cr` | 313 · 17.3 ns | 268 · 14.8 ns | 222 · 12.0 ns |
| `f64_sin_cr` | 559 · 36 ns | 484 · 34 ns | 393 · 27 ns |
| `f64_ln_cr` | 394 · 22 ns | 339 · 19 ns | 281 · 15 ns |
| `sum64`, one add and one comparison | 1,056 · 53 ns | 699 · 35 ns | 435 · 26 ns |
| `f32_mul` | 88 · 3.4 ns | 68 · 2.9 ns | 41 · 2.9 ns |
| `f32_hypot` | 155 · 6.9 ns | 132 · 5.8 ns | 81 · 4.3 ns |

The steps of 1.6.1, without the loop around the call:

| | plain | `--release` |
|---|---:|---:|
| `two_prod` | 71 · 1.9 ns | 58 · 1.7 ns |
| `sum3_cr` | 203 · 35 ns | 149 · 18 ns |
| `td_add` | 270 · 20 ns | 171 · 9 ns |
| `td_mul` | 452 · 32 ns | 326 · 14 ns |
| `td_div` | 1,858 · 246 ns | 1,304 · 123 ns |
| `td_sqrt` | 1,669 · 226 ns | 1,205 · 108 ns |
| `ln_dd` (`ln_cr`) | 282 · 14 ns (290 · 17) | 230 · 11 ns (252 · 12) |
| `exp_dd` (`exp_cr`) | 303 · 17 ns (219 · 11) | 247 · 11 ns (193 · 9) |
| `sin_dd` (`sin_cr`) | 531 · 44 ns (445 · 33) | 416 · 31 ns (371 · 26) |
| `ln_td` | 9,127 · 1.11 µs | 6,694 · 0.58 µs |
| `exp_td` | 9,155 · 0.99 µs | 6,788 · 0.53 µs |
| `sincos_td` | 13,004 · 1.26 µs | 9,645 · 0.66 µs |
| a normal number (of `_cr` functions) | 924 · 100 ns (782 · 106) | 753 · 90 ns (659 · 88) |

### Coverage

⚠ **`cyrius coverage` over-reports, and the CI gate used to sit on it.** The tool
credits a function whose name appears as a raw **substring** anywhere in the
scanned text, **comments included**. Every `_compat.cyr` alias name is a proper
substring of the canonical name it forwards to, so exercising `ganita_mat_sub`
silently credits `mat_sub` and `ganita_mat_submatrix` credits both. Reproduced
during the 1.2.3 sweep: appending **one comment line** naming `ganita_mat_print(`
— called nowhere in the repo — moved the reported total from 109/135 (80 %) to
111/135 (82 %). At 1.2.2 `ci.yml` gated on `--min 80` against a reported 80:
**zero margin, held up by the artifact.**

Two figures are now tracked, and CI gates on **both**:

| | 1.2.2 | 1.2.3 | 1.2.6 | gate |
|---|---|---|---|---|
| `cyrius coverage` (substring) | 109/135 (80 %) | 131/139 (94 %) | **133/141 (94 %)** | `--min 94` |
| `scripts/coverage-honest.sh` (word boundary, comments stripped) | 72/135 (**53 %**) | 87/153 (56 %) | **92/158 (58 %)** | `58` |

Since then the tool changed twice, and the gate followed it up, never down: cyrius
6.6.8 counts whole-identifier references outside comments and strings (98 % at 1.2.8),
and 6.6.11 excludes the entry point `main`. At the 6.6.11 pin (1.2.10) the tool reports
**139/139 (100 %)** and CI gates `--min 100`; the word-boundary gate is `88`. At 1.2.11
(6.6.12) the tool reports **142/142** and the word-boundary count **152/170 (89 %)**, so
that gate rose to `89`. At 1.2.12 (6.6.15) the tool reports **142/142** and the word-boundary
count **173/190 (91 %)**: the twenty new private helpers each have direct rows. That gate rose
to `91`. At 1.3.0 (6.7.18) the tool reports **180/180** and the word-boundary count **229/246
(93 %)**, and the gate rose to `93`. At 1.3.1 (6.7.18) the tool reports **192/192** and the
word-boundary count **267/276 (96 %)**: the audit repairs' new helpers each have direct rows, and
three dark f32 helpers are gone, inlined. That gate rose to `96`. At 1.3.2 the word-boundary count
is **277/277 (100 %)**: the last nine dark private helpers have direct rows, and the gate rose to
`100`, the tool's. At 1.4.0 it is **283/283**: the six helpers of the watched passes have direct
rows. At 1.4.1 it is **286/286**: the per-row level work's four new helpers have direct rows, and
`_linalg_ls_level` is gone. At 1.5.0 it is **307/307**: the fourteen new public functions and the
seven private cores behind them (`_linalg_qr`, `_linalg_least_squares`, `_linalg_pinv`,
`_linalg_rank`, `_linalg_condition`, `_linalg_svd_checks`, `_linalg_svd_core_bytes`) are each
called by name. At 1.5.1 it is **308/308**, with `_gcr_api_quiet32`, at 1.5.2 **309/309**, with
`_linalg_tri_prod`, at 1.5.3 **310/310**, with `_ganita_mat_write`, at 1.6.0 **343/343**, with
`src/exact_sum.cyr`'s 33, and at 1.6.1 **370/370**, with `src/crmath_wide.cyr`'s 27. The vendored `src/crmath.cyr`
(40/139 referenced by name at 1.3.1, 39/139 at 1.3.0) and `src/crmath_data.cyr` are printed but
not counted: the tests reach them through the 34 public `_cr` names, seventeen functions in both
formats, which are all called (every helper in `src/crmath_api.cyr` is called by name too), and
their evidence is the MPFR sweep, the generated `tests/crmath.tcyr` and the sha256 record (see
`scripts/coverage-honest.sh`'s header).

The honest count is the one to plan against. The tool's is kept as a ratchet
because it sees things a regex does not — but it is not the only gate, because it
is a number a comment can move.

Per module, honest count at 1.6.1 (the denominator includes private helpers; 1.3.0
figures in brackets; the two entry points, `src/main.cyr` and `src/test.cyr`, are 1/1 each):

| Module | Referenced |
|---|---|
| `math_f32.cyr`      | **44/44** (33/36) |
| `linalg.cyr`        | **108/108** (56/60) |
| `matrix.cyr`        | **20/20** (15/16) |
| `exact_sum.cyr`     | **33/33** (new at 1.6.0) |
| `math_advanced.cyr` | **32/32** (23/32) |
| `crmath_api.cyr`    | **49/49** (45/45) |
| `crmath_wide.cyr`   | **27/27** (new at 1.6.1) |
| `_compat.cyr`       | **55/55** (55/55) |
| `crmath.cyr` (vendored, not counted) | 44/139 (39/139) |

Every public function and every `_compat` alias is now called by name. The aliases
have been checked against their twins since 1.2.8, and `asin` / `atan2` have direct
rows since 1.2.8 and 1.2.11. Nothing is dark from 1.3.2: the last private helpers reached only
through their callers — the pow core's five pieces (`_gn_pow_log2`, `_gn_pow_lpoly`,
`_gn_pow_ppoly`, `_gn_pow_exp2`, `_gn_pow_pos`), three older linalg helpers
(`_linalg_mat_scale`, `_linalg_norm2`, `_linalg_row_max_col`) and matrix's
`_ganita_mat_new_raw` — have direct rows, each exact (a power of two, an exact sum, an index) or
the helper's own bits beside the correctly rounded value. `_gn_is_inf` / `_gn_is_nan_pat`
(`_f64_is_inf` / `_f64_is_nan_pat` through 1.3.0) have direct rows from 1.3.1.
The 1.2.11 kernels (`_gn_expm1`, `_gn_log1p`, `_gn_exp_half`, `_gn_k_tan`, `_gn_gcd`)
each have direct rows, and from 1.4.0 so do the watched passes' six (`_linalg_tri_level`,
`_linalg_tri_pass`, `_linalg_tri_unscale`, `_linalg_lu_solve_watch`, `_linalg_chol_solve_watch`,
`_linalg_inv_watch`), and from 1.4.1 its four (`_linalg_tri_shift`, `_linalg_tri_row`,
`_linalg_inv_lift`, `_linalg_eigen_sym`), from 1.5.2 `_linalg_tri_prod`, and from 1.5.3 `_ganita_mat_write`. History: `_compat.cyr` was published as 40/53 at 1.2.2 and was
really 5/53, so the substring counter credited aliases nobody called.

## CI

`.github/workflows/ci.yml` is the gate; `release.yml` calls it via
`workflow_call` before publishing. Rewritten at 1.1.1 from 4 steps to a full
sweep, and widened at 1.3.1 from 20 steps to 28. Properties worth remembering when
editing it:

- **Install through `scripts/install-cyrius.sh` (1.3.1), never a hand-rolled tar.**
  It verifies the release's Ed25519-signed `SHA256SUMS` against the cyrius release
  key pinned in the script, checks the tarball against it, and runs the upstream
  `install.sh` from inside that verified tarball, so nothing it runs rests on TLS
  alone (through 1.3.0 CI piped `main`'s install.sh into `sh`). No version is named
  in the YAML: the script reads the pin. An upstream key rotation fails the step,
  closed, until the new key is copied in. The installer lays out
  `~/.cyrius/versions/<pin>/{bin,lib}`, which `cyrius deps` requires; a hand-untar into
  `~/.cyrius/{bin,lib}` satisfies the compiler but not `deps`, which fails with *"pins
  version X but it is not installed"*. Compare `lib/` against `versions/<pin>/lib`, not
  the symlink.
- **`cyrius lint` always exits 0** — the step parses its `N warnings` /
  `N untracked deferrals` lines. `cyrius build` exits non-zero on errors but
  only *warns* on bad pointer typing, `lib/` shadowing and pin drift, and
  `--strict` does not promote them — so every build-like step but the bench step greps the
  warning text, with `WARN_RE = '(^|[[:space:]])warning:'` (1.3.1). `cyrius build` prints its
  `compile <src> -> <out> [x86_64] ` prefix without a newline, so the first diagnostic
  shares that line: the old `^warning:` passed a build whose only warning was its first.
  A self-test step builds a one-warning probe and fails if the pattern stops matching;
  `scripts/consumer-check.sh` uses the same pattern.

  The format step must stay a **per-file loop**. `cyrfmt` reads only `argv[1]`
  and silently ignores the rest, so `cyrius fmt src/*.cyr --check` checks the
  first file and exits 0.
- **`scripts/consumer-check.sh` must build with `--no-deps`.** `cyrius build`
  auto-prepends everything in `[deps].stdlib`, so a consumer missing a declared
  leaf still compiles and the check passes vacuously. It prepends it even to a file
  with its own includes, so the raw-include, `tests/crmath.tcyr` and examples steps
  build `--no-deps` too (the last two from 1.3.1).
- **Least privilege (1.3.1).** `ci.yml` and `aarch64.yml` hold `contents: read`;
  `release.yml` is read-only at the top and grants `contents: write` to its release job
  alone; every checkout sets `persist-credentials: false`.

Gates (28 steps at 1.3.1, in order; the eight marked *(new)* arrived with 1.3.1): toolchain
install (signature-verified from 1.3.1) · no tracked Python bytecode *(new)* · pin-drift ·
version consistency · deps · the warning gate fires *(new)* · `lib/` vs snapshot · format
(src, tests **and examples**) · lint · vet · build with 0 warnings · smoke exits 42 · test ·
test in poison mode, `-D CYRIUS_POISON` *(new)* · test bounds-checked, `--bounds` *(new)* ·
fuzz (from 1.3.1 a real harness, under `--poison`) · bench · `coverage --min 100` (since
1.2.10) · **`coverage-honest.sh 100`** (ratcheted from 54 at 1.2.3: 56 at 1.2.4, 58 at 1.2.6, 88
at 1.2.8, 89 at 1.2.11, 91 at 1.2.12, 93 at 1.3.0, 96 at 1.3.1, 100 at 1.3.2; the vendored crmath
kernels are reported, not counted) · `distlib --all --check` · regeneration leaves no tree diff ·
consumer-check · raw-include build (`--no-deps`, 1.2.14) · `tests/crmath.tcyr` builds `--no-deps`
*(new)* · **examples build and run** (`--no-deps` from 1.3.1) · archived repros build and exit 0
*(new)* · generated files current: `mpfr_ref.py`'s self-checks, `gen_crmath_tests.py --check`,
`vendor_crmath.py --check` *(new)* · `cyrius audit` *(new)*. **1.6.0 adds one**, before the generated files: the
exact sums against Python's whole numbers (`sum_verify.py`, 200,000 calls). **1.6.1 adds two**: the suites and the fuzz
harness in the optimized build, after the plain run, and the steps with two and three f64s against their comments
(`wide_verify.py`, 200,000 calls, plain and optimized), after the generated files, which now have that script's rows too.
**1.6.2 adds one**, before consumer-check: the third-party notices (`notice_check.py`).

Two of the 1.2.3 steps exist because a gate was measuring the wrong thing:

- **`coverage-honest.sh`** — `cyrius coverage` counts substrings including
  comments, so one comment line moved the old `--min 80` gate from 80 % to 82 %.
  Both figures are now gated; see Coverage above.
- **Examples build and run** — five real programs against the real API (six at
  1.3.1). Without it, an example that stopped being true would just sit there being
  wrong. Until 1.3.1 a wrong one still passed as long as it ran: every example exited 0
  whatever it printed. Each now checks the results it prints and exits 1 on a mismatch.

1.3.1's eight new steps, and the fuzz step's real harness, close the same kind of gap:

- **Poison and bounds-checked runs.** With every `alloc()` redzoned, a heap write one
  word past a block fails with exit 86 even when it changes no result the suites
  assert (lu writing `piv[n]` passes the plain run); the fuzz harness sweeps the
  redzones after every call. `--bounds` checks `a[i]` subscripts on typed arrays (the
  crmath tables, the typed scratch), not matrix storage, which is raw `load64`/`store64`.
- **The fuzz harness** (see Tests): through 1.3.0 `tests/ganita.fcyr` was the
  `cyrius init` scaffold, and the step that ran it could not fail.
- **The archived repros**: 22 programs whose exit code is their verdict, each a
  regression witness, built and run (about 10 s).
- **The generated files**: `tests/crmath.tcyr` is regenerated from MPFR and compared
  with the MPFR version in its header masked; `src/crmath.cyr` and
  `src/crmath_data.cyr` are checked against `vendor_crmath.py`'s sha256 record (the
  sibling repos are not checked out on CI).
- **`cyrius audit`**: fmt, lint and the doc-comment rule over `src/` and `tests/` (the
  Lint step covers `src/` only), then the tests and benches once more.
- **The warning-gate self-test**, the **`--no-deps` crmath build** and the **bytecode
  guard** (1.3.0 tracked a `.pyc` that every oracle import rewrote).

Outside the gate:

- **`.github/workflows/aarch64.yml`** (1.3.1) cross-builds every suite with the pinned
  toolchain's aarch64 backend and runs it under qemu-user, weekly (Mondays 05:23 UTC)
  and on demand. It is not a merge or release gate: `release.yml` does not wait for it. The roadmap's G-20
  (1.7.0) replaces it with a job per platform that the release waits for.
  For 1.6.1 the four suites and the fuzz harness were run under qemu-aarch64 and qemu-riscv64, and on no other hardware.
  For 1.6.0 the three suites and the fuzz harness were cross-built and run under qemu-aarch64, qemu-riscv64 and wine,
  and on no other hardware. For 1.5.3 the three suites were cross-built and run under qemu-aarch64 and qemu-riscv64 locally
  (`cyrius test --aarch64`, `--riscv64`): 8,488, 2,414 and 1 passed, 0 failed, on both. The three suites
  and the fuzz harness also ran on hardware: aarch64 Linux and riscv64 Linux with the same counts, and
  macOS arm64, macOS x86_64 and Windows with theirs (*Tests*).
- **Releases** (`release.yml`) publish `dist/ganita.cyr`, `dist/ganita.deps`, from 1.6.2 `LICENSE-THIRD-PARTY`, and their
  `SHA256SUMS` once the CI job passes and the tag matches `VERSION`, the CHANGELOG and
  the bundle's `# Version:` header; the release job needs no toolchain. Through 1.3.0
  they uploaded `build/*`, the smoke binary.

## Open filings

**None.** 1.6.2 closed the one open, in `issues/archived/` with a resolution banner:

| Severity | Filing | Resolution |
|---|---|---|
| LOW | [`the-notice-of-fdlibm`](issues/archived/2027-01-01-the-notice-of-fdlibm.md) (nidhi) | Sun's notices above the ported functions and in `LICENSE-THIRD-PARTY`, held there by CI. |

1.6.1 closed one, with a table for whoever converts:

| Severity | Filing | Resolution |
|---|---|---|
| LOW | [`the-wide-steps-have-no-public-names`](issues/archived/2027-01-01-the-wide-steps-have-no-public-names.md) (joshua, a request) | 21 names in `src/crmath_wide.cyr`, ADR 0010. Repro 1 → 0. |

1.6.0 closed one:

| Severity | Filing | Resolution |
|---|---|---|
| LOW | [`exact-running-sums`](issues/archived/2026-12-29-exact-running-sums.md) (kiran, a request) | `GanitaSum32`, `GanitaSumProducts`, `GanitaSum64` in `src/exact_sum.cyr`, ADR 0009. The repro holds kiran's code beside ganita's: the same words. |

1.5.3 had none to close here: its defect was named in a cyrius issue on the folds
(`2026-12-24-three-folds-wait-for-ever-where-the-clock-cannot-be-read`), and its regression rows are in
`tests/ganita.tcyr`. 1.5.2 had none either: its two repairs come from a review, and their rows are in
`tests/ganita.tcyr` too. 1.5.1 closed the one filed since 1.3.0, in `issues/archived/` with a resolution
banner:

| Severity | Filing | Resolution |
|---|---|---|
| LOW | [`pow-cr-gives-1-for-a-signaling-nan`](issues/archived/2026-12-09-pow-cr-gives-1-for-a-signaling-nan.md) (bhava) | A signalling operand comes back quieted from both `pow_cr` forms; tested in `src/crmath_api.cyr`, the tier not re-vendored. Repro 5 → 0. |

1.3.1 had no filing to close: its repairs answer the deep audit of 1.3.0 (84
findings), not a filing. 1.3.0 closed all eleven filed from 2026-10-31 to 2026-11-16, each now in
`issues/archived/` with a resolution banner and its repro exiting 0:

| Severity | Filing | Resolution |
|---|---|---|
| MEDIUM | [`correctly-rounded-exp-sin-cos-hypot`](issues/archived/2026-11-09-correctly-rounded-exp-sin-cos-hypot.md) (impetus + six) | The opt-in `_cr` tier, f64 and f32, ADR 0006; asin ganita's own (no verified sibling). Repro 48 → 0. |
| MEDIUM | [`qr-householder-overflow-near-dbl-max`](issues/archived/2026-10-31-qr-householder-overflow-near-dbl-max.md) (hisab) | 2^-64 working scale past 2^1000. Repro 6 → 0. |
| MEDIUM | [`eigen-sym-absolute-stop`](issues/archived/2026-10-31-eigen-sym-absolute-stop.md) (hisab) | Demmel–Veselić second phase. Repro 2 → 0. |
| MEDIUM | [`gaussian-elim-pivot-scale-includes-rhs`](issues/archived/2026-11-11-gaussian-elim-pivot-scale-includes-rhs.md) (ushma) | Scale over A alone. Repro 1 → 0. |
| MEDIUM | [`mat-inv-allocates-per-call`](issues/archived/2026-11-11-mat-inv-allocates-per-call.md) (pravash) | `ganita_mat_inv_into`. Repro 1 → 0. |
| MEDIUM | [`mat-lu-solve-allocates-per-call`](issues/archived/2026-11-11-mat-lu-solve-allocates-per-call.md) (ushma) | y in out_x, in place allowed. Repro 1 → 0. |
| MEDIUM | [`mat-cholesky-solve-allocates-and-sums-in-another-order`](issues/archived/2026-11-15-mat-cholesky-solve-allocates-and-sums-in-another-order.md) (pramana) | Ask 1 as lu_solve; ask 2 (a second summation order) declined. Repro 1 → 0. |
| LOW–MEDIUM | [`no-fmod`](issues/archived/2026-11-11-no-fmod.md) (pravash, soorat) | `ganita_f64_fmod` / `ganita_f32_fmod`. Repro 1 → 0. |
| LOW–MEDIUM | [`tanh-cost-on-gelu-consumers`](issues/archived/2026-11-09-tanh-cost-on-gelu-consumers.md) (attn11) | `ganita_f64_tanh_fast` (ask 3), ADR 0007. |
| LOW | [`pow-minus-one-huge-even-exponent`](issues/archived/2026-11-08-pow-minus-one-huge-even-exponent.md) (tanmatra) | fdlibm's |x| = 1 guard. Repro 12 → 0. |
| LOW | [`special-functions-scope-request`](issues/archived/2026-11-15-special-functions-scope-request.md) (pramana) | Decided: in scope, later (roadmap). |

1.2.13 closed the one open at 1.2.12:

| Severity | Filing | Resolution |
|---|---|---|
| LOW | [`svd-derived-functions-at-the-range-ends`](issues/archived/2026-10-04-svd-derived-functions-at-the-range-ends.md) (1.2.12 verification) | pseudo_inv and condition take σ in the SVD's working scale; entries past DBL_MAX are ±∞, none NaN. Repro 5 → 0. |

1.2.12 closed the three filed on 2026-10-03, and all are in `issues/archived/` with resolution
banners:

| Severity | Filing | Resolution |
|---|---|---|
| HIGH | [`mat-svd-no-convergence-on-tiny-columns`](issues/archived/2026-10-03-mat-svd-no-convergence-on-tiny-columns.md) (hisab) | The SVD is Jacobi on a pivoted QR ([ADR 0005](../adr/0005-svd-is-jacobi-on-a-pivoted-qr.md)); non-convergence is −3, none known. Repro 9 → 0 (6 as filed; rows Z, R and W54 added). |
| MEDIUM | [`mat-svd-accepts-non-finite-input`](issues/archived/2026-10-03-mat-svd-accepts-non-finite-input.md) (hisab) | One exponent-bit scan returns −2, and rank passes it through. Repro 18 → 0. |
| MEDIUM | [`linalg-non-finite-input`](issues/archived/2026-10-03-linalg-non-finite-input.md) (1.2.12 audit) | Every judging function refuses, every carrier propagates ([ADR 0004](../adr/0004-non-finite-input.md)). Repro 22 → 0. |

1.2.11 closed the six filed on 2026-09-30:

| Severity | Filing | Resolution |
|---|---|---|
| MEDIUM | [`binomial-refuses-representable-values`](issues/archived/2026-09-30-binomial-refuses-representable-values.md) (abaco) | gcd divide-first; −1 exactly when C(n, k) > i64_MAX. Repro 9 → 0. |
| MEDIUM | [`f64-atan2-signed-zero-and-nan`](issues/archived/2026-09-30-f64-atan2-signed-zero-and-nan.md) (hisab) | Zeros decided on sign bits, NaN first (the NaN operand is returned). Repro 5 → 0. |
| LOW | [`f64-atan2-infinite-arguments`](issues/archived/2026-09-30-f64-atan2-infinite-arguments.md) (abaco) | ±π/4, ±3π/4 from the sign bits. Repro 4 → 0. |
| MEDIUM | [`f64-hyperbolic-and-asin-cancellation-band`](issues/archived/2026-09-30-f64-hyperbolic-and-asin-cancellation-band.md) (abaco) | fdlibm expm1/log1p forms; up to 1.3e8 ulp → 1.6–2.2. Repro 16 → 0. |
| LOW | [`f64-sinh-cosh-overflow-band`](issues/archived/2026-09-30-f64-sinh-cosh-overflow-band.md) (abaco) | `_gn_exp_half` (k_exp.c scaling, not the filing's form); 496 → 1.04 ulp. Repro 8 → 0. |
| LOW | [`f64-tan-missing`](issues/archived/2026-09-30-f64-tan-missing.md) (abaco) | `ganita_f64_tan`, `f64_tan`, `ganita_f32_tan`; ADR 0003. Repro 6 → 0 with the candidate swapped. |

1.2.6 closed the two before that:

| Severity | Filing | Resolution |
|---|---|---|
| MEDIUM | [`f64-cbrt-missing`](issues/archived/2026-09-16-f64-cbrt-missing.md) (tanmatra) | `ganita_f64_cbrt`, correctly rounded; `ganita_f32_cbrt` re-pointed. The repro is the regression witness and exits 0. |
| MEDIUM | [`performance-backlog`](issues/archived/2026-09-07-performance-backlog.md) (1.2.3 sweep) | The last three items: `mat_inv` scratch and the discarded transposes fixed with no public API change; the element cap decided by [ADR 0002](../adr/0002-element-cap-is-policy.md). |

Closed earlier and kept as history: the four other 1.2.3 filings (1.2.4), the
`ganita_mat_least_squares` null write and `fmt_float`'s dropped carry (1.2.2), and
the `f64_pow` domain (1.1.4). All 24 repros in `issues/repros/` stay as regression
witnesses, all exiting 0, and from 1.3.1 CI builds every one warning-free and requires
that exit: 1.6.0's one, 1.5.1's one, 1.3.0's ten, 1.2.13's one, the three 2026-10-03 ones (from 1.2.12), the six
2026-09-30 ones (from 1.2.11), `repros/2026-08-23-least-squares-unchecked-q-alloc.cyr`
(exit 139 on 1.1.4 … 1.2.1, 0 from 1.2.2) and `repros/2026-09-16-f64-cbrt-missing.cyr`
(exit 2 with the pow workaround as its candidate, 0 from 1.2.6). That one and
`2026-11-09-tanh-cost-on-gelu-consumers.cyr` called ganita's private bit tests, which 1.3.1
renamed; both now carry their own (`rp_*`). Two older banners were found to overclaim
and carry 1.2.11 addenda: `2026-09-07-f64-transcendental-accuracy` and
`2026-09-07-f32-nan-inf-edges`; a third, `2026-09-07-linalg-eps-absolute-tolerance`, carries
a 1.3.1 one (its QR half closed only with 1.3.1's column-relative skip and least_squares'
−2).

## Known gaps

1. **tanh and acosh are not within 2 ulp** (1.2.11). From 1.3.0 a caller who needs better has
   `ganita_f64_tanh_cr` (correctly rounded) and `ganita_f64_tanh_fast` (at most 1.35 ulp,
   faster); there is no correctly rounded acosh yet (asin arrived with 1.3.0's tier, atan with
   1.3.1's). fdlibm's `s_tanh.c` and `e_acosh.c` forms reach 2.18 ulp (tanh near 0.23) and 2.12
   (acosh just above 1).
   That is a few points in 10^4–10^5 over 2 ulp, never more than 2 bit patterns. glibc
   is correctly rounded there. Getting under 2 needs an extra-precision step, not a
   different form. Also measured: `asin` below ½ (unchanged since 1.0.0) reaches 2.02
   on x86_64 through `f64_atan`. tanh and atanh return `x` below 2^-26, which is within
   2/3 ulp but not correctly rounded above about 1.82·2^-27, and their expm1 / log1p
   forms do worse there. Above 2^26, where 1.3.1 takes ln(2x), asinh and acosh are within
   about 0.51 ulp, not 0.50: 0.5134 for acosh just above 2^26, where ln(2x) leaves out
   −1/(4x²), and 0.5003 for asinh (the 1.3.1 audit's whole-API differential).
2. **`hypot` can return DBL_MAX where the correctly rounded result is +inf** (1.3.1, kept by
   decision). Its scaled form is up to about 1.9 ulp off, so for some exact hypotenuses at or past
   the overflow threshold DBL_MAX + 1/2 ulp (up to about DBL_MAX + 2.5 ulp) it rounds down to
   DBL_MAX. That is within its bound; 1.3.1 changed only results that were +inf, which it now
   recomputes exactly. `ganita_f64_hypot_cr` is correctly rounded.
3. **Stdlib code that ganita calls still reads stdlib's writable `F64_*` vars** (1.3.1).
   From 1.3.1 math_advanced reads private `const` copies of the seven it used, but stdlib's
   `F64_*` stay `var`s, and the stdlib code ganita calls reads them. On every target,
   `_f64_rem_pio2` reads `F64_ONE` and `F64_HALF` from |x| = 2^20·π/2 up (`ganita_f64_tan`), and
   so do the sin and cos polyfills `f64_sin` / `f64_cos` lower to (`ganita_f32_sin` / `_cos`). On
   aarch64 the exp, exp2, ln, log2 and atan polyfills read them too (`F64_ONE`, `F64_HALF`,
   `F64_TWO`, `F64_LOG2E`, `F64_ONE_HALF`, `F64_LN2`, `F64_DD_SPLIT`): cosh, sinh, asinh, acosh,
   asin, acos, atan2 and the f32 forms over those polyfills. A consumer that writes one still
   moves ganita's results: on x86_64, writing `F64_ONE` changes `ganita_f64_tan(1e10)` and
   `ganita_f64_tan(1e300)`, and writing `F64_HALF` changes `ganita_f32_cos(0.5)`; an aarch64 probe
   moved cosh, sinh, asinh and tan. The fix is upstream: stdlib making them `const`. Still so at
   6.8.8 (cyrius's open issue `2026-10-08-lib-public-constants-const-migration`).
4. **The f32 widen-narrow functions misround at exact binary32 midpoints** (pre-existing,
   documented 1.3.1). Where the f64 value lands exactly on a binary32 midpoint, narrowing rounds
   to even, the wrong way half the time: ln at 5 arguments, exp2 at 2, sin and atan at 2 each and
   cos at 4 (exhaustive scans at 6.7.18), acos at 0x328885A3 and 0x39826222, and atan2's
   subnormal results and pow, whose argument pairs cannot be enumerated. The 1.3.1 twins are
   within 1 ulp, not proven correctly rounded. Each doc names its cases and points to the `_cr`
   form; an exact fix needs the correctly rounded tier, or a table tied to toolchain-dependent
   scans.
5. **`lib/ganita.cyr` is ganita's own fold vendored back into ganita's own
   `lib/`** — new at this pin, because `lib sync --full` copies the whole
   snapshot and cyrius now carries the ganita fold. Nothing in `src/`,
   `tests/`, or `cyrius.cyml` includes it, so it is inert, but it defines the
   same symbols as `src/`. Deleting it is not durable (`--full` re-adds it on every bump);
   the durable fix is upstream, a `lib sync` self-exclusion. bayan carries the
   identical gap. At the 6.8.8 pin it holds ganita **1.6.0** (1.5.3 at 6.8.6; 1.5.2 at 6.8.3; 1.5.1 at 6.8.0; 1.5.0 at 6.7.21; 1.2.15 at 6.7.18, which
   lacked the whole 1.3.0 surface). Several 1.3.0 repros included it; they now include
   `dist/ganita.cyr` instead. Including it beside this release's code was a last-definition-wins
   hazard (one duplicate-fn warning per shared function); from 1.3.1, with
   `GANITA_MAT_MAX_ELEMS` a `const`, it is a compile error in either order, checked with
   `dist/ganita.cyr`: `'GANITA_MAT_MAX_ELEMS' is already declared as a top-level const`.
6. **`ganita_f64_cbrt` spends most of its ~105 ns in two exact comparisons.** It is
   1.1–1.15× the pow form it replaced, which is fine for tanmatra's use. If cube
   roots ever become a hotspot, a floating-point residual filter could certify the
   common case and leave the limb comparison to the rare close calls. The rounding
   would stay exact; only the cost would move. The binary32 cube root no longer pays it:
   from 1.3.1 it decides its own rounding (a ±64-ulp window and an exact Dekker test),
   about 2.2× faster with the same bits.
7. **`asinh(-0)` is +0 on stdlibs before 6.6.8** (pre-existing). Its tiny branch
   returns `|x|` re-signed with `f64_neg`, and `f64_neg(+0)` is +0 before 6.6.8. sinh,
   tanh and atanh return `x` and are sign-exact on every toolchain. This matters only
   to `dist/` consumers on old pins, so only to a 1.2.x bundle: from 1.3.0 the bundle
   needs cyrius 6.7.8 or later.
8. **The SVD's two range limits** (1.2.12, inherent).
   - σ₁ within a few ulps of DBL_MAX can round to +∞: 7 of 563 matrices built for it do, and
     1.2.11 kept 4 of those finite.
   - The single power-of-two scaling holds about 2,050 binades. A σ further than that below σ₁ is
     normwise right but not relatively accurate.

   Both are documented at `ganita_mat_svd`.
9. **The lu family, cholesky and gaussian_elim are not scaled at the subnormal end**
   (documented 1.3.1). A matrix of subnormal entries is eliminated in subnormal arithmetic,
   whose rounding is absolute, so lu (and det, inv, inv_into), a solve against such a factor,
   cholesky and gaussian_elim carry that precision, as LAPACK's dgetrf does; qr and
   least_squares lift such a matrix by 2^960 (1.3.1). An inverse entry that falls below 2^-1022
   carried subnormal rounding through 1.4.0, as dgetri's does, and so did every entry computed
   from it; from 1.4.1 such a column of an unmoved factor is solved again 2^64 up (G-10's lift),
   and only intermediates below about 2^-1086, or products of a coefficient itself near the
   subnormals, still round there.
10. **`lu_solve` and `cholesky_solve` re-scan the held factor on every call** (documented 1.3.1;
    the overflow half closed at 1.4.0). Each call re-scans the whole held factor for non-finite
    words, about a third of a solve at n = 10 to 100: ADR 0004's price, with no validate-once entry
    point. From 1.4.0 their substitutions are watched (G-9): a component above DBL_MAX is ±inf,
    correctly signed, none is NaN, and a solution past about 2^3072 is refused (−2, `out_x`
    holding no solution). From 1.4.1 each row has its own level, so the watch loses nothing a lower
    level keeps (Known gap 19).
11. **least_squares skips a column negligible at LINALG_EPS** (documented 1.3.1; qr's half closed
    at 1.4.0). least_squares leaves unreflected a column whose part on and below the diagonal is at
    most LINALG_EPS·min(max|a_ij|, ||a_k||) when its turn comes, and that test is its −2 rank
    verdict, so it stays; the fuzz harness's least_squares bound keeps a LINALG_EPS term for it.
    From 1.4.0 qr skips only an exactly zero tail, as LAPACK's dlarfg does, and stores the zeros
    its reflectors make (G-12): Q·R matches A to rounding and R is exactly upper triangular, where
    through 1.3.2 R kept a reflector's rounding residue below the diagonal and a skipped column
    matched A only to that bound.
12. **The constructors have no `_into` form** (closed for the linalg functions at 1.5.0). From
    1.5.0 every linalg function that took working memory has an allocation-free `_into` form
    (`eigen_sym`, the SVD family, `qr`, `least_squares`, `pseudo_inv`, beside `inv_into` and
    `det_into`), and `mat_mul` has `mul_into`. The functions that return a new matrix by design
    (`new`, `identity`, `from`, `copy`, `add`, `sub`, `scale`, `neg`, `transpose`, `submatrix`,
    `row`, `col`) keep only their allocating form; through 1.4.1 every decomposition but inv and
    det allocated on each call, which the bump heap never gets back.
13. **Some SVD figures are not reproduced by `scripts/svdh`.** It rebuilds the corpus, the
    adversarial sets, the hunts and the d1hunt families with every status, PASS count and metric,
    but the sweep and branch counts in `ganita_mat_svd`'s comment came from temporary counters in
    `src/`, and the 181-matrix row-graded study and the 2^20×5 run were one-off scripts.
14. **`scripts/consumer-check.sh` cannot see a missing leaf on a machine with `~/.cyrius`**
    (found 2026-10-04). On a missing `lib/` include, cycc falls back to
    `$HOME/.cyrius/versions/<v>/lib` and ignores `CYRIUS_HOME`, so `--no-deps` quietly takes the
    file from there, and CI's runner has that install. Built with `HOME` set to an empty
    directory, a consumer of the 1.2.12 bundle needs only the ten sidecar leaves plus six files
    those leaves include themselves (atomic, fnptr, result and three syscalls files), none of them
    for ganita, so the sidecar is right today. cyrius 6.6.16 made the fallback read
    `CYRIUS_HOME`'s slot when it is set (HOME's otherwise), but the fallback itself remains, so
    the check still proves less than its header says.

15. **The vendored tier follows its sources by hand.** A fix in kimiya, pramana, ushma, impetus,
    sharira or jantu reaches ganita only when `scripts/vendor_crmath.py` is pointed at the new tag
    and re-run. From 1.3.1 CI checks the two generated files against the script's sha256 record,
    so a hand edit fails, but it cannot re-derive them from the tags without the siblings checked
    out. binary32 `powf` and `atan2f` midpoints rest on the accurate path's error bound (two
    arguments cannot be enumerated); jantu's faster binary32 polynomials are not vendored.
16. **`hypot_cr`'s slow path writes a global counter** (vendored). impetus's slow path, behind
    both formats — results below 2^-1021, exact ties, and the rare pairs its phase 1 cannot
    decide — increments `_gcr_im_hypot_slow_calls`, impetus's test instrumentation, vendored
    with it (the tests and `cr_verify.py` read it). It is a plain global, so not thread-safe
    (concurrent slow-path calls lose counts), and the library's only global written at run
    time; it never feeds a result. Removing it waits on impetus.
17. **A typed value crosses the `_cr` boundary as the compiler has it** (documented 1.3.1; the f32
    side closed by cyrius 6.7.23). A typed f32 given to an `: f64` parameter, or bound to an f64, is
    widened exactly from cyrius 6.7.23. Through 6.7.22 its 32-bit pattern was read as a binary64, with
    no warning (`ganita_f64_exp_cr` of a typed f32 0.75 returned 1), so a consumer on an older
    toolchain widens with `f32_to` first. A typed f64 given to an `: f32` parameter is narrowed, and
    from 1.6.0 (G-13) so is one given to `ganita_f32_tanh_fast`, which was untyped and read its low 32
    bits. `ganita_f64_tanh_fast` stays untyped. The rules
    are the CALLING CONVENTION in
    `src/crmath_api.cyr`'s header and [ADR 0006](../adr/0006-correctly-rounded-tier-is-opt-in.md).
18. **Two outcomes of the column-relative skip that the repairs did not foresee** (found after the
    merge by the 1.3.1 audit report's whole-API differential; qr's fixed at 1.4.0, least_squares'
    kept). Reflecting a column 1.3.0
    skipped (F017) is normwise backward stable, but not always closer:
    - on a row-graded, ill-conditioned design `least_squares` can lose a component 1.3.0 solved
      exactly: A = [[1, 0], [2^-100, 2^200]] with b = (1, 2^300) gave x = (1, 2^100), the rounded
      exact solution, and gives (−0, 2^100). Of the differential's moved solutions that were not
      refused, 94 at the default `LINALG_EPS` (against 5,535 more accurate) and 46 at 0 are less
      accurate than 1.3.0's; some of them come from the lift of a b below 2^-900 instead;
    - `qr` of a matrix with an entry near DBL_MAX beside a column tiny against it can return ±inf
      in R where the exact entry is finite, and a Q·R that no longer matches A. In the 2^-64
      working scale that column has lost bits to underflow, and 1.3.1 reflects it:
      [[−6.4e-308, 0], [−1.78e-301, DBL_MAX]] gave R_01 = −inf for about −DBL_MAX·(1 − 6.5e-14),
      against [ADR 0004](../adr/0004-non-finite-input.md)'s rule that a non-finite R entry means
      an exact one above DBL_MAX. Fixed at 1.4.0 (G-11): qr scales by 2^-(E − 999), 1 to 24
      binades, and that R_01 is finite with Q·R matching A. least_squares keeps the 2^-64 scale
      and its skip, and so the first outcome.
19. **What a watched substitution still rounds, and the moved inverse's refusal** (found by the
    second review of the range code, 1.3.1; narrowed at 1.4.0 and 1.4.1, G-9, G-10, G-18). Through
    1.4.0 a row after a move was solved 2^64 down, so what that took into the subnormals was rounded
    away: under `LINALG_EPS` = 0, U = [[1, 2^1023, 0], [0, 1, 0], [0, 0, 2^-30]] with b = (1,
    2^-1011, 2^1000) gave (1, 0, +inf) for (−4095, 2^-1011, 2^1030), and gaussian_elim and
    least_squares, with one move or three, refused representable solutions of a strongly graded U
    (U = [[2^984, 2^1023, 0], [0, 2^984, 2^1023], [0, 0, 2^984]], b = (0, 0, 2^1023), x = (2^117,
    −2^78, 2^39)). From 1.4.1 every watched substitution solves each row at its own level, the
    lowest that holds it finite and loses nothing a lower one keeps, with 32 levels: both examples
    now give the exact answer where it is finite. What is left: a row whose lowest finite level
    still rounds a tiny term away (beside one that overflows a level lower, so negligible there);
    gaussian_elim's move of b's column during the elimination, which rounds an entry below 2^-958
    once; a watched inverse column's subnormal entry, within one subnormal ulp of correctly
    rounded. And after a move into the working scale, inv and inv_into still refuse an inverse
    with a column that overflows even in A's own scale (an entry above DBL_MAX, or a product past
    about 2^1088), where lu factors the matrix and the unmoved path would return ±inf entries
    (roadmap, the 1.4.x line's notes). The unmoved inverse's watch (1.4.0) gives
    [[2^1000, 0], [0, +inf]] for diag(2^-1000, 2^-1030), and refuses only a column past about
    2^3072, with `out` partly written. Through 1.5.1 "loses nothing a lower one keeps" had two holes,
    each a finite wrong component with a success status: a product whose two orders both left the
    range, and any row after 63 level changes. 1.5.2 closed both. Level 0 is still the lowest: a
    component that is subnormal there, or a solve in which nothing overflows, keeps subnormal
    arithmetic's rounding (Known gap 9), and a later row that multiplies such a component by a large
    coefficient takes the error with it, in every digit at worst, under a success status.
20. **Closed at 1.6.0** (G-19): `hypot_cr` of an infinity and a signalling NaN was +inf in both formats, where
    IEEE 754-2019 §9.2.1 gives a quiet NaN. Plain `hypot` is +inf there still, by C99 Annex F.
21. **An exact sum past its room wraps, unchecked** (1.6.0, by design). The room is 2^85 of the largest products,
    2^106 of the largest binary32 values or 2^141 of the largest binary64 ones, so no program reaches it by adding;
    `ganita_sum64_add_times` with a count near 2^63 would need 2^78 calls.
22. **The steps with two and three f64s lose bits below their range and say nothing** (1.6.1, by design): a product below
    2^-969, a quotient or a root of a number below 2^-900. The comments name the ranges. A test for it in each step would
    cost every caller.

## Dependencies

Direct (`cyrius.cyml [deps].stdlib`): string, fmt, alloc, io, vec, str,
syscalls, assert, bench, **math**. `math` is needed on every target: the software
polyfills every target lowers `f64_sin` / `f64_cos` to (`_f64_sin_polyfill`, …), on aarch64
also those behind `f64_exp`, `f64_ln`, `f64_exp2`, `f64_log2` and `f64_atan` (x86_64 lowers
those five to x87 instructions), and from 1.2.11 the private reducer `_f64_rem_pio2` behind tan
(stdlib math ≥ 6.6.9, [ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md)). Through 1.3.0 it
also supplied the `F64_*` constants math_advanced read; from 1.3.1 ganita reads none itself
(private `const` copies), though the stdlib code it calls still does (Known gaps). Consumers must
keep `math` in scope alongside ganita.

The correctly rounded tier needs no stdlib leaf (`src/crmath*.cyr` build with `--no-deps`, and
from 1.3.1 CI builds `tests/crmath.tcyr` that way), and `dist/ganita.deps` stays three leaves,
`alloc fmt math`. No sibling `[deps.NAME]` entries: the tier's sibling code is vendored by script
from tags, not depended on. `cyrius deps` still writes `cyrius.lock`, which pins the toolchain and
the hash of every vendored `lib/` file (re-locked at each pin bump, last at 1.6.1).

## Consumers

- **cyrius** — folds `dist/ganita.cyr` → `lib/ganita.cyr`. cyrius 6.8.7 and 6.8.8 carry ganita **1.6.0**, 6.8.4 to
  6.8.6 carry 1.5.3, 6.8.1 to 6.8.3 carry 1.5.2, 6.7.22 to 6.8.0 carry 1.5.1, 6.7.19 to 6.7.21 carry 1.5.0, 6.7.18 carried
  1.2.15; 1.6.2 is pinned to the released 6.8.8 and is for the refold in 6.8.9. At 6.8.3 cyrius's `docs/stdlib-reference.md`
  describes `mat_svd` as it is, with its status codes; its `mat_print` row does not say what the call answers.
- **abaco** (expression evaluator) — filed four of the six 1.2.11 filings and the
  overflow band. Its 2.4.9 `abaco_binomial` and 2.4.10 `_eval_k_tan` can go once cyrius
  refolds.
- **hisab** (complex numbers, linear algebra) — filed the atan2 signed-zero rows through
  `cx_arg(cx_conj(z))`, and both 1.2.12 SVD filings.
- **tanmatra** (atomic and nuclear physics, Rust → Cyrius port) — drove the 1.2.6
  cube root. Its nuclear radius, Bethe–Weizsäcker and Thomas–Fermi terms all take
  `A^(1/3)` and are asserted against golden values from Rust's `libm::cbrt`.
- **ranga** (image-processing port) — drove the 1.1.0 f32 tier.
- **kiran** (game engine, Rust → Cyrius port) — filed the exact running sums (1.6.0), and drops its own `src/sum.cyr`
  once a toolchain it is pinned to carries ganita's. The archived filing lists what differs for the conversion.
- **joshua** (Rust → Cyrius port) — filed the public names of 1.6.1. By its filing it, kiran and badal call the private
  kernels; the archived filing has the table of what replaces what. The private names stay in this release.
- **nidhi** — filed the missing notices of fdlibm (1.6.2). It holds ganita through its libraries.
- **The 1.3.0 filers**, each with a stand-in to convert:
  - the correctly rounded tier: impetus, kimiya, pravash, ushma, pramana, rasayan and bodh; soorat and
    sharira for binary32;
  - `ganita_f64_tanh_fast`: attn11 and rupantara, which switch together;
  - `inv_into` and fmod: pravash (ledgers L7, L14), with soorat for f32 fmod;
  - `lu_solve` and `gaussian_elim`: ushma;
  - `cholesky_solve` and the special-functions scope: pramana;
  - pow(−1, huge): tanmatra.
- Downstream repos using matrix/linalg/advanced-math migrate to `ganita_*` on
  re-pin (aliases bridge the window).

## Next

See [`roadmap.md`](roadmap.md), reorganized at 1.3.2 into release lines: 1.4.x finished the
linear-algebra range work (1.4.0: G-9, G-10's overflow half, G-11, G-12; 1.4.1: G-18, G-10's
lift, G-16), 1.5.x added an allocation-free form for everything that allocates (1.5.0: G-8),
1.6.x settles the typed idioms
and the bit-changing decisions (1.6.0: G-13, G-19 and the idioms, with the exact running sums; 1.6.1: the public names of
the steps with two and three f64s; 1.6.2: the notices of fdlibm),
1.7.x splits the workflows by platform (G-20) and makes the announced tanh change (G-7), both in 1.7.0,
then grows the correctly rounded tier (G-6), and the last 1.x line is the freeze
(G-2, G-3, the re-fold). bayan
(data formats) is the sibling carve, folded at **1.11.11** in cyrius 6.8.8; Phase E (the
stdlib data/math carve) closes with ganita.
