# ganita — Roadmap

> Release plan from 1.4 to the API freeze. State lives in [`state.md`](state.md); this file is the
> sequencing — what ships, in which release line, against what dependency gates.

ganita is past 1.0 as a *version number* (1.0.0 was the carve out of cyrius stdlib on 2026-06-10)
but has never had a **frozen API**. The release lines below get the canonical surface worth
freezing — the range work finished, an allocation-free form for everything that allocates, the
typed idioms settled, the correctly rounded tier grown — and end in the freeze itself, which waits
on the consumers to re-pin off the legacy names.

Each open item keeps the G-number it was recorded under (at the 6.7.5 pin, G-1 to G-7, and at
1.3.1, G-8 to G-18): the CHANGELOG, [`state.md`](state.md) and the
[1.3.1 audit report](../audit/2026-12-07-v1.3.1-audit.md) cite them. Lines are themes, not dates;
a line ships as one or more 1.N.x releases, and an item can move when its gate says so.

## v1.0-freeze criteria

The point at which `ganita_*` becomes load-bearing and cannot change.

- [x] Public API documented — every exported fn has a doc comment (`cyrius audit` exits 0; CI
      runs it from 1.3.1)
- [x] Security audit pass filed in [`docs/audit/`](../audit/) (1.2.3; the deep audit at 1.3.1)
- [x] Runnable, self-checking examples of the main contracts, gated by CI
      ([`docs/examples/`](../examples/))
- [x] At least one downstream consumer green (cyrius, via the `dist/ganita.cyr` fold)
- [x] CHANGELOG complete from 1.0.0 onward
- [x] Benchmark baseline captured (`scripts/bench-history.sh` → `bench-history.csv`)
- [x] **The fuzz harness does something** (1.3.1) — `tests/ganita.fcyr` drives the argument space:
      seeded and deterministic, 8 seeds × 15,000 iterations over 14 call families (round-robin in
      15 slots, the LU family taking two) with n = 1..8, valid shapes holding adversarial values,
      each call checked against its contract and error bounds (2,166,538 calls and 9,180,156 checks
      a run). CI runs it under `cyrius fuzz --poison`, which redzones every heap block, and the
      harness sweeps the redzones after every call, so the first write past a block fails at once
      and names the call.
- [x] **Test coverage adequate for the surface area** (1.3.2) — `cyrius coverage` reports 100 %
      (192/192), and counted on word boundaries with every private helper included the repo is at
      100 % too (277/277 at 1.3.2, 283/283 at 1.4.0, 286/286 at 1.4.1, 343/343 at 1.6.0, 370/370 at 1.6.1; CI's floor is 100). The
      last nine helpers reached only through their callers (the pow core's five pieces, three
      older linalg helpers and `_ganita_mat_new_raw`) have direct rows from 1.3.2. The vendored crmath kernels are reported,
      not counted: the tests reach them through the 34 public `_cr` names, and their evidence is
      the MPFR rows and the sha256 record.
- [ ] **`_compat.cyr` removed** — 55 aliases still ship (53 legacy names plus `f64_cbrt` and
      `f64_tan`, which arrived with their functions), and they are exported into cyrius's stdlib
      namespace by the fold. Needs the consumers to re-pin first (the freeze line, G-2).
- [ ] **`ganita_mat_get`/`_set` bounds policy decided and recorded as an ADR** — they are
      unchecked by design (the per-element accessors a caller's loop calls; since 1.3.1 ganita's
      own factor and solve loops walk row pointers instead,
      [ADR 0008](../adr/0008-hot-loops-walk-pointers.md)), which is a defensible choice, but
      freezing the API means freezing that choice (the freeze line, G-3).

## Shipped

- **M0 — Carve (1.0.0, 2026-06-10).** `matrix` + `linalg` moved whole out of cyrius stdlib; the
  advanced half of `lib/math.cyr` split out as `math_advanced`. `mat_*` → `ganita_mat_*`, with
  `_compat.cyr` bridging the legacy names. cyrius v6.1.26.
- **M1 — The f32 tier (1.1.0 – 1.2.0, 2026-09-01).** 27 `ganita_f32_*` helpers so f32 consumers
  (the *ranga* image-processing port) stop paying a widen-op-narrow round trip, ending with native
  single-precision `add`/`sub`/`mul`/`div` at 1.2.0; test suites for the f32 and linalg tiers, and
  the `ganita_f64_pow` domain fix.
- **M2 — Hardening (1.2.1 – 1.2.3, 2026-09-07).** Toolchain 6.6.0; the `mat_least_squares` null
  write closed and every internal allocation checked (1.2.2); then the full P(-1) sweep — audit,
  refactor, optimization, security policy, runnable examples, benchmark baseline
  ([`docs/audit/`](../audit/)).
- **1.2.4 – 1.2.15 (to 2026-10-08).** Accuracy sweeps of `math_advanced` against an mpmath oracle,
  `math_advanced` from 4/13 functions referenced to all of them, the SVD without AᵀA, relative
  tolerances, and the pin moves to 6.7.5 (*Pin history* below).
- **1.3.0 — The consumer filings and the correctly rounded tier (2026-12-07).** Toolchain 6.7.5 →
  **6.7.18**. All eleven filings of 2026-10-31 – 2026-11-16 closed: eigen_sym's relative stop, qr /
  least_squares near DBL_MAX, pow(−1, huge), gaussian_elim's tolerance over A alone,
  allocation-free `lu_solve` / `cholesky_solve` and the new `ganita_mat_inv_into`, exact
  `ganita_f64_fmod` / `ganita_f32_fmod`, the opt-in `ganita_f64_tanh_fast`
  ([ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)), the correctly rounded `_cr` tier in f64 and
  f32 with ganita's own asin ([ADR 0006](../adr/0006-correctly-rounded-tier-is-opt-in.md)), and the
  special-functions scope decision (*Scope decisions* below).
- **1.3.1 — The deep audit: 84 findings repaired (2026-12-07).** Toolchain 6.7.18, unchanged.
  The deep audit ([`docs/audit/2026-12-07-v1.3.1-audit.md`](../audit/2026-12-07-v1.3.1-audit.md))
  recorded 84 findings against 1.3.0, 41 confirmed and 43 uncertain; each is fixed, or partly fixed
  with the rest documented. Among them: lu and cholesky's unchecked out-param (a heap overwrite
  returned as success); least_squares' missing rank verdict; the range work (the lu family and
  gaussian_elim watch each step for overflow, eigen_sym scales near DBL_MAX, det carries a separate
  exponent, qr and least_squares lift a matrix below 2^-900); pow for |y| > 2^31 near x = 1 (up to
  ~710 ulp off) and hypot's +inf just below DBL_MAX; one fresh NaN, 0x7FF8000000000000 on every
  target (0x7FC00000 in binary32), for the matrix and linalg failure values and every math
  function's domain errors, and NaN arguments returned quieted; a correctly rounded f32 hypot and
  the eight missing f32 twins; the factor and solve loops on row pointers with the same bits
  ([ADR 0008](../adr/0008-hot-loops-walk-pointers.md)); the real fuzz harness under `--poison`
  (G-1, closing M3, *Coverage to the surface area*); atan in the correctly rounded tier (G-6's
  first half). Public functions 125 → 137, assertions 9,134 → 10,605.
- **1.3.2 — Quick items off the 1.3.1 roadmap (2026-12-07).** Toolchain 6.7.18, unchanged. Four
  small, self-contained items, none changing a result except to quiet a NaN:
  - **G-4 — coverage to the surface area** ✅: direct rows for the nine private helpers reached
    only through their callers; word-boundary coverage 267/276 → 277/277, CI floor 96 → 100. That
    closes the freeze criterion above.
  - **G-15 — `[build] test_standalone = true`** ✅: `cyrius test` compiles each suite with its own
    includes, so a test file's missing include fails instead of hiding behind `[deps].stdlib`.
  - **G-17 — a NaN argument comes back quiet from the `_cr` tier and `tanh_fast`** ✅: the binary64
    functions pass their kernel's result through a check that sets the quiet bit of a signalling
    NaN (so each kernel's special-value rules stand: pow(+1, NaN) = 1, for a quiet NaN only from
    1.5.1), and `ganita_f64_tanh_fast` quiets its NaN argument; the binary32 forms already widened,
    which quiets.
  - **G-14 — `const` for the vendored constants** ✅: `scripts/vendor_crmath.py` writes the 57
    untyped scalars of `src/crmath_data.cyr` as `const`; every `_cr` result is unchanged (a hash
    over a million arguments per function, both data files).
- **1.4.0 — The linear-algebra range work, first part (2026-12-07).** Toolchain 6.7.18, unchanged.
  Four items of the 1.4.x line below; no linalg function now returns a NaN with a success status
  for finite input:
  - **G-9 — `lu_solve` and `cholesky_solve` watch their substitutions** ✅: a row whose result is
    not finite moves the rest of the pass 2^-64 further down (a private watched pass, up to 32
    levels), each component keeps the level it was solved at and is scaled back once, so a
    component above DBL_MAX is ±∞, correctly signed, and none is NaN. 1.3.2's loops and bits stand
    until a row overflows; past 2^3072 the solve is refused (−2).
  - **G-10, its overflow half — the unmoved inverse is watched** ✅: a column that comes out with a
    ±∞ or NaN is solved again through the same passes (diag(2^-1000, 2^-1030) gives
    [[2^1000, 0], [0, +∞]], not [[2^1000, NaN], [0, +∞]]); the output lift is still open, below.
  - **G-11 — qr's minimal top shift** ✅: past 2^1000 qr scales by 2^-(E − 999), 1 to 24 binades;
    the DBL_MAX edge's R₀₁ is finite and Q·R matches A. least_squares keeps 2^-64.
  - **G-12 — qr skips only an exactly zero tail** ✅, as dlarfg, and stores the zeros its
    reflectors make: Q·R matches A to rounding and R is exactly upper triangular. least_squares
    keeps its LINALG_EPS skip, its −2 rank verdict.
- **1.4.1 — The linear-algebra range work, finished (2026-12-07).** Toolchain 6.7.18, unchanged.
  The rest of the 1.4.x line:
  - **G-18 — a level per row** ✅: from a row that overflows, every watched substitution solves
    each row at the lowest scale that holds it finite and loses nothing a lower one keeps, so what
    a move took into the subnormals is kept (U = [[1, 2^1023, 0], [0, 1, 0], [0, 0, 2^-30]] with
    b = (1, 2^-1011, 2^1000) gives (−4095, 2^-1011, +∞), not (1, 0, +∞)). gaussian_elim and
    least_squares substitute through the same pass, with its 32 levels: they refuse only a
    component past about 2^3072, and the strongly graded systems they refused now solve exactly.
  - **G-10's lift** ✅: an unmoved inverse's column with an entry below 2^-1022 from a nonzero
    sum is solved again 2^64 up and stored times 2^-64; a single quotient keeps its correctly
    rounded bits. A column that needs neither the lift nor the watch costs one integer add.
  - **G-16 — eigen_sym's −1 and −3 pinned** ✅: the smaller allocation is taken first, so
    `ALLOC_MAX` reaches the second-allocation −1, and a private rotation budget reaches both −3
    exits near DBL_MAX.
- **1.5.0 — An allocation-free form for everything that allocates (2026-12-07).** Toolchain
  6.7.18, unchanged. The 1.5.x line:
  - **G-8 — the remaining `_into` forms** ✅: `eigen_sym_into`, `svd_into`,
    `singular_values_into`, `rank_into`, `condition_into`, `pseudo_inv_into`, `qr_into`,
    `least_squares_into` and a public `mul_into`, each with its twin's bits and 0 bytes a call,
    and a size function per family (`eigen_sym_`, `svd_`, `pseudo_inv_`, `qr_` and
    `least_squares_scratch_bytes`). Public functions 137 → 151.
- **1.5.1 — pow_cr and a signalling NaN (2026-12-18).** Toolchain 6.7.18 → **6.7.21**. The one open
  filing closed: both `pow_cr` forms give a quiet NaN for pow(sNaN, ±0) and pow(+1, sNaN), which
  G-17 (1.3.2) had left at the kernel's 1. A quiet NaN still gives 1, and no other result changes
  ([ADR 0006](../adr/0006-correctly-rounded-tier-is-opt-in.md)'s 1.5.1 amendment). The MPFR sweep
  `scripts/oracle/cr_verify.py`, broken since 1.3.2, runs again.
- **1.5.2 — the watched substitution keeps every term and every row's level (2026-12-22).** Toolchain
  6.7.21 → **6.8.0**. Two defects of G-18 (1.4.1), each a finite wrong component with a success
  status from lu_solve, cholesky_solve, the unmoved inverse, gaussian_elim and least_squares, in a
  system where some component passes 2^1024: a product whose two orders both leave the range lost its
  term (`_linalg_tri_prod` forms it with the exponent apart), and past 63 level changes no row was
  taken back down (the record is a byte a row now, not a list of 96 changes). *Upstream*'s f32 and
  re-fold items closed; G-19 opened.
- **1.5.3 — ganita_mat_print says when the text did not go out (2026-12-25).** Toolchain 6.8.0 →
  **6.8.3**. It returned 0 whatever `write(2)` answered; it returns the first failed write's negative
  errno and writes nothing after it ([ADR 0001](../adr/0001-failure-vocabulary.md)'s 1.5.3 amendment).
  No roadmap item: the defect came from cyrius's review of its folds.

- **1.6.0 — Exact running sums, and the typed idioms (2026-12-29).** Toolchain 6.8.3 → **6.8.6**. The one open
  filing closed and the 1.6.x line below:
  - **Exact running sums** ✅ (kiran's filing, no roadmap item): `src/exact_sum.cyr`, three sums that add, take away
    and compare without any error and round once where they are read
    ([ADR 0009](../adr/0009-exact-sums-are-fixed-width-integers.md)). Public functions 151 → 170.
  - **G-13 — `ganita_f32_tanh_fast` typed** ✅: `x: f32`, so a typed f64 is narrowed, not read by its low 32 bits.
  - **G-19 — `hypot_cr` of an infinity and a signalling NaN** ✅: that NaN quieted, in both formats, as IEEE
    754-2019 and glibc have it and as 1.5.1 settled for `pow_cr`; plain `hypot` keeps +∞.
  - **The 6.7.x idioms** ✅: `: bool` on the private `_is_` predicates and on `ganita_mat_is_symmetric` with its
    alias, and if-expressions in the branches that only chose a value.
  - **G-7 — decided and announced**: `ganita_f64_tanh` returns `tanh_fast`'s bits from 1.7.0 (the 1.7.x line).
- **1.6.1 — Public names for the steps with two and three f64s (2027-01-01).** Toolchain 6.8.6 → **6.8.8**. The one open
  filing closed, joshua's, no roadmap item: `src/crmath_wide.cyr` has 21 names for the sums and products without error,
  the arithmetic with three f64s and ln, log2, exp, expm1, sin and cos before they are rounded, each with a bound that
  `scripts/oracle/wide_verify.py` holds it to ([ADR 0010](../adr/0010-the-steps-below-the-rounding-have-names.md)).
  Public functions 170 → 191. No result changes.
- **1.6.2 — The notices of fdlibm (2027-01-01).** Toolchain unchanged at 6.8.8. The one open filing closed, nidhi's, no
  roadmap item: Sun's notices in `src/math_advanced.cyr` and in `LICENSE-THIRD-PARTY`, which a release carries, and a CI
  step that holds them there. No code changes.

## 1.4.x — Linear algebra: the range work finished

_Gate: nothing external._ **Done at 1.4.1** (*Shipped* above). The 1.3.1 range work left a known
exception or a documented loss in each of G-9, G-10, G-11, G-12, G-16 and G-18; 1.4.0 and 1.4.1
removed them, and the exit criteria hold: no linalg function returns a NaN, or a non-finite entry
whose exact value is finite, with a success status, from an intermediate that overflows (ADR 0004);
qr's result near DBL_MAX matches A to rounding; and Known gaps 9, 10, 18 and 19 of
[`state.md`](state.md) are closed or narrowed to what IEEE arithmetic forces. What is left is
documented, not scheduled:
- **Precision at the subnormal end.** The lu family, cholesky and gaussian_elim eliminate a
  matrix of subnormal entries in subnormal arithmetic, as LAPACK's dgetrf does (Known gap 9);
  gaussian_elim's move of b's column rounds an entry below 2^-958 once; a watched inverse column's
  subnormal entry is within one subnormal ulp of correctly rounded. A lift of the whole factor, as
  qr and least_squares have, would be the next step, and an item of its own.
- **The moved inverse still refuses what lu factors** (1.3.1): after the move into the working
  scale, a column that overflows even in A's own scale refuses the inverse, where the unmoved path
  returns ±∞ entries. Routing it through the watched passes would make the two agree.

## 1.5.x — An allocation-free form for everything that allocates

_Gate: nothing external._ **Done at 1.5.0** (*Shipped* above). Exit criterion, met: every allocating
linalg function has a held-scratch form that takes 0 bytes per call, as `lu_solve`,
`cholesky_solve`, `inv_into` and `det_into` did, each doc's MEMORY line naming it and a
`_scratch_bytes` function giving its size; `mul` has `mul_into`. The constructors that return a new
matrix by design (`new`, `identity`, `from`, `copy`, `add`, `sub`, `scale`, `neg`, `transpose`,
`submatrix`, `row`, `col`) keep only their allocating form: a caller who wants to reuse memory
writes into a matrix it holds with `set_row`, `set_col` and `mul_into`, or asks for an `_into`
form as a filing.

## 1.6.x — Typed idioms and the decisions that change bits

_Gate: nothing external, but each item is consumer-visible: announce it one line ahead in the
CHANGELOG._ **Done at 1.6.0** (*Shipped* above): G-13, G-19 and the 6.7.x idioms. Exit criterion, met: the
decisions are taken and recorded. G-7's is yes: 1.6.0 announces it, and 1.7.0 makes the change.

What 1.6.0 left as it is, on purpose: a branch whose arms are of two kinds for the compiler (an f64
builtin's result and a function's i64) stays an if statement, and the tests that are not named `_is_`
(`ganita_mat_eq`, the f32 comparators, `_linalg_all_finite`) stay `i64`. Whether the public ones among
them should be `bool`s too is a question for the freeze (G-3's line).

## 1.7.x — The correctly rounded tier grows

_Gate: room in the generated suite; a sibling's tag for anything vendored._ Exit criterion: every
`ganita_f64_*` transcendental with a domain worth rounding correctly has a `_cr` twin in both
formats.

1.7.0 carries G-20 and then G-7: with the platforms in CI, the tanh change is run on all of them by the
release that makes it. G-6 follows in the line's later releases.

- **G-20 — the workflows split by platform, and CI from release** (asked for 2026-12-29, for 1.7.0). Today
  `ci.yml` is one job of 32 steps in a row on x86_64 Linux, so the first failure hides the rest;
  `aarch64.yml` runs the suites under qemu once a week and gates nothing; riscv64, macOS and Windows are
  run by hand, and 1.6.0 and 1.6.1 went without any of their hardware; and `release.yml` runs all of `ci.yml` before
  it looks at whether the tag matches `VERSION`.
  - **Platforms**, one job each, in a workflow of their own that `ci.yml` and `release.yml` can both call (a release
    runs each platform once): the three suites and the fuzz harness on x86_64 Linux, aarch64 Linux, riscv64 Linux (qemu), macOS arm64, macOS
    x86_64 and Windows. As cyrius does it, cross-built on x86_64 Linux by the one verified toolchain and
    handed to a native runner to run, so `scripts/install-cyrius.sh`, which installs the x86_64 Linux tarball only,
    need not learn five more. cyrius and sandhi use `ubuntu-26.04-arm`, `macos-26` and `windows-latest` or
    `windows-2025`; cyrius's macOS x86_64 is a self-hosted machine. `aarch64.yml` goes.
  - **`ci.yml`**, jobs that run at once and fail apart: the static checks (pin, version, `lib/`, format, lint, vet);
    the suites plain, optimized, poisoned and bounds-checked; fuzz and bench; coverage; `dist/` and its consumers;
    examples and repros; the oracles and generated files. One last job that needs them all keeps a single
    name for branch protection to require.
  - **`release.yml`**: the tag, `VERSION`, CHANGELOG and bundle header first, then the gate and every platform,
    then the publishing job, the only one with `contents: write`, which uploads the files the gate built and
    checked, and `LICENSE-THIRD-PARTY`, not a second checkout's.
  - **Kept:** the pin as the only version source, the verified install, `contents: read` by default, no step
    lost in the move, and the assertion count of each platform checked (macOS and Windows have fewer).
  - **To settle when it starts:** which platforms gate a pull request and which only a release; where macOS x86_64
    runs. The fuzz digest is printed and recorded, not gated: x86_64's differs between AMD and Intel CPUs
    (x87), and a hosted runner may be either.
- **G-7 — `ganita_f64_tanh` returns `ganita_f64_tanh_fast`'s bits, in 1.7.0** (decided 2026-12-29,
  announced in 1.6.0; [ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)). attn11 and rupantara, which must
  agree bit for bit, move together. What it touches, checked at 1.6.0:
  - `src/math_advanced.cyr` comes before `src/crmath_api.cyr`, which the compiler allows (a function may
    call one defined later), but a file that includes `math_advanced` without the three crmath files can no
    longer call tanh. Two examples and seven archived repros include it so, and the suites do not.
  - The tests that hold tanh to its old bound, its doc comment and `ganita_f32_tanh`'s, Known gap 1 of
    [`state.md`](state.md), and the fuzz digests of every target.
  - `ganita_f32_tanh`'s bits should not move: compare all 2^32 arguments then (1.6.0 sampled 35 million).
  - cyrius's own suites have one tanh row, within a tolerance.
- **G-6 — the correctly rounded tier's gaps** (1.3.0). atan closed in 1.3.1. No correctly rounded
  acosh yet (asin, which no sibling had either, is ganita's own in 1.3.0, from kimiya's acos
  pieces), nor asinh, atanh, sinh or cosh. First make room: `tests/crmath.tcyr`'s static data is
  130,768 of the 131,072 bytes past which `cyrius test` warns (about 18 more one-argument rows), so
  the generated suite splits into two files before it grows. When a sibling tags a fix to a
  vendored function, re-run `scripts/vendor_crmath.py` against the new tag.

## 1.x.x — The freeze (M4 → v1.0-freeze)

_Gate: the consumers re-pinned off the legacy names, and cyrius re-folded onto a current bundle
(*Upstream*)._ The last 1.x line: once it ships, `ganita_*` is load-bearing, and every later
release is additive.

- **G-2 — delete `_compat.cyr`.** 55 aliases, exported into cyrius's stdlib by the fold; the
  consumers re-pin first.
- **G-3 — the `ganita_mat_get` / `_set` bounds policy as an ADR.** The loops' side is recorded:
  [ADR 0008](../adr/0008-hot-loops-walk-pointers.md) (1.3.1) has ganita's factor and solve loops
  walk row pointers after their shape checks (POINTER POLICY in `src/matrix.cyr`), which reverses
  1.2.4's "deliberately confined to that one loop", and keeps the accessors public and unchecked.
  Whether they stay unchecked past the freeze is this item, as that ADR says.
- **Re-fold into cyrius** and confirm the stdlib namespace carries only `ganita_*`.

## Gated, unscheduled

- **Other functions in two or three parts.** tan, asin, acos, atan, atan2, log1p, log10 and tanh have the same kind of
  kernel before their rounding as the ones that 1.6.1 gave names to. Each is a few lines in `src/crmath_wide.cyr`, a
  bound, and a family in `wide_verify.py`, when somebody asks.
- **Special functions** — in scope, arriving when a second consumer needs them (*Scope decisions*
  below). They would take a 1.N.x line of their own, after 1.7.x's correctly rounded primitives.
- **G-5 — `_f64_rem_pio2` is a stdlib-private dependency**
  ([ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md)). Still a plain `fn` at the 6.8.8 pin, and
  cyrius's roadmap (*Constraints on any fold release*) names it among the internals it must not make
  `private`. If cyrius ever restricts it, ganita needs a public reducer from cyrius or its own copy. Its large-argument path also reads stdlib's writable
  `F64_*` constants (*Upstream*).
- **The cyrius pin.** It moves only when asked (*Pin history* below has the sequence).

## Upstream

Fixes that belong to other repos, tracked here. The filing drafts are in the 1.3.1 audit report
(appendix). Re-checked on cyrius 6.8.8 at 1.6.1: the typed f32 → f64 boundary and the re-fold are
done, and the constants are part of an open cyrius issue. impetus's two were not filed at 1.5.2, and
were not looked at again.

- **impetus — `_im_cr_hypot`'s NaN pair.** With both arguments NaN it returns x + y, so the target
  picks the NaN: x86_64 returns x's, aarch64 y's when x is quiet and y signalling. ganita 1.3.1
  guards it in `ganita_f64_hypot_cr` (x's NaN, quieted, on every target); the fix belongs in
  impetus.
- **impetus — `_im_cr_hypot_slow_calls`.** Test instrumentation in library code: a plain global
  incremented on every slow-path call, so not thread-safe, and the only global ganita's library
  writes at run time (vendored as `_gcr_im_hypot_slow_calls`; it never feeds a result).
- ~~**cyrius — the typed f32 → f64 boundary.**~~ **Done in cyrius 6.7.23**: an f32 value stored into
  an f64 slot is widened exactly, so `ganita_f64_exp_cr` of a typed f32 0.75 is RN(e^0.75) (it was
  1.0, with no warning). The integer-literal warning went with it: a binary64 pattern in an f32 slot,
  the case that lost the value silently, now warns.
- **stdlib — the `F64_*` constants are writable `var`s**, and stdlib code ganita calls reads them:
  `_f64_rem_pio2`'s large-argument path (F64_ONE and F64_HALF; `ganita_f64_tan` from
  |x| = 2^20·π/2, on every target); the sin and cos polyfills every target lowers `f64_sin` /
  `f64_cos` to, whose kernels read F64_HALF and F64_ONE (`ganita_f32_sin` / `ganita_f32_cos`);
  and, on aarch64, the exp, ln, log2, exp2 and atan polyfills. A consumer that writes one still
  moves ganita's results there, although math_advanced's own reads are private consts from 1.3.1.
  The fix is stdlib's: make them `const`, or have its kernels read private copies. Still `var`s at
  6.8.8 (at 6.8.3 F64_HALF = 0.25 moved `f64_cos(0.5)` itself). cyrius has the open issue
  `2026-10-08-lib-public-constants-const-migration`, placed in its roadmap.
- ~~**cyrius — re-fold ganita.**~~ **Done**: cyrius 6.7.19 to 6.7.21 carry 1.5.0, 6.7.22 to 6.8.0
  carry 1.5.1, 6.8.1 to 6.8.3 carry 1.5.2, 6.8.4 to 6.8.6 carry 1.5.3 and 6.8.7 and 6.8.8 carry 1.6.0,
  `dist/ganita.cyr` byte for byte. A fold still trails the newest release: a consumer
  that needs one its toolchain does not carry yet vendors `dist/ganita.cyr` and leaves `ganita` out
  of `[deps].stdlib` (README, *Consuming*).

## Scope decisions

- **Special functions — in scope, later** (decided at 1.3.0 on pramana's request,
  [`2026-11-15-special-functions-scope-request`](issues/archived/2026-11-15-special-functions-scope-request.md)).
  lgamma, erf / erfc, the incomplete gamma and beta functions and beta belong in ganita. They arrive
  as a module seeded from pramana's `src/special.cyr`, with its ADR 009 accuracy bounds and MPFR
  rows, when a **second** consumer needs them (a physics or signal library needing erfc or lgamma
  would be one). Until then pramana owns them. The correctly rounded primitives they stand on
  ship in 1.3.0.

## Out of scope

Deliberately not in ganita, so that nobody adds them by accident:

- **Sparse matrices.** ganita is dense, row-major, one heap block. A sparse tier
  is a different data structure with a different API and belongs in its own carve.
- **Complex numbers.** Every value here is an f64 or f32 bit pattern. Complex
  eigenvalues are the reason `ganita_mat_eigen_sym` is *symmetric*-only.
- **Iterative solvers** (CG, GMRES) and **preconditioners**. Direct methods only.
- **Threading or SIMD.** stdlib has `simd.cyr` and `thread.cyr`; a consumer that
  needs them can build on ganita rather than ganita depending on them.
- **Complete pivoting.** Partial pivoting only — the O(n³) column search per step
  buys nothing for the use cases in the ecosystem.
- **Arbitrary precision.** f64 and f32, nothing else. The steps with two and three f64s (1.6.1) are steps of a formula
  that is rounded to one f64, with a fixed number of parts, not a number type.

---

## Pin history — moving the cyrius pin (done at 1.2.7: 6.6.4 → 6.6.7; at 1.2.8: → 6.6.9; at 1.2.9: → 6.6.10; at 1.2.10: → 6.6.11; at 1.2.11: → 6.6.12; at 1.2.12: → 6.6.15; at 1.2.14: → 6.6.18; at 1.2.15: → 6.7.5; at 1.3.0: → 6.7.18; at 1.5.1: → 6.7.21; at 1.5.2: → 6.8.0; at 1.5.3: → 6.8.3; at 1.6.0: → 6.8.6; at 1.6.1: → 6.8.8)

**1.6.1 moved it to `cyrius = "6.8.8"`** by the same sequence, before any other change: the pin, then
`cyrius lib sync --full --relock` (129 files, byte-identical to the 6.8.8 snapshot: 43 changed against 6.8.6, none new) and
`cyrius deps --verify`. 1.6.0's own source was green on it as it stood, plain and as an optimized build, with the same
fuzz digest and no new warning. ganita has no `?`, no `Str` and no `CYRIUS_IR`, which 6.8.8 changes. `_f64_rem_pio2` is
still a plain `fn` (G-5).

**1.6.0 moved it to `cyrius = "6.8.6"`** by the same sequence, before any other change: the pin, then
`cyrius lib sync --full --relock` (129 files, byte-identical to the 6.8.6 snapshot, whose `lib/` and
binaries equal the signed release tarball's: 60 changed against 6.8.3, and `sbi.cyr`, `thread_chan.cyr`
and `utf16.cyr` new) and `cyrius deps --verify`. 1.5.3's own source was green on it as it stood, with
the same fuzz digest and no new warning. 6.8.6 leaves dead code out of every program it builds, so the
smoke is 12,792 bytes, and refuses a pointer to one struct where another's is stored, which ganita,
with no struct before 1.6.0, never did. `_f64_rem_pio2` is still a plain `fn` (G-5).

**1.5.3 moved it to `cyrius = "6.8.3"`** by the same sequence, before any other change: the pin, then
`cyrius lib sync --full --relock` (126 files, byte-identical to the 6.8.3 snapshot, which equals the
tag and the published tarball: 87 changed against 6.8.0, 1 new) and `cyrius deps --verify`. 1.5.2's own
source was green on it as it stood, with the same fuzz digest, and no example or archived repro drew a
warning. `_f64_rem_pio2` is still a plain `fn` in 6.8.3's `lib/math.cyr` (G-5).

**1.5.2 moved it to `cyrius = "6.8.0"`** by the same sequence, before any other change: the pin, then
`cyrius lib sync --full --relock` (125 files, byte-identical to the 6.8.0 snapshot, whose
`SOURCE_COMMIT` records it matches the tag: 77 changed against 6.7.21, 9 new) and `cyrius deps
--verify`. 1.5.1's own source was green but for one row, which pinned the f32-into-f64 crossing that
cyrius 6.7.23 changed, and one archived repro drew a new warning. `cyrius deps` alone does not
re-lock across a pin move: it names `lib sync --full`. `_f64_rem_pio2` is still a plain `fn` in
6.8.0's `lib/math.cyr` (G-5).

**1.5.1 moved it to `cyrius = "6.7.21"`**, with its one fix: the pin, then `cyrius lib sync --full
--relock` (116 files, byte-identical to the 6.7.21 snapshot: 74 changed against 6.7.18, and
`alloc_scope.cyr`, `heap.cyr` and `sort.cyr` new) and `cyrius deps --verify`. 1.5.0's own source was
green on 6.7.21 first (10,829 assertions, format and lint clean), with no new error or warning.
`_f64_rem_pio2` is still a plain `fn` in 6.7.21's `lib/math.cyr` (G-5).

**1.3.0 moved it to `cyrius = "6.7.18"`** by the same sequence, before any source change: the pin,
`cyrius deps`, `cyrius lib sync --full --relock` (113 files, 86 changed against 6.7.5, none added
or removed, byte-identical to the 6.7.18 snapshot), and the full gate green on 1.2.15's own source,
1,248 assertions. The local `~/.cyrius/versions/6.7.18` matched the published tarball (`lib/` and
`cycc` identical; only helper scripts in `bin/` differ). `_f64_rem_pio2` is still a plain `fn` in
6.7.18's `lib/math.cyr` (G-5).

**1.2.15 moved it to `cyrius = "6.7.5"`** by the same sequence, before any other change: the pin,
`cyrius deps`, `cyrius lib sync --full --relock` (113 files, byte-identical to the 6.7.5 snapshot,
which was written from the 6.7.5 tag), and the full gate green on 1.2.14's own source. No new
error or warning. `dist/ganita.cyr` changes only its version header.

**1.2.12 moved it to `cyrius = "6.6.15"`** by the same sequence, before any `src/` change. The
gate was green on 1.2.11's own source, 844/844. `lib/` is the 112-file 6.6.15 snapshot: 16 files
changed and `tls_hostid.cyr` is new. Two things to know for the next bump:
- **Vendor from the release tarball.** The local `~/.cyrius/versions/6.6.15` was an in-flight
  build reporting the same version string, with a different `cycc` and 6 different `lib/` files.
  Vendoring from it would have failed CI's lib-parity step.
- **`f64_le` / `f64_ge` / `f64_trunc` became compiler builtins at 6.6.13.** ganita's calls are
  unchanged, but a future pin that drops the builtins would need them back from `math.cyr`.

**1.2.11 moved it to `cyrius = "6.6.12"`** by the same sequence, before any `src/`
change: the pin, `cyrius lib sync --full` (111 files, 22 changed, `lib/math.cyr` not
among them), `cyrius deps` to re-lock, and the full gate green on 1.2.10's own source.
Verified against the published release tarball in an isolated `CYRIUS_HOME`. From
1.2.11 ganita's tangent calls stdlib math's private `_f64_rem_pio2`, so a future pin
bump that renames it fails to compile: see
[ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md).

**1.2.10 moved it to `cyrius = "6.6.11"`** by the same sequence (`lib/` re-vendored to the
111-file 6.6.11 snapshot, `dist/` regenerated), and raised `cyrius coverage --min` 98 → 100
in the same commit: the 6.6.11 tool excludes the entry point `main`, and older pins still
count it (139/141), so the floor and the pin move together.

**1.2.9 moved it to `cyrius = "6.6.10"`** by the same sequence (`lib/` re-vendored to the
111-file 6.6.10 snapshot, `dist/` regenerated).

**1.2.8 moved it again, to `cyrius = "6.6.9"`**, by the same sequence (`lib/` re-vendored
to the 111-file 6.6.9 snapshot, `dist/` regenerated). ⚠ From cyrius 6.6.10 a float
builtin's result is a FLOAT operand of `+ - * /` (it was an integer one), so ganita's
source keeps every builtin result out of those operators — see `_gn_pow_pos`.

**Done at 1.2.7 — the pin moved straight to `cyrius = "6.6.7"`** (the sequence below,
followed as written: `lib/` re-vendored to the 111-file 6.6.7 snapshot, `dist/`
regenerated). The notes are kept for the next bump. Nothing had to change first in
ganita's own source — but the bump is **not** a one-line edit here, see *Verify* below.

**What was checked** (7 `.cyr` under `src/`; vendored `lib/` excluded):

- **Windows write corruption: not a ganita exposure.** `O_APPEND` / `O_TRUNC` appear **47
  times, every one inside the vendored `lib/` fold, zero in `src/`**. ganita opens no files
  at all — no `file_open` / `sys_open` / `file_read_all` / `file_exists` call site in
  `src/`. It is pure computation over caller-supplied buffers.
- **No shape the new refusals catch.** Zero `struct` declarations in `src/`, so no
  struct/vector copy, no by-value struct parameter, no struct-valued return or top-level
  struct call. No `async fn`, no `operator` fn, no SIMD-returning fn (ganita's vector work
  is all memory-form: `f64v_*(dst, a, b, n)` over pointers, never a vector-typed value
  crossing a fn boundary), no fn mixing pair and scalar returns.
- **Also clean:** no `var` inside a top-level block (zero top-level `{` / `if (` / `while (`
  at column 0), no raw `SYS_STATFS`, no `lib/regression.cyr` consumer, no `vec_*` of
  ganita's own, no symlink in `lib/`. The only duplicate top-level global is `var r = main();`
  in `src/main.cyr` and `src/test.cyr` — two separate entry files that are never co-linked,
  so the new "a global declared in two co-linked files wins everywhere" rule does not reach it.
- **Platform:** CI is `ubuntu-latest` only, no `CYRIUS_TARGET_*` branch in `src/`.

**What it gains:** 6.6.5's aggregate-layout fix (the fn-local slot layout has been silently
wrong since 5.8.17 — for a repo whose whole job is dense numeric layout this is the one to
want), the three corrected ENTRY stack bases, and 6.6.6's nine new refusals.

**Verify after bumping — the lib-parity gate makes this a two-step change.**
`.github/workflows/ci.yml` runs `diff -rq lib "$HOME/.cyrius/versions/${CYRIUS_VERSION}/lib"`
and fails on any difference. ganita vendors the **whole 104-file stdlib snapshot**, so
bumping the pin without re-vendoring turns CI red immediately. Sequence: bump the pin →
`cyrius deps` → `cyrius lib sync --full` → commit the refreshed `lib/` → `cyrius build` →
`cyrius test` → `cyrius distlib --all` to regenerate `dist/ganita.cyr` (the version-consistency
gate checks the `# Version:` header in every bundle).

⚠ The refreshed `lib/` will carry the 6.6.6 `sigil.cyr` and `mabda.cyr`, whose shipped dist
does **not** pass `cyrfmt --check`. That is harmless here — ganita's format gate loops over
`src/*.cyr tests/* docs/examples/*.cyr` and never touches `lib/`. Do **not** "fix" it in the
fold; per the ecosystem rule the repair belongs in the sigil and mabda source repos.
