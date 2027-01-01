# ganita

> **Linear-algebra & advanced-math distfile for the AGNOS-lineage Cyrius
> ecosystem** — dense `matrix` ops, a `linalg` decomposition/solver suite
> (LU / QR / Cholesky / SVD / eigensolver / least-squares / pseudo-inverse),
> the advanced `math` functions (transcendental + number theory), and a
> native single-precision `f32` scalar tier. Foldable into stdlib
> byte-identical per the sandhi pattern.

**ganita** (Sanskrit गणित — *calculation, mathematics*) is the home for the
math-domain modules that don't belong in the primitives-only stdlib floor.
Written in [Cyrius](https://github.com/MacCracken/cyrius).

## Status

**1.6.2** — toolchain 6.8.8. 1.6.2 adds the notices of fdlibm, and changes no code. 1.6.1 gave names to the steps that
carry a number in two or three f64s, so that a formula is rounded once. 1.6.0 added sums that lose nothing, however long they run. 1.3.1 repaired a deep
audit's 84 findings (a few only in part, the remainder documented): linalg's out-param, range and rank contracts; `pow` for large y
with x near 1; an f32 twin of every `ganita_f64_*` transcendental and a correctly rounded
`ganita_f32_hypot`; a correctly rounded `atan`; a
[thread-safety contract](SECURITY.md#thread-safety); and a real fuzz harness, which CI runs in
poison mode. See [`CHANGELOG.md`](CHANGELOG.md) for the full history and
[`docs/development/state.md`](docs/development/state.md) for the live snapshot.
Recent releases in brief:

| | |
|---|---|
| **1.6.2** | the notices of fdlibm in `src/` and in the bundle, and [`LICENSE-THIRD-PARTY`](LICENSE-THIRD-PARTY), which a release carries; no code changes; toolchain 6.8.8 |
| **1.6.1** | 21 public names for the steps below the correctly rounded tier: sums and products without error, arithmetic with three f64s, and ln, log2, exp, expm1, sin and cos in two or three parts, each with its error bound ([ADR 0010](docs/adr/0010-the-steps-below-the-rounding-have-names.md)); no result changes; toolchain 6.8.8 |
| **1.6.0** | exact running sums: `GanitaSum32`, `GanitaSumProducts` and `GanitaSum64` add, take away and compare without any error and round once where they are read ([ADR 0009](docs/adr/0009-exact-sums-are-fixed-width-integers.md)); `hypot_cr` of an infinity and a signalling NaN is a quiet NaN (was +∞); `ganita_f32_tanh_fast` takes a typed `f32`; `ganita_mat_is_symmetric` is a `bool`; **announced: `ganita_f64_tanh` returns `ganita_f64_tanh_fast`'s bits from 1.7.0**; toolchain 6.8.6 |
| **1.5.3** | `ganita_mat_print` returns the negative errno of the first write that failed, and writes nothing after it (it returned 0 for text that was lost); toolchain 6.8.3 |
| **1.5.2** | `lu_solve`, `cholesky_solve`, `inv`, `gaussian_elim` and `least_squares` no longer lose a term, or a whole row, where some component of the solution passes DBL_MAX: 1.4.1's watched substitution could return a finite wrong component with a success status; toolchain 6.8.0 |
| **1.5.1** | `ganita_f64_pow_cr` / `ganita_f32_pow_cr` give a quiet NaN for pow(sNaN, ±0) and pow(+1, sNaN) (were 1; a quiet NaN still gives 1, and plain `pow` is unchanged); toolchain 6.7.21 |
| **1.5.0** | an allocation-free `_into` form for everything that allocates: `eigen_sym_into`, `svd_into`, `singular_values_into`, `rank_into`, `condition_into`, `pseudo_inv_into`, `qr_into`, `least_squares_into`, `mul_into`, each its twin's bits at 0 bytes a call, and a `_scratch_bytes` function per family; toolchain 6.7.18 |
| **1.4.1** | every watched substitution solves each row at its own scale, so a move no longer rounds away what a later row needs; `gaussian_elim` and `least_squares` share `lu_solve`'s watched pass and solve the graded systems they refused; the inverse of an unmoved factor is lifted 2^64 where an entry falls below 2^-1022; `eigen_sym`'s −1 and −3 paths pinned; toolchain 6.7.18 |
| **1.4.0** | `lu_solve`, `cholesky_solve` and the inverse of an unmoved factor watch their substitutions: a component above DBL_MAX is ±inf, correctly signed, never NaN, and past about 2^3072 the solve is refused; `qr` scales past 2^1000 by 1 to 24 binades (not 64) and reflects every nonzero tail, so Q·R matches A to rounding and R is exactly upper triangular; toolchain 6.7.18 |
| **1.3.1** | deep audit, 84 findings: `lu` / `cholesky` check their out-param's shape (an undersized one was a heap overwrite returned as success), overlapping out-params are refused, `cholesky(A, A)` works in place; `least_squares` returns `-2` for a rank-deficient design; the lu family and `gaussian_elim` take an overflowing step in a 2^-64 working scale, `eigen_sym` scales near DBL_MAX, `det` keeps a separate exponent; the O(n³) factor loops walk row pointers ([ADR 0008](docs/adr/0008-hot-loops-walk-pointers.md)), 2.9–5.2× faster at 40×40; `pseudo_inv` / `rank` / `condition` take a wide matrix; `ganita_mat_det_into`, `ganita_mat_singular_values`; `ganita_f32_sinh` / `cosh` / `tanh` / `asin` / `acos` / `asinh` / `acosh` / `atanh`; `ganita_f64_atan_cr` / `ganita_f32_atan_cr`; `pow` for y beyond ±2^31 with x near 1 (was up to ~710 ulp off); `ganita_f32_hypot` correctly rounded; `math_advanced`'s f64 functions return a NaN argument quieted, and the NaN they create, like the failure NaN of `det`, `condition` and `trace`, has the same bits on every target; a real fuzz harness, run by CI in poison mode; toolchain 6.7.18 |
| **1.3.0** | `ganita_f64_*_cr` / `ganita_f32_*_cr` (exp, expm1, ln, log1p, log2, log10, sin, cos, sincos, tan, acos, asin, atan2, hypot, pow, tanh), vendored from kimiya / pramana / ushma / impetus tags (asin ganita's own); `ganita_f64_fmod` / `ganita_f32_fmod` (exact); `ganita_f64_tanh_fast` / `ganita_f32_tanh_fast`; `ganita_mat_inv_into`; `lu_solve` / `cholesky_solve` take no memory; eigen_sym's relative stop; qr / least_squares near DBL_MAX; `pow(-1, huge)`; gaussian_elim judges A alone; toolchain 6.7.18 |
| **1.2.15** | toolchain 6.7.5 (the W2 stdlib wave) |
| **1.2.14** | toolchain 6.6.18; `dist/ganita.cyr` carries a compile-verified `# Requires` block (raw-includable); `dist/ganita.deps` 10 leaves → `math alloc fmt` |
| **1.2.13** | `pseudo_inv` / `condition` work in the SVD's working scale: no NaN entries for a σ below 2^-1024, and condition(DBL_MAX·[[1, 1], [1, −1]]) is 1, not −1.0 |
| **1.2.12** | SVD rewritten as Jacobi on a column- and row-pivoted QR ([ADR 0005](docs/adr/0005-svd-is-jacobi-on-a-pivoted-qr.md)): no finite input known to reach non-convergence, now `-3`; 2.5–2.8× faster at 20×20 and 40×40; non-finite input refused across linalg ([ADR 0004](docs/adr/0004-non-finite-input.md)); toolchain 6.6.15 |
| **1.2.11** | `ganita_f64_tan` / `ganita_f32_tan` (fdlibm `k_tan`; tan needs stdlib math ≥ 6.6.9, [ADR 0003](docs/adr/0003-tan-uses-stdlib-rem-pio2.md)); `binomial` refuses only past i64_MAX; `atan2` signed zeros / NaN / (±∞, ±∞); sinh/tanh/atanh/asinh/acosh/asin up to 1.3e8 ulp → ~2; sinh/cosh overflow band 495 → 1 ulp; toolchain 6.6.12 |
| **1.2.10** | toolchain 6.6.11; `cyrius coverage --min 100` (6.6.11 no longer counts the uncallable `main`) |
| **1.2.9** | f32 `sin` / `cos` correct past 2^63 (the NaN guard dropped — stdlib's `f64_sin` reduces every finite argument since cyrius 6.6.9); toolchain 6.6.10 |
| **1.2.8** | `pow` within 1 ulp everywhere — an fdlibm `e_pow` core replaces `exp(y·ln x)` (909 ulp) and the squaring path (772 ulp); toolchain 6.6.9. Except one band its sweeps missed, fixed in 1.3.1: y beyond ±2^31 with x within 2^-20 of 1, up to ~710 ulp off through 1.3.0, at most ~0.83 ulp seen since (MPFR, sampled) |
| **1.2.7** | `pow` answers the C99 Annex F special values (was NaN for every infinite base/exponent off the integral path, and for `pow(1, NaN)`); toolchain 6.6.7 |
| **1.2.6** | `ganita_f64_cbrt`, correctly rounded for every f64 (and so every f32); `inv`/`qr`/`pseudo_inv` stop discarding scratch; element cap settled by ADR 0002; toolchain 6.6.4 |
| **1.2.5** | toolchain 6.6.0 → 6.6.2 |
| **1.2.4** | relative tolerances, one-sided Jacobi SVD, exact integer `pow`, f32 comparators; mat_mul 3.34× |
| **1.2.3** | P(-1) sweep: audit, hardening, optimization, runnable examples, security policy |
| **1.2.2** | `mat_least_squares` forms no Q at all (was a SIGSEGV at m ≈ 5793); every internal allocation checked |
| **1.2.1** | toolchain 6.5.36 → 6.6.0 |
| **1.2.0** | native f32 arithmetic (`add`/`sub`/`mul`/`div`), `lerp` de-widened onto it |
| **1.1.x** | the f32 scalar tier; linalg and f32 test suites; the `f64_pow` domain fix |
| **1.0.0** | initial carve out of cyrius stdlib (v6.1.26) |

## Modules

| Module | Public prefix | Surface |
|--------|---------------|---------|
| `matrix` | `ganita_mat_*` | dense f64 matrix: new / from / identity / get / set / add / sub / scale / mul / mul_into / transpose / dot / print |
| `linalg` | `ganita_mat_*` | copy / neg / row / col / set_row / set_col / submatrix / trace / eq / is_symmetric / frobenius / max_norm · LU / det / inverse / Cholesky / QR / Gaussian-elim / least-squares / eigen-sym / SVD / singular values / pseudo-inverse / rank / condition, each that takes working memory also as an allocation-free `_into` form on a held scratch (`_scratch_bytes` sizes it) |
| `math_advanced` | `ganita_f64_*`, `ganita_fibonacci`/`ganita_binomial` | transcendental (sinh/cosh/tanh/pow/cbrt/tan/asin/acos/atan2/asinh/acosh/atanh/hypot), exact fmod, number theory |
| `crmath_data`, `crmath` | private `_gcr_*` | the correctly rounded tier's tables and kernels, vendored by `scripts/vendor_crmath.py` from sibling tags (never edited by hand) |
| `crmath_api` | `ganita_f64_*_cr`, `ganita_f32_*_cr`, `ganita_f64_tanh_fast` / `ganita_f32_tanh_fast` | the correctly rounded tier: exp / expm1 / ln / log1p / log2 / log10 / sin / cos / sincos / tan / acos / asin / atan / atan2 / hypot / pow / tanh, RN of the exact value, the same bits on every target; and the opt-in fast tanh built on its exp |
| `math_f32` | `ganita_f32_*` | single-precision scalar tier: native arithmetic (add/sub/mul/div), comparators (lt/le/gt/ge), shape (abs/neg/sign/min/max/clamp/floor/ceil/trunc/round/lerp), sqrt, fmod, and transcendentals (exp/exp2/ln/log2/sin/cos/tan/asin/acos/atan/atan2/sinh/cosh/tanh/asinh/acosh/atanh/pow/hypot/cbrt), a twin of every `ganita_f64_*` one: most widen onto the f64 function and narrow, while hypot and cbrt are correctly rounded by binary32 methods of their own |
| `exact_sum` | `ganita_sum32_*`, `ganita_sum_products_*`, `ganita_sum64_*` | exact running sums of binary32 values, of products of two of them and of binary64 values: clear / add / sub / cmp, and a read rounded once to f32 or f64; fixed-size structs, no allocation |
| `crmath_wide` | `ganita_f64_two_sum`, `_two_prod`, `_sum3_cr`, …; `ganita_td_*`; `ganita_f64_*_dd`, `ganita_f64_*_td` | what a formula needs to be rounded once: sums and products with what their rounding lost, norm / add / mul / div / sqrt on three f64s, and ln / log2 / exp / expm1 / sin / cos in two parts (within 2^-66) or three (2^-135) |

### Back-compat aliases

`src/_compat.cyr` forwards 55 names (`mat_mul`, `f64_pow`, `binomial`, …)
to the canonical `ganita_*` API for the migration window. Deprecated; removed
once the ecosystem re-pins. Two of them, `f64_cbrt` (1.2.6) and `f64_tan`
(1.2.11), are not legacy names: they arrived with their functions, under the
stdlib-style name the requesting consumer reaches for.

## Two contracts worth knowing before you call anything

**Constructors return null, they do not abort.** `ganita_mat_new` returns `0` for
a non-positive dimension, for an element count past `GANITA_MAT_MAX_ELEMS`
(33,554,430 — the CWE-190 guard that keeps `16 + rows*cols*8` from wrapping i64,
and a deliberate per-matrix memory limit, [ADR 0002](docs/adr/0002-element-cap-is-policy.md)),
and for an allocation failure. Every function that builds a matrix propagates
that null. **Check it.** ganita 1.2.2 fixed a SIGSEGV that existed only because
one internal caller did not, on a caller's matrix that was 0.05 % of the cap.

**Failure is reported in each function's own vocabulary**, settled in
[ADR 0001](docs/adr/0001-failure-vocabulary.md): null for the matrix- and
array-returning functions; **negative** for the status ones (`-1` allocation,
`-2` contract violation, `-3` non-convergence), so `< 0` is a universal failure
test; and **NaN** for the f64-returning ones (`det`, `det_into`, `condition`, `trace`,
`frobenius`, `max_norm`, `dot`) — because for `det` and `condition`, `0.0` and `-1.0`
are real answers *about the matrix*, and overloading either would report an
invertible matrix as singular. Four functions fail with `0` instead of a
negative: `ganita_mat_lu`, whose successes are the permutation signs `+1`/`-1`,
and `ganita_mat_cholesky`, `ganita_mat_gaussian_elim` and `ganita_mat_inv_into`,
which return `1` on success. A NaN or infinite input is refused by every function that judges a
matrix ([ADR 0004](docs/adr/0004-non-finite-input.md)). The full table is in
[`docs/examples/README.md`](docs/examples/README.md).

## Build

```sh
cyrius deps                               # resolve stdlib deps (incl. math)
cyrius build src/main.cyr build/ganita    # compile the smoke (exits 42)
cyrius test                               # [build].test + every tests/*.tcyr
cyrius distlib --all                      # regenerate dist/ganita.cyr (the fold artifact)
```

## Consuming

ganita's product is one bundle, `dist/ganita.cyr`; from 1.3.1 each GitHub release attaches it,
with `dist/ganita.deps`, from 1.6.2 `LICENSE-THIRD-PARTY`, and their `SHA256SUMS`. It opens with a `# Requires` block that
includes the stdlib leaves it needs (`math`, `alloc`, `fmt`; `dist/ganita.deps` lists them),
so a single include compiles wherever those leaves are in your `lib/`:

```cyrius
include "vendor/ganita.cyr"     # this release's dist/ganita.cyr, copied into your tree
```

cyrius also folds the bundle into its stdlib as `lib/ganita.cyr`, but a fold trails the
release: cyrius 6.8.7 and 6.8.8, the toolchain ganita 1.6.2 pins, carry **ganita 1.6.0** (no steps with two and
three f64s), 6.8.4 to 6.8.6 carry 1.5.3 (no exact sums), 6.8.1 to 6.8.3 carry 1.5.2, 6.7.22 to 6.8.0 carry 1.5.1, 6.7.19 to 6.7.21 carry 1.5.0, and 6.7.18 carries 1.2.15, which has none of 1.3.0's additions
(the `_cr` tier, `fmod`, `tanh_fast`, `inv_into`) and nothing later. `include "lib/ganita.cyr"` gets whatever your
toolchain folded, and the file's second line says which (`# Version: …`). To use a newer
ganita than that, vendor the bundle as above, include it instead of `lib/ganita.cyr`, and
leave `ganita` out of your manifest's `[deps].stdlib`. With both copies in scope the build
fails: from 1.3.1 ganita declares `GANITA_MAT_MAX_ELEMS` a `const`, so the older copy's `var` of that
name is an error (`already declared as a top-level const`) whichever copy comes first, and
each function the two share draws a duplicate-function warning besides. (Through 1.3.0 the
duplicates only warned, and the last definition won.)

The bundle needs **cyrius 6.7.8 or later** (from 1.3.0): its correctly rounded kernels index typed
`f64` arrays, which 6.7.7 and earlier reject. A consumer that vendors it and builds with
`--no-deps` against its toolchain's own `lib/` compiles with no warnings and runs on every
cyrius from 6.7.8 to 6.8.8, and fails to compile on 6.7.7. Stdlib `math` must be in scope
on every target. It holds the software polyfills every target lowers `f64_sin` / `f64_cos`
to (behind `ganita_f32_sin` and `ganita_f32_cos`), and aarch64 also `f64_exp`, `f64_ln`,
`f64_exp2`, `f64_log2` and `f64_atan` (x86_64 uses x87 instructions for those five); and
`ganita_f64_tan` and `ganita_f32_tan` call its fdlibm argument reduction `_f64_rem_pio2`
(stdlib math has carried it since cyrius 6.6.9;
[ADR 0003](docs/adr/0003-tan-uses-stdlib-rem-pio2.md)). From 1.3.1 ganita reads none of
stdlib's `F64_*` constants itself; it keeps private `const` copies.

An optimized build of ganita is your program's own switch: `cyrius build --release` (or `CYRIUS_RELEASE=1`, or
`release = true` under `[build]`), from cyrius 6.8.8 on, writes ganita's functions a second time with the rest of your
program: the same results in half to four fifths of the plain build's instructions, on x86_64 Linux, Intel macOS and
agnos (elsewhere the switch gives the plain build).

## Examples

Runnable programs in [`docs/examples/`](docs/examples/): matrix basics, the three routes to
a square solve, least-squares fitting, the decompositions, the f32 bit-pattern contract,
the correctly rounded tier with the allocation-free solves, running sums that lose
nothing, and a formula that is rounded once. Each checks the results it
prints and exits non-zero on a wrong one, and CI builds and runs every one, so an example
that stops being true fails the gate.

```sh
cyrius build docs/examples/01-matrix-basics.cyr /tmp/ex01 && /tmp/ex01
```

## Documentation

- [`docs/examples/`](docs/examples/) — runnable programs, gated by CI
- [`docs/guides/`](docs/guides/) — task-oriented how-tos
- [`docs/adr/`](docs/adr/) — architecture decision records (*why X over Y?*)
- [`docs/architecture/`](docs/architecture/) — non-obvious constraints (*what's true about the code?*)
- [`docs/audit/`](docs/audit/) — security and hardening sweeps
- [`docs/development/state.md`](docs/development/state.md) — live state snapshot
- [`docs/development/roadmap.md`](docs/development/roadmap.md) — milestones through v1.0
- [`SECURITY.md`](SECURITY.md) — attack surface, [thread safety](SECURITY.md#thread-safety) (what a multi-threaded caller owns: `LINALG_EPS` is one process-wide variable, a scratch buffer or out-param belongs to one call at a time, and matrices are not locked) and reporting
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — the gate, and the house rules

## License

GPL-3.0-only. Some functions are ported from Sun's fdlibm, and one has coefficients from Cephes:
[`LICENSE-THIRD-PARTY`](LICENSE-THIRD-PARTY) names them, with Sun's notices, which `dist/ganita.cyr` holds too.
