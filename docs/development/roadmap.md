# ganita — Roadmap

> Milestone plan through v1.0. State lives in [`state.md`](state.md);
> this file is the sequencing — what ships, in what order, against
> what dependency gates.

ganita is past 1.0 as a *version number* (1.0.0 was the carve out of cyrius
stdlib on 2026-06-10) but has never had a **frozen API**. That is what the
milestones below are for: the deprecated `_compat` surface has to go, and the
canonical surface has to be worth freezing before the ecosystem re-pins onto it.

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
- [ ] **Test coverage adequate for the surface area** — `cyrius coverage` reports
      100 % (142/142 at 1.2.12, 180/180 at 1.3.0, 192/192 at 1.3.1; it counts references since
      cyrius 6.6.8), and every public fn and every `_compat` alias is now called by name. Counted
      on word boundaries with private helpers included the repo is at 96 % (267/276 at 1.3.1, the
      vendored crmath kernels reported but not counted; CI's floor is 96). The floor is a floor,
      not the target: what is still dark is nine private helpers (the pow core's five pieces, three
      older linalg helpers and `_ganita_mat_new_raw`) reached only through their callers.
- [ ] **`_compat.cyr` removed** — 55 aliases still ship (53 legacy names plus
      `f64_cbrt` and `f64_tan`, which arrived with their functions), and they are
      exported into cyrius's stdlib namespace by the fold. Needs the consumers to
      re-pin first.
- [ ] **`ganita_mat_get`/`_set` bounds policy decided and recorded as an ADR** —
      they are unchecked by design (the per-element accessors a caller's loop calls; since 1.3.1
      ganita's own factor and solve loops walk row pointers instead,
      [ADR 0008](../adr/0008-hot-loops-walk-pointers.md)), which is a defensible choice, but
      freezing the API means freezing that choice.

## Milestones

### M0 — Carve (1.0.0) — ✅ shipped 2026-06-10

`matrix` + `linalg` moved whole out of cyrius stdlib; the advanced half of
`lib/math.cyr` split out as `math_advanced`. `mat_*` → `ganita_mat_*`, with
`_compat.cyr` bridging the legacy names. cyrius v6.1.26.

### M1 — The f32 tier (1.1.0 – 1.2.0) — ✅ shipped 2026-09-01

27 `ganita_f32_*` helpers so f32 consumers (the *ranga* image-processing port)
stop paying a widen-op-narrow round trip, ending with native single-precision
`add`/`sub`/`mul`/`div` at 1.2.0. Along the way: test suites for the f32 and
linalg tiers (0/23 and 2/26 referenced, respectively, before), and the
`ganita_f64_pow` domain fix.

### M2 — Hardening (1.2.1 – 1.2.3) — ✅ shipped 2026-09-07

Toolchain 6.6.0; the `mat_least_squares` null write closed and every internal
allocation checked (1.2.2); then the full P(-1) sweep — audit, refactor,
optimization, security policy, runnable examples, benchmark baseline. Both open
filings in `docs/development/issues/` closed. See
[`docs/audit/`](../audit/) for the findings.

### M3 — Coverage to the surface area (1.3.1) — ✅ shipped 2026-12-07

_Gate: nothing external._

> 1.3.0 itself became the consumer-filings release (below): the cyrius 6.7.18 pin, every open
> filing closed, and the correctly rounded tier. The fuzz harness this milestone names (G-1) moved
> to a 1.3.x patch, and 1.3.1 shipped it (below).

Close the real coverage gaps rather than the reported percentage. When this
milestone was written `math_advanced.cyr` was 4/13, the largest untested public
surface in the repo, and exactly the module whose defects have historically been
*silent* — `f64_pow` returned NaN for every non-positive base for four releases.
Releases 1.2.4–1.2.11 have since covered all 15 of its public functions by name,
with accuracy sweeps against an mpmath oracle behind the rows. What remained here
was the fuzz harness, a `tests/ganita.fcyr` that drives the real input surface:
ganita takes no external input, so the thing to fuzz is the argument space —
dimensions, indices, and bit patterns. 1.3.1 replaced the scaffold with a harness that draws
dimensions and adversarial bit patterns; its shapes are always valid, and the suite pins the
refusals of invalid ones. The freeze criterion on coverage stays open on G-4: nine private helpers
are still reached only through their callers.

### 1.3.0 — The consumer filings and the correctly rounded tier — ✅ shipped 2026-12-07

Toolchain 6.7.5 → **6.7.18**. All eleven filings of 2026-10-31 – 2026-11-16 closed:
eigen_sym's relative stop, qr / least_squares near DBL_MAX, pow(−1, huge), gaussian_elim's
tolerance over A alone, allocation-free `lu_solve` / `cholesky_solve` and the new
`ganita_mat_inv_into`, exact `ganita_f64_fmod` / `ganita_f32_fmod`, the opt-in
`ganita_f64_tanh_fast` ([ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)), the correctly rounded
`_cr` tier in f64 and f32 with ganita's own asin ([ADR 0006](../adr/0006-correctly-rounded-tier-is-opt-in.md)), and the
special-functions scope decision (in scope, later: see *Scope* below).

### 1.3.1 — The deep audit: 84 findings repaired — ✅ shipped 2026-12-07

Toolchain 6.7.18, unchanged. The deep audit
([`docs/audit/2026-12-07-v1.3.1-audit.md`](../audit/2026-12-07-v1.3.1-audit.md)) recorded 84
findings against 1.3.0, 41 confirmed and 43 uncertain; each is fixed, or partly fixed with the rest
documented, and the work left is under *Later — recorded at 1.3.1* below. Among them: lu and
cholesky's unchecked out-param (a heap overwrite returned as success); least_squares' missing rank
verdict; the range work (the lu family and gaussian_elim watch each step for overflow, eigen_sym
scales near DBL_MAX, det carries a separate exponent, qr and least_squares lift a matrix below
2^-900); pow for |y| > 2^31 near x = 1 (up to ~710 ulp off) and hypot's +inf just below DBL_MAX;
one fresh NaN, 0x7FF8000000000000 on every target (0x7FC00000 in binary32), for the matrix and linalg
failure values and every math function's domain errors (fmod keeps glibc's; the f32 arithmetic
operators keep IEEE's), and NaN arguments returned quieted; a
correctly rounded f32 hypot and the eight missing f32 twins; the factor and solve loops on row
pointers with the same bits (2.9–5.2× faster for the O(n³) loops at 40×40, about 2× for the solves;
[ADR 0008](../adr/0008-hot-loops-walk-pointers.md)). The fuzz harness is real and runs under
`--poison` (G-1, closing M3); CI also runs the suites in poison and bounds-checked modes and
installs a signature-verified toolchain, a weekly workflow runs them on aarch64 under qemu (not a
gate), and releases publish `dist/`. The correctly rounded tier gains atan (G-6). Public functions
125 → 137, assertions 9,134 → 10,605. See the [CHANGELOG](../../CHANGELOG.md).

### M4 — Freeze the surface (1.4.0 → v1.0-freeze)

_Gate: consumers re-pinned off the legacy names._

Delete `_compat.cyr`. Record the `mat_get`/`mat_set` bounds policy as an ADR.
Re-fold into cyrius and confirm the stdlib namespace carries only `ganita_*`.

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
- **Arbitrary precision.** f64 and f32, nothing else.

---

## Later — recorded at the 6.7.5 pin (W2, 2026-10-08)

1.2.15 is the pin and `dist/` only (the W2 stdlib wave: every fold moves to 6.7.5, carrying its
high items — ganita had none open). Placed here for later:

- **G-1 — a real fuzz harness** (M3) — ✅ 1.3.1. `tests/ganita.fcyr` drives the argument space,
  and CI runs it under `cyrius fuzz --poison` (see the v1.0-freeze criteria above).
- **G-2 — delete `_compat.cyr`** (M4). 55 aliases, exported into cyrius's stdlib by the fold;
  the consumers re-pin first.
- **G-3 — the `ganita_mat_get` / `_set` bounds policy as an ADR** (M4). The loops' side is
  recorded: [ADR 0008](../adr/0008-hot-loops-walk-pointers.md) (1.3.1) has ganita's factor and
  solve loops walk row pointers after their shape checks (POINTER POLICY in `src/matrix.cyr`),
  which reverses 1.2.4's "deliberately confined to that one loop", and keeps the accessors public
  and unchecked. Whether they stay unchecked past v1.0 is this item, as that ADR says.
- **G-4 — coverage to the surface area.** The tool says 192/192 (1.3.1); on word boundaries with
  private helpers it is 267/276 (96 %), and the nine dark ones are private helpers reached only
  through callers.
- **G-6 — the correctly rounded tier's gaps** (1.3.0). atan closed in 1.3.1: `ganita_f64_atan_cr` /
  `ganita_f32_atan_cr`, the tier's atan2 at (x, 1), 0 mismatches against MPFR on 1.2 million
  arguments in each format, and the binary32 midpoints found by a scan of all 2^32 arguments. No
  correctly rounded acosh yet (asin, which no sibling had either, is ganita's own in 1.3.0, from
  kimiya's acos pieces). An acosh_cr's test rows need room first: `tests/crmath.tcyr`'s static
  data is 130,768 of the 131,072 bytes past which `cyrius test` warns (about 18 more one-argument
  rows). When a sibling tags a fix to a vendored function, re-run `scripts/vendor_crmath.py`
  against the new tag.
- **G-7 — route `ganita_f64_tanh` through `ganita_f64_tanh_fast`?** The opt-in form is more
  accurate (at most 1.35 ulp, an error bound, against tanh's 2.18) as well as faster, but adopting
  it changes every tanh bit for every consumer ([ADR 0007](../adr/0007-tanh-fast-is-opt-in.md)). A
  decision, not a defect; still undecided at 1.3.1.
- **G-5 — `_f64_rem_pio2` is a stdlib-private dependency** ([ADR 0003](../adr/0003-tan-uses-stdlib-rem-pio2.md)).
  It is still a plain `fn` in 6.7.5's `lib/math.cyr`, and cyrius's W2 notes say it must not become
  `private` in 6.7.6. If cyrius ever restricts it, ganita needs a public reducer from cyrius or
  its own copy. Still a plain `fn` at the 6.7.18 pin (1.3.1); its large-argument path also reads
  stdlib's writable `F64_*` constants (see *Upstream* under *Later — recorded at 1.3.1*).
- **Optional 6.7.x adoption, each only where it makes the code clearer.** The `const` half shipped
  in 1.3.1. At 1.3.0 ganita's own modules held 71 private bit-pattern knobs in writable `var`s (61
  in `math_advanced.cyr`, 4 in `linalg.cyr` and the 6 `_GTF_*` tanh_fast coefficients in
  `crmath_api.cyr`); all are `const` now, with the constants 1.3.1 added beside them
  (`math_advanced.cyr` holds 71: its 61 and 10 new), and so is the public `GANITA_MAT_MAX_ELEMS`.
  Besides the two entry files' `var r = main();`, the writable top-level globals left in
  `src/*.cyr` are `LINALG_EPS`, the caller's tolerance (a `var` by design), and 69 in the generated
  crmath files: 60 scalar constants (G-14), the 8 tables and impetus's run-time counter
  (*Upstream*). Still open: `: bool` on the private `_is_` predicates (three left — `_gn_is_inf`,
  `_gn_is_nan_pat`, `_linalg_is_nan` — since 1.3.1 inlined the other three) and if-expressions in
  the select-a-value branches; and, a minor, `: bool` on `ganita_mat_is_symmetric` and its
  `mat_is_symmetric` alias (public names change kind).

## Later — recorded at 1.3.1 (the deep audit, 2026-12-07)

What the 1.3.1 repairs left, and what the audit found upstream. The findings behind each (F-numbers)
are in [`docs/audit/2026-12-07-v1.3.1-audit.md`](../audit/2026-12-07-v1.3.1-audit.md).

- **G-8 — the remaining `_into` forms** (F048). 1.3.1 added `ganita_mat_det_into`, det's bits into
  a held `ganita_mat_inv_scratch_bytes(n)` scratch with no allocation. eigen_sym, the SVD family,
  qr, least_squares and pseudo_inv still take their working memory on every call, and the bump heap
  never gets it back (each doc's MEMORY line gives the bytes). To add, each with a held scratch:
  `eigen_sym_into` (16 + 8n² + 8n bytes), a `ganita_mat_svd_scratch_bytes(m, n, want_uv)` with
  `_into` forms of svd, singular_values, rank and condition, `qr_into` (8m), `least_squares_into`
  (16 + 8mn + 16m) and `pseudo_inv_into`; and a public `mul_into` writing a held product
  (`_ganita_mat_mul_into` does, but it is private and checks nothing).
- **G-9 — an overflow watch for `lu_solve` and `cholesky_solve`** (F010's remainder). From 1.3.1
  gaussian_elim and least_squares watch their substitutions: a component that comes out non-finite
  moves the right-hand side down by 2^-64 and is solved again. These two solve with the caller's
  factor as it comes and do not, so near DBL_MAX a substitution product can overflow although x is
  representable, and the other components can then turn NaN, all with status 0: lu_solve, on lu's
  factor of 2^1022·[[1, 1], [1, 1 + 2^-27]] with b = (2^999, 1.5·2^999), gives x = (−inf, 8) for an
  exact (−7.99999988, 8). Both docs state the gap.
- **G-10 — an output lift and an overflow check for `inv` / `inv_into` on an unmoved factor.**
  Where the elimination did not overflow, an inverse entry that falls below 2^-1022 (in the
  inverse of a matrix near DBL_MAX, say) is solved in m's own scale and carries subnormal
  arithmetic's absolute rounding, as LAPACK's dgetri does; solving 2^64 up and scaling back would
  round it once. And that solve is 1.3.0's, unwatched: an entry above DBL_MAX is ±∞ and can turn
  others in its column NaN (diag(2^-1000, 2^-1030) gives [[2^1000, NaN], [0, +∞]]). 1.3.1 checks
  and re-solves the columns of a MOVED factor's inverse (solved again in A's own scale, or
  refused); the same per-column check on an unmoved factor would cost a scan of each column.
- **G-11 — optionally, a minimal top shift for `qr` and `least_squares`** (F014). Past 2^1000 they
  factor A·2^-64, which rounds an entry below about 2^-958 into the subnormal range: normwise
  negligible, componentwise lossy. The smallest shift that restores the headroom, 2^-(E − 999)
  for E the exponent of max|a_ij| (1 to 24 binades, not 64), would lose less.
- **G-12 — `qr`'s reflector-skip tolerance** (F017). A column whose part on and below the diagonal
  is at most LINALG_EPS·min(max|a_ij|, ||a_k||) is left unreflected, so Q·R matches A in that
  column only to that bound (1e-12 relative at the default LINALG_EPS), not to rounding. Consider
  skipping only an exactly zero sub-column, as LAPACK's dlarfg does, so that the backward error
  stays at rounding level. least_squares shares the step, and its −2 rank verdict is that same test,
  which it would keep. The 1.3.1 audit report's whole-API differential, run after the merge, found
  two costs of the column-relative test itself ([state.md](state.md), Known gap 18): row-graded,
  ill-conditioned least_squares designs that lose a component 1.3.0 solved exactly, and qr returning
  ±inf in R near DBL_MAX, where the 2^-64 working scale has already rounded a tiny column away
  (G-11's smaller shift would keep more of it).
- **G-13 — type `ganita_f32_tanh_fast`?** (F041, deferred at 1.3.1). `x: f32` would change no
  result for a bit-pattern caller (checked at all 2^32 patterns), and a typed f64 argument would be
  narrowed, as `ganita_f32_tanh_cr` narrows it, instead of read by its low 32 bits. What it costs:
  an integer literal in an f32 slot draws a compiler warning, so `tests/ganita.tcyr`'s two literal
  calls (tanh_fast of +inf and of −0) move into variables first, the assertion that pins the
  low-32-bit read flips to 0x3F22991F (RN32(tanh 0.75)), and ADR 0006, ADR 0007's 1.3.1 amendment,
  the `src/crmath_api.cyr` header and the function's doc change with it. The binary64 form stays
  untyped: typing it would make an untyped caller's `var y = ganita_f64_tanh_fast(x)` an f64
  binding.
- **G-14 — `const` for the vendored constants** (F079's generator part). `src/crmath_data.cyr` and
  `src/crmath.cyr` hold 60 scalar constants as writable `var`s (57 and 3), none written or
  address-taken. `scripts/vendor_crmath.py` should emit them as `const` (the generated files are
  not edited by hand), with the bits checked as 1.3.1 checked its own. The 8 tables stay `var`s: at
  cyrius 6.7.18 a const has no storage, and the kernels read every table through its address. A
  const takes no type annotation either, which the three `_GCR_CR_INVLN2_*: f64` carry.
- **G-15 — `[build] test_standalone = true`?** (F052, F075). `cyrius test` prepends
  `[deps].stdlib` to every suite, so a missing include in a test file stays hidden; CI proves an
  include list only where it builds with `--no-deps` (`tests/crmath.tcyr`, the raw-include test,
  the consumer check, the examples). cyrius 6.7.18's `test_standalone` compiles each test with only
  its own includes. The three suites and the `[build].test` stub already build with `--no-deps`,
  warning-free.
- **G-16 — two eigen_sym paths the suite cannot reach** (deferred from 1.3.1's linalg review). On −1
  nothing is written, because the per-row maxima are allocated before out_vecs is first written
  (F081); but ALLOC_MAX caps one allocation, and that array (8n bytes) is always smaller than the
  working copy (16 + 8n²), so only exhausting the heap between the two reaches the path. And the −3
  exit scales out_vals back from the working scale near DBL_MAX, on an exit no test input reaches.
  Both were checked by reading the code.
- **G-17 — quiet a signalling NaN in the `_cr` tier and `tanh_fast`** (found by the 1.3.1 review).
  math_advanced and math_f32 return a NaN argument quieted from 1.3.1 (F026, F027); the correctly
  rounded tier and `ganita_f64_tanh_fast` / `ganita_f32_tanh_fast` were not swept, and
  `ganita_f64_exp_cr`, `ganita_f64_asin_cr` and `ganita_f64_tanh_fast`, for three, return a
  signalling NaN as it is. The fix is a NaN test in each `src/crmath_api.cyr` wrapper (x | the quiet
  bit; for the two-argument forms the rule hypot_cr already follows, x's NaN first), with rows in
  `tests/crmath.tcyr` through the generator.
- **G-18 — per-row scales for the watched back substitutions.** After a move, gaussian_elim and
  least_squares solve the remaining rows 2^64 down, rounding once what that takes into the
  subnormals: a later row's b entry, an earlier component's product, and during gaussian_elim's
  elimination b's column. A component solved after the move then carries an absolute error a
  large coefficient can amplify (under LINALG_EPS = 0, U = [[1, 2^1023, 0], [0, 1, 0],
  [0, 0, 2^-30]] with b = (1, 2^-1011, 2^1000) gives (1, 0, +∞) for (−4095, 2^-1011, 2^1030)).
  A scale per row would remove it; least_squares has spare scratch for the exponents, gaussian_elim
  none. The refusal with a representable solution (a strongly graded U) is the same limit seen from
  the other side: more moves while every x' stays normal would solve more of those.

**Upstream** — fixes that belong to other repos, tracked here. The filing drafts are in the 1.3.1
audit report; none is filed yet.

- **impetus — `_im_cr_hypot`'s NaN pair.** With both arguments NaN it returns x + y, so the target
  picks the NaN: x86_64 returns x's, aarch64 y's when x is quiet and y signalling. ganita 1.3.1
  guards it in `ganita_f64_hypot_cr` (x's NaN, quieted, on every target); the fix belongs in
  impetus.
- **impetus — `_im_cr_hypot_slow_calls`.** Test instrumentation in library code: a plain global
  incremented on every slow-path call, so not thread-safe, and the only global ganita's library
  writes at run time (vendored as `_gcr_im_hypot_slow_calls`; it never feeds a result).
- **cyrius — the typed f32 → f64 boundary.** A typed f32 given to an f64 parameter keeps its 32-bit
  pattern, not widened and with no warning (`ganita_f64_exp_cr` of a typed f32 0.75 returns 1.0),
  while a typed f64 given to an f32 parameter is narrowed. Request: widen, or warn. The
  integer-literal warning is uneven besides: at 6.7.18 it fires for a non-zero literal below 2^52,
  wherever the call sits, so a binary64 pattern such as 0x3FE8000000000000 passes into an f64
  parameter silently while every non-zero binary32 pattern warns in an f32 one, as a small integer
  does in either.
- **stdlib — the `F64_*` constants are writable `var`s**, and stdlib code ganita calls reads them:
  `_f64_rem_pio2`'s large-argument path (F64_ONE and F64_HALF; `ganita_f64_tan` from
  |x| = 2^20·π/2, on every target); the sin and cos polyfills every target lowers `f64_sin` /
  `f64_cos` to, whose kernels read F64_HALF and F64_ONE (`ganita_f32_sin` / `ganita_f32_cos`);
  and, on aarch64, the exp, ln, log2, exp2 and atan polyfills. A consumer that writes one still
  moves ganita's results there, although math_advanced's own reads are private consts from 1.3.1.
  The fix is stdlib's: make them `const`. With G-5, `_f64_rem_pio2` is still a plain `fn` at
  6.7.18.
- **cyrius — re-fold ganita.** The toolchain's own `lib/ganita.cyr` is still 1.2.15 at 6.7.18: it
  carries defects 1.3.1 fixes (lu's unchecked out-param; pow up to ~710 ulp off for |y| > 2^31
  with x within 2^-20 of 1) and none of 1.3.0's or 1.3.1's additions, and it no longer compiles
  beside 1.3.1's bundle (`GANITA_MAT_MAX_ELEMS`, a `const` from 1.3.1, is declared twice). Until a
  fold takes 1.3.1, consumers vendor `dist/ganita.cyr` and leave `ganita` out of `[deps].stdlib`
  (README, *Consuming*).

## Moving the cyrius pin (done at 1.2.7: 6.6.4 → 6.6.7; at 1.2.8: → 6.6.9; at 1.2.9: → 6.6.10; at 1.2.10: → 6.6.11; at 1.2.11: → 6.6.12; at 1.2.12: → 6.6.15; at 1.2.14: → 6.6.18; at 1.2.15: → 6.7.5; at 1.3.0: → 6.7.18)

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
