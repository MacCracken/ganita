# 0006 — The correctly rounded tier is opt-in `_cr` names, vendored from sibling tags

**Status**: Accepted (amended at 1.3.1, 1.5.1, 1.5.2, 1.6.0 and 1.6.1, see the end)
**Date**: 2026-12-07
**Version**: 1.3.0

## Context

ganita's transcendentals and the stdlib polyfills they sit on aim at about 1 ulp, and nothing decides
the last bit. Against MPFR, `ganita_f64_hypot` misrounds 34 % of ordinary arguments, `ganita_f64_pow`
and `ganita_f64_atan2` about 10 % and 25 %, and the stdlib's `exp`, `sin` and `cos` polyfills 3–10 %.
glibc misrounds 22–145 times less often. On x86_64 the builtins are x87, so their bits also differ by
target.

Seven consumers needed correct rounding and wrote or vendored private copies: impetus, kimiya,
pravash, ushma, pramana, rasayan and bodh. Two more, soorat and sharira, needed it for binary32.
Their reasons were golden-row parity against a corrected oracle, deterministic replays across
targets, and accuracy as the ecosystem's stated aim
([`2026-11-09-correctly-rounded-exp-sin-cos-hypot`](../development/issues/archived/2026-11-09-correctly-rounded-exp-sin-cos-hypot.md)).
Verified implementations already existed at the siblings' release tags, under the same author and the
same license:
- kimiya 2.0.1: exp, expm1, ln, log10, pow, sin, cos, sincos, atan2 and acos. Each is two-phase
  (Ziv), with a triple-double accurate path, on MPFR-generated tables.
- pramana 2.0.1: log1p, tan and log2. ushma 2.0.0: tanh. Both are built on kimiya's helpers.
- impetus 2.0.0: hypot, with an exact slow path.
- sharira 2.1.1 and jantu 2.0.1: the binary32 narrowing with its midpoint tie-break.

The questions were whether ganita's existing functions should change, and how to take the code.

## Decision

**A separate, opt-in tier.**
- **f64:** `ganita_f64_<f>_cr` for exp, expm1, ln, log1p, log2, log10, sin, cos, sincos, tan, acos,
  asin, atan (1.3.1), atan2, hypot, pow and tanh.
- **asin:** `ganita_f64_asin_cr` and `ganita_f32_asin_cr`, ganita's own. No sibling had a verified asin, so it
  is built in `src/crmath_api.cyr` from the vendored pieces of kimiya's acos: the same 1 − x², √ and atan core,
  with numerator and denominator exchanged, so the core's proven bounds carry over.
- **atan** (1.3.1): `ganita_f64_atan_cr` is kimiya's correctly rounded atan2 at (x, 1), whose angle is atan x
  exactly, and `ganita_f32_atan_cr` sharira's binary32 atan2 at (x, 1); the midpoint scan lists atan's two
  binary32 midpoint arguments, so the binary32 form is proved by exhaustion like the other one-argument functions.
- **f32:** `ganita_f32_<f>_cr` for the same seventeen (ganita's f32-parity rule).
- **Bits:** every existing `ganita_f64_*` and `ganita_f32_*` function keeps its bits; only defect
  fixes change them.

**Vendored, never retyped.**
- **The script.** `scripts/vendor_crmath.py` copies each function's dependency closure from the
  siblings' **git tags** (`git show <tag>:path`) into `src/crmath_data.cyr` (tables) and
  `src/crmath.cyr` (kernels), and renames every prefix to `_gcr_` / `_GCR_`.
- **One copy of each helper.** Where a sibling carries its own copy of a kimiya helper, the script
  asserts the copy is text-identical to kimiya's and keeps kimiya's once.
- **`--check`.** It regenerates and compares, and reports "unverified" when the siblings are not
  checked out (as on CI; from 1.3.1 it checks a sha256 record there instead, see the end).
- **ganita's own code** is `src/crmath_api.cyr`: the public names and their doc comments, asin, atan, and the
  binary32 tie-breaks no sibling had (log10, tan, hypot, asin).

**Typed signatures.** The binary64 functions take `x: f64` and return `f64`
(`ganita_f64_sincos_cr` returns `(f64, f64)`), because the consumers are typed-code ports. The
binary32 functions take `x: f32` and return the binary32 bits in an i64, as the rest of the f32 tier
does. An untyped value crosses the boundary by its bits, so ganita's untyped bit-pattern style calls
them unchanged; a binary64 result bound with no annotation is an f64 binding, though, so its bits
pass on as they are but arithmetic and comparisons with it on the left are binary64 operations. A
typed value does not always cross by its bits (cyrius 6.7.18): a typed f64 given to an `f32`
parameter is narrowed, rounded to the nearest binary32; a typed f32 given to an `f64` parameter is
passed by its 32-bit pattern, not widened, and the compiler does not warn, so a typed-code port
must widen with `f32_to` before calling a binary64 function. (1.3.0 said every value crossed by its
bits; 1.3.1 corrects it here and in the module header, which spells the rules out. From cyrius 6.7.23
the typed f32 is widened: the 1.5.2 amendment.)
`ganita_f64_tanh_fast` and `ganita_f32_tanh_fast` ([ADR 0007](0007-tanh-fast-is-opt-in.md)) are
untyped.

## Consequences

**Positive.**
- One verified copy replaces the private ones, and the consumers can convert.
- The same bits on every target: only + − × ÷, `f64_sqrt`, `f64_floor` and integer operations, no
  x87 and no polyfill.
- No existing caller's bits move.
- 1.3.0 checked it on top of the siblings' own sweeps:
  - `scripts/oracle/cr_verify.py`: about 250,000 arguments per binary64 function, plus about 20,000
    with the accurate path forced, and 112,000–121,000 per binary32 function. Every one equals
    MPFR 4.2.2, with identical bits on x86_64 and aarch64.
  - An exhaustive 2^32 midpoint scan of the twelve one-argument binary32 functions (thirteen with
    atan's, merged in at 1.3.1).
  - 7,751 assertions in `tests/crmath.tcyr` (8,488 at 1.3.1).

**Negative.**
- `dist/ganita.cyr` grows from 5,036 to 12,451 lines, and the fold into cyrius's stdlib grows with it.
- ganita now owns 139 vendored kernels, about 4,400 lines, that it did not write. A fix in a sibling
  reaches ganita only by re-running the script against the new tag.
- The kernels are not counted in `scripts/coverage-honest.sh`'s gated figure. They are reported
  beside it; their evidence is the MPFR sweep and the tag check.
- Correct rounding costs time. It ranges from about 50 ns (exp, expm1) to 190 ns (tan) a call,
  against 15–60 ns for the approximate forms.
- pow's and atan2's binary32 ties, and binary64 pow at pairs within 2^-130 of a rounding boundary,
  are argued from the accurate path's error bound, not enumerated. The module header says so.

**Neutral.**
- The special functions pramana owns can move here later on these primitives (see the roadmap's
  scope decision).
- Routing the existing names, or stdlib `f64_exp` / `f64_sin`, through the tier remains possible as
  a separate decision.

## Alternatives considered

- **Make `ganita_f64_hypot`, `_pow`, `_atan2`, `_tan`, `_tanh` and `_acos` themselves correctly
  rounded.** Rejected for 1.3.0: it changes every consumer's bits at once. hypot and tanh would also
  become 1.6–5× slower for callers who never asked for correct rounding.
- **Write the tier afresh in ganita.** Rejected: the siblings' code is already verified against
  MPFR on three targets. Retyping it would add risk and remove the provenance check.
- **Leave it in the consumers.** Rejected: seven copies of the same functions, which the filing
  exists to end.
- **jantu's binary32 fast polynomials.** Not vendored. They save 5–15 ns a call, but each needs its
  own exhaustive fast-against-exact proof. The narrowing method needs only the midpoint scan.

## Amended at 1.3.1

- **atan joins the tier** in both formats (above): a consumer no longer has to know that atan2(x, 1)
  is a correctly rounded atan.
- **The binary32 tanh narrows `ganita_f64_tanh_fast`**, not the correctly rounded binary64 tanh: one
  exception to the narrowing-only rule above, taken because the fast kernel was already in the tier
  and the proof is an exhaustive one. At all 2^32 arguments it gives the same bits as narrowing the
  correctly rounded binary64 tanh, at about half the cost; why, and what that asks of tanh_fast, is in
  [ADR 0007](0007-tanh-fast-is-opt-in.md)'s amendment.
- **The typed-signatures paragraph** above is corrected: a typed f32 is not widened on its way into a
  binary64 function, and a binary64 result bound with no annotation is an f64 binding.
- **`ganita_f32_hypot` is correctly rounded, and its bits changed.** The Bits rule above lets only
  defect fixes move an existing function's bits, and 1.3.0's doc promised no particular rounding,
  so this is a decision, taken for 1.3.1 and recorded here. Through 1.3.0 it narrowed
  `ganita_f64_hypot` and missed the correctly rounded value near binary32 midpoints: 625 of
  1,350,001 MPFR rows, 11,874 of 44,903 constructed near-midpoint pairs, and FLT_MAX for +∞ at
  exactly the overflow threshold. It now uses an exact binary32 method in `src/math_f32.cyr`: the
  legs square exactly in binary64, one square root, and a result on a binary32 rounding boundary is
  settled exactly. A result moves only where 1.3.0 misrounded, to the correctly rounded value. The
  speed objection under Alternatives does not hold for it: the exact method is about 2.7 times
  faster than 1.3.0's narrowed form (14–16 against 40 ns a call) and about 14 times faster than
  `ganita_f32_hypot_cr` (200–208 ns), whose bits it gives on every pair compared (30,003,267).
  `ganita_f32_hypot_cr` keeps its own method and stays the tier's reference: forwarding it to
  `math_f32` would break the tier's rule of needing nothing else in ganita, and a copy of the
  method would duplicate it inside the tier.
- **hypot_cr's two-NaN case.** "The same bits on every target" (above) failed there through 1.3.0:
  with both arguments NaN impetus's hypot returns x + y, which leaves the choice to the target, and
  aarch64, which gives a signalling NaN priority, returned y's NaN for a quiet x and a signalling y
  where x86_64 returns x's. From 1.3.1 `ganita_f64_hypot_cr` settles two NaN arguments itself and
  returns x's, quieted, on every target; x86_64's bits do not change.
- **One vendored global is written at run time.** hypot_cr's slow path (results below 2^-1021,
  exact ties, the rare pairs phase 1 cannot decide) adds 1 to `_gcr_im_hypot_slow_calls`, impetus's
  test counter, vendored with the kernel. It never feeds a result, but it is a plain global, so
  concurrent calls lose counts. Both hypot_cr docs say so; removing it waits on impetus.
- **`--check` without the siblings.** Through 1.3.0 it reported "unverified" there and exited 0,
  so where ganita is checked out alone, as on CI, nothing could see a hand edit of
  `src/crmath.cyr` or `src/crmath_data.cyr`. Every write now records both files' sha256 in
  `scripts/vendor_crmath.py`, and `--check` verifies that record first: without the siblings it
  exits 0 only when the record matches (the tags are not re-read), and with them it also
  regenerates both files from the tags and compares them byte for byte. CI runs it from 1.3.1.

## Amended at 1.5.1

- **pow_cr and a signalling NaN.** pow(x, ±0) = 1 and pow(+1, y) = 1 hold for a quiet NaN operand only
  (IEEE 754-2019 §9.2.1). The vendored kernel answers both before it tests for a NaN, so through 1.5.0
  both `pow_cr` forms gave 1 for a signalling operand too. From 1.5.1 they return that operand
  quieted, sign and payload kept. The test is in ganita's own `src/crmath_api.cyr`, not in the
  vendored kernel, and the binary32 form makes it on the binary32 bits, because widening quiets the
  NaN. Plain `ganita_f64_pow` and `ganita_f32_pow` keep 1: they follow C99 Annex F, which does not
  tell the two kinds of NaN apart.

## Amended at 1.5.2

- **A typed f32 is widened on its way into a binary64 function, from cyrius 6.7.23.** The compiler now
  stores an f32 value into an `f64` slot (a parameter, a variable, a return) as the exact binary64
  value, so `ganita_f64_exp_cr` of a typed f32 0.75 is RN(e^0.75), as with `f32_to`. Through cyrius
  6.7.22 the 32-bit pattern was read as a binary64 and that call returned 1, with no warning. Nothing
  in ganita changed: the parameters were `f64` already. `f32_to` gives the same value on every
  toolchain, so code that must build on an older one keeps it. An untyped value still crosses by its
  bits, and a binary32 function's i64 result is still a pattern, never to be bound to an f64.

## Amended at 1.6.0

- **hypot_cr and a signalling NaN beside an infinity** (roadmap G-19). hypot(±∞, y) = +∞ holds for every y
  that is not a signalling NaN (IEEE 754-2019 §9.2.1); through 1.5.3 both `hypot_cr` forms gave +∞ for that one
  too. They return it quieted now, sign and payload kept, as glibc's `hypot` does and as 1.5.1 settled for
  `pow_cr`. The test is ganita's own, in `src/crmath_api.cyr`, made only under an infinite result, and in the
  binary32 form on the binary32 bits, because widening quiets the NaN. Plain `ganita_f64_hypot` and
  `ganita_f32_hypot` keep +∞ (C99 Annex F), so `ganita_f32_hypot` and `ganita_f32_hypot_cr` now differ in that
  one case.
- **`ganita_f32_tanh_fast` is typed** (roadmap G-13): `x: f32`, as every binary32 function of the tier, so the
  "untyped" sentence of *Typed signatures* above holds for `ganita_f64_tanh_fast` alone.
  [ADR 0007](0007-tanh-fast-is-opt-in.md)'s 1.6.0 amendment has what changes for a caller.

## Amended at 1.6.1

- **Some kernels carry a public promise of their own** ([ADR 0010](0010-the-steps-below-the-rounding-have-names.md)).
  `src/crmath_wide.cyr` gives names to the sums and products without error, the arithmetic in three parts and the
  logarithm, the exponential, the sine and the cosine before they are rounded. So a new tag of a sibling has to pass
  `scripts/oracle/wide_verify.py` beside `cr_verify.py`: a kernel can keep its rounded results and lose a bound.
- **The roots of the vendoring script are all the names that ganita's own files read**, constants too, and `--check`
  holds the list to that, with or without the siblings. Before, some were vendored only because another kernel needed
  them, and a new tag could have dropped one. The generated files did not change.
