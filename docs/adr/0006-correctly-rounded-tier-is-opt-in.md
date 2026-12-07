# 0006 — The correctly rounded tier is opt-in `_cr` names, vendored from sibling tags

**Status**: Accepted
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
  asin, atan2, hypot, pow and tanh.
- **asin:** `ganita_f64_asin_cr` and `ganita_f32_asin_cr`, ganita's own. No sibling had a verified asin, so it
  is built in `src/crmath_api.cyr` from the vendored pieces of kimiya's acos: the same 1 − x², √ and atan core,
  with numerator and denominator exchanged, so the core's proven bounds carry over.
- **f32:** `ganita_f32_<f>_cr` for the same sixteen (ganita's f32-parity rule).
- **Bits:** every existing `ganita_f64_*` and `ganita_f32_*` function keeps its bits; only defect
  fixes change them.

**Vendored, never retyped.**
- **The script.** `scripts/vendor_crmath.py` copies each function's dependency closure from the
  siblings' **git tags** (`git show <tag>:path`) into `src/crmath_data.cyr` (tables) and
  `src/crmath.cyr` (kernels), and renames every prefix to `_gcr_` / `_GCR_`.
- **One copy of each helper.** Where a sibling carries its own copy of a kimiya helper, the script
  asserts the copy is text-identical to kimiya's and keeps kimiya's once.
- **`--check`.** It regenerates and compares, and reports "unverified" when the siblings are not
  checked out (as on CI).
- **ganita's own code** is `src/crmath_api.cyr`: the public names and their doc comments, asin, and the
  binary32 tie-breaks no sibling had (log10, tan, hypot, asin).

**Typed signatures.** The binary64 functions take `x: f64` and return `f64`
(`ganita_f64_sincos_cr` returns `(f64, f64)`), because the consumers are typed-code ports. Values
cross the boundary by their bits, so ganita's untyped bit-pattern style calls them unchanged. The
binary32 functions return the binary32 bits in an i64, as the rest of the f32 tier does.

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
  - An exhaustive 2^32 midpoint scan of the twelve one-argument binary32 functions.
  - 7,751 assertions in `tests/crmath.tcyr`.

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
